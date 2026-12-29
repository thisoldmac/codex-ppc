"""Leopard console test. Open a local page from onboarding without signing in."""
import fcntl
import os
import pty
import select
import shutil
import signal
import struct
import sys
import tempfile
import termios
import time
from BaseHTTPServer import BaseHTTPRequestHandler, HTTPServer

from run import CONTROL, Terminal


class LocalPage(BaseHTTPRequestHandler):
    def log_message(self, *args):
        # Never record the authorization URL.
        pass

    def do_GET(self):
        if self.path.split('?', 1)[0] != '/oauth/authorize':
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.end_headers()
        self.wfile.write('Codex browser test passed. You can close this tab.')
        self.server.opened = True


def wait_for(term, server, marker, require_browser=False):
    deadline = time.time() + 45
    visible = False
    while time.time() < deadline:
        if select.select([server], [], [], 0)[0]:
            server.handle_request()
        visible = visible or marker in CONTROL.sub('', term.plain)
        if visible and (server.opened or not require_browser):
            term.plain = ''
            return
        if not term.read(.1):
            raise RuntimeError('Codex exited before ' + marker)
    raise RuntimeError('Waiting for %s (visible=%s, browser opened=%s)' % (marker, visible, server.opened))


def check(exe, home, server):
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
        wait_for(term, server, issuer, True)
        term.send('\x1b')
        wait_for(term, server, 'Sign in with ChatGPT')
        print('Browser launch and cancel PASS')
    finally:
        os.close(fd)
        os.kill(pid, signal.SIGKILL)
        os.waitpid(pid, 0)


if __name__ == '__main__':
    os.umask(63)
    server = HTTPServer(('127.0.0.1', 0), LocalPage)
    home = tempfile.mkdtemp(prefix='browser-login-', dir='/tmp')
    try:
        check(os.path.abspath(sys.argv[1]), home, server)
    finally:
        server.server_close()
        shutil.rmtree(home)
