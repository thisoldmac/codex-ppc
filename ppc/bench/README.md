# Leopard benchmark

Run from Terminal with the launcher you want to test. No Python packages,
Xcode, login or cloud model are needed.

```sh
/usr/bin/python bench/run.py /usr/local/bin/codex 20 > dmg.txt
/usr/bin/python bench/run.py /opt/local/bin/codex 20 > ports.txt
```

Use one installed copy at a time. Record the machine, OS, package version,
and whether the run followed a reboot. Repeat in alternating order. A
fresh profile does not clear the OS disk cache.

The driver launches the real TUI in a 110×32 pseudo-terminal with an empty
home and a loopback Responses provider. Plugins are disabled in the temporary
profile so a catalog download cannot compete with the replay. The server sends
80 Markdown list items at 10 ms intervals plus an end marker. Title requests
are answered separately.
Every turn has to render the input and response, and the CLI must exit cleanly.
The driver removes its temporary home on exit.

Append `--typing` after the turn count to type four distinct characters
130 ms apart during each replay. The default remains one key per turn.
On a G4, use `--typing --paced` to space deltas 80 ms apart and allow
eight seconds for startup and two seconds between turns. The shorter
stream can finish before all four keys arrive.

Use `--plugins` to include normal plugin activity. To test deferred downloads,
run `/usr/bin/python bench/check_catalog.py /usr/local/bin/codex` with internet
access. It checks that a fresh profile stays idle without starting a catalog
sync, then opens `/plugins` twice and checks the downloaded snapshot.
Both options can contact the public plugin service.

Compare complete runs on the build Mac. Use matching turn counts, input
patterns, pacing and plugin settings. Older logs used the default plugin
settings and must be compared separately.

```sh
python3 bench/compare.py dmg.txt ports.txt
```

- `ready_ms` ends at the first shortcuts hint. Idle CPU is sampled for two
  seconds after four seconds of settling (eight with `--paced`).
- `burst_ms` times the prompt sent together. `key_ms` records each character
  typed during the stream. The comparison reports the median and nearest-rank
  95th percentile across all keystrokes. Both timings measure PTY output,
  excluding Terminal drawing.
- `request_ms` and `render_ms` start at Return and end at the local request
  and final visible marker respectively. Render time includes replay pacing.
- `cpu_ms` is process CPU between successive samples, including typing and
  settling. It can exceed wall time on a multicore machine. Leopard ps has
  10 ms resolution. `bytes` counts terminal traffic after Return.
- RSS and VSZ are resident and virtual sizes sampled at rest, not peak or
  system memory. The comparison prints initial and final sizes in MiB and
  medians for per-turn metrics.

## Experimental builds

From the [prepared cross-build tree](../BUILD.md), with `PPC_LINK_HOST` and `PPC_LINK_DIR` configured,
run `bash bench/build.sh VARIANT`. All variants use opt-level s, eight
codegen units, no LTO and a Leopard certificate display adapter.

- `size` keeps the upstream 120 FPS draw limit.
- `tuned` also reduces release worker stacks to 32 MiB and limits draws
  to 30 FPS. Debug builds retain 64 MiB stacks.
- `interactive` adds a faster deadline for keys, paste and mouse actions.
  These can advance the next draw to 8.3 ms after the previous draw.
  The same draw satisfies pending stream requests and resets the 33 ms
  background interval.

Use the tag from `target/bench/logs/VARIANT` with the DMG runtime command
in the build guide. Put the stripped runtime under a separate prefix alongside the
same launcher and roots as the baseline. Keep experiments separate from
release inputs. A successful replay does not qualify stack depth for all workloads.

Run `python3 bench/test_frames.py` with host Cargo in the prepared tree
to test both frame intervals with a paused clock. CI runs the same tests with crates.io dependencies.
The release uses the checked-in source. Only the older comparison builds
reverse the timing patches in temporary copies.

## Browser sign-in

From a Leopard desktop session, run
`/usr/bin/python bench/check_browser_login.py /usr/local/bin/codex`.
The probe selects ChatGPT in an empty profile, waits for the default browser
to load a loopback page, checks the HTTP callback listener, then cancels
and checks that the sign-in menu returns.
It leaves a test tab open. It does not sign in or test TLS. Over SSH,
`--listener-only` skips the browser delivery assertion. Codex still attempts
to launch the browser.
