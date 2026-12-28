#!/bin/bash
# Run on Leopard with the link tag as the only parameter.
set -eu
umask 022
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
test "$(sw_vers -productVersion)" = 10.5.8
[[ "$1" =~ ^link-[a-z0-9_]+$ ]] || exit 1
exe=$HOME/Lab/codex-ppc/$1/product
test -x "$exe"
cd "$HOME/Lab/CodexDMG"
mkdir "$1"
cd "$1"
copylib() {
    cp -L "/opt/local/$1" "$2.dylib"
    chmod 755 "$2.dylib"
    install_name_tool -id "@loader_path/$2.dylib" "$2.dylib"
}
copylib libexec/openssl3/lib/libssl.3.dylib ssl
copylib libexec/openssl3/lib/libcrypto.3.dylib crypto
copylib lib/libiconv.2.dylib iconv
copylib lib/libz.1.dylib z
copylib lib/libgcc/libgcc_s.1.dylib gcc
copylib lib/libgcc/libgcc_s.1.1.dylib gccs
copylib lib/libgcc/libgcc_ehs.1.1.dylib gcceh
strip -u -r -o codex "$exe"
for f in codex *.dylib; do
    install_name_tool \
        -change /opt/local/libexec/openssl3/lib/libssl.3.dylib @loader_path/ssl.dylib \
        -change /opt/local/libexec/openssl3/lib/libcrypto.3.dylib @loader_path/crypto.dylib \
        -change /opt/local/lib/libiconv.2.dylib @loader_path/iconv.dylib \
        -change /opt/local/lib/libz.1.dylib @loader_path/z.dylib \
        -change /opt/local/lib/libgcc/libgcc_s.1.dylib @loader_path/gcc.dylib \
        -change /opt/local/lib/libgcc/libgcc_s.1.1.dylib @loader_path/gccs.dylib \
        -change /opt/local/lib/libgcc/libgcc_ehs.1.1.dylib @loader_path/gcceh.dylib "$f"
    otool -L "$f" > "../$1-$f.deps"
    if grep -q /opt/ "../$1-$f.deps"; then exit 1; fi
done
ls -lh codex
mkdir -p test-home
HOME="$PWD" CODEX_HOME="$PWD/test-home" ./codex --version
