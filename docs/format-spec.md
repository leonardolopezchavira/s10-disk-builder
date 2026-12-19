# Roland S-10 `.qd` disk format specification (v1.0)

We found this format in Phase 0 (November 2026). We used disks that a real Roland S-10 saved to a Gotek Quick Disk emulator (`test-data/phase0/`). We wrote our own disks and tested them on the S-10 (`test-data/writer/`). We also compared the results with the S-10 Owner's Manual.

The reader and writer in `tools/rolandqd.py` and the web app in `app/index.html` use this specification. The container and MFM layer follow the HxC QuickDisk Toolkit (`qd_roland.c`, GPL v2 or later).

**Status:** We can read and write all the data that is necessary for single-bank disks, split sets and long samples. We tested this data on the S-10.
- **Read:** The audio decodes bit-exact (ramp, click, sine and multi-bank slow ramps). All block CRCs are correct on all images that the S-10 wrote.
- **Write, tested on the S-10:**
  - `W1_CLAUDE01.qd`: a one-shot sawtooth at C4. The disk loads, the name shows and the sound is correct.
  - `W2_CLAUDELP.qd`: our own loop length and end point. The saw attack plays one time. Then the triangle loop plays without clicks.
  - `W3_CLAUDEMS_A–D.qd`: a 4-disk A/B/C/D split multisample. It has a square, a saw, a triangle and a sine, all looped. The roots are C2 to C5. The split points are F#2, F#3 and F#4. The four disks load as one set. The pitch, the zone changes and the loops are correct.

## 1. Container (FlashFloppy / HxC `.qd`)
- `0x000`: header `00 00 00 'Q' 'D'`.
- `0x200`: track descriptor, 4 × little-endian uint32: offset (`0x400`), length, window start, window end.
- The track contains raw MFM cells, approximately 203,000 cells per second.
- The cells are **LSB-first**. Reverse the bit order of each byte before you decode it.
- MFM decode: the cell pair (0,1) is 1. All other pairs are 0. Then reverse the bit order of each decoded byte.
- A blank track that has no data is all `0x11` in the file.
- **Each disk image contains one bank.** The S-10 does not write a disk for an empty bank.

## 2. Blocks on the track
Each block has this sequence: preamble → sync `16` ×7 → `A5` → type byte → length → payload → CRC-16.
- Sync pattern to search for (in the bit-reversed cell stream): `94 4A` ×7, then `44 91`.
- CRC: polynomial `0x8005`, initial value 0. Calculate it on the bit-reversed bytes from `A5` to the end of the payload. Add `REV(crc>>8), REV(crc&0xFF)` after the payload. A CRC calculation on the payload and the CRC gives 0.
- In this document, all offsets start at the `A5` byte (offset 0).

| Block | Type | Length field | Contents |
|---|---|---|---|
| 1 | `02` | none | Disk marker (`A5 02` + CRC `FA 91`). This block is the same on all disks. |
| 2 | `00` | `40 00` (0x40, LE) | Name block |
| 3 | `05` | `A0 C0` (0xC0A0, LE) | Wave parameters (0xA4 bytes, `A5` included) and sample data |

## 3. Block 2: name block
- `0x05–0x0D`: the name, 9 ASCII characters. `0x0E` is the terminator `0D`. Spaces follow it. (Tested on the S-10.)
- A sample that you record on the S-10 without a name has the name `_` (0x5F) ×9.
- `0x1E`: ASCII `"Roland S10"`.
- In a multi-disk set, all disks have the same name.

## 4. Block 3: wave parameter header (offsets from `A5`)

The manual uses these parameter names: Start Point (ST), End Point (END), Loop Length (LP), and the auto-loop values ALP and AEN. The addresses are 0 to 32,767 for one bank, 0 to 65,535 for two banks and 0 to 131,071 for four banks.

