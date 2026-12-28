"""Expand the released patch kit into an inspectable Leopard source tree."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

from inventory import read_lock
from package import NAME

CODEX = "codex-rust-v0.180.0"
PREFIX = NAME + "-patched-source"


def vendor_inputs(work, rows):
    # Vendoring the whole upstream workspace would fetch unused V8 submodules.
    # prepare.py fetches and checks libc separately.
    deps = [r for r in rows if "patch" in r and r["name"] != "libc"]
    lines = ['[package]', 'name="source-inputs"', 'version="0.1.0"', 'edition="2024"',
             '[lib]', 'path="lib.rs"', '[dependencies]']
    for row in deps:
        source = row["source"]
        if source == "crates.io":
            spec = f'"={row["version"]}"'
        else:
            url, rev = source.removeprefix("git+").split("#")
            spec = f'{{git="{url.split("?")[0]}",rev="{rev}"}}'
        lines.append(f'{row["name"]} = {spec}')
    (work / "lib.rs").touch()
    (work / "Cargo.toml").write_text("\n".join(lines) + "\n")
    subprocess.run(["cargo", "vendor", "--quiet", "--versioned-dirs", "vendor"], cwd=work,
                   check=True, stdout=subprocess.DEVNULL)
    lock = read_lock((work / "Cargo.lock").read_bytes())
    for row in deps:
        entry = lock[row["name"], row["version"]]
        if row["source"] == "crates.io":
            matches = entry["checksum"] == row["sha256"]
        else:
            matches = entry["source"] == row["source"]
        if not matches:
            raise ValueError(f"wrong source for {row['name']}")
    return work / "vendor"


def normalized(info):
    info.uid = info.gid = 0
    info.uname = info.gname = ""
    info.mtime = 978307200
    if info.isfile():
        info.mode = 0o755 if info.mode & 0o111 else 0o644
    return info


def build(kit, out):
    dest = out / (PREFIX + ".tar.gz")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        root = work / (NAME + "-source")
        with tarfile.open(kit) as tar:
            tar.extractall(work, filter="data")
        # Capture the kit inventory before preparation generates local configs and links.
        files = [p for p in root.rglob("*") if p.is_file()]
        rows = json.loads((root / "licenses/dependencies.json").read_text())
        vendor = vendor_inputs(work, rows)
        subprocess.run([sys.executable, root / "prepare.py", "--vendor", vendor], check=True)
        port = root / "port"
        tree = port / CODEX
        for patch in ("leopard.patch", "interactive.patch"):
            subprocess.run(["git", "apply", root / "bench" / patch], cwd=tree, check=True,
                           env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(port)))
        expected = {Path(r["patch"]).stem for r in rows if "patch" in r}
        if expected != {p.name for p in (port / "patches").iterdir()}:
            raise ValueError("incomplete patched crate inventory")
        for folder in (tree, port / "patches"):
            files.extend(p for p in folder.rglob("*") if p.is_file() or p.is_symlink())
        with dest.open("wb") as raw, \
                gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0, compresslevel=6) as gz, \
                tarfile.open(fileobj=gz, mode="w", format=tarfile.GNU_FORMAT) as tar:
            for path in sorted(files):
                tar.add(path, PREFIX + "/" + path.relative_to(root).as_posix(),
                        recursive=False, filter=normalized)
    return dest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kit", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(build(args.kit, args.output))
