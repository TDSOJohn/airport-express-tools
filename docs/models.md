# Models

Measured data for each base station checked so far. Sources: **L** = read from the unit,
**F** = Apple's firmware image, **E** = public teardown ([conventions](README.md#conventions)).
Topic detail: [boot](boot.md), [firmware](firmware.md), [properties](properties.md),
[rpc-surface](rpc-surface.md), [dbug](dbug.md). All product IDs and codenames:
[README § Compatibility](../README.md#compatibility), generated from
[`airportctl/models.py`](../airportctl/models.py).

## Platform

| | A1392 Express (2012) | A1254 Time Capsule (2008) | A1301 Extreme (2009) | A1408 Extreme (2011) |
|---|---|---|---|---|
| `syAP` / `syAM` (L) | 115 / `AirPort10,115` | 106 / `TimeCapsule6,106` | 108 / `AirPort5,108` | 117 / `AirPort5,117` |
| Codename (F) | K31 | M52 | K10 | K10B |
| Firmware seen (L) | 7.8.1 (78100.3) | 7.8.1 (78100.3) | 7.6.9 (76900.11) | 7.8.1 (78100.3) |
| Newest from Apple | 7.8.1 | 7.8.1 | 7.8.1 | 7.8.1 |
| Kernel / `hw.machine_arch` (L) | NetBSD 4.0 evbmips / `mipseb` | NetBSD 4.0 evbarm / `armeb` | NetBSD 4.0 evbarm / `armeb` | NetBSD 4.0 evbarm / `arm` (**little-endian**) |
| SoC | Atheros AR9344, MIPS 74Kc (E; kernel says ar7240) | Marvell 88F5281 Orion rev 4 (L `chip`) | Marvell 88F5281 Orion rev 6 (L `chip`) | Marvell 88F6281 Kirkwood rev 3, ARM926E-S (L dmesg, `chip`) |
| RAM (L) | 64 MB | 128 MB | 64 MB | 128 MB |
| Ethernet (L) | `ag7240` | `gec0` (Marvell GbE) | `gec0` (Marvell GbE) | `mgi0` LAN, `mgi1` WAN (Marvell GbE); switch MV88E6350 |
| LAN port to LAN port, TCP (L) | | | | 927 Mbit/s one way, 907 + 923 both ways at once |
| Clock chip (L) | | ISL1208 | present, type not in the boot log | ISL1208; a time set with `date` is kept over a restart |
| Wi-Fi `card` (L) | Atheros, driver 4.0.27.6, mac 768.3 | Marvell, driver 0.8.7.0 | Atheros, driver 3.0.57, mac 128.2 | empty; Broadcom, driver 5.100.51.42 (F) |
| Radios | `ath0` 2.4 GHz AR9344, `ath1` 5 GHz AR9582 (E) | 1 × Marvell 88W8363 (E) | `ath0` **5 GHz**, `ath1` **2.4 GHz**; both PCI 0x0029, AR922x (L) | `bwl0` 2.4 GHz, `bwl1` 5 GHz; 802.11n, 3 streams (450 Mbit/s) (L) |
| `WiFi` blob radio 0 / 1 (L) | 2.4 / 5 GHz | one radio | **5 / 2.4 GHz** | 2.4 / 5 GHz |
| Other I/O | USB | USB 2.0, SATA 88SE6121 (L) | USB (disk sharing in `feat`) | USB (disk sharing in `feat`); SoC SATA controller, nothing attached (L) |

## Flash and boot

| | A1392 | A1254 | A1301 | A1408 |
|---|---|---|---|---|
| Flash (L) | 16 MB SPI NOR, W25Q128BV (E) | 16 MB CFI parallel NOR, 128 KB sectors | 16 MB NOR, 128 KB sectors | 16 MB SPI NOR, W25Q128 (JEDEC `ef4018`), 64 KB sectors |
| flash0 / flash1: banks A / B | 7 MB / 7 MB | 7 MB / 7 MB | 7 MB / 7 MB | 7 MB / 7 MB |
| flash2: `/mnt/Flash` (translated) | 1.25 MB | 1.375 MB | 1.375 MB | 1.25 MB |
| flash3: nvram | 256 KB | 128 KB | 128 KB | 256 KB |
| flash4: bootloader | 512 KB | 512 KB | 512 KB | 512 KB |
| nvram keys (L) | `apple-minver`, `apple-sn`, `ethaddr`, `apple-sku`, `radio-cal-ath0/1` | `apple-sn`, `ethaddr`, `apple-sku` | `apple-sn`, `ethaddr` | `apple-minver`, `apple-sn`, `ethaddr`, `apple-sku` |
| Bootloader `syBL` (L) | Apple CFE (bcm 1.4.2, ath 2012-1-15, apple a4), Apr 2012 | apple microboot 3.0.0b1, Mar 2008 | apple microboot 3.0.0b1, Dec 2008 | Apple EFI 1.0.0 (r2401), Nov 2011 |
| Bank as stored (L) | gzboot (MIPS stub + gzip): the decrypted payload, so ACPd decrypts at update | gzboot (ARM stub + gzip): the decrypted payload, so ACPd decrypts at update | same as A1254 | same as A1254 |
| Bank B as found (L) | 7.6.2 (76200.16) | factory, Mar 2008 | factory, NetBSD 4.0_BETA2, Dec 2008 | factory, 7.6 (76000.14), Nov 2011 |
| Anti-rollback `minS` (L) | 76200.16 (from `apple-minver`) | none | none | 76000.14 (from `apple-minver`) |
| Signature check at boot | none: Adler-32/CRC only | none found | none found (no rsa/sha strings; 97 % erased) | none found: Adler-32; no rsa/sha strings or SHA constants in the unpacked EFI image |
| Root (L) | md0 RAM disk, ~11.5 MB | md0, 15.5 MB | md0, 9.9 MB, 93 % full | md0, 9.9 MB, 95 % full |

## ACP and access

| | A1392 | A1254 | A1301 | A1408 |
|---|---|---|---|---|
| Readable properties, of 520 (L) | 147 | 190 | 132 | 140 |
| `feat` entries (L) | 89 | 90 | 92 | 92 |
| RPCs registered, as an AP (L) | 107 | not counted | 108 | 110 |
| SSH with `dbug` bit 0x200 clear + reboot (L) | `SSH-1.99 OpenSSH_4.4`, root = admin password | same | same; first banner after ~3–4 min (host-key generation) | same; first banner 87 s after the reboot |
| SSH off with `dbug` 0x3200 + reboot (L) | | | | TCP 22 and 5001 refused |
| TCP ports open on the LAN, SSH off (L) | 53, 5009, 7000, 10000 | | | 53, 5009, 10000 (25 ports tried) |
| After a factory reset (L) | | | NAT router at 10.0.1.1, open Wi-Fi `Apple Network xxxxxx`, password `public`; old `ACPData.bin.1-3` stay on `/mnt/Flash` | same as A1301, but `/mnt/Flash` keeps only the new `ACPData.bin` |

Differences between models (L):

| | Only on | Missing on |
|---|---|---|
| Properties | A1392: `au*` (AirPlay), `CLTM`, `TMEn`, `laIS`, `sPLL`. A1392 + A1408: `laMA`, `6CPa`, `6CPl`, `minS`. A1254 + A1301 + A1408: `MaSt`, `diSD`, `usbF` | A1301 (7.6.9): `sySI`, `6!at` |
| `feat` | A1301 vs A1392: `gigE` `DisB` `DisF` `MSto` `RTCp` `RaRo` `diSD`. A1254 vs A1301: `ArcI` `EraI` `IntD` `TimM`. A1408 vs A1301: `i6NR` | A1301 vs A1392: `AP20` `aTns` `i6NR` `pSTA`. A1254 vs A1301: `GNAs` `GstN` `IGCR` `RaRo` `iEAP` `sbDB`. A1408 vs A1301: `RaRo` |
| RPCs | A1301 + A1408: `acpd.controlFileServers`, `acpd.processDiskChanges`, 14 × `diskd.*` | A1254 (F), A1301, A1408: `wifi.proxy.sta.discovery`, `wifi.proxy.sta.idle`, `wifi.proxysta.status`. A1301: `dhcp6.client.lease.address-delete`, `dhcp6.client.lease.prefix-delegation` |

## airportctl on each model

| Command | A1392 / 7.8.1 | A1254 / 7.8.1 | A1301 / 7.6.9 | A1408 / 7.8.1 |
|---|---|---|---|---|
| `info`, `wifi show`, `mode show` | ✓ | not run (ACP reads ✓) | ✓ (the `WiFi` blob re-encodes byte-identically) | ✓ (the `WiFi` blob re-encodes byte-identically) |
| `rpc` (read-only ones) | ✓ | not run | ✓ with `--force` | ✓ with `--force` |
| `admin-password` | ✓ | ACP write ✓ | ✓ with `--untested` | ✓ with `--untested` |
| `wifi backup`, `wifi ssid`, `wifi secure wpa2` | ✓ | untested | untested | ✓ with `--untested`, both radios: kept after a restart, a client joined on 5 GHz |
| Other writes | ✓ | untested | untested | untested |
| `join` | ✓ | ✗: Marvell Wi-Fi | ✗: needs an armeb build, and the radio on `ath1` | ✗: Broadcom Wi-Fi, and needs an `arm` build |

## Firmware images

Apple's catalog: `http://apsu.apple.com/version.xml`. Unpack with
[`tools/decrypt_basebinary.py`](../tools/decrypt_basebinary.py) + [`tools/ufs1.py`](../tools/ufs1.py)
([firmware.md](firmware.md)).

| `syAP` | Newest | AES key | Offline unpack == live unit |
|---|---|---|---|
| 106 | 7.8.1 | known (TimeCapsuleSMB) | bank A, byte-identical |
| 107 | 7.8.1 | public (airpyrt-tools) | |
| 108 | 7.8.1 | public (airpyrt-tools) | 7.6.9: bank A and ACPd, byte-identical |
| 115 | 7.8.1 | public (airpyrt-tools) | 7.8.1: ACPd, byte-identical |
| 117 | 7.8.1 | known (read from an A1408) | 7.8.1: ACPd, byte-identical |
| 120 | 7.9.1 | public (airpyrt-tools) | 7.9.1: unpacked (little-endian UFS1); no unit to compare |
| 104, 105, 109, 113, 114, 116 | 7.8.1 | not public | |
| 119 | 7.9.1 | not public | |

Each model's ACPd holds its own AES key as raw bytes (checked on 106, 108, 115, 117, 120), so a unit with
SSH gives up its model's key ([`tools/locate_basebinary_key.py`](../tools/locate_basebinary_key.py)). 7.8.1 (n models) is NetBSD 4.0:
big-endian on 106, 108 and 115, little-endian ARM on 117. 7.9.1 (ac models) is NetBSD 6.0, little-endian ARM.
