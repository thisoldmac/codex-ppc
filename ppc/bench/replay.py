"""Fixed Responses stream. Runs on stock Leopard Python 2.5 and Python 3."""
import socket
import threading
import time
try:
    from http.server import HTTPServer, BaseHTTPRequestHandler
    from socketserver import TCPServer
except ImportError:
    from BaseHTTPServer import HTTPServer, BaseHTTPRequestHandler
    from SocketServer import TCPServer

PROMPT = 'benchprobe'
END = 'benchcomplete'


def events(number, title=False):
    # Fixed ASCII fixture, with JSON-escaped newlines for Python 2.5 (no json).
    lines = ['- **Entry %03d** check `sample.c` and compare the result.\\n' % i
             for i in range(80)]
    lines.append('\\n%s%d\\n' % (END, number))
    if title:
        lines = [r'{\"title\":\"Replay\"}']
    response = 'resp_%d' % number
    item = '"id":"msg_%d","type":"message","role":"assistant"' % number
    yield '{"type":"response.created","response":{"id":"%s","status":"in_progress","output":[]}}' % response
    yield '{"type":"response.output_item.added","output_index":0,"item":{%s,"content":[]}}' % item
    for line in lines:
        yield ('{"type":"response.output_text.delta","output_index":0,"content_index":0,'
               '"item_id":"msg_%d","delta":"%s"}' % (number, line))
    yield ('{"type":"response.output_item.done","output_index":0,"item":{%s,'
           '"status":"completed","content":[{"type":"output_text","text":"%s"}]}}' % (item, ''.join(lines)))
    yield '{"type":"response.completed","response":{"id":"%s","status":"completed","output":[]}}' % response


class Handler(BaseHTTPRequestHandler):
    def setup(self):
        self.request.settimeout(5)
        BaseHTTPRequestHandler.setup(self)

    def log_message(self, *args):
        pass

    def do_POST(self):
        self.connection.settimeout(5)
        length = int(self.headers.get('Content-Length', '0'))
        body = self.rfile.read(length) if 0 < length <= 8000000 else ''.encode('ascii')
        if (self.path != '/v1/responses' or self.headers.get('Authorization')
                or not 0 < length <= 8000000
                or self.server.marker not in body):
            self.send_error(400)
            return
        title = '"json_schema"'.encode('ascii') in body and '"title"'.encode('ascii') in body
        if not title:
            self.server.started.append(time.time())
        self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream')
        self.end_headers()
        for event in events(len(self.server.started), title):
            if 'response.output_text.delta' in event:
                time.sleep(self.server.interval_ms / 1000.0)
            self.wfile.write(('data: ' + event + '\n\n').encode('ascii'))
            self.wfile.flush()
        if not title:
            self.server.finished.append(time.time())


class Replay(HTTPServer):
    interval_ms = 10

    def server_bind(self):
        # HTTPServer normally looks up the hostname, which can stall offline.
        TCPServer.server_bind(self)

    def start(self, marker):
        self.marker = marker.encode('ascii')
        self.started, self.finished = [], []
        self.running = True
        thread = threading.Thread(target=self.serve)
        if hasattr(thread, 'daemon'):
            thread.daemon = True
        else:
            thread.setDaemon(True)
        thread.start()
        self.worker = thread

    def serve(self):
        import select
        while self.running:
            if select.select([self.socket], [], [], .2)[0]:
                self.handle_request()

    def stop(self):
        self.running = False
        self.worker.join(6)
        self.server_close()
