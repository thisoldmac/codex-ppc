"""Assemble a PowerPC Ports distfile from a stripped, relocated CLI."""
import argparse
import gzip
import hashlib
import io
from pathlib import Path
import struct
import tarfile

ROOT = Path(__file__).resolve().parents[1]
NAME = "codex-ppc-0.180.0-ppc.7"
PREVIEW = "b2fa9cec8c16a6bfb963a9bf0fc62f950e7c4901e3164d0b9c576a605ebca250"
NORMALIZED = "9cea09cf3291b89b7dc708997f985c68ccaf0da48ad42ed84d3eaf4d63516d08"


def binary(path, prefixes):
    data = path.read_bytes()
    if data[:8] != bytes.fromhex("feedface00000012"):
        raise ValueError("expected a 32-bit PowerPC Mach-O")
    offset = 28
    ranges = []
    for _ in range(struct.unpack_from(">I", data, 16)[0]):
        cmd, size = struct.unpack_from(">II", data, offset)
        if cmd == 29:
            raise ValueError("expected unsigned input")
        if cmd == 1:
            for i in range(struct.unpack_from(">I", data, offset + 48)[0]):
                name, length, start = struct.unpack_from(">16s20xII", data, offset + 56 + i*68)
                if name.rstrip(b"\0") in (b"__const", b"__cstring"):
                    ranges.append((start, start + length))
        offset += size
    # The toolchain and workspace can have different roots. Keep Rust
    # slice lengths and Mach-O offsets intact, including in static libraries.
    if prefixes:
        if hashlib.sha256(data).hexdigest() != PREVIEW:
            raise ValueError("unknown preview build")
        for prefix in prefixes:
            old = bytes(prefix.resolve())
            count = sum(data.count(old, start, end) for start, end in ranges)
            if not count or count != data.count(old):
                raise ValueError("missing build path or occurrence outside constants")
            new = b"/build/codex-ppc/".ljust(len(old), b"_")
            if len(new) != len(old):
                raise ValueError("invalid path length")
            data = data.replace(old, new)
        if hashlib.sha256(data).hexdigest() != NORMALIZED:
            raise ValueError("unexpected normalized preview")
    if b"/Users/" in data or b"/var/folders/" in data:
        raise ValueError("unmapped host paths")
    return data


def archive(stream, entries, *, mtime=0):
    with gzip.GzipFile(fileobj=stream, filename="", mode="wb", mtime=0, compresslevel=6) as gz:
        with tarfile.open(fileobj=gz, mode="w", format=tarfile.GNU_FORMAT) as tar:
            for path, (data, mode) in sorted(entries.items()):
                member = tarfile.TarInfo(path)
                member.mtime = mtime
                member.mode = mode
                member.size = len(data)
                tar.addfile(member, io.BytesIO(data))


def mpl_sources(port, inventory):
    entries = {}
    for line in inventory.decode().split("\n----", 1)[0].splitlines():
        if not line.endswith("   MPL-2.0"):
            continue
        name, version, _ = line.split()
        crate = f"{name}-{version}"
        folder = (ROOT / "crates" if name == "nucleo" else port / "vendor2") / crate
        if not (folder / "Cargo.toml").is_file():
            raise ValueError(crate)
        for f in folder.rglob("*"):
            if f.is_symlink():
                raise ValueError(f)
            if f.is_file() and f.name not in (".cargo-checksum.json", ".DS_Store"):
                entries[str(f.relative_to(folder.parent))] = f.read_bytes(), 0o644
    if len({p.split("/")[0] for p in entries}) != 12:
        raise ValueError("review the new MPL inventory")
    buf = io.BytesIO()
    archive(buf, entries)
    return buf.getvalue()


def payload(cli, mpl):
    files = {"runtime/codex": (cli, 0o755),
             "bin/codex": ((ROOT / "standalone/codex").read_bytes(), 0o755)}
    for path in ["LICENSE", "NOTICE", "licenses/Supplement.txt", "licenses/rust/COPYRIGHT",
                 "licenses/APSL-2.0.txt", "licenses/LegacySupport.txt", "licenses/Two-face.txt",
                 "licenses/rust/COPYRIGHT-library.html", "licenses/dependencies.json",
                 "licenses/choices.json",
                 "licenses/rust/LICENSE-MIT", "licenses/rust/LICENSE-APACHE",
                 "licenses/rust-port/LICENSE-MIT", "licenses/rust-port/LICENSE-APACHE"]:
        files[path] = (ROOT / path).read_bytes(), 0o644
    inventory = (ROOT / "standalone/licenses/Third-party.txt").read_bytes()
    files["licenses/LICENSING.md"] = (ROOT / "LICENSING.md").read_bytes(), 0o644
    files["Third-party.txt"] = inventory, 0o644
    files["mpl-sources.tar.gz"] = mpl, 0o644
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cli", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--port", type=Path, default=ROOT / "port")
    parser.add_argument("--preview-root", type=Path, action="append")
    args = parser.parse_args()
    inventory = (ROOT / "standalone/licenses/Third-party.txt").read_bytes()
    files = payload(binary(args.cli, args.preview_root), mpl_sources(args.port, inventory))
    args.out.mkdir(parents=True, exist_ok=True)
    dest = args.out / (NAME + ".tar.gz")
    with dest.open("wb") as f:
        archive(f, {NAME + "/" + k: v for k, v in files.items()})
    for algo in ("ripemd160", "sha256"):
        with dest.open("rb") as f:
            print(algo, hashlib.file_digest(f, algo).hexdigest())
    print("size", dest.stat().st_size)


if __name__ == "__main__":
    main()
