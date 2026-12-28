#!/bin/bash
# Run on the Leopard linker host. Keep the original product for debugging.
set -eu
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
test "$(sw_vers -productVersion)" = 10.5.8
[[ "$1" =~ ^link-[a-z0-9_]+$ ]] || exit 1
cd "$HOME/Lab/codex-ppc/$1"
test ! -e codex
strip -u -r -o codex product
install_name_tool \
    -change /opt/local/libexec/openssl3/lib/libssl.3.dylib @loader_path/ssl.dylib \
    -change /opt/local/libexec/openssl3/lib/libcrypto.3.dylib @loader_path/crypto.dylib \
    -change /opt/local/lib/libiconv.2.dylib @loader_path/iconv.dylib \
    -change /opt/local/lib/libgcc/libgcc_s.1.dylib @loader_path/gcc.dylib codex
otool -L codex
