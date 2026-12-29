# Codex PPC

Unofficial 32-bit PowerPC port of [OpenAI Codex CLI](https://github.com/openai/codex) 0.180.0 for Mac OS X 10.5.x Leopard. The CLI runs on your Mac with cloud inference. No second Mac required.

## Install

Choose one installer.

**[Download the Preview 8 DMG](https://github.com/thisoldmac/codex-ppc/releases/download/v0.180.0-ppc.8/Codex-PPC-0.180.0-ppc.8.dmg)** — Open the disk image and run `Codex PPC.pkg`. The unsigned installer includes the runtime libraries and CA bundle. It installs `/usr/local/bin/codex`.

**[PPCPorts](https://github.com/macos-powerpc/powerpc-ports)** — Requires PPCPorts in `/opt/local`. Extract [the Preview 8 archive](https://github.com/thisoldmac/codex-ppc/releases/download/v0.180.0-ppc.8/codex-ppc-0.180.0-ppc.8-ppcports.tar) in `/Users/Shared`, then run

```sh
cd /Users/Shared/codex-ppc-0.180.0-ppc.8-ppcports
sudo /opt/local/bin/port -D "$PWD/llm/codex-ppc" install
```

This installs `/opt/local/bin/codex`. Use `which codex` to check which copy your shell runs.

## First run

On first launch, choose **Sign in with ChatGPT**. To sign in on another device, use `codex login --device-auth`. Sign-in requires modern SSL/TLS support. We recommend PowerFox on Leopard.

Start Codex in a dedicated project directory with a simple ASCII path.

```sh
mkdir -p ~/my-project
cd ~/my-project
codex
```

Open `/plugins` to download the plugin catalog. The first load may take a minute.

Check access with `/status` or change it with `/permissions`.

`Ctrl+T` expands collapsed output. `Esc` returns to the latest output.

## Remove

- DMG — Remove `/usr/local/bin/codex` and `/usr/local/libexec/codex-ppc`.
- PPCPorts — Run `sudo port uninstall codex-ppc`.

Both leave your login and history in `~/.codex`.

## Build and release

The [Rust workspace](codex-rs/) includes the Leopard changes. [ppc/](ppc/) contains the [build instructions](ppc/BUILD.md), modified crates, native adapters and packaging. The `upstream` branch tracks pristine Codex releases.

[GitHub Actions](.github/workflows/release.yml) tests packaging on pushes and pull requests. A manual run builds both installers from the same checksum-pinned executable and can create a draft release.

[Apache 2.0](LICENSE) · [Notices](NOTICE) · [Dependency licenses](ppc/standalone/licenses/Third-party.txt)

[Redistribution notes](ppc/LICENSING.md) cover bundled libraries, third-party credits and the matching source archives.
