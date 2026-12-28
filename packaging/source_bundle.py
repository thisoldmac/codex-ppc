"""Collect checksum-pinned distribution sources and the scripts used to build them."""
import email.utils
import hashlib
import os
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import zipfile

from package import NAME, ROOT
from runtime import sha256

MANIFEST = ROOT / "packaging/sources.json"
BUNDLE = NAME + "-dependency-sources.tar"
EXTRAS = ["packaging/dmg/runtime.sh", "packaging/sources.json", "packaging/source_bundle.py",
          "packaging/runtime.py", "packaging/package.py", "packaging/release.py", "BUILD.md",
          "LICENSING.md", "licenses/APSL-2.0.txt", "licenses/LegacySupport.txt", "packaging/dmg/licenses/Port.txt"]


def fetch(cache, name, info):
    path = cache / name
    if Path(name).is_absolute() or not path.resolve().is_relative_to(cache.resolve()):
        raise ValueError(name)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
            subprocess.run(["curl", "-fsSL", "--proto", "=https", "--retry", "2",
                            "--max-time", "240", info["url"], "-o", tmp.name], check=True)
            if sha256(Path(tmp.name)) != info["sha256"]:
                raise ValueError(f"source digest mismatch: {name}")
            shutil.copyfile(tmp.name, path)
    if sha256(path) != info["sha256"]:
        raise ValueError(f"source digest mismatch: {name}")
    return path


def verify_ca(files, roots):
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        source = work / "certdata.txt"
        with zipfile.ZipFile(next(p for n, p in files.items() if n.startswith("mozilla-central-"))) as archive:
            [entry] = [i for i in archive.namelist() if i.endswith("/certdata.txt")]
            source.write_bytes(archive.read(entry))
        if hashlib.sha256(source.read_bytes()).hexdigest().encode() not in roots.read_bytes().split(b"-----BEGIN")[0]:
            raise ValueError("certificate input mismatch")
        # mk-ca-bundle writes the source mtime to the PEM header.
        stamp = roots.read_text().split("Mozilla as of: ", 1)[1].splitlines()[0]
        epoch = email.utils.parsedate_to_datetime(stamp).timestamp()
        os.utime(source, (epoch, epoch))
        subprocess.run(["/usr/bin/tar", "-xf", files["curl-8.23.0.tar.xz"],
                        "curl-8.23.0/scripts/mk-ca-bundle.pl"], cwd=work, check=True)
        subprocess.run(["/usr/bin/perl", "curl-8.23.0/scripts/mk-ca-bundle.pl", "-n", "roots.pem"],
                       cwd=work, env=dict(os.environ, LC_ALL="C", TZ="UTC"), check=True)
        if sha256(work / "roots.pem") != sha256(roots):
            raise ValueError("regenerated CA bundle differs")


def build(cache, roots, out):
    pins = json.loads(MANIFEST.read_text())
    files = {name: fetch(cache.resolve(), name, item) for name, item in pins.items()}
    verify_ca(files, roots)
    files.update({name: ROOT / name for name in EXTRAS})
    for report in (ROOT / "licenses/evidence").glob("*.txt"):
        files["evidence/" + report.name] = report
    dest = out / BUNDLE
    with tarfile.open(dest, "w") as tar:
        for name, path in sorted(files.items()):
            info = tarfile.TarInfo(NAME + "-dependency-sources/" + name)
            info.size = path.stat().st_size
            info.mode = 0o755 if name.endswith((".sh", "/mp-gcc15")) else 0o644
            with path.open("rb") as stream:
                tar.addfile(info, stream)
    with tarfile.open(dest) as tar:
        if len(tar.getmembers()) != len(files):
            raise ValueError("missing source files")
        for member in tar:
            key = member.name.split("/", 1)[1]
            if hashlib.file_digest(tar.extractfile(member), "sha256").hexdigest() != sha256(files[key]):
                raise ValueError(key)
