"""Offline tests for tools/{decrypt,repack,locate}_basebinary*.py on synthetic images (no Apple
firmware). They need pycryptodome or pycryptodomex and are skipped without it.
Run: python3 -m unittest discover -s tests   (from the repository root)"""
import contextlib
import io
import os
import random
import struct
import sys
import tempfile
import unittest
import zlib
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
try:
    import decrypt_basebinary as decrypt
    import locate_basebinary_key as locate
    import repack_basebinary as repack
except ImportError as e:
    raise unittest.SkipTest(f'no AES module: {e}')

MODEL = 119                                     # a model without a key in the table
RNG = random.Random(119)
KEY = bytes(RNG.randrange(256) for _ in range(16))
LOADER = b'\x40\x80\x60\x00\x3c\x08\x83\x00' * 100
KERNEL = b'NetBSD kernel ' * 5000
GZ_HEADER = b'\x1f\x8b\x08\x08\0\0\0\0\x02\x03netbsd.test.bin\0'
DRIVER_NAMES = b'\0\0debug\0\0mvwgsi\0\0mvgec\0\0\0gec\0mvusb\0\0\0'      # as in the kernel


def header(flags):
    return decrypt.HDR.pack(decrypt.MAGIC, 1, MODEL, 0x07818000, 0, 0, 0, flags, 0)


def quiet(f, *args):
    with contextlib.redirect_stderr(io.StringIO()):
        return f(*args)


class Tools(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with mock.patch.dict(decrypt._BASEBINARY_KEYS, {MODEL: KEY.hex()}):
            cls.image = repack.join(header(0), header(2), LOADER, GZ_HEADER, KERNEL)

    def locate(self, acpd, image=None):
        """(stdout, SystemExit message or None) of the command."""
        with tempfile.TemporaryDirectory() as tmp:
            argv = ['locate_basebinary_key.py']
            for name, data in (('ACPd', acpd), ('image', image)):
                if data is not None:
                    argv.append(os.path.join(tmp, name))
                    with open(argv[-1], 'wb') as f:
                        f.write(data)
            out = io.StringIO()
            with mock.patch.object(sys, 'argv', argv), contextlib.redirect_stdout(out):
                try:
                    quiet(locate.main)
                except SystemExit as e:
                    return out.getvalue().strip(), str(e)
        return out.getvalue().strip(), None

    def test_unpack_and_roundtrip(self):
        with mock.patch.dict(decrypt._BASEBINARY_KEYS, {MODEL: KEY.hex()}):
            self.assertEqual(quiet(decrypt.unpack, self.image), KERNEL)
            self.assertEqual(repack.join(*quiet(repack.split, self.image)), self.image)

    def test_unknown_model_points_to_locate(self):
        with self.assertRaisesRegex(SystemExit, 'locate_basebinary_key.py'):
            quiet(decrypt.unpack, self.image)

    def test_locate(self):
        acpd = b'\x7fELF' + bytes(100) + KEY + b'gec\0APPLE BOOTLOADER INFO' + bytes(64)
        self.assertEqual(self.locate(acpd), (KEY.hex(), None))
        self.assertEqual(self.locate(acpd, self.image), (KEY.hex(), None))

    def test_locate_skips_driver_name_tables(self):
        acpd = b'\x7fELF' + DRIVER_NAMES + KEY + b'gec\0APPLE'
        self.assertEqual(self.locate(acpd), (KEY.hex(), None))

    def test_locate_driver_names(self):
        for name in (b'gec', b'eth', b'mgi', b'bcmeth'):       # the ones seen on real units
            with self.subTest(driver=name):
                acpd = b'\x7fELF' + bytes(100) + KEY + name + b'\0' + bytes(64)
                self.assertEqual(self.locate(acpd), (KEY.hex(), None))

    def test_locate_in_raw_bank(self):
        inflated = bytes(64) + KEY + b'eth\0hw.audio' + bytes(64)
        c = zlib.compressobj(9, zlib.DEFLATED, 16 + zlib.MAX_WBITS)
        self.assertEqual(self.locate(LOADER + c.compress(inflated) + c.flush() + b'\xff' * 32),
                         (KEY.hex(), None))

    def test_locate_scans_when_the_driver_is_unknown(self):
        other = bytes(RNG.randrange(256) for _ in range(16))
        acpd = b'\x7fELF' + other + b'eth\0' + bytes(200) + KEY + b'newdrv0\0'
        self.assertEqual(self.locate(acpd, self.image), (KEY.hex(), None))

    def test_locate_wrong_acpd(self):
        out, err = self.locate(b'\x7fELF' + bytes(RNG.randrange(256) for _ in range(4000)),
                               self.image)
        self.assertEqual(out, '')
        self.assertIn('no key for model 119', err)

    def test_locate_will_not_guess(self):
        other = bytes(RNG.randrange(256) for _ in range(16))
        out, err = self.locate(b'\x7fELF' + other + b'eth\0' + KEY + b'gec\0')
        self.assertEqual(out, '')
        self.assertIn('2 candidates', err)


class ReplaceByteOrder(unittest.TestCase):
    """replace_file on a minimal one-file UFS1, big-endian (n models) and little-endian (ac)."""
    BSIZE, FSIZE = 4096, 512

    def fs(self, e, content):
        """fs: superblock at 0x2000, inodes at fragment 32, root dir at 40, the file at 48."""
        img = bytearray(64 * self.FSIZE)
        sb = 0x2000
        for off, v in ((0x10, 32), (0x18, 0), (0x1c, -1), (0x30, self.BSIZE), (0x34, self.FSIZE),
                       (0x38, 8), (0x74, 1024), (0x78, 32), (0xb8, 32), (0xbc, 64)):
            struct.pack_into(e + 'i', img, sb + off, v)
        struct.pack_into(e + 'I', img, sb + 0x55c, 0x11954)

        def inode(ino, mode, size, frag, sectors):
            o = 32 * self.FSIZE + ino * 128
            struct.pack_into(e + 'Hh', img, o, mode, 1)
            struct.pack_into(e + 'Q', img, o + 8, size)
            struct.pack_into(e + 'i', img, o + 0x28, frag)
            struct.pack_into(e + 'i', img, o + 0x68, sectors)
        inode(2, 0o040755, 512, 40, 1)
        inode(3, 0o100644, len(content), 48, 2)
        d = 40 * self.FSIZE
        for name, ino, reclen in ((b'.', 2, 12), (b'..', 2, 12), (b'rc', 3, 488)):
            struct.pack_into(e + 'IHBB', img, d, ino, reclen, 8 if ino == 3 else 4, len(name))
            img[d + 8:d + 8 + len(name)] = name
            d += reclen
        img[48 * self.FSIZE:48 * self.FSIZE + len(content)] = content
        return bytes(img)

    def test_replace(self):
        for e in '><':
            with self.subTest(byte_order=e):
                img = self.fs(e, b'old contents')
                new = b'new and longer contents\n' * 30         # 720 bytes, 1024 allocated
                out = repack.replace_file(img, '/rc', new)
                fs = repack.UFS1(out)
                self.assertEqual((fs.e, fs.read_file(3)), (e, new))
                with self.assertRaises(SystemExit):
                    repack.replace_file(img, '/rc', b'x' * 1025)


if __name__ == '__main__':
    unittest.main()
