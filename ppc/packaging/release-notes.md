Codex CLI 0.180.0 for PowerPC Macs running Mac OS X 10.5.x Leopard. This unofficial port runs on your Mac and uses cloud inference.

Download the DMG and run `Codex PPC.pkg`. The installer is signed with Apple Developer ID and includes the runtime libraries. It upgrades earlier previews in place.

Use a project folder inside your home directory with a simple ASCII path. Leopard’s sandbox needs this for editing files.

In Terminal, run `codex` from your project folder. On first launch, choose how to sign in.

- **Sign in with ChatGPT** opens your Mac’s default browser. It needs modern SSL/TLS support. We recommend PowerFox on Leopard.
- **Sign in with Device Code** shows a link and a one-time code. Open the link on another device and enter the code.

Tested on a PowerBook G4 and a Power Mac G5 Quad running Sorbet Leopard. Typing and streaming can lag on a G4. This release uses the same CLI binary as Preview 8.

The patched source archive includes the CLI and PowerPC changes. The dependency archive contains library sources, patches and build recipes.
