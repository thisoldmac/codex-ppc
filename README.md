# Codex PPC

Unofficial 32-bit port of [OpenAI Codex CLI](https://github.com/openai/codex) 0.180.0 for PowerPC Macs running Mac OS X 10.5.x Leopard. Inference runs in the cloud.

Tested on a PowerBook G4 and Power Mac G5 Quad running Sorbet Leopard. Typing and streaming can lag on a G4.

## Install

[Download Codex PPC for Leopard](https://github.com/thisoldmac/codex-ppc/releases/download/v0.180.0-ppc.9/Codex-PPC-0.180.0-ppc.9.dmg) and run `Codex PPC.pkg`. The installer is signed with Apple Developer ID. No developer tools are required.

Use a project folder inside your home directory with a simple ASCII path. Leopard’s sandbox needs this for editing files.

In Terminal, run `codex` from your project folder. On first launch, choose how to sign in.

- **Sign in with ChatGPT** opens your Mac’s default browser. It needs modern SSL/TLS support. We recommend PowerFox on Leopard.
- **Sign in with Device Code** shows a link and a one-time code. Open the link on another device and enter the code.

## Using Codex

- Check access with `/status` or change it with `/permissions`.
- Press `Ctrl+T` to expand output and `Esc` to return to the latest output.
- Open `/plugins` to download the plugin catalog.

## Uninstall

Remove `/usr/local/bin/codex` and `/usr/local/libexec/codex-ppc`. Your login and history stay in place.

[Build from source](ppc/BUILD.md) · [License](LICENSE) · [Notices](NOTICE) · [Redistribution](ppc/LICENSING.md)