| Offset | Meaning | Values seen | Status |
|---|---|---|---|
| `0x04` | High nibble: **bank / disk index** (0 = A … 3 = D). Low nibble: **structure**. | `0–3` single A to D; `4` AB; `6` ABCD; `7` A/B split; `A` A/B/C/D split. Probably also 5 CD, 8 C/D, 9 AB/CD. | Tested: 0, 1, 4, 6, 7, A. Not tested: 5, 8, 9. |
| `0x05` | Flags. **Bit 0: 15 kHz.** Bit 1: vibrato. Bit 2: key follow. Bit 3: pitch bend. **Bits 4–5: scan** (FWD, ALT, BWD). **Bits 6–7: loop type**: `00` one-shot; `01` (`4E`) **MANUAL**, uses LP and END; `10` (`8E`) **AUTO**, uses ALP and AEN. | `0E`, `4E`, `8E` | Tested. The names come from the S-10 MIDI implementation. Earlier versions of this document had MANUAL and AUTO in the wrong sequence. Refer to the note below the table. |
| `0x06` | **Recording key** (MIDI note; `3C` = C4) | `24`, `30`, `3C`, `48` (W3) | Tested |
| `0x08–0x09` | **ST**, start point (word address) | `0000`; `8000` for banks B and D | Tested |
| `0x0A–0x0B` | **LP**, loop length (samples) | | Tested (W2, W3) |
| `0x0C–0x0D` | **END**, end point (word address). Loop = [END − LP, END]. | | Tested (W2, W3) |
| `0x0E–0x0F` | **ALP**, auto-loop length | The writer sets ALP = its loop length | Tested (W7, W8) |
| `0x10–0x11` | **AEN**, auto-loop end | The writer sets AEN = its loop end | Tested (W7, W8) |
| `0x12` | **Address half flags.** High nibble: ST half (`4` = lower, A/B; `8` = upper, C/D). Low nibble: END half (`1` = lower; `2` = upper). | `41` A/B banks; `82` C/D banks; `42` full ABCD (ST lower, END upper) | Tested (W5b plays all 4 banks) |
| `0x13` | High nibble: AEN half (`1` = lower; `2` = upper) | `10`, `20` | Probable |
| `0x14` / `0x15` | Bank tune / loop tune (signed, ±50) | | From the S-10 MIDI implementation |
| `0x16` | Envelope velocity sensitivity | | From the S-10 MIDI implementation |
| `0x17–0x1A` | Envelope rates 1 to 4 | `0x1A` = rate 4 (`9B` / `FF`) | From the S-10 MIDI implementation |
| `0x1B–0x1D` | Envelope levels 1 to 3 | | From the S-10 MIDI implementation |
| `0x1E–0x20` | **Three split points** (the highest key of each lower section, MIDI note) | Default `2F 3B 47` = B2/B3/B4; M2Retest `28 36 44` = E2/F#3/G#4; W3 `2A 36 42` | Tested |
| `0x21–0x23` | Dynamics sensitivity, auto-bend rate, auto-bend depth | | From the S-10 MIDI implementation |
| `0x24–0x37` | Performance parameters | | From the sysex (refer to the appendix) |
| `0x38–0xA3` | Constant | | The writer copies these bytes from the template |

> **Note:** Do not use the loop type MANUAL for AB or ABCD sounds. With MANUAL, the S-10 writes over the last 4 samples of bank A when it loads the disk. This causes a click (W6). The writer uses AUTO and sets ALP and AEN to its loop (W7, W8).

- **Panel values:** On the S-10 panel, the envelope and dynamics values are 0 to 127. The disk stores them as 0 to 255 (×2). The editor of Espen Kraft reads these values from the dump block. The dump block is this header in nibble pairs.
- **Split points:** The S-10 stores your split points on disk A only. Disks B to D keep the default values. The writer puts the split points on all disks of the set. This operates correctly (W3).
- **A/B split (structure 7, 2 disks):** The single split point is the **middle** byte `0x1F` (the highest key of A). The S-10 writes `0x1E` = C1 (`18`) and `0x20` = G7 (`67`) around it. Examples: M5 `18 37 67` (split G3); T5d `18 3C 67` (split C4).
- **Addresses:** The memory has 131,072 words: A = `0x00000–0x07FFF`, B = `0x08000–0x0FFFF`, C = `0x10000–0x17FFF`, D = `0x18000–0x1FFFF`. The disk stores the low 16 bits of a point and a half flag in `0x12` or `0x13` (lower = A/B, upper = C/D). Example: an ABCD sound that ends at 131,071 has END `FFFF` and the low nibble `2` in `0x12`. All disks of a set have the same points.

