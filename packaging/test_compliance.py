"""Mutation checks for the source, archive and draft gates."""
import json
from pathlib import Path
import tempfile
import unittest

from package import ROOT, archive, payload
import compliance as c
from source_bundle import fetch


class Compliance(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.folder = Path(self.work.name)
        self.review, self.mpl = c.source_checks()
        self.rows = json.loads((ROOT / "licenses/dependencies.json").read_text())
        self.choices = json.loads((ROOT / "licenses/choices.json").read_text())
        self.supplement = (ROOT / "licenses/Supplement.txt").read_text()

    def check(self):
        c.inventory(c.NOTICES.read_text(), self.rows, self.choices, self.supplement)

    def test_unknown_license(self):
        self.choices.pop(self.rows[0]["declared"])
        with self.assertRaisesRegex(ValueError, "unreviewed license"):
            self.check()

    def test_missing_credit(self):
        self.supplement = self.supplement.replace("debugserver-types 0.5.0", "")
        with self.assertRaisesRegex(ValueError, "missing notice: debugserver-types"):
            self.check()

    def test_dropped_dependency(self):
        self.rows.pop()
        with self.assertRaisesRegex(ValueError, "dependency count"):
            self.check()

    def test_wrong_crate(self):
        row = next(r for r in self.rows if r["source"] == "crates.io" and "patch" not in r)
        with self.assertRaisesRegex(ValueError, "checksum drift"):
            c.check_lock([row], {(row["name"], row["version"]): {"checksum": "wrong"}})

    def test_missing_mpl_source(self):
        dest = self.folder / "sources.tar.gz"
        with dest.open("wb") as stream:
            archive(stream, {p + "/Cargo.toml": (b"test", 0o644) for p in sorted(self.mpl)[1:]})
        with self.assertRaisesRegex(ValueError, "MPL sources mismatch"):
            c.check_mpl(dest, self.mpl)

    def test_dropped_theme_notices(self):
        files = payload(b"cli", b"mpl")
        c.check_payload(files, self.review)
        del files["licenses/Two-face.txt"]
        with self.assertRaisesRegex(ValueError, "Two-face"):
            c.check_payload(files, self.review)

    def test_unverified_cached_source(self):
        (self.folder / "source").write_bytes(b"wrong")
        with self.assertRaisesRegex(ValueError, "source digest"):
            fetch(self.folder, "source", {"sha256": "bad"})

    def test_draft_requires_all_records(self):
        self.review["evidence"] = {}
        with self.assertRaisesRegex(ValueError, "draft blocked"):
            c.draft_checks(self.review)


if __name__ == "__main__":
    unittest.main()
