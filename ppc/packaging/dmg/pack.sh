#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
work=$1
prefix=$work/prefix
image=$work/image
pkg=$work/flat
name=$2
mkdir "$image" "$pkg"
# Use an odc archive without the build Mac's extended attributes.
export COPYFILE_DISABLE=1
(cd "$prefix" && /usr/bin/tar --format=odc --uid 0 --gid 0 --no-xattrs --no-mac-metadata -cf - .) | gzip -n >"$pkg/Payload"
mkbom "$prefix" "$work/build.bom"
lsbom "$work/build.bom" | awk 'BEGIN{OFS="\t"} {$3="0/0"; print}' >"$work/files"
mkbom -i "$work/files" "$pkg/Bom"
count=$(wc -l <"$work/files" | tr -d ' ')
size=$(du -sk "$prefix" | awk '{print $1}')
cat >"$pkg/PackageInfo" <<XML
<?xml version="1.0" encoding="utf-8"?>
<pkg-info overwrite-permissions="false" relocatable="false" identifier="org.codexppc.preview" postinstall-action="none" version="$3" format-version="2" install-location="/usr/local" auth="root">
  <payload numberOfFiles="$count" installKBytes="$size"/>
  <bundle-version/>
</pkg-info>
XML
if [[ -n "${4:-}" ]]; then
    pkgutil --flatten "$pkg" "$work/unsigned.pkg"
    productsign --timestamp --sign "$4" "$work/unsigned.pkg" "$image/Codex PPC.pkg"
else
    pkgutil --flatten "$pkg" "$image/Codex PPC.pkg"
fi
pkgutil --payload-files "$image/Codex PPC.pkg" | LC_ALL=C sort >"$work/contents"
cut -f1 "$work/files" | LC_ALL=C sort | diff -u - "$work/contents"
python3 readme_rtf.py >"$image/Read Me.rtf"
hdiutil create -fs HFS+ -volname 'Codex PPC' -srcfolder "$image" -format UDZO -imagekey zlib-level=6 "$work/$name.dmg"
cd "$work"
hdiutil verify "$name.dmg"
