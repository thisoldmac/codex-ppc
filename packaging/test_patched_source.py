"""Exercise the release source builder with the pinned upstream tree."""
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from package import ROOT
from patched_source import CODEX, PREFIX
from release import sources


class PatchedSource(unittest.TestCase):
    def test_release_tree(self):
        with tempfile.TemporaryDirectory() as tmp:
            with tarfile.open(sources(Path(tmp))) as tar:
                names = set(tar.getnames())
                self.assertEqual(len(names), len(tar.getmembers()))
                tree = f"{PREFIX}/port/{CODEX}/codex-rs"
                for path in ("cli/src/main.rs", "sandboxing/src/seatbelt_leopard.rs",
                             "Cargo.lock", "Cargo.toml"):
                    self.assertTrue(f"{tree}/{path}" in names, path)
                for path, marker in [
                    ("arg0/src/lib.rs", b"else { 32 }"),
                    ("tui/src/tui/frame_requester.rs", b"fn schedule_input_frame"),
                    ("tui/src/app.rs", b"schedule_input_frame("),
                ]:
                    self.assertTrue(marker in tar.extractfile(f"{tree}/{path}").read(), path)
                for path in ("leopard/darwin.c", "bench/summary.c", "LICENSE", "NOTICE"):
                    self.assertEqual(tar.extractfile(f"{PREFIX}/{path}").read(), (ROOT / path).read_bytes())
                rows = json.loads((ROOT / "licenses/dependencies.json").read_text())
                for row in rows:
                    if "patch" in row:
                        crate = Path(row["patch"]).stem
                        self.assertTrue(f"{PREFIX}/port/patches/{crate}/Cargo.toml" in names, crate)
                for path in ("port/vendor2/", "cargo-home/", "logs/", "target/"):
                    self.assertFalse(any(n.startswith(f"{PREFIX}/{path}") for n in names))


if __name__ == "__main__":
    unittest.main()
