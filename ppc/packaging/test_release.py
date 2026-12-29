"""Exercise real archive and installer tooling with inert stand-ins on macOS."""
from pathlib import Path
import hashlib
import struct
import tempfile
import unittest
from unittest.mock import patch

import package
import release
import runtime


class Packages(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work = Path(temp.name)
        self.out = self.work / "out"
        self.out.mkdir()
        self.files = package.payload(b"test program", b"test sources")

    def test_normalize_two_build_roots_only_in_constants(self):
        roots = [(self.work / name).resolve() for name in ("toolchain", "checkout")]
        strings = b"\0".join(bytes(root) for root in roots)
        expected = b"\0".join(b"/build/codex-ppc/".ljust(len(bytes(root)), b"_") for root in roots)
        header = bytearray(28 + 56 + 68)
        struct.pack_into(">8s8xI", header, 0, bytes.fromhex("feedface00000012"), 1)
        struct.pack_into(">II40xI", header, 28, 1, 124, 1)
        struct.pack_into(">16s20xII", header, 84, b"__const", len(strings), len(header))
        path = self.work / "codex"
        path.write_bytes(header + strings)
        with patch.object(package, "PREVIEW", runtime.sha256(path)), patch.object(
            package, "NORMALIZED", hashlib.sha256(header + expected).hexdigest()
        ):
            self.assertEqual(package.binary(path, roots), header + expected)
            with self.assertRaisesRegex(ValueError, "normalized"):
                package.binary(path, roots[:1])
        path.write_bytes(header + strings + bytes(roots[0]))
        with patch.object(package, "PREVIEW", runtime.sha256(path)):
            with self.assertRaisesRegex(ValueError, "outside constants"):
                package.binary(path, roots)

    def test_release_assets(self):
        def unpack_fixture(_, native):
            native.mkdir()
            (native / "codex").write_bytes(b"fixture")
            (native / "mpl-sources.tar.gz").write_bytes(b"fixture")

        image = f"Codex-PPC-{release.VERSION}.dmg"
        source = package.NAME + "-patched-source.tar.gz"
        deps = release.source_bundle.BUNDLE
        dest = self.work / "release"
        with (
            patch("sys.argv", ["release.py", "fixture", str(dest)]),
            patch.object(release, "unpack", unpack_fixture),
            patch.object(release.compliance, "check_native"),
            patch.object(release.source_bundle, "build", lambda cache, roots, out: (out / deps).touch()),
            patch.object(release, "dmg", lambda files, native, work, out, **kwargs: (out / image).touch()),
            patch.object(release, "sources", lambda out: (out / source).touch()),
        ):
            release.main()
        self.assertEqual({p.name for p in dest.iterdir()}, {image, source, deps, "SHA256SUMS"})
        checksums = (dest / "SHA256SUMS").read_text().splitlines()
        self.assertEqual([line.split()[1] for line in checksums], sorted([image, source, deps]))

    def test_signing_requires_installer_and_timestamp(self):
        for text in ("", "1. Developer ID Installer: Example", "Signed with a trusted timestamp"):
            with self.subTest(text=text), patch.object(release.subprocess, "check_output", return_value=text):
                with self.assertRaisesRegex(ValueError, "timestamped"):
                    release.verify_signature("fixture.pkg")

    def test_reject_changed_signed_image(self):
        image = self.work / "candidate.dmg"
        image.write_bytes(b"original")
        pin = self.work / "pin"
        pin.write_text(runtime.sha256(image))
        release.verify_image(image, pin)
        image.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "signed DMG digest mismatch"):
            release.verify_image(image, pin)

    def test_dmg_roundtrip(self):
        native = self.work / "native"
        native.mkdir()
        for name in runtime.LIBS | {"roots.pem"}:
            (native / name).write_bytes(b"fixture")
        release.dmg(self.files, native, self.work, self.out)
        self.assertTrue((self.out / ("Codex-PPC-" + release.VERSION + ".dmg")).exists())
        info = (self.work / "expanded/PackageInfo").read_text()
        self.assertIn('install-location="/usr/local"', info)
        self.assertIn('version="' + release.VERSION.replace("-ppc.", ".") + '"', info)

    def test_reject_changed_input_before_extraction(self):
        data = self.work / "runtime.tar.gz"
        data.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            runtime.unpack(data, self.work / "native")
        self.assertFalse((self.work / "native").exists())

    def test_reject_unexpected_file_even_when_pinned(self):
        data = self.work / "runtime.tar.gz"
        with data.open("wb") as stream:
            package.archive(stream, {"unrelated": (b"test", 0o644)})
        pin = self.work / "pin"
        pin.write_text(runtime.sha256(data))
        with patch.object(runtime, "PIN", pin), self.assertRaisesRegex(ValueError, "unexpected runtime"):
            runtime.unpack(data, self.work / "native")


if __name__ == "__main__":
    unittest.main()
