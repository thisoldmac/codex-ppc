"""Host-side tests for the shipped Bash launcher. Stub only Leopard and the PPC process."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class LauncherTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='Codex PPC ')
        self.addCleanup(temp.cleanup)
        self.prefix = Path(temp.name)
        self.launcher = self.prefix / 'bin/codex'
        self.launcher.parent.mkdir()
        source = (HERE / 'codex').read_text()
        self.assertIn('/usr/bin/sw_vers -productVersion', source)
        self.launcher.write_text(source.replace('/usr/bin/sw_vers -productVersion', 'echo 10.5.8'))
        self.launcher.chmod(0o755)
        root = self.prefix / 'libexec/codex-ppc'
        runtime = root / 'runtime/codex'
        runtime.parent.mkdir(parents=True)
        self.roots = root / 'roots.pem'
        self.roots.write_text('fixture')
        runtime.write_text("""#!/bin/bash
printf '%s\\0' "$PWD" "$SSL_CERT_FILE" "$OPENSSL_CONF" "$@"
""")
        runtime.chmod(0o755)

    def invoke(self, *args):
        out = subprocess.check_output([self.launcher, *args], cwd=self.prefix,
                                      env={'HOME': str(self.prefix), 'PATH': '/usr/bin:/bin'})
        cwd, roots, conf, *argv = out.decode().split(chr(0))[:-1]
        self.assertEqual(Path(cwd), self.prefix.resolve())
        self.assertEqual(Path(roots), self.roots.resolve())
        self.assertEqual(conf, '/dev/null')
        return argv

    def test_native_options(self):
        for args in [[], ['-C', 'my project'], ['resume', '--last'],
                     ['-s', 'read-only', '-a', 'on-request'],
                     ['--sandbox', 'workspace-write', '--ask-for-approval', 'on-request'],
                     ['exec', '-C', 'my project', '--', 'check * and $PATH'],
                     ['-c', 'approval_policy="on-request"', 'exec', 'check'],
                     ['--write']]:
            with self.subTest(args=args):
                self.assertEqual(self.invoke(*args),
                                 ['--no-daemon', '-c', 'check_for_update_on_startup=false', *args])

    def test_passthrough(self):
        for args in [['login', '--device-auth'], ['logout'], ['--help'], ['--version']]:
            self.assertEqual(self.invoke(*args), args)


if __name__ == '__main__':
    unittest.main()
