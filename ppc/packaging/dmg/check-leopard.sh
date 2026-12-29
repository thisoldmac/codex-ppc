#!/bin/bash
set -euo pipefail
umask 077
ulimit -c 0
export PATH=/usr/bin:/bin:/usr/sbin:/sbin
[[ "$(/usr/bin/uname -r)" == 9.* ]]
source_dir=$(cd "$(dirname "$0")/../../standalone" && pwd)
cd "$source_dir"
# The patch probe creates a writable workspace beneath this checkout.
if [[ "$(pwd -P)" != /Users/* ]]; then
    echo "Run the Leopard tests from a checkout under /Users to allow sandboxed edits." >&2
    exit 1
fi
dmg="$1"
work=$(mktemp -d "$PWD/verify.XXXXXXXX")
echo "$work"
mkdir "$work/mount" "$work/home" "$work/prefix"
hdiutil attach -readonly -nobrowse -mountpoint "$work/mount" "$dmg" >"$work/attach"
trap 'hdiutil detach "$work/mount" >/dev/null' EXIT
pkg="$work/mount/Codex PPC.pkg"
test -s "$work/mount/Read Me.rtf"
installer -pkginfo -pkg "$pkg" -target /
pkgutil --expand "$pkg" "$work/expanded"
lsbom "$work/expanded/Bom" >"$work/bom"
(cd "$work/prefix" && /usr/bin/gzip -dc "$work/expanded/Payload" | /usr/bin/cpio -idm)
test -x "$work/prefix/bin/codex"
cd "$work/prefix"
cut -f1 "$work/bom" | LC_ALL=C sort >"$work/manifest"
find . -print | LC_ALL=C sort >"$work/actual"
diff -u "$work/manifest" "$work/actual"
cli="$PWD/bin/codex"
profile='(version 1)(allow default)(deny file-read* (regex #"^/opt(/|$)"))'
if test -d /opt/local; then
    if sandbox-exec -p "$profile" /bin/ls /opt/local > /dev/null 2>"$work/control"; then exit 1; fi
    grep -E 'Operation not permitted|Permission denied' "$work/control"
else
    echo 'No /opt/local on this host'
fi
clean() {
    /usr/bin/env -i HOME="$work/home" LANG=en_US.UTF-8 TERM=xterm PATH="$PATH" /usr/bin/sandbox-exec -p "$profile" "$@"
}
clean /usr/bin/env DYLD_PRINT_LIBRARIES=1 "$cli" --version >"$work/version" 2>"$work/loader"
cat "$work/version"
grep -q 'codex-cli 0.180.0' "$work/version"
if grep -q '/opt/' "$work/loader"; then exit 1; fi
for name in ssl crypto iconv z gcc gccs gcceh; do
    grep -Fq "/$name.dylib" "$work/loader" || { echo "missing $name in loader trace"; exit 1; }
done
clean "$cli" login status >"$work/login" 2>&1 || grep -iq 'not logged in' "$work/login"
clean "$cli" exec --help >"$work/help"
grep 'Usage: codex exec' "$work/help"
echo 'Blocked /opt startup PASS'
cd "$source_dir"
# The patch probe creates a writable workspace beneath this checkout.
if [[ "$(pwd -P)" != /Users/* ]]; then
    echo "Run the Leopard tests from a checkout under /Users to allow sandboxed edits." >&2
    exit 1
fi
# Leopard cannot nest Seatbelt profiles. The agent tools use their own sandbox.
sandbox-exec -p "$profile" /usr/bin/python setup/composer.py "$cli" >"$work/tty" 2>&1 &
tty_pid=$!
for name in guard write patch; do
    opts=(--guard)
    case "$name" in
        write)
            if ! test -x /usr/bin/gcc-4.0; then
                echo 'SKIP workspace compile (no gcc-4.0)'
                continue
            fi
            opts=(--workspace-write) ;;
        patch) opts=(--workspace-write --patch) ;;
    esac
    python setup/offline.py "$cli" "${opts[@]}" </dev/null >"$work/$name" 2>&1 || { tail -5 "$work/$name"; exit 1; }
    grep 'matched tool output' "$work/$name" |cut -c1-490
    grep 'Loopback protocol PASS' "$work/$name"
done
wait "$tty_pid" || { tail -10 "$work/tty"; exit 1; }
grep 'Composer PASS' "$work/tty"
echo 'DMG verification PASS'
