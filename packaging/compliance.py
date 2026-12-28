"""Fail closed on changes to the reviewed license inventory and binary payload."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

from package import NAME, ROOT
from runtime import LIBS, MEMBERS, sha256, source_digest
from inventory import read_lock

REVIEW = ROOT / "packaging/review.json"
NOTICES = ROOT / "standalone/licenses/Third-party.txt"
MPL = "mpl-sources.tar.gz"
NATIVE = {"gcc.dylib", "gccs.dylib", "gcceh.dylib", "crypto.dylib",
          "iconv.dylib", "ssl.dylib", "z.dylib"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def inventory(text, rows, choices, supplement):
    header, *groups = text.split("\n" + "-" * 64 + "\n")
    reported = {}
    for line in header.splitlines()[5:]:
        if line:
            key, license_id = line.split("   ", 1)
            require(key not in reported, f"duplicate dependency: {key}")
            reported[key] = license_id
    credited = {key for group in groups for key in group.splitlines()[0].split(", ")}
    require(len(rows) == len(reported), "dependency count mismatch")
    mpl = set()
    for row in rows:
        key = row["name"] + " " + row["version"]
        require(reported.pop(key, None) == row["declared"], f"inventory drift: {key}")
        require(row["selected"] and choices.get(row["declared"]) == row["selected"],
                f"unreviewed license: {key}")
        if row["selected"] != "Apache-2.0":
            require(key in credited or key in supplement, f"missing notice: {key}")
        if row["selected"] == "MPL-2.0":
            mpl.add(key.replace(" ", "-"))
    require(not reported, "omitted dependencies")
    return mpl


def check_lock(rows, lock):
    for row in rows:
        key = row["name"], row["version"]
        require(key in lock, f"dependency absent from lockfile: {key}")
        meta = lock[key]
        if row["source"] == "crates.io" and "patch" not in row:
            require(row["sha256"] == meta.get("checksum"), f"crate checksum drift: {key}")
        elif row["source"].startswith("git+") and "patch" not in row:
            require(row["source"] == meta.get("source"), f"git revision drift: {key}")
        else:
            require("source" not in meta, f"unexpected remote source: {key}")


def source_checks(upstream=False):
    review = json.loads(REVIEW.read_text())
    rows = json.loads((ROOT / "licenses/dependencies.json").read_text())
    mpl = inventory(NOTICES.read_text(), rows, json.loads((ROOT / "licenses/choices.json").read_text()),
                    (ROOT / "licenses/Supplement.txt").read_text())
    if upstream:
        lockfile = ROOT / "port/codex-rust-v0.180.0/codex-rs/Cargo.lock"
        check_lock(rows, read_lock(lockfile.read_bytes()))
    require(set(review["native"]) == MEMBERS, "native digest coverage changed")
    expected = {"LICENSE", "NOTICE", "LICENSING.md", "standalone/licenses/Third-party.txt",
                "packaging/runtime.sha256", "packaging/source.sha256", "packaging/sources.json"}
    for folder in ("licenses", "packaging/dmg/licenses"):
        expected.update(str(p.relative_to(ROOT)) for p in (ROOT / folder).rglob("*")
                        if p.is_file() and "evidence" not in p.relative_to(ROOT).parts)
    require(set(review["files"]) == expected, "review file coverage changed")
    require(LIBS == NATIVE, "review runtime library changes")
    require(review["version"] == NAME, "review the new version")
    require(source_digest() == (ROOT / "packaging/source.sha256").read_text().strip(),
            "native build inputs changed")
    patches = {row["patch"] for row in rows if "patch" in row} | {"patches/codex.patch"}
    require(patches == {str(p.relative_to(ROOT)) for p in ROOT.glob("patches/*.patch")},
            "patch inventory changed")
    for path, digest in review["files"].items():
        require(sha256(ROOT / path) == digest, f"review required for {path}")
    return review, mpl


def check_mpl(path, expected):
    found = set()
    with tarfile.open(path) as archive:
        for member in archive:
            require(member.isfile() and not Path(member.name).is_absolute() and
                    ".." not in Path(member.name).parts, "unsafe MPL archive member")
            if member.name.endswith("/Cargo.toml"):
                found.add(member.name.split("/")[0])
    require(found == expected, f"MPL sources mismatch: {found ^ expected}")


def check_native(folder, review, mpl):
    check_mpl(folder / MPL, mpl)
    for name, digest in review["native"].items():
        require(sha256(folder / name) == digest, f"unreviewed native input: {name}")


def check_payload(files, review):
    for path, digest in review["files"].items():
        key = {"standalone/licenses/Third-party.txt": "Third-party.txt",
               "LICENSING.md": "licenses/LICENSING.md"}.get(path, path)
        if key.startswith("licenses/") or key in ("NOTICE", "LICENSE", "Third-party.txt"):
            require(key in files and hashlib.sha256(files[key][0]).hexdigest() == digest,
                    f"missing or changed packaged notice: {key}")


def draft_checks(review):
    # Provenance and review decisions live in the reviewed commit, never a dispatch input.
    for item in ("legacy_support", "libgcc", "libiconv", "redistribution"):
        record = review["evidence"].get(item)
        report = ROOT / "licenses/evidence" / (item + ".txt")
        require(record and report.is_file() and report.read_text().strip() and record.get("runtime") == (ROOT / "packaging/runtime.sha256").read_text().strip()
                and record.get("sources") == review["files"]["packaging/sources.json"]
                and record.get("report_sha256") == sha256(report),
                f"draft blocked: missing or stale {item} evidence")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--upstream", action="store_true")
    args = parser.parse_args()
    reviewed, crates = source_checks(args.upstream)
    print(f"Checked dependency decisions, {len(crates)} MPL crates and {len(reviewed['files'])} pinned files")
    if args.draft:
        draft_checks(reviewed)
