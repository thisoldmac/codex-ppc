# Leopard benchmarks

Run from `ppc/` in Terminal on Leopard. The benchmark uses the installed CLI,
a temporary profile and a local replay server. It needs no account.

```sh
cli=$(command -v codex)
/usr/bin/python bench/run.py "$cli" 20 --typing > before.txt
```

Repeat with the other build and save as `after.txt`. Alternate builds and
record the hardware, OS, version and reboot state. Match all flags and turn
counts. Compare on the build Mac with `python3 bench/compare.py before.txt after.txt`.

- `--typing` sends four keys 130 ms apart during each response. The default sends one.
- Add `--paced` on a G4 to allow eight seconds for startup and 80 ms between chunks.
- `--plugins` enables normal plugin activity and may contact the public service.

## Reading results

- `ready_ms` ends at the first shortcuts hint. Idle CPU covers two seconds after startup settles.
- `burst_ms` and `key_ms` measure prompt and keystroke latency at the pseudo-terminal. Terminal drawing time is excluded.
- `request_ms` and `render_ms` measure time from Return to the request and final response marker. Rendering includes replay delays.
- `cpu_ms` includes typing and settling. `bytes` counts output after Return. RSS and VSZ are sampled at rest.

## Other checks

- Run `/usr/bin/python bench/check_catalog.py "$cli"` online to verify that the catalog downloads only after opening `/plugins`.
- Run `/usr/bin/python bench/check_browser_login.py "$cli"` on the desktop to test the callback and cancellation. It opens a browser tab and skips authentication and TLS. Over SSH, `--listener-only` skips the delivery check but still launches the browser.

## Comparing redraw settings

In a [prepared build tree](../BUILD.md), run `bash bench/build.sh VARIANT`.
Use the resulting link tag to package each runtime separately.

- `size` uses the upstream 120 FPS limit.
- `tuned` uses 32 MiB worker stacks and a 30 FPS limit.
- `interactive` lets input advance a pending redraw to 8.3 ms after the last frame. Streaming resumes at 33 ms intervals.

Run `python3 bench/test_frames.py` on the build Mac to test both intervals.
