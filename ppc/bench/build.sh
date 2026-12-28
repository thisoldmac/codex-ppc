#!/bin/bash
# Build an experiment without replacing the release tree or native asset pins.
set -eu
cd "$(dirname "$0")/.."
source ./env.sh
: "${G5_SSH:?set G5_SSH for the Leopard linker}"
case "${1:-}" in
    size|tuned|interactive) variant=$1 ;;
    *) echo 'usage: bash bench/build.sh size|tuned|interactive' >&2; exit 2 ;;
esac
export CARGO_TARGET_DIR="$G5_BASE/target/bench"
# g5-link derives stage/ and logs/last-cli from its own location.
mkdir -p "$CARGO_TARGET_DIR/bin" "$CARGO_TARGET_DIR/logs"
cp bin/g5-link bin/compact.py bin/tree_imports.py "$CARGO_TARGET_DIR/bin/"
export CARGO_TARGET_POWERPC_APPLE_DARWIN_LINKER="$CARGO_TARGET_DIR/bin/g5-link"
# Preserve paths relative to port/patches. Never edit the prepared release.
scratch=$(mktemp -d "$G5_BASE/port/bench.XXXXXXXX")
trap 'rm -rf "$scratch"' EXIT
cp -R port/codex-rust-v0.180.0/. "$scratch/"
if [ "$variant" != size ]; then
    GIT_CEILING_DIRECTORIES="$G5_BASE/port" git -C "$scratch" apply "$G5_BASE/bench/leopard.patch"
fi
if [ "$variant" = interactive ]; then
    GIT_CEILING_DIRECTORIES="$G5_BASE/port" git -C "$scratch" apply "$G5_BASE/bench/interactive.patch"
fi
"$G5_BASE/bin/ppc-clang" -Os -c bench/summary.c -o "$scratch/summary.o"
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_PANIC=abort
export CARGO_PROFILE_RELEASE_LTO=off CARGO_PROFILE_RELEASE_CODEGEN_UNITS=8
export CARGO_PROFILE_RELEASE_OPT_LEVEL=s CARGO_PROFILE_RELEASE_STRIP=none
export CARGO_TARGET_POWERPC_APPLE_DARWIN_RUSTFLAGS="$CARGO_TARGET_POWERPC_APPLE_DARWIN_RUSTFLAGS --remap-path-prefix=$G5_BASE=/build/codex-ppc -C link-arg=-Wl,-headerpad_max_install_names"
(
    cd "$scratch/codex-rs"
    cargo rustc -j12 --release --target powerpc-apple-darwin --offline --locked \
        -p codex-cli --bin codex -- -C link-arg="$scratch/summary.o"
)
cp "$CARGO_TARGET_DIR/powerpc-apple-darwin/release/codex" "$CARGO_TARGET_DIR/codex-$variant"
cp "$CARGO_TARGET_DIR/logs/last-cli" "$CARGO_TARGET_DIR/logs/$variant"
cat "$CARGO_TARGET_DIR/logs/$variant"
