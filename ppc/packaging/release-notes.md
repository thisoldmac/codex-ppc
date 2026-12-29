Codex CLI 0.180.0 for PowerPC Macs running Mac OS X 10.5.x Leopard. This unofficial port runs on your Mac and uses cloud inference.

Download the DMG and run `Codex PPC.pkg`. The installer is signed with Apple Developer ID and includes the runtime libraries. It upgrades earlier previews in place.

Run `codex` in a project folder under your home directory. Use a simple ASCII path for sandboxed edits. Choose **Sign in with ChatGPT** or run `codex login --device-auth` to use another device. We recommend PowerFox for browser sign-in on Leopard.

Tested on a PowerBook G4 and a Power Mac G5 Quad running Sorbet Leopard. Typing and streaming can lag on a G4. This release uses the same CLI binary as Preview 8.

The patched source archive includes the CLI and PowerPC changes. The dependency archive contains library sources, patches and build recipes.
