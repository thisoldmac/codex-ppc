#!/bin/bash
# Read-only evidence collection on the Leopard linker host. Keep the output private.
set -eu
export PATH=/opt/local/bin:/usr/bin:/bin:/usr/sbin:/sbin
test "$(sw_vers -productVersion)" = 10.5.8
port version
for name in legacy-support libgcc libgcc15 libiconv openssl3 zlib curl-ca-bundle; do
    port -q installed "$name"
done
for file in lib/libMacportsLegacySupport.a lib/libgcc/libgcc_s.1.dylib \
    lib/libgcc/libgcc_s.1.1.dylib lib/libgcc/libgcc_ehs.1.1.dylib \
    lib/libiconv.2.dylib lib/libz.1.dylib libexec/openssl3/lib/libssl.3.dylib \
    libexec/openssl3/lib/libcrypto.3.dylib share/curl/curl-ca-bundle.crt; do
    path=/opt/local/$file
    port provides "$path"
    /usr/bin/python - "$path" <<'PY'
import hashlib, sys
f = open(sys.argv[1], 'rb')
digest = hashlib.sha256()
for block in iter(lambda: f.read(1024*1024), ''):
    digest.update(block)
print digest.hexdigest(), sys.argv[1]
PY
done
/usr/bin/ar -t /opt/local/lib/libMacportsLegacySupport.a
