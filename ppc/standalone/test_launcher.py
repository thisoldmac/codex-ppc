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
        self.source = (HERE / 'codex').read_text()
        self.assertIn('/usr/bin/sw_vers -productVersion', self.source)
        self.version('10.5.8')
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

    def version(self, version):
        self.launcher.write_text(self.source.replace('/usr/bin/sw_vers -productVersion', 'echo ' + version))

    def test_leopard_versions(self):
        for version in ('10.5', '10.5.0', '10.5.7', '10.5.8', '10.5.9', '10.5.10'):
            with self.subTest(version=version):
                self.version(version)
                self.assertEqual(self.invoke('--version'), ['--version'])
        for version in ('10.4.11', '10.6.0', '10.50', '10.5.bad', '10.5.9x', ''):
            with self.subTest(version=version):
                self.version(version)
                result = subprocess.run([self.launcher, '--version'], capture_output=True)
                self.assertEqual(result.returncode, 1)
                self.assertIn(b'requires Mac OS X 10.5', result.stderr)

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
