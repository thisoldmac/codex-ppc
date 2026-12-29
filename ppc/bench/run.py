"""Run with /usr/bin/python run.py /absolute/path/to/codex [turns] [--typing] [--paced] [--plugins]."""
import binascii
import errno
import fcntl
from optparse import OptionParser
import os
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time
from replay import Replay, Handler, PROMPT, END

CONFIG = '''model_provider="bench"
model="gpt-6.3-astra"
check_for_update_on_startup=false
web_search="disabled"
features.plugins=%s
[analytics]
enabled=false
[model_providers.bench]
name="Local replay"
base_url="http://127.0.0.1:%d/v1"
wire_api="responses"
requires_openai_auth=false
request_max_retries=0
stream_max_retries=0
[projects."%s"]
trust_level="trusted"
'''
CONTROL = re.compile(r'\033(?:\[[0-?]*[ -/]*[@-~]|\][^\007\033]*(?:\007|\033\\))')


def profile(port, work, plugins=False):
    return CONFIG % (str(plugins).lower(), port, work)


def report(*fields):
    sys.stdout.write(' '.join(map(str, fields)) + '\n')
    sys.stdout.flush()


def sample(pid):
    proc = subprocess.Popen(['/bin/ps', '-p', str(pid), '-o', 'rss=,vsz=,time='],
                            stdout=subprocess.PIPE)
    rss, vsz, cpu = proc.communicate()[0].split()
    minutes, seconds = cpu.decode('ascii').split(':')
    return int(rss), int(vsz), int(minutes) * 60 + float(seconds)


