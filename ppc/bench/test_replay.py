"""Host-side checks for the Leopard fixture and terminal parser."""
import http.client
import json
import os
import unittest
import tomllib

from replay import Handler, Replay, events
from run import Terminal, profile
from compare import comparable, parse, summarize


class ReplayTests(unittest.TestCase):
    def test_replay_skips_catalog_download(self):
        config = tomllib.loads(profile(12345, '/tmp/project'))
        enabled = tomllib.loads(profile(12345, '/tmp/project', plugins=True))
        self.assertIs(enabled['features']['plugins'], True)
        self.assertIs(config['features']['plugins'], False)
        self.assertEqual(config['model_providers']['bench']['base_url'],
                         'http://127.0.0.1:12345/v1')

    def test_partial_logs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'complete'):
            parse('ready_ms=1\nturn=1')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            parse('ready_ms=1\nturn=1\nturn=1\ntotal_cpu_ms=1')

    def test_key_latency_across_turns(self):
        def log(keys):
            lines = ['ready_ms=1 rss_kib=1 idle_2s_cpu_ms=0']
            for i, samples in enumerate(keys, 1):
                lines.append(f'turn={i} key_ms={samples} burst_ms=1 request_ms=1 '
                             'render_ms=2 cpu_ms=3 bytes=4 rss_kib=5 vsz_kib=6')
            return '\n'.join(lines + ['total_cpu_ms=7'])

        self.assertEqual(summarize(log(['34', '36']))['key_ms'], 35)
        row = summarize(log(['8,17,9,12', '18,13,10,11']))
        self.assertEqual(row['interval_ms'], 10)
        self.assertEqual(row['plugins'], 'default')
        self.assertTrue(comparable([row, row.copy()]))
        self.assertFalse(comparable([row, dict(row, interval_ms=80)]))
        self.assertFalse(comparable([row, dict(row, plugins='off')]))
        self.assertEqual(row['keys_per_turn'], 4)
        self.assertEqual(row['key_ms'], 11.5)
        self.assertEqual(row['key_p95_ms'], 18)
        with self.assertRaisesRegex(ValueError, 'inconsistent'):
            summarize(log(['17', '12,13']))

    def test_body_matches_stream(self):
        packets = [json.loads(line) for line in events(2)]
        self.assertEqual(packets[0]['type'], 'response.created')
        self.assertEqual(packets[-1]['type'], 'response.completed')
        deltas = [p['delta'] for p in packets if p['type'] == 'response.output_text.delta']
        self.assertEqual(len(deltas), 81)
        self.assertEqual(''.join(deltas), packets[-2]['item']['content'][0]['text'])
        self.assertTrue(deltas[-1].endswith('benchcomplete2\n'))

    def test_reject_foreign_requests_and_exclude_titles(self):
        server = Replay(('127.0.0.1', 0), Handler)
        server.start('nonce')
        self.addCleanup(server.stop)

        def request(body, headers):
            client = http.client.HTTPConnection(*server.server_address, timeout=3)
            try:
                client.request('POST', '/v1/responses', body, headers)
                response = client.getresponse()
                return response.status, response.read()
            finally:
                client.close()

        self.assertEqual(request('other', {})[0], 400)
        self.assertEqual(request('nonce', {'Authorization': 'test'})[0], 400)
        status, body = request('{"type":"json_schema","title":"nonce"}', {})
        self.assertEqual(status, 200)
        self.assertIn(b'Replay', body)
        self.assertFalse(server.started)
        self.assertFalse(server.finished)

    def test_split_escape_sequences_do_not_hide_typed_input(self):
        reader, writer = os.pipe()
        self.addCleanup(os.close, reader)
        self.addCleanup(os.close, writer)
        term = Terminal(reader)
        os.write(writer, b'b\033]7501;state=idle:app=codex\033')
        term.read(1)
        os.write(writer, b'\\en\033[0mch')
        term.wait('bench', 1)
        with self.assertRaisesRegex(RuntimeError, 'missing'):
            term.wait('bench', 0)


if __name__ == '__main__':
    unittest.main()
