# Codex PPC

Unofficial [Codex CLI](https://github.com/openai/codex) 0.180.0 port for PowerPC Mac OS X 10.5.8. Cloud inference. No second Mac needed at runtime.

## PPCPorts preview 5

Use [PPCPorts](https://github.com/macos-powerpc/powerpc-ports) in `/opt/local`. Unpack the PPCPorts archive in `/Users/Shared`. From the extracted directory run

```sh
sudo /opt/local/bin/port -D "$PWD/llm/codex-ppc" install
/opt/local/bin/codex login --device-auth
mkdir -p ~/Lab/my-project
cd ~/Lab/my-project
/opt/local/bin/codex
```

Finish sign-in in a browser. Check `which codex` if you also installed the DMG. That copy lives in `/usr/local/bin`.

Use `/permissions` to change access. Leopard supports one writable project with a simple ASCII path. Sandboxed commands cannot use the network or write hidden files. Keep sensitive files outside the workspace.

`Ctrl+T` expands output. If Terminal intercepts Page Up, run `codex -c 'tui.keymap.global.select_transcript="ctrl-x"'`. Press Ctrl+X, navigate with the arrows or g/G, and press q to return.

Stock Terminal has limited color and mouse support. JavaScript Code Mode is unavailable. Web search defaults to off. Tiger is unsupported. G4 and this PPCPorts package still need hardware testing.

Remove with `sudo port uninstall codex-ppc`. Login and history remain in `~/.codex`.

## Source

[Build instructions](BUILD.md) cover the cross compiler, native link and offline tests. See [LICENSE](LICENSE), [NOTICE](NOTICE) and [dependency notices](standalone/licenses/Third-party.txt).

The [standalone DMG](packaging/dmg/README.md) includes the runtime libraries and CA bundle. It installs in `/usr/local` without PPCPorts.
