"""Prepare the offline dependency cache and local cross-build configuration."""
import argparse
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent
WORKSPACE = ROOT.parent / "codex-rs"


def configure(template, output):
    output.parent.mkdir(exist_ok=True)
    output.write_text((ROOT / template).read_text().replace("@ROOT@", ROOT.as_posix()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--vendor", type=Path, help="reuse a versioned Cargo vendor directory")
    args = parser.parse_args()
    if any(c.isspace() or c in '"\\' for c in str(ROOT)):
        parser.error("use a simple build path without spaces")
    vendor = ROOT / "port/vendor2"
    vendor.parent.mkdir(exist_ok=True)
    if args.vendor:
        target = args.vendor.resolve(strict=True)
        if not target.is_dir():
            parser.error("expected a vendor directory")
        if vendor.resolve() != target:
            vendor.symlink_to(target, target_is_directory=True)
    else:
        if vendor.is_symlink():
            parser.error("pass --vendor again to reuse the linked cache")
        subprocess.run(["cargo", "vendor", "--locked", "--versioned-dirs", vendor],
                       cwd=WORKSPACE, check=True, stdout=subprocess.DEVNULL)
    configure("cargo.toml.in", ROOT / "cargo-home/config.toml")
    rust = ROOT / "rustc-1.100.1-src"
    if rust.is_dir():
        configure("bootstrap.toml.in", rust / "bootstrap.toml")
    (ROOT / "logs").mkdir(exist_ok=True)
    for name, target in [("ppc-clang++", "ppc-clang"), ("rust-objcopy", "../llvm/bin/llvm-objcopy")]:
        if not os.path.lexists(ROOT / "bin" / name):
            (ROOT / "bin" / name).symlink_to(target)


if __name__ == "__main__":
    main()
