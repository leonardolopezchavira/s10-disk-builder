#!/usr/bin/env python3
"""Regenerate the S-10 template disks embedded in app/index.html (TEMPLATES_GZ_B64).

Each template is a disk written by a real S-10 (so it keeps the S-10's own track
timing and gaps) with its name set to TEMPLATE and its audio zeroed:
  single   <- test-data/phase0/T5.qd          (Bank A, looped, 30 kHz)
  A..D     <- test-data/phase0/M2Retest_*.qd  (A/B/C/D split set)
  AB_*     <- test-data/phase0/M3_*.qd        (AB long sample, 2 disks)
  ABCD_*   <- test-data/phase0/M4_*.qd        (ABCD long sample, 4 disks)
  S2_*     <- test-data/phase0/M5_*.qd        (A/B split set, 2 disks)

Usage: python tools/make_templates.py > templates.js
Copyright (C) 2026 Leonardo Lopez Chavira and contributors. GPL-3.0-or-later.
"""
import base64, gzip, os, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from rolandqd import read_blocks, build_block2, build_block3, write_image, crc16, BLK_LEN

ROOT = os.path.join(os.path.dirname(__file__), '..', 'test-data', 'phase0')
SOURCES = {'single': 'T5.qd', 'A': 'M2Retest_A.qd', 'B': 'M2Retest_B.qd', 'C': 'M2Retest_C.qd', 'D': 'M2Retest_D.qd',
           'AB_A': 'M3_A.qd', 'AB_B': 'M3_B.qd',
           'ABCD_A': 'M4_A.qd', 'ABCD_B': 'M4_B.qd', 'ABCD_C': 'M4_C.qd', 'ABCD_D': 'M4_D.qd',
           'S2_A': 'M5_A.qd', 'S2_B': 'M5_B.qd'}

out = {}
for key, fname in SOURCES.items():
    src = os.path.join(ROOT, fname)
    bl, _ = read_blocks(src)
    tmp = tempfile.mktemp(suffix='.qd')
    write_image(src, tmp, {1: build_block2(bytes(bl[1][7:7 + 0x44]), 'TEMPLATE'),
                           2: build_block3(bytes(bl[2][7:0xAB]), np.zeros(32768, int))})
    r, _ = read_blocks(tmp)
    assert all(crc16(b[7:BLK_LEN[i]]) == 0 for i, b in enumerate(r)), key
    out[key] = base64.b64encode(gzip.compress(open(tmp, 'rb').read(), 9)).decode()
    os.remove(tmp)

print('const TEMPLATES_GZ_B64 = {\n' + ',\n'.join(f'  {k}: "{v}"' for k, v in out.items()) + '\n};')
