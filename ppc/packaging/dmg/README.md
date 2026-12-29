# Codex PPC 0.180.0-ppc.9

Unofficial 32-bit port of OpenAI Codex CLI 0.180.0 for PowerPC Macs running Mac OS X 10.5.x Leopard. Inference runs in the cloud.

## Install

Run `Codex PPC.pkg`.

Use a project folder inside your home directory with a simple ASCII path. Leopard's sandbox needs this for editing files.

In Terminal, run `codex` from your project folder. On first launch, choose how to sign in.

- Sign in with ChatGPT opens your Mac's default browser. It needs modern SSL/TLS support. We recommend PowerFox on Leopard.
- Sign in with Device Code shows a link and a one-time code. Open the link on another device and enter the code.

## Permissions

Check access with `/status` or change it with `/permissions`. Leopard's sandbox allows one writable workspace. Sandboxed commands cannot use the network or write hidden files. Keep sensitive files outside the workspace.

## Uninstall

Remove `/usr/local/bin/codex` and `/usr/local/libexec/codex-ppc`. Your login and history stay in place.

## License

Codex uses the Apache 2.0 license. Bundled licenses are in `/usr/local/libexec/codex-ppc/licenses`.
