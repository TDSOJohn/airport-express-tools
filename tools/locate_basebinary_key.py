#!/usr/bin/env python3
"""Find a model's AES ".basebinary" key inside that model's own ACPd (offline).

Each ACPd holds its model's 16-byte raw key (the form decrypt_basebinary.py's table uses) as a
constant. On the five models checked it sits right before the Ethernet driver's name:

    106 A1254, 108 A1301 (Marvell)   key, "gec\\0APPLE BOOTLOADER INFO..."
    115 A1392 (Atheros)              key, "eth\\0hw.audio_pll_retries..."
    117 A1408 (Marvell)              key, "mgi\\0APPLE BOOTLOADER INFO..."
    120 A1521 (Broadcom)             key, "bcmeth\\0\\0kern.cltm.disabled..."

Usage:
    locate_basebinary_key.py ACPD                      # candidates by position, unconfirmed
    locate_basebinary_key.py ACPD MODEL.basebinary     # the key, confirmed by the image's Adler-32

ACPD is any of: /sbin/ACPd, an inflated bank image, or a raw flash bank dump (gzboot + gzip).
MODEL.basebinary is any version of Apple's image for the same model (docs/firmware.md). With
it, if no candidate fits, every 4-byte-aligned position in ACPD is tried (about 30 s).
Prints the key in hex on stdout, everything else on stderr. Exit 1 if no key was found, or if
there is no image to choose between several candidates.
"""
import os, re, struct, sys, zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # also under `python3 -I`
from decrypt_basebinary import AES, HDR, MAGIC, _decrypt, cipher_key, parse

# Ethernet driver names: seen (gec, eth, mgi, bcmeth), or likely on other Marvell units.
TOKEN = re.compile(rb"(?:bcmeth|eth|gec|mgi|mvgbe|mgeth|egiga|gfe)\0")


def _is_text(b):
    """NUL-padded ASCII, i.e. part of a string table and not a key."""
    return all(c == 0 or 32 <= c < 127 for c in b)


def candidates(data):
    """[(offset, key)] for each distinct 16 non-text bytes right before a driver name."""
    found = {}
    for m in TOKEN.finditer(data):
        off = m.start() - 16
        if off >= 0 and not _is_text(data[off:off + 16]):
            found.setdefault(data[off:off + 16], off)
    return [(off, key) for key, off in found.items()]


class Image:
    """The encrypted inner container of a .basebinary."""
    def __init__(self, data):
        inner = parse(data, "outer")
        self.header, self.payload = inner[:HDR.size], inner[HDR.size:-4]
        self.adler, = struct.unpack(">I", inner[-4:])
        magic, b0f, self.model, *_, flags, _unk = HDR.unpack(self.header)
        if magic != MAGIC or not flags & 2:
            raise SystemExit("the inner container is not an encrypted APPLE-FIRMWARE one")
        self.iv = MAGIC + bytes([b0f])

    def confirm(self, key):
        """True if the payload decrypted with this raw key matches the stored Adler-32."""
        plain = _decrypt(self.payload, cipher_key(key), self.iv)
        return zlib.adler32(self.header + plain) & 0xffffffff == self.adler

    def plausible(self, key, n=512):
        """Quick filter: the payload starts with loader code, which uses far fewer distinct
        byte values than the ~221 of 256 that 512 bytes from a wrong key do."""
        plain = AES.new(cipher_key(key), AES.MODE_CBC, self.iv).decrypt(self.payload[:n])
        return len(set(plain)) < 180


def scan(data, image):
    """(offset, key) from trying every aligned position in data, or None."""
    for off in range(0, len(data) - 15, 4):
        key = data[off:off + 16]
        if len(set(key)) >= 8 and not _is_text(key) and image.plausible(key) and image.confirm(key):
            return off, key
    return None


def load(path):
    """The file's bytes; a raw flash bank (gzip after a small loader) is inflated."""
    with open(path, "rb") as f:
        data = f.read()
    gz = data.find(b"\x1f\x8b\x08", 0, 0x10000)
    if gz >= 0 and data[:4] != b"\x7fELF":
        try:
            return zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(data[gz:])
        except zlib.error:
            pass
    return data


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    say = lambda *a: print(*a, file=sys.stderr)
    data = load(sys.argv[1])
    image = None
    if len(sys.argv) == 3:
        with open(sys.argv[2], "rb") as f:
            image = Image(f.read())
    found = candidates(data)
    for off, key in found:
        say(f"candidate at 0x{off:x}: {key.hex()}")
    if image is None:
        if len(found) != 1:
            raise SystemExit(f"{len(found)} candidates: pass the model's .basebinary to "
                             + ("tell them apart" if found else "search every position"))
        say("not confirmed: pass the model's .basebinary to check it")
        print(found[0][1].hex())
        return
    hit = next(((off, key) for off, key in found if image.confirm(key)), None)
    if hit is None:
        say("no candidate fits, trying every position")
        hit = scan(data, image)
    if hit is None:
        raise SystemExit(f"no key for model {image.model} in {sys.argv[1]}: wrong model's ACPd?")
    say(f"confirmed by Adler-32: model {image.model}, at 0x{hit[0]:x}")
    print(hit[1].hex())


if __name__ == "__main__":
    main()
