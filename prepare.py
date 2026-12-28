"""Recreate the PPC source tree from pinned releases and Cargo's vendor output."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tarfile

root = Path(__file__).resolve().parent
port = root / "port"
codex = port / "codex-rust-v0.180.0"


def extract(path, url, digest, target):
    if not path.exists():
        subprocess.run(["curl", "-fLsS", url, "-o", path], check=True)
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        raise SystemExit(f"checksum mismatch: {path}")
    with tarfile.open(path) as archive:
        archive.extractall(target, filter="data")


def patch(directory, file):
    # Inside a checkout, Git otherwise silently skips paths outside its cwd prefix.
    env = dict(os.environ, GIT_CEILING_DIRECTORIES=str(directory.parent))
    args = ["git", "apply", "--whitespace=nowarn", root / "patches" / file]
    subprocess.run(args, cwd=directory, env=env, check=True)
    subprocess.run(args + ["--reverse", "--check"], cwd=directory, env=env, check=True)
    # Apply after git's reverse check so diff context and old license headers stay intact.
    for line in (root / "patches" / file).read_text().splitlines():
        if line.startswith("+++ b/"):
            path = directory / line[6:]
            marker = {".rs": "//", ".toml": "#", ".lock": "#", ".sbpl": ";"}[path.suffix]
            notice = f"{marker} Modified by Codex PPC contributors for PowerPC Leopard ({file})."
            path.write_bytes(notice.encode() + b"\n" + path.read_bytes())
    if file == "codex.patch" and not (directory / "codex-rs/sandboxing/src/seatbelt_leopard.rs").is_file():
        raise ValueError("Leopard source missing after patching")


def configure(template, output):
    output.parent.mkdir(exist_ok=True)
    output.write_text((root / template).read_text().replace("@ROOT@", root.as_posix()))


def vendor_locked(destination):
    # The release tag bumps Cargo.toml but leaves 182 workspace versions at 0.0.0.
    workspace = codex / "codex-rs"
    lock = workspace / "Cargo.lock"
    original = lock.read_bytes()
    resolved = original.replace(b'\nversion = "0.0.0"\n', b'\nversion = "0.180.0"\n')
    if hashlib.sha256(resolved).hexdigest() != "7c5ca6be121cd2e6001b89aa8dcdd4d49ff589f340ac97823bbf0f8e33a8eb60":
        raise ValueError("unexpected vendor lockfile")
    try:
        lock.write_bytes(resolved)
        subprocess.run(["cargo", "vendor", "--locked", "--versioned-dirs", destination],
                       cwd=workspace, check=True, stdout=subprocess.DEVNULL)
    finally:
        lock.write_bytes(original)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vendor", type=Path, help="existing versioned Cargo vendor directory")
    parser.add_argument("--check-upstream", action="store_true", help="check the Codex patch only")
    args = parser.parse_args()
    if any(c.isspace() or c in '"\\' for c in str(root)):
        parser.error("use a simple build path without spaces")
    port.mkdir()
    extract(root / "base.tgz",
            "https://codeload.github.com/openai/codex/tar.gz/refs/tags/rust-v0.180.0",
            "fe7c2c5b7f594c902a23098c88529020372ad0f48227b2a01c16a15c7a6d115d", port)
    if args.check_upstream:
        patch(codex, "codex.patch")
        return
    vendor = port / "vendor2"
    if args.vendor:
        vendor.symlink_to(args.vendor.resolve(strict=True), target_is_directory=True)
    else:
        vendor_locked(vendor)
    patches = port / "patches"
    patches.mkdir()
    extract(root / "libc.crate", "https://static.crates.io/crates/libc/libc-0.2.191.crate",
            "65cd87c9a6d60536580b316ad985726104730a5151c99845f2490428ef91240a", patches)
    (patches / "libc-0.2.191").rename(patches / "libc")
    for file in sorted((root / "patches").glob("*.patch")):
        if file.stem == "codex":
            patch(codex, file.name)
            continue
        dest = patches / file.stem
        if file.stem != "libc":
            shutil.copytree(vendor / file.stem, dest)
        patch(dest, file.name)
    configure("cargo.toml.in", root / "cargo-home/config.toml")
    rust = root / "rustc-1.100.1-src"
    if rust.is_dir():
        configure("bootstrap.toml.in", rust / "bootstrap.toml")
    (root / "logs").mkdir(exist_ok=True)
    for name, target in [("ppc-clang++", "ppc-clang"), ("rust-objcopy", "../llvm/bin/llvm-objcopy")]:
        if not os.path.lexists(root / "bin" / name):
            (root / "bin" / name).symlink_to(target)


if __name__ == "__main__":
    main()
