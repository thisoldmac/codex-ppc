# Codex PPC Preview 8

Unofficial 32-bit port of OpenAI Codex CLI 0.180.0 for PowerPC Macs running Mac OS X 10.5.x Leopard. Inference runs in the cloud.

## Install

Run `Codex PPC.pkg`. The installer is unsigned.

In Terminal, run `codex` from your project directory and choose Sign in with ChatGPT. Browser sign-in requires modern SSL/TLS. We recommend PowerFox on Leopard. To sign in on another device, run `codex login --device-auth`.

## Permissions

Check access with `/status` or change it with `/permissions`. Leopard's sandbox allows one writable workspace. Sandboxed commands cannot use the network or write hidden files. Keep sensitive files outside the workspace.

## Uninstall

Remove `/usr/local/bin/codex` and `/usr/local/libexec/codex-ppc`. Your login and history stay in place.

## License

Codex uses the Apache 2.0 license. Bundled licenses are in `/usr/local/libexec/codex-ppc/licenses`.
