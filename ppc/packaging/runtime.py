"""Freeze reviewed linker outputs before handing them to a hosted runner."""
import argparse
import hashlib
from pathlib import Path
import struct
import subprocess
import tarfile

from package import ROOT, archive, binary, mpl_sources

LIBS = {name + ".dylib" for name in "ssl crypto iconv gcc gccs gcceh z".split()}
MEMBERS = LIBS | {"codex", "roots.pem", "mpl-sources.tar.gz"}
PIN = ROOT / "packaging/runtime.sha256"


def sha256(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def ppc_slice(path):
    data = path.read_bytes()
    if data[:4] == bytes.fromhex("cafebabe"):
        count = struct.unpack_from(">I", data, 4)[0]
        slices = [struct.unpack_from(">5I", data, 8 + 20*i) for i in range(count)]
        [(start, length)] = [(a, n) for cpu, _, a, n, _ in slices if cpu == 18]
        if start + length > len(data):
            raise ValueError(path.name)
        data = data[start:start+length]
    if data[:8] != bytes.fromhex("feedface00000012"):
        raise ValueError(path.name)
    return data


def source_digest():
    # Include checked-out content, including edits since the last commit.
    inputs = ["codex-rs", "ppc/crates", "ppc/leopard", "ppc/bin", "ppc/cargo.toml.in",
              "ppc/bootstrap.toml.in", "ppc/standalone/build.sh", "ppc/env.sh",
              "ppc/bench/build.sh", "ppc/bench/summary.c", "ppc/prepare.py", ".cargo"]
    repo = ROOT.parent
    names = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *inputs],
        cwd=repo)
    digest = hashlib.sha256()
    for name in sorted(names.rstrip(b"\0").split(b"\0")):
        path = repo / name.decode()
        digest.update(name + b"\0")
        digest.update(bytes.fromhex(sha256(path)))
    return digest.hexdigest()


def check_links(folder):
    for name in sorted(LIBS | {"codex"}):
        path = folder / name
        data = path.read_bytes()
        if data[:8] != bytes.fromhex("feedface00000012") or b"/Users/" in data:
            raise ValueError(f"invalid PPC runtime or private path in {name}")
        lines = subprocess.check_output(["otool", "-L", path], text=True).splitlines()
        deps = {line.strip().split(" (")[0] for line in lines[1:]}
        local = {d for d in deps if not d.startswith(("/usr/lib/", "/System/Library/"))}
        if not local or not local <= {"@loader_path/" + lib for lib in LIBS}:
            raise ValueError(f"unexpected dependencies in {name}: {local}")
        if name == "codex" and local != {"@loader_path/" + lib + ".dylib"
                                         for lib in ("ssl", "crypto", "gcc", "iconv")}:
            raise ValueError("unexpected CLI library dependencies")
    roots = (folder / "roots.pem").read_bytes()
    if b"BEGIN CERTIFICATE" not in roots or b"PRIVATE KEY" in roots:
        raise ValueError("invalid CA bundle")


def unpack(path, folder):
    if sha256(path) != PIN.read_text().strip():
        raise ValueError("runtime digest mismatch")
    with tarfile.open(path) as tar:
        if set(tar.getnames()) != MEMBERS or len(tar.getmembers()) != len(MEMBERS):
            raise ValueError("unexpected runtime files")
        for member in tar:
            if not member.isfile():
                raise ValueError(member.name)
        tar.extractall(folder, filter="data")
    check_links(folder)
    if source_digest() != PIN.with_name("source.sha256").read_text().strip():
        raise ValueError("native sources changed since the reviewed build")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime", type=Path, help="thin PPC files with relocated load commands")
    parser.add_argument("roots", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--preview-root", type=Path, action="append")
    parser.add_argument("--port", type=Path, default=ROOT / "port")
    args = parser.parse_args()
    inventory = (ROOT / "standalone/licenses/Third-party.txt").read_bytes()
    entries = {name: (ppc_slice(args.runtime / name), 0o755) for name in LIBS}
    entries["codex"] = binary(args.runtime / "codex", args.preview_root), 0o755
    entries["roots.pem"] = args.roots.read_bytes(), 0o644
    entries["mpl-sources.tar.gz"] = mpl_sources(args.port, inventory), 0o644
    with args.output.open("xb") as stream:
        archive(stream, entries)
    print(sha256(args.output))


if __name__ == "__main__":
    main()
