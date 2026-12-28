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
home and a loopback Responses provider. It sends 80 Markdown list items
at 10 ms intervals plus an end marker. Title requests are answered separately.
Every turn has to render the input and response, and the CLI must exit cleanly.
The driver removes its temporary home on exit.

On the build Mac compare complete runs with the same turn count.

```sh
python3 bench/compare.py dmg.txt ports.txt
```

- `ready_ms` ends at the first shortcuts hint. Idle CPU is sampled for two
  seconds after four seconds of settling.
- `burst_ms` times the prompt sent together. `key_ms` times one character
  typed during the stream. Both measure PTY output, excluding Terminal drawing.
- `request_ms` and `render_ms` start at Return and end at the local request
  and final visible marker respectively. Render time includes replay pacing.
- `cpu_ms` is process CPU between successive samples, including typing and
  settling. It can exceed wall time on a multicore machine. Leopard ps has
  10 ms resolution. `bytes` counts terminal traffic after Return.
- RSS and VSZ are resident and virtual sizes sampled at rest, not peak or
  system memory. The comparison prints initial and final sizes in MiB and
  medians for per-turn metrics.

## Experimental builds

From the [prepared cross-build tree](../BUILD.md), with G5_SSH configured,
run `bash bench/build.sh size` or `bash bench/build.sh tuned`. Both use
opt-level s, eight codegen units, no LTO, and a Leopard certificate display
adapter. The tuned variant also reduces optimized Tokio thread stacks to
32 MiB and caps draw requests at 30 FPS. Debug builds retain 64 MiB stacks.

Use the tag from `target/bench/logs/size` or `target/bench/logs/tuned`
with `packaging/dmg/runtime.sh` on Leopard. Put
the stripped runtime under a separate prefix alongside the same launcher and
roots as the baseline. Keep these experiments separate from release inputs.
A successful replay does not qualify stack depth for all workloads.
