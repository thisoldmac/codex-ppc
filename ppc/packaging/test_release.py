"""Exercise real archive and installer tooling with inert stand-ins on macOS."""
from pathlib import Path
import hashlib
import subprocess
import struct
import tarfile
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

    def test_ports(self):
        release.ports(self.files, self.out, "example/project")
        dist = self.out / (package.NAME + ".tar.gz")
        remote = (self.out / "Portfile").read_text()
        self.assertIn("https://github.com/example/project/releases/download/" + release.TAG + "/", remote)
        self.assertIn("port:libgcc15 ", remote)
        # Exercise the generated Tcl guard without requiring a ports installation.
        guard = remote.split("pre-fetch {", 1)[1].split("\n}", 1)[0]
        script = """proc check {prefix os.major os.arch} {
%s
}
foreach args {{/opt/local 9 powerpc} {/opt/local 8 powerpc} {/opt/local 10 powerpc}
              {/opt/local 9 i386} {/usr/local 9 powerpc}} {
    puts [catch {check {*}$args}]
}
""" % guard
        result = subprocess.run(["tclsh"], input=script, text=True, capture_output=True, check=True)
        self.assertEqual(result.stdout.splitlines(), ["0", "1", "1", "1", "1"], result.stderr)
        self.assertNotRegex(remote, r"(?m)^conflicts\s+codex$")
        with tarfile.open(dist) as tar:
            self.assertTrue(all(entry.mtime == release.PORT_MTIME for entry in tar))
        self.assertIn(hashlib.sha256(dist.read_bytes()).hexdigest(), remote)
        self.assertIn(str(dist.stat().st_size), remote)
        with tarfile.open(self.out / (package.NAME + "-ppcports.tar")) as tar:
            self.assertTrue(all(entry.mtime == release.PORT_MTIME for entry in tar))
            port = package.NAME + "-ppcports/llm/codex-ppc/"
            self.assertIn(b"file://${portpath}/dist/", tar.extractfile(port + "Portfile").read())
            self.assertEqual(dist.read_bytes(), tar.extractfile(port + "dist/" + dist.name).read())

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
