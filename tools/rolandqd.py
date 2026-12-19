#!/usr/bin/env python3
"""rolandqd.py: read and write Roland S-10 Quick Disk images (.qd, FlashFloppy/HxC container).

Copyright (C) 2026 Leonardo Lopez Chavira and contributors.
Licensed under the GNU General Public License v3.0 or later (see LICENSE).

The container/MFM layer follows the HxC QuickDisk Toolkit (qd_roland.c,
(C) Jean-Francois DEL NERO, GPL v2 or later), reimplemented here in Python.
The S-10 block layout, sample packing and parameter map were reverse-engineered
from test disks saved by a real S-10 (see docs/format-spec.md).

CLI:
    python rolandqd.py info  DISK.qd [...]       show name, bank, structure, rate, root, loop, splits
    python rolandqd.py wav   DISK.qd OUT.wav     extract the bank's 32,768 samples as 16-bit WAV
"""
import struct, sys, wave
import numpy as np

REV = np.array([int(f"{i:08b}"[::-1], 2) for i in range(256)], np.uint8)
SYNC = bytes([0x94, 0x4A] * 7 + [0x44, 0x91])     # sync pattern as it appears in the bit-reversed cell stream
BLK_LEN = [7 + 4, 7 + 0x46, 7 + 0xC0A6]           # decoded bytes per block, incl. 7 sync bytes, A5 ... CRC
NSAMP = 32768
DATA_OFF = 0xAB                                   # sample data offset in decoded block 3 (= A5 + 0xA4)
STRUCTURES = {0: "A", 1: "B", 2: "C", 3: "D", 4: "AB", 5: "CD", 6: "ABCD",
              7: "A/B", 8: "C/D", 9: "AB/CD", 10: "A/B/C/D"}
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
note_name = lambda n: f"{NOTE[n % 12]}{n // 12 - 1}"


# ---------------------------------------------------------------- container / MFM
def load_track(path):
    d = open(path, 'rb').read()
    off, ln, ws, we = struct.unpack('<4I', d[0x200:0x210])
    trk = REV[np.frombuffer(d[off:off + ln], np.uint8)]          # bit-invert each byte
    return np.unpackbits(trk), (off, ln, ws, we)

def find_syncs(cells):
    key = np.unpackbits(np.frombuffer(SYNC, np.uint8)).tobytes()
    s, out, i = cells.tobytes(), [], 0
    while True:
        j = s.find(key, i)
        if j < 0:
            return out
        out.append(j); i = j + 32 * 8

def mfm_decode(cells, start, nbytes):
    c = cells[start:start + nbytes * 16].reshape(-1, 2)
    bits = ((c[:, 0] == 0) & (c[:, 1] == 1)).astype(np.uint8)
    return REV[np.packbits(bits)]                                 # back to LSB-first byte values

def mfm_encode(data, prev_bit):
    bits = np.unpackbits(REV[np.frombuffer(bytes(data), np.uint8)])   # LSB-first data bits
    cells = np.zeros(len(bits) * 2, np.uint8)
    prev = prev_bit
    for i, b in enumerate(bits):
        if b: cells[2 * i + 1] = 1
        elif not prev: cells[2 * i] = 1
        prev = b
    return cells

def crc16(buf):
    """CRC-16, poly 0x8005, init 0, over bit-reversed bytes. 0 over payload+CRC == valid."""
    crc = 0
    for b in REV[np.frombuffer(bytes(buf), np.uint8)]:
        crc ^= int(b) << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x8005) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc

def crc_bytes(payload):
    c = crc16(payload)
    return bytes([int(REV[c >> 8]), int(REV[c & 0xFF])])


# ---------------------------------------------------------------- S-10 blocks
def read_blocks(path):
    cells, _ = load_track(path)
    syncs = find_syncs(cells)
    return [mfm_decode(cells, s, BLK_LEN[i]) for i, s in enumerate(syncs[:3])], syncs

