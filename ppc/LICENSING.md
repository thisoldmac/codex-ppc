# Redistribution

Original port work is Apache-2.0. Upstream Codex retains its LICENSE and
NOTICE. Changes to third-party crates retain their upstream licenses.
The modified crates are in ppc/crates/ and the ported workspace is in codex-rs/.

## Both packages

- Third-party.txt groups notices for the normal PowerPC Cargo graph.
  dependencies.json records declared licenses, selected alternatives and
  locked sources. This inventory includes transitive and procedural macro
  dependencies. It is not a list of every object linked into the executable.
- Two-face.txt covers embedded bat syntax and theme data from two-face 0.5.1
  at 61d1e8d42cfe3c80e5f3d1bc9a71a4a59ee9ebee. Supplement.txt credits the
  remaining components. See rust/COPYRIGHT-library.html for the upstream
  Rust 1.100.1 library inventory and rust-port/ for the PowerPC port terms.
- The 12 MPL crate trees, including patched nucleo, are in mpl-sources.tar.gz.
  PPCPorts installs these in share/doc/codex-ppc and the DMG installs them
  in /usr/local/libexec/codex-ppc/licenses.
- The CLI statically links MacPorts LegacySupport. Its Apple Public Source
  License 2.0 files are available in legacy-1.5.2.tar.gz inside the dependency
  sources archive. Keep this source available alongside both downloads.
  The static archive matched the original PPCPorts package.

## Standalone DMG

Distribute the versioned dependency-sources.tar with the DMG at no charge.
It contains upstream source archives, MacPorts and PowerPC Ports recipes,
patches, and the scripts for library relocation and packaging. Use the
matching recipes and variants from the link host. No Apple SDK is included.
The PPCPorts installer obtains its libraries and CA bundle through the ports
tree and does not redistribute the DMG copies.

For the CA bundle, extract certdata.txt from the Mozilla archive, restore
its modification time from the PEM header in UTC, and run the matching curl
scripts/mk-ca-bundle.pl with -n roots.pem. Packaging verifies the original
certdata digest and reproduces the PEM byte for byte.

## Preview 7

Use the MacPorts recipes for legacy-support 1.5.2 and libgcc15 15.2.0
and the PowerPC Ports recipe for libiconv 1.19. All three were revision
zero for Darwin 9 PowerPC without variants. The original package recipes
and recorded patch lists were checked on the linker host. See
ppc/licenses/evidence/ in the patched-source archive for the findings.

Keep the dependency archive available alongside the binaries and observe
any longer obligations under the enclosed licenses.
