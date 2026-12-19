#!/usr/bin/env python3
"""Regression tests for the S-10 disk format, against disks written by a real S-10.

Run:  python tests/test_format.py      (or: pytest tests/)
Copyright (C) 2026 Leonardo Lopez Chavira and contributors. GPL-3.0-or-later.
"""
import glob, os, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import rolandqd as q

P0 = os.path.join(HERE, '..', 'test-data', 'phase0')
WR = os.path.join(HERE, '..', 'test-data', 'writer')
N = 32768
idx = np.arange(N)

def test_all_crcs_valid():
    files = [f for f in glob.glob(os.path.join(P0, '*.qd')) + glob.glob(os.path.join(WR, '*.qd')) if not f.endswith('Blank.qd')]
    assert len(files) >= 30
    for f in files:
        assert all(q.read_disk(f)['crc_ok']), f

def test_ramp_bit_exact():
    v = q.read_disk(os.path.join(P0, 'T2.qd'))['samples']
    assert np.array_equal(v, (idx % 4096) - 2048)

def test_click_bit_exact():
    exp = np.zeros(N, int); exp[1000] = 2047; exp[1001] = -2048
    assert np.array_equal(q.read_disk(os.path.join(P0, 'T4.qd'))['samples'], exp)

def test_multibank_continuity():
    for tag, banks, step in [('M3', 'AB', 16), ('M4', 'ABCD', 32)]:
        exp = (np.arange(N * len(banks)) // step) % 4096 - 2048
        for i, b in enumerate(banks):
            v = q.read_disk(os.path.join(P0, f'{tag}_{b}.qd'))['samples']
            e = exp[i * N:(i + 1) * N]
            assert np.array_equal(v[:N - 4], e[:N - 4]), (tag, b)   # last 4 samples: S-10 tail quirk

def test_header_fields():
    d = q.read_disk(os.path.join(P0, 'T3b.qd')); assert d['rate'] == 15000
    d = q.read_disk(os.path.join(P0, 'T3a.qd')); assert d['rate'] == 30000
    d = q.read_disk(os.path.join(P0, 'T5e.qd')); assert d['root'] == 0x3B
    d = q.read_disk(os.path.join(P0, 'M2Retest_A.qd')); assert d['splits'] == [40, 54, 68] and d['structure'] == 10   # E2 / F#3 / G#4
    d = q.read_disk(os.path.join(P0, 'T5f.qd')); assert d['bank'] == 1 and d['ST'] & 0x8000

def test_writer_roundtrip_identical():
    src = os.path.join(P0, 'T2.qd')
    bl, _ = q.read_blocks(src)
    out = tempfile.mktemp(suffix='.qd')
    q.write_image(src, out, {1: bytes(bl[1][:q.BLK_LEN[1]]), 2: bytes(bl[2][:q.BLK_LEN[2]])})
    r, _ = q.read_blocks(out)
    assert bytes(r[1][:q.BLK_LEN[1]]) == bytes(bl[1][:q.BLK_LEN[1]])
    assert bytes(r[2][:q.BLK_LEN[2]]) == bytes(bl[2][:q.BLK_LEN[2]])
    os.remove(out)

def test_writer_new_content():
    src = os.path.join(P0, 'T2.qd'); bl, _ = q.read_blocks(src)
    saw = np.round(((idx * 261.6256 / 30000) % 1.0 * 2 - 1) * 0.8 * 2047).astype(int)
    out = tempfile.mktemp(suffix='.qd')
    q.write_image(src, out, {1: q.build_block2(bytes(bl[1][7:7 + 0x44]), 'CLAUDE01'), 2: q.build_block3(bytes(bl[2][7:0xAB]), saw)})
    d = q.read_disk(out)
    assert all(d['crc_ok']) and d['name'] == 'CLAUDE01 ' and np.array_equal(d['samples'], saw)
    # identical to the hardware-verified W1 disk
    assert open(out, 'rb').read() == open(os.path.join(WR, 'W1_CLAUDE01.qd'), 'rb').read()
    os.remove(out)

def test_global_addressing():
    # S-10-written: full ABCD set ends at 131071; split-set bank C starts at 65536, bank D at 98304
    assert q.read_disk(os.path.join(P0, 'M1_A.qd'))['END_global'] == 0x1FFFF
    assert q.read_disk(os.path.join(P0, 'M2_C.qd'))['ST_global'] == 0x10000
    assert q.read_disk(os.path.join(P0, 'M2Retest_D.qd'))['ST_global'] == 0x18000
    assert q.read_disk(os.path.join(P0, 'T5.qd'))['END_global'] == 0x7ED6

def test_long_sample_disks():
    for prefix, nb, end, quirk in [('W4a_ABQUIRK', 2, 65531, True), ('W4b_ABPLAIN', 2, 65531, False),
                                   ('W5a_ABCDQUIRK', 4, 131067, True), ('W5b_ABCDPLAIN', 4, 131067, False),
                                   ('W6_LOOPABCD', 4, 76713, False)]:
        ds = [q.read_disk(os.path.join(WR, f'{prefix}_{"ABCD"[b]}.qd')) for b in range(nb)]
        assert all(all(d['crc_ok']) for d in ds)
        assert [d['bank'] for d in ds] == list(range(nb)) and all(d['structure'] == (4 if nb == 2 else 6) for d in ds)
        assert all(d['END_global'] == end for d in ds)
        s = np.concatenate([d['samples'] for d in ds]).astype(int)
        if quirk: s[N - 4:N] = ds[-1]['samples'][N - 4:]   # undo the tail quirk (W4a/W5a only)
        assert np.abs(np.diff(s[:end - 40])).max() < 200, prefix   # continuous across bank boundaries

def test_ab_split_set():
    # S-10-written A/B split (M5, split G3 on the display) and the app-built W9 (split E3)
    a, b = q.read_disk(os.path.join(P0, 'M5_A.qd')), q.read_disk(os.path.join(P0, 'M5_B.qd'))
    assert (a['structure'], a['bank'], b['structure'], b['bank']) == (7, 0, 7, 1)
    assert a['splits'] == [24, 55, 103]                     # C1 / G3 / G7: the A/B split is the middle byte
    for x in 'AB':
        d = q.read_disk(os.path.join(WR, f'W9_TWOSPLIT_{x}.qd'))
        assert all(d['crc_ok']) and d['structure'] == 7 and d['splits'] == [24, 52, 103] and d['loop_mode'] == 2

def test_sysex_conversion_matches_s10_saves():
    # converting the test .syx files must reproduce the S-10's own saves of them (header 0x04-0xA3 exact;
    # audio exact except the S-10's 4-sample bank-A tail relocation on multi-bank saves)
    import s10syx as sx
    for syx, ref, n in [('S10_ramp_30k_bankA', 'T2', 1), ('S10_slowramp_AB', 'M3', 2), ('S10_slowramp_ABCD', 'M4', 4)]:
        snd = sx.parse(open(os.path.join(HERE, '..', 'test-data', 'signals', syx + '.syx'), 'rb').read())
        paths = sx.to_qd(snd, tempfile.mktemp())
        for k, p in enumerate(paths):
            a = q.read_disk(p); c = q.read_disk(os.path.join(P0, f'{ref}_{"ABCD"[k]}.qd' if n > 1 else f'{ref}.qd'))
            assert a['header'][4:] == c['header'][4:] and a['name'] == c['name'], (syx, k)
            assert np.array_equal(a['samples'][:N - 4], c['samples'][:N - 4])
            os.remove(p)

if __name__ == '__main__':
    tests = [v for k, v in sorted(globals().items()) if k.startswith('test_')]
    for t in tests:
        t(); print('ok  ', t.__name__)
    print(f'{len(tests)} tests passed')