class Terminal:
    def __init__(self, fd):
        self.fd = fd
        self.size = 0
        self.tail = ''
        self.plain = ''

    def send(self, text):
        os.write(self.fd, text.encode('ascii'))

    def read(self, timeout):
        if not select.select([self.fd], [], [], timeout)[0]:
            return True
        try:
            data = os.read(self.fd, 32768)
        except OSError:
            if sys.exc_info()[1].errno == errno.EIO:
                return False
            raise
        if not data:
            return False
        self.size += len(data)
        chunk = data.decode('latin1')
        text = self.tail + chunk
        for query, answer in [('\033[6n', '\033[1;1R'), ('\033[c', '\033[?1;2c')]:
            # Count only queries ending in the new data.
            for _ in range(text.count(query) - self.tail.count(query)):
                self.send(answer)
        self.tail = text[-3:]
        self.plain = (self.plain + chunk)[-32768:]
        return True

    def wait(self, marker, timeout=18):
        deadline = time.time() + timeout
        while marker not in CONTROL.sub('', self.plain):
            if time.time() >= deadline or not self.read(.1):
                raise RuntimeError('missing %s, screen tail %r' % (marker, self.plain[-400:]))
        self.plain = ''
        return time.time()

    def drain(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            if not self.read(max(0, end - time.time())):
                raise RuntimeError('unexpected EOF')


def measure(pid, term, server, marker, turns, start, keys, plugins):
    ready = term.wait('shortcuts')
    paced = server.interval_ms > Replay.interval_ms
    term.drain(8 if paced else 4)
    rss, vsz, cpu = sample(pid)
    idle = term.size
    term.drain(2)
    last_cpu = sample(pid)[2]
    report('ready_ms=%d rss_kib=%d vsz_kib=%d idle_2s_cpu_ms=%d idle_bytes=%d interval_ms=%d plugins=%s' %
           (1000*(ready-start), rss, vsz, round(1000*(last_cpu-cpu)), term.size-idle,
            server.interval_ms, 'on' if plugins else 'off'))
    for number in range(1, turns+1):
        typed = time.time()
        prompt = marker + ("x%03d" % number)
        term.plain = ''
        term.send(prompt)
        echo = term.wait(prompt)
        term.drain(.25)
        initial = term.size
        sent = time.time()
        term.send('\r')
        # Measure single characters outside the paste detector. The fixture
        # never emits these uppercase letters, even as Markdown is reflowed.
        term.wait('Entry')
        delays = []
        first_key = time.time()
        for i, key in enumerate(keys):
            if i:
                term.drain(max(0, first_key + i * .13 - time.time()))
            key_start = time.time()
            term.send(key)
            delays.append(int(1000 * (term.wait(key) - key_start)))
        term.send('\x7f' * len(keys))
        done = term.wait(END + str(number))
        term.drain(2 if paced else .4)
        if len(server.finished) != number or len(server.started) != number:
            raise RuntimeError('unexpected replay count %r %r' % (server.started, server.finished))
        if not server.started[-1] <= first_key <= key_start < server.finished[-1]:
            raise RuntimeError('missed stream input window')
        rss, vsz, cpu = sample(pid)
        report('turn=%d burst_ms=%d key_ms=%s request_ms=%d render_ms=%d cpu_ms=%d bytes=%d rss_kib=%d vsz_kib=%d' %
               (number, 1000*(echo-typed), ','.join(map(str, delays)), 1000*(server.started[-1]-sent),
                1000*(done-sent), round(1000*(cpu-last_cpu)), term.size-initial, rss, vsz))
        last_cpu = cpu


def run(exe, turns, home, server, keys, plugins=False, probe=measure):
    work = home + '/project'
    os.mkdir(work)
    config = open(home + '/config.toml', 'w')
    config.write(profile(server.server_address[1], work, plugins))
    config.close()
    marker = PROMPT + binascii.hexlify(os.urandom(4)).decode('ascii')
    start = time.time()
    pid, fd = pty.fork()
    if pid == 0:
        try:
            server.server_close()
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 32, 110, 0, 0))
            os.chdir(work)
            os.execve(exe, [exe], dict(HOME=home, CODEX_HOME=home, TERM='xterm-color',
                      TERM_PROGRAM='Apple_Terminal', TERM_PROGRAM_VERSION='133',
                      LANG='en_US.UTF-8', PATH='/usr/bin:/bin:/usr/sbin:/sbin'))
        finally:
            os._exit(127)
    term = Terminal(fd)
    reaped = False
    try:
        server.start(marker)
        probe(pid, term, server, marker, turns, start, keys, plugins)
        term.send('/quit')
        term.drain(1)
        term.send('\r')
        deadline = time.time() + 10
        while time.time() < deadline:
            if not term.read(.1):
                break
        while time.time() < deadline:
            child, status, usage = os.wait4(pid, os.WNOHANG)
            if child:
                reaped = True
                if status:
                    raise RuntimeError('exit status %d' % status)
                report('total_cpu_ms=%d' % (1000*(usage.ru_utime+usage.ru_stime)))
                return
            time.sleep(.05)
        raise RuntimeError('quit timed out')
    finally:
        if not reaped:
            os.kill(pid, signal.SIGKILL)
            os.waitpid(pid, 0)
        os.close(fd)


if __name__ == '__main__':
    os.umask(63)
    parser = OptionParser(usage='%prog /absolute/path/to/codex [turns] [options]')
    parser.add_option('--typing', action='store_true', help='type four keys per turn')
    parser.add_option('--paced', action='store_true', help='allow more time on slower Macs')
    parser.add_option('--plugins', action='store_true', default=False,
                      help='enable plugins (may download the catalog)')
    options, args = parser.parse_args()
    if len(args) not in (1, 2):
        parser.error('expected a launcher and optional turn count')
    keys = 'QXZJ' if options.typing else 'Q'
    turns = int(args[1]) if len(args) > 1 else 3
    if not 1 <= turns <= 100:
        raise ValueError('expected 1 to 100 turns')
    server = Replay(('127.0.0.1', 0), Handler)
    if options.paced:
        server.interval_ms = 80
    home = tempfile.mkdtemp(prefix='codex-bench-', dir='/tmp')
    try:
        run(os.path.abspath(args[0]), turns, os.path.realpath(home), server, keys, options.plugins)
    finally:
        if hasattr(server, 'worker'):
            server.stop()
        shutil.rmtree(home)
