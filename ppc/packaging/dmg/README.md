# Codex PPC Preview 8

Unofficial PowerPC port of [OpenAI Codex CLI](https://github.com/openai/codex) 0.180.0 for Mac OS X 10.5.x. Runs locally with cloud inference. No PPCPorts or second Mac required.

## Install

Open the DMG and run `Codex PPC.pkg`. This unsigned preview installs `/usr/local/bin/codex`. Choose Sign in with ChatGPT on first launch or run `codex login --device-auth` to sign in on another device.

```sh
mkdir -p ~/my-project
cd ~/my-project
codex
```

Browser sign-in requires modern SSL/TLS support. We recommend PowerFox on Leopard. Use a dedicated project directory with a simple ASCII path.

Open `/plugins` to download the plugin catalog. The first load may take a minute.

## Permissions

Codex uses your project trust and approval settings. Check `/status` or change access with `/permissions`.

```sh
codex --sandbox read-only
codex --sandbox workspace-write --ask-for-approval on-request
```

Leopard's sandbox supports a single writable workspace. Sandboxed commands cannot use the network or write hidden files. Keep sensitive files out of the workspace.

## Terminal

- `Ctrl+T` expands collapsed output. `Esc` returns to the latest output.
- If Terminal intercepts Page Up, launch with `codex -c 'tui.keymap.global.select_transcript="ctrl-x"'`. Press `Ctrl+X`, then use the arrows or `g` and `G`. Press `q` to exit selection.
- Stock Terminal has limited colors and mouse support.

Tiger is unsupported. JavaScript Code Mode is unavailable. Web search defaults to off.

## Remove

Remove `/usr/local/bin/codex` and `/usr/local/libexec/codex-ppc`. Your login and history stay in `~/.codex`.

## License

Codex is licensed under Apache 2.0. Bundled licenses are in `/usr/local/libexec/codex-ppc/licenses`.
