"""Build both installers from the same verified native product."""
import argparse
import io
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

import compliance
import source_bundle
from package import NAME, ROOT, archive, payload
from runtime import LIBS, sha256, unpack

PORTFILE = ROOT / "packaging/ppcports/llm/codex-ppc/Portfile"
DMG = ROOT / "packaging/dmg"
VERSION = NAME.removeprefix("codex-ppc-")
TAG = "v" + VERSION
# Leopard tar warns for files dated at the Unix epoch.
PORT_MTIME = 978307200  # 2001-01-01 UTC


def run(*cmd, **kwargs):
    subprocess.run(cmd, check=True, **kwargs)


def recipe(dist, repository=None):
    text = PORTFILE.read_text()
    version, revision = VERSION.split("-ppc.")
    for field, value in [("version", version), ("revision", revision)]:
        if not re.search(rf"^{field}\s+{re.escape(value)}$", text, re.M):
            raise ValueError(f"wrong Portfile {field}")
    digest = subprocess.check_output(["openssl", "dgst", "-rmd160", dist], text=True).split()[-1]
    if not re.fullmatch("[0-9a-f]{40}", digest):
        raise ValueError("RIPEMD160 unavailable")
    for key, value in [("rmd160", digest), ("sha256", sha256(dist)), ("size", str(dist.stat().st_size))]:
        text, count = re.subn(rf"(\b{key}\s+)[a-f0-9]+", lambda m: m[1] + value, text)
        if count != 1:
            raise ValueError(key)
    if repository:
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repository):
            raise ValueError("invalid repository")
        url = f"https://github.com/{repository}/releases/download/{TAG}/"
        text = text.replace("file://${portpath}/dist/", url)
        if url not in text:
            raise ValueError("missing master_sites")
    return text.encode()


def ports(files, out, repository):
    dist = out / (NAME + ".tar.gz")
    expected = {NAME + "/" + path: entry for path, entry in files.items()}
    with dist.open("wb") as stream:
        archive(stream, expected, mtime=PORT_MTIME)
    with tarfile.open(dist) as tar:
        if sorted(tar.getnames()) != sorted(expected):
            raise ValueError("distfile inventory")
        for member in tar:
            if (tar.extractfile(member).read(), member.mode) != expected[member.name]:
                raise ValueError(member.name)
    (out / "Portfile").write_bytes(recipe(dist, repository))
    base = NAME + "-ppcports/"
    port = base + "llm/codex-ppc/"
    entries = {base + "README.md": ((ROOT.parent / "README.md").read_bytes(), 0o644),
               port + "Portfile": (recipe(dist), 0o644),
               port + "dist/" + dist.name: (dist.read_bytes(), 0o644)}
    with tarfile.open(out / (NAME + "-ppcports.tar"), "w") as tar:
        for name, (data, mode) in entries.items():
            info = tarfile.TarInfo(name)
            info.mtime = PORT_MTIME
            info.mode, info.size = mode, len(data)
            tar.addfile(info, io.BytesIO(data))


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
    parser.add_argument("--repository")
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
        ports(files, out, args.repository)
        dmg(files, native, work, out)
        sources(out)
        sums = "".join(f"{sha256(p)}  {p.name}\n" for p in sorted(out.iterdir()))
        (out / "SHA256SUMS").write_text(sums)
        run("shasum", "-a", "256", "-c", "SHA256SUMS", cwd=out)
        shutil.copytree(out, args.output)


if __name__ == "__main__":
    main()
