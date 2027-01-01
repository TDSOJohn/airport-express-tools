"""Offline tests for the Wi-Fi backups (wifi.py) and how the web UI lists them (ui.py).
Run: python3 -m unittest discover -s tests   (from the repository root)"""
import datetime
import os
import sys
import tempfile
import unittest
from unittest import mock

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
sys.path.insert(0, ROOT)
from airportctl import acp, ui, wifi  # noqa: E402


class FixedClock(datetime.datetime):
    @classmethod
    def now(cls, tz=None):
        return cls(2026, 1, 2, 3, 4, 5)


class DefaultDir(unittest.TestCase):
    def test_outside_the_checkout(self):
        with mock.patch.dict(os.environ):
            os.environ.pop('XDG_STATE_HOME', None)
            path = os.path.realpath(wifi._default_backup_dir())
        root = os.path.realpath(ROOT)
        self.assertFalse(path.startswith(root + os.sep), path)
        self.assertTrue(path.endswith(os.path.join('airportctl', 'backups')))


class Backups(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name
        for p in (mock.patch.object(wifi, 'BACKUP_DIR', self.dir),
                  mock.patch.object(wifi.datetime, 'datetime', FixedClock)):
            p.start()
            self.addCleanup(p.stop)

    def backup(self, raw, **kw):
        with mock.patch.object(acp, 'get_raw', return_value=raw):
            return wifi.backup('10.0.1.1', 'pw', **kw)

    def test_same_second_keeps_every_backup(self):
        paths = [self.backup(raw) for raw in (b'first', b'second', b'third')]
        self.assertEqual([os.path.basename(p) for p in paths],
                         ['WiFi-pre-write-20260102-030405.cfb',
                          'WiFi-pre-write-20260102-030405-2.cfb',
                          'WiFi-pre-write-20260102-030405-3.cfb'])
        for path, raw in zip(paths, (b'first', b'second', b'third')):
            with open(path, 'rb') as f:
                self.assertEqual(f.read(), raw)

    def test_notes_do_not_clash(self):
        self.assertEqual(os.path.basename(self.backup(b'x', note='manual')),
                         'WiFi-manual-20260102-030405.cfb')
        self.assertEqual(os.path.basename(self.backup(b'y')),
                         'WiFi-pre-write-20260102-030405.cfb')

    def test_ui_lists_same_second_backups_newest_first(self):
        paths = [self.backup(raw) for raw in (b'first', b'second', b'third')]
        t = 1767319445 * 10**9
        for i, path in enumerate(paths):        # 10 ms apart, within one second
            os.utime(path, ns=(t + i * 10**7, t + i * 10**7))
        newest_first = [os.path.basename(p) for p in reversed(paths)]
        for order in (newest_first, newest_first[::-1]):    # whatever order the directory gives
            with mock.patch.object(ui.os, 'listdir', return_value=order):
                self.assertEqual([b['file'] for b in ui.backups()], newest_first)
        self.assertEqual(ui._backup_file(newest_first[0]), paths[-1])


if __name__ == '__main__':
    unittest.main()
