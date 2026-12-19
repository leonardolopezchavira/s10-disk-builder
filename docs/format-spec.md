# Roland S-10 `.qd` Disk Format Spec (v1.0)

Reverse-engineered in Phase 0 (November 2026) from disks saved by a real Roland S-10 onto a Gotek Quick Disk emulator (`test-data/phase0/`), confirmed by writing disks and loading them on the S-10 (`test-data/writer/`), and cross-checked with the S-10 Owner's Manual. The reader/writer in `tools/rolandqd.py` and the web app in `app/index.html` implement this spec. The container/MFM layer follows the HxC QuickDisk Toolkit (`qd_roland.c`, GPL v2 or later).

**Status:** everything needed to build single-bank and A/B/C/D split disks is read, written and confirmed on hardware.
- **Reading:** audio decodes bit-exact (ramp, click, sine, multi-bank slow ramps). All block CRCs validate on every S-10-written image.
- **Writing, confirmed on hardware:**
  - `W1_CLAUDE01.qd`: one-shot sawtooth at C4. Loads, name displays, plays correctly.
  - `W2_CLAUDELP.qd`: our own loop length and end point. The saw attack plays once, then the triangle loop sustains with no clicks.
  - `W3_CLAUDEMS_A–D.qd`: 4-disk A/B/C/D split multisample (square / saw / triangle / sine, roots C2–C5, split points F#2 / F#3 / F#4, all looped). Loads as one set; pitch, zone changes and click-free sustain all correct.

## 1. Container (FlashFloppy / HxC `.qd`)
- `0x000`: `00 00 00 'Q' 'D'` header; `0x200`: track descriptor, 4 × LE uint32 (offset `0x400`, length, window start, window end)
- Track = raw MFM cells, ~203 k cells/s, **LSB-first**: bit-reverse every byte before decoding
- MFM decode: cell pair (0,1) = 1, anything else = 0; then bit-reverse each decoded byte
- An unwritten blank track is all `0x11` in the file
- **One bank per disk image.** The S-10 does not write a disk for an empty bank

## 2. Blocks on the track
Each block: preamble → sync `16` ×7 → `A5` → type byte → length → payload → CRC-16.
- Sync search pattern (in the bit-reversed cell stream): `94 4A` ×7, `44 91`
- CRC: poly `0x8005`, init 0, computed over bit-reversed bytes from `A5` through the end of the payload. Append `REV(crc>>8), REV(crc&0xFF)`. Verifying over payload + CRC gives 0.
- Offsets below count from the `A5` byte (offset 0).

| Block | Type | Length field | Contents |
|---|---|---|---|
| 1 | `02` | none | Disk marker (`A5 02` + CRC `FA 91`), identical on every disk |
| 2 | `00` | `40 00` (0x40, LE) | Name block |
| 3 | `05` | `A0 C0` (0xC0A0, LE) | Wave parameters (0xA4 bytes incl. A5) + sample data |

## 3. Block 2: name block
- `0x05–0x0D`: name, 9 ASCII chars; `0x0E` = `0D` terminator, then spaces (confirmed on hardware)
- Samples recorded on the S-10 without a name use `_` (0x5F) ×9
- `0x1E`: ASCII `"Roland S10"`
- In a multi-disk set, every disk carries the same name

## 4. Block 3: wave parameter header (offsets from `A5`)

The manual names these parameters: Start Point (ST), End Point (END), Loop Length (LP), and separate auto-loop values ALP and AEN. Addresses run 0–32,767 for one bank, 65,535 for two, 131,071 for four.

| Offset | Meaning | Values seen | Confidence |
|---|---|---|---|
| `0x04` | high nibble = **bank / disk index** (0=A … 3=D); low nibble = **structure** | `0–3` single A–D; `4` AB; `6` ABCD; `7` A/B split; `A` A/B/C/D split. Likely also 5 CD, 8 C/D, 9 AB/CD | Confirmed for 0, 1, 4, 6, 7, A; 5/8/9 inferred |
| `0x05` | Flags: **bit 0 = 15 kHz**, bit 1 vibrato, bit 2 key follow, bit 3 pitch bend; **bits 4–5 scan** (FWD/ALT/BWD); **bits 6–7 loop type**: `00` one-shot, `01` (`4E`) **MANUAL** (uses LP/END), `10` (`8E`) **AUTO** (uses ALP/AEN) | `0E`, `4E`, `8E` | Confirmed (names per the S-10 MIDI implementation; earlier drafts had MANUAL/AUTO swapped). With MANUAL the S-10 overwrites the last 4 samples of bank A when it loads the disk, which clicks in AB/ABCD sounds (W6); the writer uses AUTO with ALP/AEN = its loop (W7, W8) |
| `0x06` | **Recording key** (MIDI note; `3C` = C4) | `24`, `30`, `3C`, `48` (W3) | Confirmed |
| `0x08–0x09` | **ST**, start point (word address) | `0000`; `8000` for banks B and D | Confirmed |
| `0x0A–0x0B` | **LP**, loop length (samples) | | Confirmed (W2, W3) |
| `0x0C–0x0D` | **END**, end point (word address); loop = [END−LP, END] | | Confirmed (W2, W3) |
| `0x0E–0x0F` | **ALP**, auto-loop length | set = LP by the writer | Medium |
| `0x10–0x11` | **AEN**, auto-loop end | set = END by the writer | Medium |
| `0x12` | **Address half flags**: high nibble = ST half (`4` = lower A/B, `8` = upper C/D); low nibble = END half (`1` = lower, `2` = upper) | `41` A/B banks; `82` C/D banks; `42` full ABCD (ST lower, END upper) | Confirmed (W5b plays all 4 banks) |
| `0x13` | High nibble = AEN half (`1` = lower, `2` = upper) | `10`, `20` | High |
| `0x14` / `0x15` | Bank tune / Loop tune (signed, ±50) | | From the S-10 MIDI implementation |
| `0x16` | Envelope velocity sensitivity | | " |
| `0x17–0x1A` | Envelope rate 1–4 | `0x1A` = rate 4 (`9B` / `FF`) | " |
| `0x1B–0x1D` | Envelope level 1–3 | | " |
| `0x21–0x23` | Dynamics sense, auto-bend rate, auto-bend depth | | " |

Envelope and dynamics values are 0–127 on the S-10 panel and stored as 0–255 (×2). Mapping source: Espen Kraft's S-10 editor reads these from the dump block, which is this header in nibble pairs.
| `0x1E–0x20` | **Three split points** (highest key of each lower section, MIDI note) | default `2F 3B 47` = B2/B3/B4; M2Retest `28 36 44` = E2/F#3/G#4; W3 `2A 36 42` | Confirmed |

- **Split points:** the S-10 stores the user's split points on disk A only (disks B–D keep the defaults). The writer puts them on every disk of the set, which works (W3).
- **A/B split (structure 7, 2 disks):** the single split point is the **middle** byte `0x1F` (highest key of A); the S-10 writes `0x1E` = C1 (`18`) and `0x20` = G7 (`67`) around it (M5: `18 37 67`, split G3; T5d: `18 3C 67`, split C4).
- **Addressing:** memory is 131,072 words: A = `0x00000–0x07FFF`, B = `0x08000–0x0FFFF`, C = `0x10000–0x17FFF`, D = `0x18000–0x1FFFF`. A point is stored as its low 16 bits, plus a half flag in `0x12` / `0x13` (lower = A/B, upper = C/D). So an ABCD sound ending at 131,071 is stored as END `FFFF` with `0x12` low nibble `2`. Every disk of a set carries the same points.
- The remaining header bytes up to `0xA3` stay constant (envelope, level, tune and so on are not mapped yet; they're copied from the template).

## 5. Sample data
- Starts at **A5 + `0xA4`** (byte `0xAB` of the decoded block including syncs): 49,152 bytes = 32,768 samples, then CRC
- 12-bit two's complement, **3 bytes per 2 samples**: `[A hi8] [A lo4 | B lo4] [B hi8]`
  - A = `b0<<4 | b1>>4`, B = `b2<<4 | (b1 & 0x0F)`
- **Multi-bank structures** (AB, ABCD): the sound is split in order across disks A→D, 32,768 samples each, continuous at the boundaries (verified with slow ramps)
- **Tail quirk (S-10 saves only):** in the S-10's own multi-bank saves, the last 4 samples of the *first* bank are written as 0, and the last bank's last 4 samples hold the values that belonged at the end of the first bank. **Hardware test W4a/W4b (2026-11-30): the S-10 plays disk data exactly as stored**, so copying that layout causes a click at the A→B boundary. The writer stores the audio straight (plain layout) and only zeroes the last 4 samples of the whole structure (END ≤ structure length − 5).

## 6. Writer
- Template approach: start from an S-10-written image (keeps the S-10's own track timing and gaps) and replace blocks 2 and 3 in place with re-encoded MFM
- Templates: `T5.qd` for a single looped bank; `M2Retest_A–D` for a 4-disk A/B/C/D split set (regenerate the app's embedded copies with `tools/make_templates.py`)
- Verified: round-trip identical; new data is clean MFM; CRCs valid; W1–W3 load and play correctly

## 7. Open items
2. Envelope, level, tune and other per-bank parameters

## Appendix: S-10 sysex
From the S-10 web editor's code:
- Roland DT1: `F0 41 dev 10 12 aH aM aL data… ck F7`; checksum = (128 − Σ(addr+data) mod 128) mod 128
- Enter dump mode: DT1 to `00 10 02` with value `00`
- Wave data per bank: A `02 00 00`, B `06 00 00`, C `0A 00 00`, D `0E 00 00` (7-bit addressing, 65,536 bytes per bank)
- Sample packing: 12-bit two's complement, 2 bytes per sample: `0aaaaaaa 0bbbbb00`
- Wave parameters at `01 00 00` (nibble-packed; name 0–8, structure at 0x09, dest bank at 0x0A, loop mode at 0x0C, …); performance parameters at `01 08 00`

**Sound files (Roland L-series layout, confirmed by exact conversion):**
- Wave data: DT1 packets of 128 bytes; bank b at linear address `(0x02 << 14) + b × 0x10000` (aH `02–05` A, `06–09` B, `0A–0D` C, `0E–11` D)
- Wave parameters `01 00 00`: one 73-byte **voice** per independently played part = name (9), structure, bank, then disk header bytes `0x05–0x23` as (low, high) nibble pairs. Joined structures (AB/CD/ABCD) have one voice, splits one per bank. 4-voice files send voices 1–2 at `01 00 00` and voices 3–4 at `01 00 52`; each voice states its own bank
- Performance `01 08 00`: 40 nibbles = disk header bytes `0x24–0x37`
- So a sysex sound maps onto disks exactly: header `0x04` = bank << 4 | structure, `0x05–0x37` from the voice and performance blocks, `0x38–0xA3` constant
