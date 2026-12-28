#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
source ./env.sh
: "${G5_SSH:?set G5_SSH for Leopard link}"
export CARGO_PROFILE_RELEASE_DEBUG=0 CARGO_PROFILE_RELEASE_PANIC=abort
export CARGO_PROFILE_RELEASE_LTO=off CARGO_PROFILE_RELEASE_CODEGEN_UNITS=32
export CARGO_PROFILE_RELEASE_OPT_LEVEL=1 CARGO_PROFILE_RELEASE_STRIP=none
export CARGO_TARGET_POWERPC_APPLE_DARWIN_RUSTFLAGS="$CARGO_TARGET_POWERPC_APPLE_DARWIN_RUSTFLAGS --remap-path-prefix=$G5_BASE=/build/codex-ppc -C link-arg=-Wl,-headerpad_max_install_names"
cd port/codex-rust-v0.180.0/codex-rs
exec cargo build -j12 --release --target powerpc-apple-darwin --offline --locked -p codex-cli --bin codex
