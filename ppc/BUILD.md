# Building the Leopard port

Build from a checkout of `main` or the full `*-patched-source.tar.gz` archive. The workspace is in `codex-rs/`. Its Cargo manifest points directly to the modified dependencies in `ppc/crates/`. The SDK, toolchain, unmodified Cargo dependencies and signing material are separate. PPCPorts installs a prebuilt CLI. A rebuild needs Apple Silicon and a PowerPC linker host.

Run the following commands from `ppc/`. Preview 6 and earlier release assets retain the original patch-kit layout and their own instructions.

## Prepare

Use a fresh extraction in a simple path without spaces. Use Python 3.12, Git, CMake, Ninja and Cargo 1.100.1 on the build Mac. Put the arm64 Cargo executable in `bin/cargo` and prepend `$PWD/bin` to PATH.

1. Extract Rust 1.100.1 source as `rustc-1.100.1-src` (tar.xz SHA-256 `0478d9d8c0e462dfc51bc277c77dab80de8f93d83a39ad8f258bf92e6678a5ad`). Apply the six patches from [rust-darwin-ppc](https://github.com/cmstuberg/rust-darwin-ppc/tree/5069186e5cba5c3bf00b1ea30398a2b3753db2be) in order. Keep that checkout as `rust-port`.
2. Check out [LLVM](https://github.com/cmstuberg/llvm-project/tree/ab48879463119cf9af8ae736dfa88ed754eb4cb0) as `llvm-project`. Supply your own `sysroot/MacOSX10.5.sdk`, GCC 15 C++ headers in `gcc15/c++`, GCC's fixed `fixed/architecture/ppc/math.h`, and the target's `deps/include/LegacySupport` and `deps/libexec/openssl3` trees.
3. Run `python3 prepare.py` to vendor locked dependencies and generate local configuration. Pass `--vendor /path/to/vendor` to reuse a trusted versioned cache. This leaves the checked-in sources untouched.

## Build

The linker host needs PowerPC Leopard 10.5.x, Xcode 3 and PPCPorts with GCC 15, LegacySupport, OpenSSL 3 and libiconv. Configure an SSH alias for that host and verify the host key and noninteractive login first.

On the build Mac, replace `leopard` with your SSH alias. Choose a remote build directory relative to the SSH account's home or use an absolute path. Use a simple path without spaces or shell metacharacters.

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
ssh -o BatchMode=yes "$PPC_LINK_HOST" "cd '$PPC_LINK_DIR' && bash -s -- '$tag'" < standalone/strip.sh
ssh -o BatchMode=yes "$PPC_LINK_HOST" "cat '$PPC_LINK_DIR/$tag/codex'" > stage/codex
python3 packaging/package.py stage/codex packaging/ppcports/llm/codex-ppc/dist
```

Check the load commands and refresh all three Portfile checksums for a new build. The CLI needs four loader-relative libraries. The Portfile links these and the CA bundle to PPCPorts files. The sandbox assumes the default prefix.

Preview 7 retains toolchain and workspace paths in string constants. For this exact binary only, pass `--preview-root /path/to/toolchain-root --preview-root /path/to/checkout` to package.py or runtime.py. The packager verifies the original and normalized hashes and only replaces equal-length strings in constant sections. For new binaries, remap both roots during compilation and check the output for residual paths.

## Verify

Run `python3 standalone/test_launcher.py` and `port -D "$PWD/packaging/ppcports/llm/codex-ppc" lint --nitpick`. On Leopard, install the port and run `bash standalone/check-port.sh` from a writable source extraction in your home directory. It uses a disposable home and a loopback provider to exercise the composer, read-only commands, compilation and patching.

After dependency changes, source `env.sh` in Bash. From `../codex-rs` run `cargo tree --offline --locked -p codex-cli --target powerpc-apple-darwin -e normal --prefix none --format '{p}|{l}' > "$PPC_BASE/standalone/tree"`. Run `python3 standalone/notice.py` from `ppc/`. Review supplemental notices and the MPL source inventory before redistribution.

## GitHub Actions

Pushes and pull requests run launcher tests, build and unpack fixture packages, check input rejection and test the checked-in scheduler and release source archive on macOS. No pull request runs on the link host.

For a dual release, use the product from the native link above. Prepare the runtime on Leopard from the same shell on the build Mac.

```sh
ssh -o BatchMode=yes "$PPC_LINK_HOST" "cd '$PPC_LINK_DIR' && bash -s -- '$tag'" < packaging/dmg/runtime.sh
```

Transfer only the codex executable and seven dylibs from the remote `$PPC_LINK_DIR/dmg/$tag` to a clean runtime directory on the build Mac. Obtain the matching curl-ca-bundle.crt from PPCPorts. Check the versions and texts in `packaging/dmg/licenses`.

```sh
python3 packaging/runtime.py /path/to/runtime /path/to/curl-ca-bundle.crt runtime.tar.gz
PYTHONPATH=packaging python3 -c 'from runtime import source_digest; print(source_digest())'
```

Review the native build and record those two digests in `packaging/runtime.sha256` and `packaging/source.sha256` respectively. They check for drift. They cannot prove the inputs came from a particular compiler. Commit the reviewed pins before packaging. Use a clean checkout. Run `python3 packaging/release.py runtime.tar.gz assets` for a local build.

Configure the GitHub environment `leopard-release` with required reviewers and default-branch access. After approval to upload, attach runtime.tar.gz to a separate staging draft in the same repository. Keep that draft private. Run **Leopard packages** manually on the default branch with the runtime asset's numeric ID. The workflow needs contents write access for GitHub's draft assets. The default run verifies and discards the output. Select **Also create a draft GitHub release** to retain the packages for review. No workflow publishes or submits a ports PR.

The draft contains the unsigned DMG, binary distfile, local PPCPorts archive, full source archive, release URL Portfile and SHA256SUMS. Use the local archive for prepublication tests. Its embedded Portfile reads the adjacent distfile. The separate Portfile targets the public release URL and becomes usable after publication.

Before publishing, check the notices and redistribution terms, verify SHA256SUMS, run `bash packaging/dmg/check-leopard.sh /absolute/path/to/image.dmg` on Leopard from a writable source extraction, then run the installed port checks above. Verify interactive operation on hardware. The hosted tests cannot execute the PowerPC CLI.

## License checks

Run `python3 packaging/compliance.py` and `python3 packaging/test_compliance.py`.
The checks compare the dependency inventory with the checked-in Cargo.lock.
Use a Git checkout for release packaging and source digest checks.

When dependencies change, regenerate the Cargo tree and Third-party.txt as
above. Review each new expression in `licenses/choices.json`, retaining
conjunctive obligations. Run `python3 packaging/inventory.py` on the prepared
tree with `origin/upstream` at the matching release, then check every added crate, bundled asset and nested native library.
The top-level notice collector cannot discover all of these. Refresh the
supplements, source URLs, digest pins and Portfile when inputs change.
The Rust 1.100.1 COPYRIGHT-library.html came from the aarch64-apple-darwin
rustc archive with SHA-256 48a4996564c1abca4cc127fb6c4a074fa3f30a5a4e28541352410507dd994201.

The release command fetches the files pinned in packaging/sources.json.
Use `--source-cache /path/to/cache` to reuse verified inputs. The extra
dependency-sources.tar is mandatory alongside the other assets. See
[LICENSING.md](LICENSING.md) before distributing the preview.

On the Leopard link host, run `bash packaging/linker-provenance.sh` and keep
the output private. Compare the installed ports, library hashes, recipes,
variants and patches with the original build. An upgraded machine may
require rebuilding from known inputs. Review source availability and the
license of each linked component. Record sanitized, public findings in
`licenses/evidence/<key>.txt` for legacy_support, libgcc, libiconv and
redistribution. Each matching evidence entry in packaging/review.json must
pin the runtime archive SHA-256, sources.json SHA-256 and report SHA-256
under runtime, sources and report_sha256. Use the actual reviewed hashes.
Run `python3 packaging/compliance.py --draft` before requesting a draft.
The check verifies file integrity. Reviewers decide whether the evidence is
sufficient. Keep the release environment restricted to trusted reviewers.


## Upstream updates

The first `upstream` snapshot matches OpenAI’s `rust-v0.180.0` tree at
`cc8ab2ea5654c15673ca3095fee461c88429a0c3`. Its history starts at that snapshot.
For each update, commit the next pristine release tree on top of `upstream`.
Verify its Git tree ID against OpenAI’s tag and use `[skip ci]` on snapshot commits.
Merge that branch into a port update branch based on `main`. Resolve changes to
the Rust workspace, local crates and lockfile there. Keep only the port’s own
Actions workflows and repository settings on `main`. Refresh the inventory,
reviewed inputs and native binary together before creating a release.
