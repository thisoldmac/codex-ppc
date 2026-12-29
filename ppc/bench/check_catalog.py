"""Live Leopard check. Downloads the public catalog in a disposable profile."""
import os
import shutil
import sys
import tempfile
import time

from run import CONTROL, Handler, Replay, report, run, sample


def check(home):
    def probe(pid, term, server, marker, turns, start, keys, plugins):
        lock = os.path.join(home, '.tmp', 'plugins.sync.lock')
        snapshot = os.path.join(home, '.tmp', 'plugins.sha')
        term.wait('shortcuts')
        term.drain(8)
        before = sample(pid)[2]
        term.drain(10)
        rss, _, cpu = sample(pid)
        report('idle_10s_cpu_ms=%d rss_kib=%d' % (round((cpu-before)*1000), rss))
        if os.path.exists(lock):
            raise RuntimeError('catalog sync started before /plugins')

        for attempt in (1, 2):
            term.plain = ''
            term.send('/plugins')
            term.wait('/plugins')
            term.drain(.5)
            term.plain = ''
            opened = time.time()
            term.send('\r')
            deadline = opened + (150 if attempt == 1 else 15)
            while 'All Plugins' not in CONTROL.sub('', term.plain):
                if time.time() >= deadline or not term.read(.2):
                    raise RuntimeError('catalog menu missing: %r' % CONTROL.sub('', term.plain)[-350:])
            if not os.path.isfile(lock) or not os.path.isfile(snapshot):
                raise RuntimeError('catalog did not sync: %r' % CONTROL.sub('', term.plain)[-350:])
            report('open=%d menu_ms=%d' % (attempt, (time.time()-opened)*1000))
            term.send('\x1b')
            term.drain(1)
    return probe


if __name__ == '__main__':
    os.umask(63)
    server = Replay(('127.0.0.1', 0), Handler)
    home = os.path.realpath(tempfile.mkdtemp(prefix='codex-catalog-', dir='/tmp'))
    try:
        run(os.path.abspath(sys.argv[1]), 0, home, server, '', True, check(home))
    finally:
        if hasattr(server, 'worker'):
            server.stop()
        shutil.rmtree(home)
