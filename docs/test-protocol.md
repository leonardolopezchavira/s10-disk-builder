# Phase 0 test protocol (how we made `test-data/phase0/`)

**Purpose:** Make `.qd` images that have one known difference between them. Then a comparison of two images shows the bytes that contain that field.

## Rules
1. Start each save from a new copy of `Blank.qd`. Do not save two times to the same image.
2. Make only one change for each test.
3. Copy each image from the USB stick immediately after the save. Give the image the name of its test ID.
4. For each test, write down the data that the S-10 display shows.

## Source audio
We loaded bit-exact test sounds into the S-10 as sysex (`test-data/signals/*.syx`). The tool `tools/make_test_signals.py` makes these files. We used the "load .syx into the S-10" function of a web editor.

The WAV versions are for reference only. A WAV import in a browser resamples the sound, and this changes the sample values.

We sampled the 15 kHz test directly on the S-10. The sysex data does not contain the sample rate.

| Signal | What it shows |
|---|---|
| Ramp (all 12-bit codes from −2048 to 2047 in sequence) | Bit packing, byte order, signed format |
| Click (silence and one click at sample 1000) | The position of sample 0, the addresses |
| Sine C4 | Musical reference, loop tests |
| Slow ramps across AB and ABCD | Continuity across banks and disks |

## Test matrix

| ID | Content | Change | Result |
|---|---|---|---|
| T0 / T1 / T1b | Blank; empty bank saved; the same again | — | The S-10 writes nothing for an empty bank. These images are the same as `Blank.qd`, thus they are not in the repository. |
| T2 | Ramp, Bank A | Compared with the blank | Position and packing of the data |
| T3a / T3b | Synthesizer sine, sampled at 30 kHz and 15 kHz | Sample rate | Rate flag (`0x05` bit 0) |
| T4 | Click | Content only | Addresses |
| T5 | Sine C4, loop on | Content and loop | Reference for the parameter tests |
| T5a | T5 with a different loop end | One parameter | END |
| T5b | T5a with a different start | One parameter | ST |
| T5c | T5b with a different loop mode | One parameter | Loop flags |
| T5d | T5c with a different split structure and split point | One parameter | Structure nibble, split points |
| T5e | T5d with a different original key | One parameter | Recording key |
| T5f | T5e copied to Bank B | Bank only | Bank nibble, +0x8000 addresses |
| M1 | A to D = ramp, click, sine, empty, saved as a set | — | Set layout |
| M2 | M1 in the A/B/C/D split structure | Structure | Structure `A` |
| M2Retest | M2 with the split points E2, F#3 and G#4 | Split points | `0x1E–0x20` |
| M3 | Slow ramp in AB | — | Continuity across two disks |
| M4 | Slow ramp in ABCD | — | Continuity across four disks |
| M5 | The square (A) and the saw (B) from W3 in the A/B split structure, split G3 | Structure | Structure `7`, A/B split point in `0x1F` |

> **Note:** We made T5a to T5f in sequence. Each test started from the previous test. Each step changed only one thing.

## Writer tests (`test-data/writer/`), all correct on the S-10

| ID | Content | Result |
|---|---|---|
| W1 | Sawtooth C4, one-shot, name CLAUDE01 | The disk loads, the name shows, the sound is correct. |
| W2 | Saw attack, then triangle loop. Our loop length and end. Name CLAUDELP. | The attack plays one time. The loop plays without clicks. |
| W3 A–D | Square, saw, triangle and sine; roots C2 to C5; splits F#2, F#3 and F#4; looped | The disks load as a set. The zones, the pitch and the loops are correct. |

## Long-sample tests

| ID | Content | Result |
|---|---|---|
| W4a / W4b | AB: sine C4, one-shot, 2.18 s. **a** = S-10 tail layout ("AB QUIRK"). **b** = plain data ("AB PLAIN"). | 2026-11-30: W4a clicks at approximately 1.1 s. W4b is clean. Thus the plain layout is correct. The app writes the plain layout. |
| W5a / W5b | ABCD: sine C4, one-shot, 4.37 s, the same two layouts | 2026-11-30: W5a clicks at the A→B boundary. W5b plays without a gap across the four banks. This test shows that the upper-half address flag and the plain layout are correct. |
| W6 | ABCD: sine C4 with a 1.27 s loop across banks B and C ("LOOP ABCD"), loop type MANUAL (`4E`) | A click at approximately 1.1 s, then a clean loop. After the S-10 loaded the disk, a save from the S-10 had zeros in the last 4 samples of bank A. The S-10 moved these samples to the end of D. |
| W7 | W6 with the loop type AUTO (`8E`), ALP and AEN set to the same loop ("MANUALLP") | 2026-12-18: the loop plays without clicks. Thus MANUAL causes the click. The writer now always uses AUTO and sets ALP and AEN to its loop. (The disk name is older than the corrected names of the loop types.) One "I/O Error 2" occurred on disk D. It stopped after a restart of the S-10. It was a read error, not a data error. |
| W8 | W2 with the loop type AUTO (`8E`) ("MANUALLP1") | 2026-12-18: a short saw attack plays one time, then a clean triangle loop without clicks. This test shows that AUTO with ALP and AEN is correct for single-bank sounds. |
| W9 A–B | A 2-disk A/B set from the app: square C2 (A), saw C5 (B), split E3 ("TWOSPLIT") | 2026-12-18: correct. The square plays up to E3. The saw plays from F3 and up. The pitch is correct and the loops are clean. |
