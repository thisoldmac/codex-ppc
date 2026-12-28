"""Compare complete output logs on the build Mac (Python 3)."""
import statistics
import sys
from pathlib import Path


def parse(text):
    records = [dict(field.split('=', 1) for field in line.split())
               for line in text.splitlines()
               if line.startswith(('ready_ms=', 'turn=', 'total_cpu_ms='))]
    if (len(records) < 3 or 'ready_ms' not in records[0]
            or 'total_cpu_ms' not in records[-1]):
        raise ValueError('expected a complete run including clean exit')
    turns = records[1:-1]
    for i, row in enumerate(turns, 1):
        if int(row['turn']) != i:
            raise ValueError('missing or duplicate turn')
    return records[0], turns


def summarize(text):
    initial, turns = parse(text)
    row = dict(turns=len(turns), ready_ms=int(initial['ready_ms']),
               idle_cpu_ms=int(initial['idle_2s_cpu_ms']),
               idle_mib=int(initial['rss_kib']) / 1024,
               final_mib=int(turns[-1]['rss_kib']) / 1024,
               final_vsz_mib=int(turns[-1]['vsz_kib']) / 1024)
    samples = [turn['key_ms'].split(',') for turn in turns]
    row['keys_per_turn'] = len(samples[0])
    if any(len(group) != row['keys_per_turn'] for group in samples):
        raise ValueError('inconsistent key count')
    keys = sorted(int(sample) for group in samples for sample in group)
    row['key_ms'] = statistics.median(keys)
    row['key_p95_ms'] = keys[(95 * len(keys) - 1) // 100]
    for key in ('burst_ms', 'request_ms', 'render_ms', 'cpu_ms', 'bytes'):
        row[key] = statistics.median(int(turn[key]) for turn in turns)
    return row


if __name__ == '__main__':
    paths = [Path(name) for name in sys.argv[1:]]
    if not paths:
        sys.exit('usage: python3 bench/compare.py LOG [LOG ...]')
    rows = [summarize(path.read_text()) for path in paths]
    if len({(row['turns'], row['keys_per_turn']) for row in rows}) != 1:
        sys.exit('compare runs with the same number of turns and keys per turn')
    print('metric', *(path.stem for path in paths), sep='\t')
    for key in rows[0]:
        print(key, *(round(row[key], 1) for row in rows), sep='\t')
