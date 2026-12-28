# Source this file from bash in the cross-build directory.
export G5_BASE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export STAGE="$G5_BASE/rustc-1.100.1-src/build/aarch64-apple-darwin"
export RUSTC="$STAGE/stage1/bin/rustc"
export RUSTDOC="$STAGE/stage1/bin/rustdoc"
export CARGO_HOME="$G5_BASE/cargo-home"
export CARGO_TARGET_DIR="$G5_BASE/target"
export CARGO_TARGET_POWERPC_APPLE_DARWIN_LINKER="$G5_BASE/bin/g5-link"
export CC_powerpc_apple_darwin="$G5_BASE/bin/ppc-clang"
export CXX_powerpc_apple_darwin="$G5_BASE/bin/ppc-clang++"
export AR_powerpc_apple_darwin="$G5_BASE/llvm/bin/llvm-ar"
export RANLIB_powerpc_apple_darwin="$G5_BASE/llvm/bin/llvm-ranlib"
export CFLAGS_powerpc_apple_darwin="-DTARGET_OS_OSX=1 -I$G5_BASE/deps/include/LegacySupport -Wno-error=incompatible-pointer-types"
export CXXFLAGS_powerpc_apple_darwin="$CFLAGS_powerpc_apple_darwin"
export POWERPC_APPLE_DARWIN_OPENSSL_DIR="$G5_BASE/deps/libexec/openssl3"
export CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_DEV_PANIC=abort CARGO_INCREMENTAL=0
export CARGO_TARGET_POWERPC_APPLE_DARWIN_RUSTFLAGS="-C strip=none -C debuginfo=0"
export CARGO_NET_OFFLINE=true
export PATH="$G5_BASE/bin:$STAGE/stage0/bin:$PATH"
export CARGO_PROFILE_DEV_STRIP=none
