# Source this file from bash in the cross-build directory.
export PPC_BASE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export STAGE="$PPC_BASE/rustc-1.100.1-src/build/aarch64-apple-darwin"
export RUSTC="$STAGE/stage1/bin/rustc"
export RUSTDOC="$STAGE/stage1/bin/rustdoc"
export CARGO_HOME="$PPC_BASE/cargo-home"
export CARGO_TARGET_DIR="$PPC_BASE/target"
export CARGO_TARGET_POWERPC_APPLE_DARWIN_LINKER="$PPC_BASE/bin/ppc-link"
export CC_powerpc_apple_darwin="$PPC_BASE/bin/ppc-clang"
export CXX_powerpc_apple_darwin="$PPC_BASE/bin/ppc-clang++"
export AR_powerpc_apple_darwin="$PPC_BASE/llvm/bin/llvm-ar"
export RANLIB_powerpc_apple_darwin="$PPC_BASE/llvm/bin/llvm-ranlib"
export CFLAGS_powerpc_apple_darwin="-DTARGET_OS_OSX=1 -I$PPC_BASE/deps/include/LegacySupport -Wno-error=incompatible-pointer-types"
export CXXFLAGS_powerpc_apple_darwin="$CFLAGS_powerpc_apple_darwin"
export POWERPC_APPLE_DARWIN_OPENSSL_DIR="$PPC_BASE/deps/libexec/openssl3"
export CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_DEV_PANIC=abort CARGO_INCREMENTAL=0
export CARGO_TARGET_POWERPC_APPLE_DARWIN_RUSTFLAGS="-C strip=none -C debuginfo=0"
export CARGO_NET_OFFLINE=true
export PATH="$PPC_BASE/bin:$STAGE/stage0/bin:$PATH"
export CARGO_PROFILE_DEV_STRIP=none
