#!/bin/bash
# Build an experiment without replacing the release tree or native asset pins.
set -eu
cd "$(dirname "$0")/.."
source ./env.sh
: "${PPC_LINK_HOST:?set PPC_LINK_HOST for the Leopard linker}"
: "${PPC_LINK_DIR:?set PPC_LINK_DIR to the remote build directory}"
case "${1:-}" in
    size|tuned|interactive) variant=$1 ;;
    *) echo 'usage: bash bench/build.sh size|tuned|interactive' >&2; exit 2 ;;
esac
export CARGO_TARGET_DIR="$PPC_BASE/target/bench"
# ppc-link derives stage/ and logs/last-cli from its own location.
mkdir -p "$CARGO_TARGET_DIR/bin" "$CARGO_TARGET_DIR/logs"
cp bin/ppc-link bin/compact.py bin/tree_imports.py "$CARGO_TARGET_DIR/bin/"
export CARGO_TARGET_POWERPC_APPLE_DARWIN_LINKER="$CARGO_TARGET_DIR/bin/ppc-link"
workspace="$PPC_BASE/../codex-rs"
# Reverse only the historical benchmark deltas in a disposable workspace.
if [ "$variant" != interactive ]; then
    scratch=$(mktemp -d "$CARGO_TARGET_DIR/bench.XXXXXXXX")
    trap 'rm -rf "$scratch"' EXIT
    cp -R "$workspace" "$scratch/codex-rs"
    ln -s "$PPC_BASE" "$scratch/ppc"
    workspace="$scratch/codex-rs"
    export GIT_CEILING_DIRECTORIES="$CARGO_TARGET_DIR"
    git -C "$scratch" apply --reverse "$PPC_BASE/bench/interactive.patch"
    if [ "$variant" = size ]; then
        git -C "$scratch" apply --reverse "$PPC_BASE/bench/leopard.patch"
    fi
    unset GIT_CEILING_DIRECTORIES
fi
summary="$CARGO_TARGET_DIR/summary-$variant.o"
"$PPC_BASE/bin/ppc-clang" -Os -c bench/summary.c -o "$summary"
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_PANIC=abort
export CARGO_PROFILE_RELEASE_LTO=off CARGO_PROFILE_RELEASE_CODEGEN_UNITS=8
export CARGO_PROFILE_RELEASE_OPT_LEVEL=s CARGO_PROFILE_RELEASE_STRIP=none
export CARGO_TARGET_POWERPC_APPLE_DARWIN_RUSTFLAGS="$CARGO_TARGET_POWERPC_APPLE_DARWIN_RUSTFLAGS --remap-path-prefix=$(dirname "$PPC_BASE")=/build/codex-ppc -C link-arg=-Wl,-headerpad_max_install_names"
(
    cd "$workspace"
    cargo rustc -j12 --release --target powerpc-apple-darwin --offline --locked \
        -p codex-cli --bin codex -- -C link-arg="$summary"
)
cp "$CARGO_TARGET_DIR/powerpc-apple-darwin/release/codex" "$CARGO_TARGET_DIR/codex-$variant"
cp "$CARGO_TARGET_DIR/logs/last-cli" "$CARGO_TARGET_DIR/logs/$variant"
cat "$CARGO_TARGET_DIR/logs/$variant"
