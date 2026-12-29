"""Build the standalone DMG and corresponding source archives."""
import argparse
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


def dmg(files, native, work, out):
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
    run("bash", DMG / "pack.sh", work, name, VERSION.replace("-ppc.", "."))
    image = work / (name + ".dmg")
    mount = work / "mount"
    mount.mkdir()
    run("hdiutil", "attach", "-readonly", "-nobrowse", "-mountpoint", mount, image)
    try:
        run("pkgutil", "--expand", mount / "Codex PPC.pkg", work / "expanded")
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
    args = parser.parse_args()
    review, mpl = compliance.source_checks()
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
        dmg(files, native, work, out)
        sources(out)
        sums = "".join(f"{sha256(p)}  {p.name}\n" for p in sorted(out.iterdir()))
        (out / "SHA256SUMS").write_text(sums)
        run("shasum", "-a", "256", "-c", "SHA256SUMS", cwd=out)
        shutil.copytree(out, args.output)


if __name__ == "__main__":
    main()
