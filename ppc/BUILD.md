# Build Codex PPC

Use a Git checkout for releases. For a local build you can also unpack the
patched source archive. Run commands from `ppc/` in a path without spaces.

## Requirements

- Apple Silicon Mac with Python 3.12, Git, CMake and Ninja. Put arm64 Cargo
  1.100.1 in `bin/cargo` and prepend `$PWD/bin` to `PATH`.
- PowerPC Mac running Leopard with Xcode 3, GCC 15, LegacySupport, OpenSSL 3,
  libiconv, zlib and curl-ca-bundle. The linker and packaging scripts expect
  these dependencies under `/opt/local`. Verify noninteractive SSH access.

1. Extract Rust 1.100.1 source as `rustc-1.100.1-src` (tar.xz SHA-256 `0478d9d8c0e462dfc51bc277c77dab80de8f93d83a39ad8f258bf92e6678a5ad`). Apply the six patches from [rust-darwin-ppc](https://github.com/cmstuberg/rust-darwin-ppc/tree/5069186e5cba5c3bf00b1ea30398a2b3753db2be) in order. Keep that checkout as `rust-port`.
2. Check out [LLVM](https://github.com/cmstuberg/llvm-project/tree/ab48879463119cf9af8ae736dfa88ed754eb4cb0) as `llvm-project`. Supply your own `sysroot/MacOSX10.5.sdk`, GCC 15 C++ headers in `gcc15/c++`, GCC's fixed `fixed/architecture/ppc/math.h`, and the target's `deps/include/LegacySupport` and `deps/libexec/openssl3` trees.
3. Run `python3 prepare.py` to vendor locked dependencies and generate the build configuration.

## Compile and link

Set your SSH alias and a remote working directory. Use the same shell throughout.

```sh
export PPC_LINK_HOST=leopard
export PPC_LINK_DIR=codex-ppc
ssh -o BatchMode=yes "$PPC_LINK_HOST" "mkdir -p '$PPC_LINK_DIR'"
COPYFILE_DISABLE=1 tar -cf - leopard -C port vendor2/tree-sitter-0.25.10/include |
  ssh -o BatchMode=yes "$PPC_LINK_HOST" "cd '$PPC_LINK_DIR' && tar -xf - && bash leopard/build.sh"
```

Run the cross-build in the same shell. The compiler sends objects to the linker host and retrieves the executable.

```sh
sh rust-port/scripts/build-llvm-for-rustc.sh "$PWD/llvm-project" "$PWD/llvm"
bash build-clang.sh
bash build-host.sh
bash build-std.sh
bash standalone/build.sh
tag=$(cat logs/last-cli)
```

## Package the DMG

Start with an empty staging directory. Collect the executable, seven libraries and CA bundle.

```sh
mkdir -p stage/runtime
ssh -o BatchMode=yes "$PPC_LINK_HOST" "cd '$PPC_LINK_DIR' && bash -s -- '$tag'" < packaging/dmg/runtime.sh
ssh "$PPC_LINK_HOST" "cd '$PPC_LINK_DIR/dmg/$tag' && tar cf - codex *.dylib" | tar xf - -C stage/runtime
ssh "$PPC_LINK_HOST" 'cat /opt/local/share/curl/curl-ca-bundle.crt' > stage/roots.pem
python3 packaging/runtime.py stage/runtime stage/roots.pem stage/runtime.tar.gz
PYTHONPATH=packaging python3 -c 'from runtime import source_digest; print(source_digest())'
```

For the original Preview 8 binary only, pass `--preview-root` to `runtime.py`
once for each embedded root (toolchain and checkout). Remap both at compile
time for new builds.

Review the runtime and source digests and commit them in `packaging/runtime.sha256`
and `packaging/source.sha256`. Complete the [redistribution review](LICENSING.md)
before building from a clean checkout.

```sh
python3 standalone/test_launcher.py
python3 packaging/compliance.py --draft
python3 packaging/release.py stage/runtime.tar.gz stage/assets --sign "$identity"
```

## Release

Set `identity` to the Developer ID Installer name in your login keychain
before packaging. Omitting `--sign` makes an unsigned test image.

After hardware testing, record the signed DMG's SHA-256 in
`packaging/dmg/signed.sha256` and commit it with the release notes.
Keep the signing key on the Mac. Attach the reviewed runtime archive and
tested DMG to a private staging draft. Run **Leopard packages** on the
default branch with both numeric asset IDs. Restrict `leopard-release`
to trusted reviewers. Select **Also create a draft GitHub release** to
retain the verified image, both source archives and checksums.

Verify `SHA256SUMS`. On Leopard, set `image` to the absolute DMG path and run
`bash packaging/dmg/check-leopard.sh "$image"` from a writable checkout.
Test the [interactive CLI and browser login](bench/README.md) before publishing.

## Updating dependencies

After dependency changes, source `env.sh` in Bash. From `../codex-rs` run `cargo tree --offline --locked -p codex-cli --target powerpc-apple-darwin -e normal --prefix none --format '{p}|{l}' > "$PPC_BASE/standalone/tree"`. Run `python3 standalone/notice.py` from `ppc/`. Review supplemental notices and the MPL source inventory before redistribution.

Run `python3 packaging/inventory.py` with `origin/upstream` at the matching release.
Review new license expressions, bundled assets and native libraries. Update
the source manifest, notices and review hashes. The Rust 1.100.1 library
inventory comes from the aarch64-apple-darwin rustc archive (SHA-256
`48a4996564c1abca4cc127fb6c4a074fa3f30a5a4e28541352410507dd994201`).

Run `bash packaging/linker-provenance.sh` on Leopard. Keep raw output private.
Check library hashes, recipes, variants and patches against the original packages.
Record findings in `licenses/evidence/` and pin each report, runtime and source
manifest digest in `packaging/review.json`.

## Updating Codex

Commit the pristine release to `upstream` and verify its tree against OpenAI's
tag. Merge into a branch off `main`, keeping this project's workflows. Reconcile
the workspace, modified crates and lockfile, then rebuild and review dependencies.