## 5. Sample data
- The sample data starts at **A5 + `0xA4`** (byte `0xAB` of the decoded block, syncs included). It has 49,152 bytes (32,768 samples). The CRC follows it.
- Format: 12-bit two's complement, **3 bytes for 2 samples**: `[A hi8] [A lo4 | B lo4] [B hi8]`.
  - A = `b0<<4 | b1>>4`
  - B = `b2<<4 | (b1 & 0x0F)`
- **Multi-bank structures** (AB, ABCD): the sound continues in sequence across disks A to D, with 32,768 samples on each disk. There is no gap at the boundaries. (We tested this with slow ramps.)
- **Tail layout in S-10 saves:** In multi-bank saves from the S-10, the last 4 samples of the *first* bank are 0. The last 4 samples of the last bank contain the values from the end of the first bank.

> **Note:** Do not copy this tail layout. The S-10 plays the disk data exactly as the disk stores it (test W4a/W4b, 2026-11-30). With the S-10 tail layout, the sound clicks at the A→B boundary. The writer stores the audio in sequence (plain layout). It sets only the last 4 samples of the full structure to 0 (END ≤ structure length − 5).

## 6. Writer
- The writer starts from an image that the S-10 wrote. This keeps the track timing and gaps of the S-10. The writer encodes blocks 2 and 3 again in MFM and puts them in the same position.
- Templates: `T5.qd` for a single looped bank. `M2Retest_A–D` for a 4-disk A/B/C/D split set. To make the template copies in the app again, use `tools/make_templates.py`.
- Tests: A round trip gives the same image. The new data is correct MFM. The CRCs are correct. W1 to W3 load and play correctly on the S-10.

## 7. Open items
- We did not find the extra address bit for loops that are longer than 65,535 samples.
- Structures 5 (CD), 8 (C/D) and 9 (AB/CD) are not tested.

## Appendix: S-10 sysex
This data comes from the code of the S-10 web editor:
- Roland DT1: `F0 41 dev 10 12 aH aM aL data… ck F7`. Checksum = (128 − Σ(addr + data) mod 128) mod 128.
- To start the dump mode, send DT1 to `00 10 02` with the value `00`.
- Wave data for each bank: A `02 00 00`, B `06 00 00`, C `0A 00 00`, D `0E 00 00` (7-bit addresses, 65,536 bytes for each bank).
- Sample format: 12-bit two's complement, 2 bytes for each sample: `0aaaaaaa 0bbbbb00`.
- Wave parameters are at `01 00 00` (in nibbles: name 0–8, structure at 0x09, destination bank at 0x0A, loop mode at 0x0C, and more). Performance parameters are at `01 08 00`.

**Sound files (Roland L-series layout).** We tested this layout with exact conversions:
- Wave data: DT1 packets of 128 bytes. Bank b starts at the linear address `(0x02 << 14) + b × 0x10000` (aH `02–05` A, `06–09` B, `0A–0D` C, `0E–11` D).
- Wave parameters at `01 00 00`: one 73-byte **voice** for each part that plays independently. A voice contains the name (9), the structure, the bank, and the disk header bytes `0x05–0x23` as (low, high) nibble pairs.
  - Joined structures (AB, CD, ABCD) have one voice. Split structures have one voice for each bank.
  - Files with 4 voices send voices 1 and 2 at `01 00 00`, and voices 3 and 4 at `01 00 52`.
  - Each voice gives its own bank number.
- Performance parameters at `01 08 00`: 40 nibbles = the disk header bytes `0x24–0x37`.
- Thus a sysex sound converts exactly to disks: header `0x04` = bank << 4 | structure; `0x05–0x37` from the voice and performance blocks; `0x38–0xA3` constant.