def unpack_samples(t):
    t = np.asarray(t[:NSAMP * 3 // 2], np.int32).reshape(-1, 3)
    a = (t[:, 0] << 4) | (t[:, 1] >> 4)            # [A hi8] [A lo4 | B lo4] [B hi8]
    b = (t[:, 2] << 4) | (t[:, 1] & 15)
    v = np.stack([a, b], 1).reshape(-1)
    v[v >= 2048] -= 4096
    return v

def pack_samples(samples):
    v = np.asarray(samples, np.int32) & 0xFFF
    a, b = v[0::2], v[1::2]
    return np.stack([a >> 4, ((a & 15) << 4) | (b & 15), b >> 4], 1).astype(np.uint8).reshape(-1).tobytes()

def wave_from_block3(d):
    return unpack_samples(d[DATA_OFF:DATA_OFF + NSAMP * 3 // 2])

def read_disk(path):
    bl, _ = read_blocks(path)
    if len(bl) < 3:
        raise ValueError("no S-10 blocks found")
    crc_ok = [crc16(b[7:BLK_LEN[i]]) == 0 for i, b in enumerate(bl)]
    h = bytes(bl[2][7:7 + 0xA4])
    w16 = lambda o: (h[o] << 8) | h[o + 1]
    return dict(crc_ok=crc_ok, name=bytes(bl[1][12:21]).decode('latin1'), header=h, block2=bytes(bl[1][7:7 + 0x44]),
                bank=h[4] >> 4, structure=h[4] & 15, rate=15000 if h[5] & 1 else 30000, loop_mode=h[5] >> 6,
                root=h[6], ST=w16(8), LP=w16(10), END=w16(12), ALP=w16(14), AEN=w16(16),
                splits=list(h[0x1E:0x21]), samples=wave_from_block3(bl[2]),
                # global word addresses: 0x12 bit7 = ST in upper half (C/D), bit1 = END in upper half
                ST_global=(0x10000 if h[0x12] & 0x80 else 0) + w16(8), END_global=(0x10000 if h[0x12] & 0x02 else 0) + w16(12))

def build_block2(block2_payload, name, keep_case=False):
    p = bytearray(block2_payload)                  # 0x44 bytes from A5, without CRC
    p[5:14] = (name if keep_case else name.upper()).ljust(9)[:9].encode('latin1')
    p = bytes(p)
    return bytes([0x16] * 7) + p + crc_bytes(p)

def build_block3(header, samples):
    payload = bytes(header) + pack_samples(samples)  # header: 0xA4 bytes from A5
    return bytes([0x16] * 7) + payload + crc_bytes(payload)

def write_image(template_path, out_path, new_blocks):
    """Replace decoded blocks {index: bytes incl. syncs..CRC} in place, keeping the template's track timing."""
    d = bytearray(open(template_path, 'rb').read())
    off, ln, ws, we = struct.unpack('<4I', d[0x200:0x210])
    cells, _ = load_track(template_path)
    cells = cells.copy()
    syncs = find_syncs(cells)
    for bi, data in new_blocks.items():
        s = syncs[bi]
        enc = mfm_encode(data, cells[s - 1])
        cells[s:s + len(enc)] = enc
        e = s + len(enc)
        cells[e] = 1 if (cells[e + 1] == 0 and enc[-1] == 0) else 0   # fix clock of the following cell pair
    d[off:off + ln] = REV[np.packbits(cells)][:ln].tobytes()
    open(out_path, 'wb').write(d)


# ---------------------------------------------------------------- CLI
def _info(path):
    try:
        d = read_disk(path)
    except Exception as e:
        print(f"{path}: {e}"); return
    loop = ["one-shot", "manual loop", "auto loop", "mode 3"][d['loop_mode']]
    print(f"{path}: CRC {'ok' if all(d['crc_ok']) else 'BAD ' + str(d['crc_ok'])} | \"{d['name']}\" | bank {'ABCD'[d['bank']] if d['bank'] < 4 else d['bank']} | "
          f"{STRUCTURES.get(d['structure'], d['structure'])} | {d['rate'] // 1000} kHz | root {note_name(d['root'])} | {loop} | "
          f"ST {d['ST_global']} LP {d['LP']} END {d['END_global']} | splits {'/'.join(map(note_name, d['splits']))}")

def _wav(path, out):
    d = read_disk(path)
    with wave.open(out, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(d['rate'])
        w.writeframes((d['samples'].astype('<i2') * 16).tobytes())
    print(f"wrote {out} ({d['rate']} Hz)")

if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'info':
        for p in sys.argv[2:]: _info(p)
    elif len(sys.argv) == 4 and sys.argv[1] == 'wav':
        _wav(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
