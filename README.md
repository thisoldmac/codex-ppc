# Codex PPC

Unofficial 32-bit PowerPC port of [OpenAI Codex CLI](https://github.com/openai/codex) 0.180.0 for Mac OS X 10.5.8 Leopard. The CLI runs on your Mac with cloud inference. No second Mac required.

Developed on a Power Mac G5 Quad. Both Preview 5 installers still need hardware testing. G4 compatibility is unverified. Tiger is unsupported.

## Install

Choose one installer.

**Standalone DMG** — Open `Codex-PPC-0.180.0-ppc.5.dmg` and run `Codex PPC.pkg`. The unsigned installer includes the runtime libraries and CA bundle. It installs `/usr/local/bin/codex`.

**[PPCPorts](https://github.com/macos-powerpc/powerpc-ports)** — Requires PPCPorts in `/opt/local`. Extract `codex-ppc-0.180.0-ppc.5-ppcports.tar` in `/Users/Shared`, then run

```sh
cd /Users/Shared/codex-ppc-0.180.0-ppc.5-ppcports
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

Check access with `/status` or change it with `/permissions`. Leopard supports one writable workspace. Sandboxed commands cannot use the network or write hidden files. Keep sensitive files outside the workspace.

## Terminal

- `Ctrl+T` expands collapsed output. `Esc` returns to the latest output.
- If Terminal intercepts Page Up, start with `codex -c 'tui.keymap.global.select_transcript="ctrl-x"'`. Press `Ctrl+X`, navigate with the arrows or `g` and `G`, then press `q` to return.
- Stock Terminal has limited color and mouse support. JavaScript Code Mode is unavailable. Web search defaults to off.

## Remove

- DMG — Remove `/usr/local/bin/codex` and `/usr/local/libexec/codex-ppc`.
- PPCPorts — Run `sudo port uninstall codex-ppc`.

Both leave your login and history in `~/.codex`.

## Build and release

The [source kit](BUILD.md) contains patches against upstream Codex and its dependencies. The G5 performs the final link. [GitHub Actions](.github/workflows/release.yml) tests packaging on pushes and pull requests. A manual run builds both installers from the same checksum-pinned executable and can create a draft release.

[Apache 2.0](LICENSE) · [Notices](NOTICE) · [Dependency licenses](standalone/licenses/Third-party.txt)
