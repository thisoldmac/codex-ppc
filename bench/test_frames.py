"""Run the isolated TUI scheduler tests on the build Mac, using vendored crates."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
TUI = Path("codex-rs/tui/src")
PPC = 'all(target_os = "macos", target_arch = "powerpc")'


def prepare(source, work):
    # Include every patched file so a stale input dispatch hunk fails here too.
    for path in (Path("codex-rs/arg0/src/lib.rs"), TUI / "app.rs",
                 TUI / "tui/frame_requester.rs", TUI / "tui/frame_rate_limiter.rs"):
        (work / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / path, work / path)
    for patch in ("leopard.patch", "interactive.patch"):
        subprocess.run(["git", "apply", ROOT / "bench" / patch], cwd=work, check=True,
                       env=dict(os.environ, GIT_CEILING_DIRECTORIES=str(work.parent)))


def run_tests(work, vendor):
    # Select the Leopard branches for this host test crate only.
    src = work / "src"
    src.mkdir()
    for name in ("frame_rate_limiter.rs", "frame_requester.rs"):
        code = (work / TUI / "tui" / name).read_text()
        if PPC not in code:
            raise ValueError(f"missing PowerPC selection in {name}")
        (src / name).write_text(code.replace(PPC, "test"))
    (src / "lib.rs").write_text("mod frame_rate_limiter;\nmod frame_requester;\n")
    (work / "Cargo.toml").write_text("""[package]
name = "frame-tests"
version = "0.0.1"
edition = "2024"

[dependencies]
tokio = { version = "=1.52.3", features = ["macros", "sync", "time", "rt", "test-util"] }
tokio-util = { version = "=0.7.18", features = ["time"] }
pretty_assertions = "=1.4.1"
""")
    (work / ".cargo").mkdir()
    (work / ".cargo/config.toml").write_text(f'''[source.crates-io]
replace-with = "local"
[source.local]
directory = "{vendor}"
''')
    subprocess.run(["cargo", "test", "--lib", "--offline"], cwd=work, check=True)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-patches", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        prepare(ROOT / "port/codex-rust-v0.180.0", Path(folder))
        if not args.check_patches:
            run_tests(Path(folder), ROOT / "port/vendor2")
