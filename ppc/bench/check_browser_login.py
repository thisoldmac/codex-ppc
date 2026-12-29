"""Leopard console test. Open a local page from onboarding without signing in."""
import fcntl
import httplib
import os
from optparse import OptionParser
import pty
import re
import select
import shutil
import signal
import socket
import struct
import tempfile
import termios
import time
from BaseHTTPServer import BaseHTTPRequestHandler, HTTPServer

from run import CONTROL, Terminal


CALLBACK = re.compile(
    r'redirect_uri=http%3A%2F%2F127\.0\.0\.1%3A([0-9]+)%2Fauth%2Fcallback', re.I)


class LocalPage(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Never record the authorization URL.
        pass

    def do_GET(self):
        if self.path.split('?', 1)[0] != '/oauth/authorize':
            self.send_error(404)
            return
        # Retain only the port, never the login state or authorization URL.
        match = CALLBACK.search(self.path)
        if not match:
            self.send_error(400)
            return
        self.server.callback_port = int(match.group(1))
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.end_headers()
        self.wfile.write('Codex browser test passed. You can close this tab.')
        self.server.opened = True


def wait_for(term, server, marker, require_browser=False, read_port=False):
    deadline = time.time() + 45
    visible = False
    while time.time() < deadline:
        if select.select([server], [], [], 0)[0]:
            server.handle_request()
        text = CONTROL.sub('', term.plain)
        visible = visible or marker in text
        if read_port:
            match = CALLBACK.search(''.join(text.split()))
            if match:
                server.callback_port = int(match.group(1))
                read_port = False
        if visible and not read_port and (server.opened or not require_browser):
            term.plain = ''
            return
        if not term.read(.1):
            raise RuntimeError('Codex exited before ' + marker)
    raise RuntimeError('Waiting for %s (visible=%s, browser opened=%s)' % (marker, visible, server.opened))


def check(exe, home, server, listener_only):
    issuer = 'http://127.0.0.1:%d' % server.server_address[1]
    server.opened = False
    pid, fd = pty.fork()
    if pid == 0:
        try:
            server.server_close()
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 32, 110, 0, 0))
            os.chdir(home)
            os.execve(exe, [exe], dict(HOME=home, CODEX_HOME=home, TERM='xterm-color',
                      TERM_PROGRAM='Apple_Terminal', TERM_PROGRAM_VERSION='133',
                      LANG='en_US.UTF-8', PATH='/usr/bin:/bin:/usr/sbin:/sbin',
                      CODEX_APP_SERVER_LOGIN_ISSUER=issuer))
        finally:
            os._exit(127)
    try:
        term = Terminal(fd)
        wait_for(term, server, 'Sign in with ChatGPT')
        term.drain(1)
        term.send('\r')
        wait_for(term, server, issuer, not listener_only, listener_only)
        # Exercise accept, read and write without submitting a login.
        conn = httplib.HTTPConnection('127.0.0.1', server.callback_port)
        try:
            conn.request('GET', '/browser-test', headers={'Connection': 'close'})
            response = conn.getresponse()
            if response.status != 404 or response.read() != 'Not Found':
                raise RuntimeError('unexpected callback server response')
        finally:
            conn.close()
        print('Callback listener PASS')
        term.send('\x1b')
        wait_for(term, server, 'Sign in with ChatGPT')
        if listener_only:
            print('Cancel PASS (browser delivery untested)')
        else:
            print('Browser launch and cancel PASS')
    finally:
        os.close(fd)
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)


if __name__ == '__main__':
    parser = OptionParser(usage='%prog [--listener-only] /absolute/path/to/codex')
    parser.add_option('--listener-only', action='store_true', default=False,
                      help='test the callback over SSH without requiring browser delivery')
    options, args = parser.parse_args()
    if len(args) != 1:
        parser.error('expected a launcher')
    os.umask(63)
    socket.setdefaulttimeout(15)
    server = HTTPServer(('127.0.0.1', 0), LocalPage)
    home = tempfile.mkdtemp(prefix='browser-login-', dir='/tmp')
    try:
        check(os.path.abspath(args[0]), home, server, options.listener_only)
    finally:
        server.server_close()
        shutil.rmtree(home)
