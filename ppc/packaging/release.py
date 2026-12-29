"""Build the standalone DMG and corresponding source archives."""
import argparse
import os
import xml.etree.ElementTree as ET
from pathlib import Path
import shutil
import subprocess
import tempfile

import compliance
import source_bundle
from package import NAME, ROOT, payload
from runtime import LIBS, sha256, unpack

DMG = ROOT / "packaging/dmg"
VERSION = NAME.removeprefix("codex-ppc-")


def run(*cmd, **kwargs):
    subprocess.run(cmd, check=True, **kwargs)


def verify_signature(pkg):
    result = subprocess.check_output(["pkgutil", "--check-signature", pkg],
                                     env=dict(os.environ, LC_ALL="C"), text=True)
    if "1. Developer ID Installer:" not in result or "Signed with a trusted timestamp" not in result:
        raise ValueError("expected timestamped Developer ID Installer signature")


def verify_image(image, pin):
    if sha256(image) != pin.read_text().strip():
        raise ValueError("signed DMG digest mismatch")


def dmg(files, native, work, out, *, sign=None, signed_image=None):
    prefix = work / "prefix"
    root = prefix / "libexec/codex-ppc"
    for name, (data, mode) in files.items():
        if name == "bin/codex":
            path = prefix / name
        elif name.startswith("runtime/"):
            path = root / name
        else:
            path = root / "licenses" / name.removeprefix("licenses/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        path.chmod(mode)
    for lib in LIBS:
        shutil.copyfile(native / lib, root / "runtime" / lib)
        (root / "runtime" / lib).chmod(0o755)
    shutil.copyfile(native / "roots.pem", root / "roots.pem")
    shutil.copytree(DMG / "licenses", root / "licenses", dirs_exist_ok=True)
    for path in prefix.rglob("*"):
        if path.is_dir():
            path.chmod(0o755)
    name = "Codex-PPC-" + VERSION
    version = VERSION.replace("-ppc.", ".")
    image = work / (name + ".dmg")
    if signed_image is not None:
        shutil.copyfile(signed_image, image)
        verify_image(image, DMG / "signed.sha256")
    else:
        run("bash", DMG / "pack.sh", work, name, version, sign or "")
    mount = work / "mount"
    mount.mkdir()
    run("hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", mount, image)
    try:
        pkg = mount / "Codex PPC.pkg"
        if sign is not None or signed_image is not None:
            verify_signature(pkg)
        run("pkgutil", "--expand", pkg, work / "expanded")
        info = ET.parse(work / "expanded/PackageInfo").getroot()
        if (info.get("version"), info.get("identifier"), info.get("install-location")) != (
                version, "org.codexppc.preview", "/usr/local"):
            raise ValueError("unexpected package version, identifier or install location")
        if not (mount / "Read Me.rtf").stat().st_size:
            raise ValueError("empty installer guide")
    finally:
        run("hdiutil", "detach", mount)
    actual = work / "actual"
    actual.mkdir()
    run("/usr/bin/tar", "-xf", work / "expanded/Payload", "-C", actual)
    run("diff", "-qr", prefix, actual)
    for name in ["bin/codex", "libexec/codex-ppc/runtime/codex"]:
        if not (actual / name).stat().st_mode & 0o111:
            raise ValueError(name)
    shutil.move(image, out / image.name)


def sources(out):
    archive_path = out / (NAME + "-patched-source.tar.gz")
    run("git", "-C", ROOT.parent, "archive", "--format=tar.gz",
        "--prefix=" + NAME + "-patched-source/", "-o", archive_path.resolve(), "HEAD")
    return archive_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("runtime", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--source-cache", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sign", metavar="IDENTITY", help="sign with a local Developer ID Installer identity")
    mode.add_argument("--signed-image", type=Path, help="verify and reuse the pinned signed DMG")
    args = parser.parse_args()
    review, mpl = compliance.source_checks()
    if args.sign is not None or args.signed_image is not None:
        compliance.draft_checks(review)
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp)
        native = work / "native"
        unpack(args.runtime, native)
        compliance.check_native(native, review, mpl)
        files = payload((native / "codex").read_bytes(), (native / "mpl-sources.tar.gz").read_bytes())
        out = work / "assets"
        out.mkdir()
        compliance.check_payload(files, review)
        source_bundle.build(args.source_cache or work / "cache", native / "roots.pem", out)
        dmg(files, native, work, out, sign=args.sign, signed_image=args.signed_image)
        sources(out)
        sums = "".join(f"{sha256(p)}  {p.name}\n" for p in sorted(out.iterdir()))
        (out / "SHA256SUMS").write_text(sums)
        run("shasum", "-a", "256", "-c", "SHA256SUMS", cwd=out)
        shutil.copytree(out, args.output)


if __name__ == "__main__":
    main()
