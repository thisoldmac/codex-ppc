"""Host-side checks for the Leopard fixture and terminal parser."""
import http.client
import json
import os
import unittest

from replay import Handler, Replay, events
from run import Terminal
from compare import parse


class ReplayTests(unittest.TestCase):
    def test_partial_logs_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'complete'):
            parse('ready_ms=1\nturn=1')
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            parse('ready_ms=1\nturn=1\nturn=1\ntotal_cpu_ms=1')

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
