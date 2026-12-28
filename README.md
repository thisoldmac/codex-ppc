# Codex PPC

Unofficial 32-bit PowerPC port of [OpenAI Codex CLI](https://github.com/openai/codex) 0.180.0 for Mac OS X 10.5.x Leopard. The CLI runs on your Mac with cloud inference. No second Mac required.

## Install

Choose one installer.

**Standalone DMG** — Open `Codex-PPC-0.180.0-ppc.6.dmg` and run `Codex PPC.pkg`. The unsigned installer includes the runtime libraries and CA bundle. It installs `/usr/local/bin/codex`.

**[PPCPorts](https://github.com/macos-powerpc/powerpc-ports)** — Requires PPCPorts in `/opt/local`. Extract `codex-ppc-0.180.0-ppc.6-ppcports.tar` in `/Users/Shared`, then run

```sh
cd /Users/Shared/codex-ppc-0.180.0-ppc.6-ppcports
sudo /opt/local/bin/port -D "$PWD/llm/codex-ppc" install
```

This installs `/opt/local/bin/codex`. Use `which codex` to check which copy your shell runs.

## First run

Run `codex login --device-auth` and finish signing in through a browser. Start Codex in a dedicated project directory with a simple ASCII path.

```sh
mkdir -p ~/Lab/my-project
cd ~/Lab/my-project
codex
```

Check access with `/status` or change it with `/permissions`.

`Ctrl+T` expands collapsed output. `Esc` returns to the latest output.

## Limitations and known issues

- **Compatibility** — Tested on a Power Mac G5 Quad running Sorbet Leopard. The updated launcher also starts on a PowerBook G4 running Sorbet 10.5.9. Stock Leopard remains unverified. The original Preview 6 launcher requires exactly 10.5.8. Tiger is unsupported.
- **G4 performance** — A fresh profile can spend most of a CPU core downloading the plugin catalog. Run `codex --disable plugins` if you don't need plugins for that session.
- **Scrollback** — Earlier output can disappear from Terminal's scrollback. Use Codex's transcript view instead. If Terminal intercepts Page Up, launch with `codex -c 'tui.keymap.global.select_transcript="ctrl-x"'`. Press `Ctrl+X`, navigate with the arrows or `g` and `G`, then press `q` to return.
- **Color and mouse input** — Leopard's Terminal has a limited palette and may ignore clicks. Use the keyboard to navigate.
- **Sandbox** — Leopard supports one writable workspace. Sandboxed commands cannot access the network or write hidden files. Keep sensitive files outside the workspace.
- **Features** — JavaScript Code Mode is unavailable. Web search defaults to off.

## Remove

- DMG — Remove `/usr/local/bin/codex` and `/usr/local/libexec/codex-ppc`.
- PPCPorts — Run `sudo port uninstall codex-ppc`.

Both leave your login and history in `~/.codex`.

## Build and release

The [Rust workspace](codex-rs/) includes the Leopard changes. [ppc/](ppc/) contains the [build instructions](ppc/BUILD.md), modified crates, native adapters and packaging. The `upstream` branch tracks pristine Codex releases.

The G5 performs the final link. [GitHub Actions](.github/workflows/release.yml) tests packaging on pushes and pull requests. A manual run builds both installers from the same checksum-pinned executable and can create a draft release.

[Apache 2.0](LICENSE) · [Notices](NOTICE) · [Dependency licenses](ppc/standalone/licenses/Third-party.txt)

[Redistribution notes](ppc/LICENSING.md) cover bundled libraries, third-party credits and the matching source archives.
