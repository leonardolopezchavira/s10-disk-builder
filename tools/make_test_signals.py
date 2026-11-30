#!/usr/bin/env python3
"""Generate the Phase 0 test signals in test-data/signals/.

WAVs (16-bit, values exactly on the 12-bit grid, 32,768 samples = one bank):
  S10_ramp_{30k,15k}.wav     every 12-bit code -2048..2047 in order, repeated
  S10_click_{30k,15k}.wav    silence + one full-scale click at sample 1000
  S10_sine_C4_{30k,15k}.wav  261.63 Hz sine at 90 %
Sysex (Roland DT1, model 0x10; load with a .syx sender that enters dump mode first):
  S10_{ramp,click,sine_C4}_30k_bankA.syx   the same sounds, bit-exact, into Bank A
  S10_slowramp_{AB,ABCD}.syx               one slow ramp across AB / ABCD structures

The wave/performance parameter templates are the defaults used by the S-10 web
editor's WAV import path. Copyright (C) 2026 Leonardo Lopez Chavira and contributors. GPL-3.0-or-later.
"""
import os, wave
import numpy as np

OUT = os.path.join(os.path.dirname(__file__), '..', 'test-data', 'signals')
TPL_W = [0x42,0x41,0x20,0x4a,0x55,0x4e,0x4f,0x20,0x36,0x00,0x00,0x0e,0x04,0x0c,0x03,0x00,0x00,0x00,0x00,0x04,0x0a,0x0e,0x00,0x0b,0x04,0x0e,0x07,0x06,0x0d,0x0e,0x00,0x0b,0x04,0x0e,0x07,0x06,0x0d,0x01,0x04,0x00,0x01,0x00,0x00,0x00,0x00,0x00,0x00,0x0f,0x0f,0x0f,0x0f,0x0f,0x0f,0x0b,0x09,0x0f,0x0f,0x0f,0x0f,0x0f,0x0f,0x0f,0x02,0x0b,0x03,0x07,0x04,0x0f,0x0f,0x0f,0x0f,0x00,0x00]
TPL_P = [0x07,0x01,0x07,0x01,0x07,0x01,0x07,0x01,0x07,0x01,0x0e,0x0a,0x00,0x09,0x01,0x00,0x0a,0x00,0x0e,0x06,0x0e,0x06,0x02,0x01,0x0e,0x02,0x0d,0x02,0x06,0x09,0x0c,0x00,0x04,0x00,0x00,0x04,0x00,0x05,0x04,0x00]
BANK_BASE = {'A': 0x02 << 14, 'B': 0x06 << 14, 'C': 0x0A << 14, 'D': 0x0E << 14}
N = 32768

def write_wav(name, codes, sr):
    with wave.open(os.path.join(OUT, name), 'wb') as f:
        f.setnchannels(1); f.setsampwidth(2); f.setframerate(sr)
        f.writeframes((np.asarray(codes) * 16).astype('<i2').tobytes())

def dt1(addr, data):
    body = list(addr) + list(data)
    return bytes([0xF0, 0x41, 0x00, 0x10, 0x12] + body + [(128 - sum(body) % 128) % 128, 0xF7])

def build_syx(codes, banks, structure, name):
    out = bytearray()
    for bi, bk in enumerate(banks):
        b = bytearray()
        for v in codes[bi * N:(bi + 1) * N]:
            v = int(v) & 0xFFF; b += bytes([(v >> 5) & 0x7F, (v << 2) & 0x7C])     # 0aaaaaaa 0bbbbb00
        for off in range(0, len(b), 240):
            a = BANK_BASE[bk] + off
            out += dt1([(a >> 14) & 0x7F, (a >> 7) & 0x7F, a & 0x7F], b[off:off + 240])
    w = TPL_W[:]; w[9] = structure; w[10] = 0; w[12] = 0
    for i, c in enumerate(name.ljust(9)[:9]): w[i] = ord(c) & 0x7F
    return bytes(out + dt1([1, 0, 0], w) + dt1([1, 8, 0], TPL_P))

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    i = np.arange(N)
    ramp = (i % 4096) - 2048
    click = np.zeros(N, int); click[1000] = 2047; click[1001] = -2048
    for sr in (30000, 15000):
        k = sr // 1000
        write_wav(f"S10_ramp_{k}k.wav", ramp, sr)
        write_wav(f"S10_click_{k}k.wav", click, sr)
        write_wav(f"S10_sine_C4_{k}k.wav", np.clip(np.round(0.9 * 2047 * np.sin(2 * np.pi * 261.6256 * i / sr)), -2048, 2047), sr)
    sine = np.round(0.9 * 2047 * np.sin(2 * np.pi * 261.6256 * i / 30000)).astype(int)
    for nm, c, label in [("ramp", ramp, "RAMP"), ("click", click, "CLICK"), ("sine_C4", sine, "SINE C4")]:
        open(os.path.join(OUT, f"S10_{nm}_30k_bankA.syx"), 'wb').write(build_syx(c, ['A'], 0, label))
    for tag, banks, st, step in [('AB', ['A', 'B'], 4, 16), ('ABCD', ['A', 'B', 'C', 'D'], 6, 32)]:
        codes = (np.arange(N * len(banks)) // step) % 4096 - 2048
        open(os.path.join(OUT, f"S10_slowramp_{tag}.syx"), 'wb').write(build_syx(codes, banks, st, 'RAMP ' + tag))
    print("signals written to", os.path.abspath(OUT))
