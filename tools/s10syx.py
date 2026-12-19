#!/usr/bin/env python3
"""s10syx.py: read Roland S-10 sysex sound files and convert them to .qd disk images.

Copyright (C) 2026 Leonardo Lopez Chavira and contributors. GPL-3.0-or-later.

Sysex layout (Roland DT1 0x12, or handshake DAT 0x42; model ID 0x10):
  wave data     aH 0x02-0x11 (bank = (aH-2)>>2), 2 bytes per sample: 0aaaaaaa 0bbbbb00 (12-bit two's complement)
  wave params   aH 0x01, aM < 0x08: one or more 73-byte voices, in message order:
                  name[9], structure, bank, then 31 bytes as (low nibble, high nibble) pairs = disk header 0x05-0x23
  performance   01 08 00: 20 bytes as nibble pairs = disk header 0x24-0x37
Each voice carries its own bank number, so voices are placed by that, not by address.

CLI:
  python s10syx.py info  FILE.syx [...]
  python s10syx.py toqd  FILE.syx OUTDIR       writes one .qd per bank of the structure
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rolandqd as q

N = 32768
STRUCT_BANKS = {0: [0], 1: [1], 2: [2], 3: [3], 4: [0, 1], 5: [2, 3], 6: [0, 1, 2, 3],
                7: [0, 1], 8: [2, 3], 9: [0, 1, 2, 3], 10: [0, 1, 2, 3]}
STRUCT_NAME = q.STRUCTURES

def messages(data):
    out, cur = [], None
    for b in data:
        if b == 0xF0: cur = [b]
        elif cur is not None:
            if b & 0x80 and b != 0xF7: cur = None; continue      # stray status byte: drop the broken message
            cur.append(b)
            if b == 0xF7: out.append(cur); cur = None
    return out

def smf_sysex(data):
    """Pull F0 ... F7 sysex out of a Standard MIDI File (.mid)."""
    out = bytearray(); i = 14
    while i + 8 <= len(data) and data[i:i + 4] == b'MTrk':
        ln = int.from_bytes(data[i + 4:i + 8], 'big'); p, end, status = i + 8, i + 8 + ln, 0
        def vlq(p):
            v = 0
            while True:
                b = data[p]; p += 1; v = (v << 7) | (b & 0x7F)
                if not b & 0x80: return v, p
        while p < end:
            _, p = vlq(p); b = data[p]
            if b in (0xF0, 0xF7):
                n, p2 = vlq(p + 1); body = data[p2:p2 + n]
                out += (b'\xF0' if b == 0xF0 else b'') + body; p = p2 + n
            elif b == 0xFF:
                n, p2 = vlq(p + 2); p = p2 + n
            else:
                if b & 0x80: status = b; p += 1
                p += 1 if (status & 0xF0) in (0xC0, 0xD0) else 2
        i = end
    return bytes(out)

def parse(data):
    if data[:4] == b'MThd': data = smf_sysex(data)
    wave = bytearray(N * 4 * 2); have = [False] * 4
    voices, perf = [], None
    for m in messages(data):
        if len(m) < 10 or m[1] != 0x41 or m[3] != 0x10 or m[4] not in (0x12, 0x42): continue
        aH, aM, aL, body = m[5], m[6], m[7], bytes(m[8:-2])
        if 0x02 <= aH <= 0x11:
            off = ((aH - 2) << 14) | (aM << 7) | aL
            wave[off:off + len(body)] = body; have[(aH - 2) >> 2] = True
        elif aH == 0x01 and aM == 0x08 and aL == 0x00:
            perf = body
        elif aH == 0x01 and aM < 0x08:
            for k in range(0, len(body) - 72, 73): voices.append(body[k:k + 73])
    w = np.frombuffer(bytes(wave), np.uint8).astype(np.int32).reshape(-1, 2)
    smp = ((w[:, 0] << 5) | (w[:, 1] >> 2)) & 0xFFF
    smp[smp >= 2048] -= 4096
    if not voices: raise ValueError("no wave parameter block (01 00 00) found")
    v0 = voices[0]
    return dict(name=bytes(v0[:9]).decode('latin1'), structure=v0[9], voices=voices, perf=perf,
                samples=smp, banks_present=have)

def voice_header_bytes(v):
    nib = v[11:73]
    return bytes((nib[i] & 0x0F) | ((nib[i + 1] & 0x0F) << 4) for i in range(0, 62, 2))

def to_qd(snd, out_prefix, template=None):
    """Write one .qd per bank of the sound's structure. Returns the list of paths."""
    template = template or os.path.join(os.path.dirname(__file__), '..', 'test-data', 'phase0', 'T5.qd')
    tb, _ = q.read_blocks(template)
    by_bank = {}
    for v in snd['voices']:
        by_bank.setdefault(v[10] & 3, v)
    banks = STRUCT_BANKS.get(snd['structure'], [0])
    paths = []
    for b in banks:
        v = by_bank.get(b) or snd['voices'][0]                  # joined structures share voice 1
        h = bytearray(tb[2][7:0xAB])
        h[4] = (b << 4) | (snd['structure'] & 0x0F)
        h[5:0x24] = voice_header_bytes(v)
        if snd['perf'] and len(snd['perf']) >= 40:
            h[0x24:0x38] = bytes((snd['perf'][i] & 0x0F) | ((snd['perf'][i + 1] & 0x0F) << 4) for i in range(0, 40, 2))
        name = bytes(v[:9]).decode('latin1')
        out = f"{out_prefix}_{'ABCD'[b]}.qd"
        q.write_image(template, out, {1: q.build_block2(bytes(tb[1][7:7 + 0x44]), name, keep_case=True),
                                      2: q.build_block3(bytes(h), snd['samples'][b * N:(b + 1) * N])})
        paths.append(out)
    return paths

def _info(path):
    s = parse(open(path, 'rb').read())
    banks = STRUCT_BANKS.get(s['structure'], [0])
    vs = [f"{'ABCD'[v[10] & 3]}:root {q.note_name(voice_header_bytes(v)[1])}" for v in s['voices']]
    print(f"{os.path.basename(path)}: \"{s['name']}\" | {STRUCT_NAME.get(s['structure'], s['structure'])} -> {len(banks)} disk(s) "
          f"| voices {', '.join(vs)} | audio banks {''.join('ABCD'[i] for i, h in enumerate(s['banks_present']) if h)}")

if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'info':
        for p in sys.argv[2:]: _info(p)
    elif len(sys.argv) == 4 and sys.argv[1] == 'toqd':
        s = parse(open(sys.argv[2], 'rb').read()); os.makedirs(sys.argv[3], exist_ok=True)
        base = os.path.join(sys.argv[3], os.path.splitext(os.path.basename(sys.argv[2]))[0])
        for p in to_qd(s, base): print('wrote', p)
    else:
        print(__doc__)
