#!/bin/bash
set -eu
cd "$HOME/Lab/codex-ppc/leopard"
[ "$(sw_vers -productVersion)" = 10.5.8 ]
[ "$(df -k . | tail -1 | awk '{print $4}')" -gt 100000000 ]
check() {
  local f=$1 name=$2
  shift 2
  /usr/bin/gcc-4.0 -arch ppc -std=gnu99 -Os -DTEST_$name "$f" "$@" -o "check-${f%.*}"
  "./check-${f%.*}"
  /usr/bin/gcc-4.0 -arch ppc -std=gnu99 -Os -c "$f" -o "${f%.*}.o"
}
check ownership.m OWNERSHIP -framework Foundation
check process.c PROCESS -lproc
check permissions.c PERMISSIONS
check watch.c WATCH -framework CoreServices -framework CoreFoundation
check audio.c AUDIO -framework AudioUnit -framework CoreServices
check plist.m PLIST -framework Foundation
/usr/bin/gcc-4.0 -arch ppc -std=gnu99 -Os -c darwin.c -o darwin.o
mkdir -p ../tools
python tree-abi.py
/usr/bin/gcc-4.0 -arch ppc -std=gnu99 -Os -I../vendor2/tree-sitter-0.25.10/include -c tree-abi.c -o tree-abi.o
