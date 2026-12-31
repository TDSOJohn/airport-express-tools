"""Offline tests for how the SSH host key is filed (acp.host_key_alias, join.ssh, tools/essh.sh).
Run: python3 -m unittest discover -s tests   (from the repository root)"""
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from airportctl import acp, join  # noqa: E402

MAC_A, MAC_B = bytes.fromhex('0200000000aa'), bytes.fromhex('0200000000bb')


class Alias(unittest.TestCase):
    def test_from_wan_mac(self):
        with mock.patch.object(acp, 'get_raw', return_value=MAC_A) as get_raw:
            self.assertEqual(acp.host_key_alias('10.0.1.1', 'pw'), 'airport-0200000000aa')
        get_raw.assert_called_once_with('10.0.1.1', 'pw', 'waMA')

    def test_rejects_non_mac(self):
        for raw in (b'', bytes(6), b'\x02\x00'):
            with self.subTest(raw=raw), mock.patch.object(acp, 'get_raw', return_value=raw), \
                    self.assertRaises(RuntimeError):
                acp.host_key_alias('10.0.1.1', 'pw')


class JoinSsh(unittest.TestCase):
    def argv(self, **get_raw):
        done = subprocess.CompletedProcess([], 0, b'ok', b'')
        with mock.patch.object(acp, 'get_raw', **get_raw), \
                mock.patch.object(join.subprocess, 'run', return_value=done) as run:
            self.assertEqual(join.ssh('10.0.1.1', 'secret', 'true'), b'ok')
        return run.call_args[0][0]

    def test_same_address_different_units(self):
        a, b = self.argv(return_value=MAC_A), self.argv(return_value=MAC_B)
        self.assertIn('HostKeyAlias=airport-0200000000aa', a)
        self.assertIn('HostKeyAlias=airport-0200000000bb', b)
        self.assertIn('CheckHostIP=no', a)      # older ssh also checks the address otherwise
        self.assertEqual(a[-2:], ['root@10.0.1.1', 'true'])
        self.assertNotIn('secret', ' '.join(a))

    def test_no_acp_answer_files_by_address(self):
        for err in (OSError('timed out'), RuntimeError('getprop waMA failed')):
            with self.subTest(err=err):
                a = self.argv(side_effect=err)
                self.assertFalse([x for x in a if x.startswith('HostKeyAlias')])
                self.assertEqual(a[-2:], ['root@10.0.1.1', 'true'])


@unittest.skipIf(os.name == 'nt', 'essh.sh needs a POSIX shell')
class Essh(unittest.TestCase):
    """essh.sh with a stub `ssh` that prints its arguments, and `airportctl.acp` replaced by a
    stub package next to a copy of tools/."""
    def run_essh(self, alias_body):
        with tempfile.TemporaryDirectory() as tmp:
            for d in ('tools', 'airportctl', 'bin'):
                os.mkdir(os.path.join(tmp, d))
            with open(os.path.join(ROOT, 'tools', 'essh.sh')) as f:
                script = f.read()
            files = {'tools/essh.sh': script, 'airportctl/__init__.py': '',
                     'airportctl/acp.py': 'default_password = lambda: "pw"\n'
                                          'read_password = lambda p: p\n'
                                          f'def host_key_alias(host, pw):\n    {alias_body}\n',
                     'bin/ssh': '#!/bin/sh\nfor a in "$@"; do echo "arg:$a"; done\ncat\n'}
            for name, text in files.items():
                with open(os.path.join(tmp, name), 'w') as f:
                    f.write(text)
            os.chmod(os.path.join(tmp, 'bin', 'ssh'), 0o755)
            env = dict(os.environ, AIRPORT_HOST='10.0.1.9',
                       PATH=os.path.join(tmp, 'bin') + os.pathsep + os.environ['PATH'])
            r = subprocess.run(['sh', os.path.join(tmp, 'tools', 'essh.sh'), 'cat > /x'], env=env,
                               input='upload', capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def test_alias(self):
        r = self.run_essh('return "airport-0200000000aa"')
        args = r.stdout.splitlines()
        self.assertIn('arg:HostKeyAlias=airport-0200000000aa', args)
        self.assertEqual(args[-3:], ['arg:root@10.0.1.9', 'arg:cat > /x', 'upload'])  # stdin kept

    def test_no_acp_answer(self):
        r = self.run_essh('raise OSError("timed out")')
        self.assertNotIn('HostKeyAlias', r.stdout)
        self.assertIn('by address (timed out)', r.stderr)
        self.assertEqual(r.stdout.splitlines()[-1], 'upload')


if __name__ == '__main__':
    unittest.main()
