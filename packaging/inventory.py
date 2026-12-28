"""Generate the target inventory from Cargo's normal dependency tree and both lockfiles."""
import argparse
import json
from pathlib import Path
import re
import tarfile
import tomllib

from package import ROOT

INVENTORY = ROOT / "licenses/dependencies.json"
POLICY = ROOT / "licenses/choices.json"


def declarations(lines):
    result = {}
    for line in lines:
        match = re.fullmatch(r"(\S+) v(\S+).*?\|(.+?)(?: \(\*\))?", line)
        if not match:
            raise ValueError(f"unrecognized Cargo line {len(result) + 1}")
        name, version, license_id = match.groups()
        if result.setdefault((name, version), license_id) != license_id:
            raise ValueError(f"conflicting declarations for {name}")
    return result


def read_lock(data):
    return {(p["name"], p["version"]): p for p in tomllib.loads(data.decode())["package"]}


def generate(tree, base, lock):
    with tarfile.open(base) as tar:
        upstream = read_lock(tar.extractfile("codex-rust-v0.180.0/codex-rs/Cargo.lock").read())
    current = read_lock(lock.read_bytes())
    choices = json.loads(POLICY.read_text())
    rows = []
    for key, declared in sorted(declarations(tree.read_text().splitlines()).items()):
        name, version = key
        metadata = current[key]
        row = dict(name=name, version=version, declared=declared, selected=choices[declared])
        if "source" not in metadata:
            if name.startswith("codex"):
                row["source"] = "openai/codex@rust-v0.180.0"
            else:
                stem = "libc" if name == "libc" else name + "-" + version
                row["patch"] = f"patches/{stem}.patch"
                if key == ("libc", "0.2.191"):
                    row["sha256"] = "65cd87c9a6d60536580b316ad985726104730a5151c99845f2490428ef91240a"
                    row["source"] = "crates.io"
                else:
                    metadata = upstream[key]
        if "source" in metadata:
            if metadata["source"].startswith("git+"):
                row["source"] = metadata["source"]
            elif metadata["source"] == "registry+https://github.com/rust-lang/crates.io-index":
                row.update(source="crates.io", sha256=metadata["checksum"])
            else:
                raise ValueError(metadata["source"])
        rows.append(row)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tree", type=Path, default=ROOT / "standalone/tree")
    parser.add_argument("--base", type=Path, default=ROOT / "base.tgz")
    parser.add_argument("--lock", type=Path, default=ROOT / "port/codex-rust-v0.180.0/codex-rs/Cargo.lock")
    args = parser.parse_args()
    data = generate(args.tree, args.base, args.lock)
    INVENTORY.write_text(json.dumps(data, indent=2) + "\n")
