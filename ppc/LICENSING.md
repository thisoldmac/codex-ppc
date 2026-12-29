# Redistribution

Codex and the original PowerPC changes are licensed under Apache 2.0.
Modified dependencies retain their upstream licenses.

Keep the patched source and dependency source archives freely available
alongside each DMG. Preserve older releases and their sources.

## Included with the installer

- `Third-party.txt` groups Cargo dependency notices. `dependencies.json` records
  licenses, selected alternatives and locked sources, including build-time macros.
- `Two-face.txt` credits the embedded syntax and theme data from two-face 0.5.1.
  `Supplement.txt` covers other components. The Rust notices cover the 1.100.1
  standard library and PowerPC toolchain changes.
- `mpl-sources.tar.gz` contains all 12 MPL crate trees, including patched nucleo.

## Dependency sources

The CLI statically links LegacySupport. Its Apple Public Source License 2.0
files are in `legacy-1.5.2.tar.gz` inside the dependency source archive.

The archive also contains upstream sources, recipes, patches and library
relocation scripts. Supply your own Apple SDK to rebuild. This release uses
legacy-support 1.5.2, libgcc15 15.2.0 and libiconv 1.19, all revision zero
for Darwin 9 PowerPC without variants. See the [component reviews](licenses/evidence/).

To reproduce the CA bundle, extract Mozilla's `certdata.txt`, restore its
modification time from the PEM header in UTC and run the matching curl
`scripts/mk-ca-bundle.pl -n roots.pem`. Packaging checks the source digest
and compares the resulting PEM byte for byte.
