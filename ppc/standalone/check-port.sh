#!/bin/bash
# Run as a regular user from a writable copy of the source kit on Leopard.
set -eu
umask 077
test "$(/usr/bin/sw_vers -productVersion)" = 10.5.8
test "$(id -u)" != 0
cd "$(dirname "$0")"
cli=/opt/local/bin/codex
root=/opt/local/libexec/codex-ppc
for file in "$root"/runtime/{ssl,crypto,gcc,iconv}.dylib "$root"/roots.pem; do
    test -s "$file" || { echo "Missing $file" >&2; exit 1; }
done
"$cli" --version | grep 'codex-cli 0.180.0'
/usr/bin/python setup/composer.py "$cli"
/usr/bin/python setup/offline.py "$cli" --guard
/usr/bin/python setup/offline.py "$cli" --workspace-write
/usr/bin/python setup/offline.py "$cli" --workspace-write --patch
