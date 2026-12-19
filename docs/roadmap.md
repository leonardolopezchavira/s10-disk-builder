# Roadmap

**Goal:** Make S-10 `.qd` images for the Gotek from up to 4 audio files in one operation. You do not sample manually, send sysex or save each bank on the S-10.

## Phase 0: disk format (complete, November 2026)
We found the layout of the Gotek `.qd` container and the S-10 blocks from test disks with known contents. Then we wrote disks and tested them on the S-10. Refer to [format-spec.md](format-spec.md) and [test-protocol.md](test-protocol.md).

## Phase 1: Disk Builder app (complete, December 2026, release v0.5.0)
One offline HTML app for Chrome. Refer to [disk-builder.md](disk-builder.md).

| # | Function | Status |
|---|---|---|
| 1.1 | Load up to 4 samples | Complete |
| 1.2 | Root note: `smpl` chunk, pitch detection, file name | Complete |
| 1.3 | Loop search without clicks, loop candidates, start and end buttons, crossfade | Complete |
| 1.4 | Conversion to 30 kHz or 15 kHz, 12-bit | Complete. 15 kHz tested on the S-10. |
| 1.5 | Split points for A/B/C/D sets | Complete |
| 1.6 | Export 1 to 4 `.qd` files, zip file, Gotek indexed names | Complete |
| 1.7 | Disk check after the build, inspector | Complete |
| 1.8 | AB and ABCD long-sample structures | Complete. Tested on the S-10 (W4 and W5 one-shot, W7 looped). |
| 1.9 | 2-disk A/B split for two samples | Complete. Tested on the S-10 (W9). |
| 1.10 | Edit tuning, switches, scan, envelope and dynamics. Audio tools (reverse, normalize, fades, silence, gain, trim). | Complete (map from the S-10 MIDI implementation). Not tested on the S-10. |

## Phase 2: sysex libraries (complete, December 2026, release v0.5.0)
| # | Function | Status |
|---|---|---|
| 2.1 | Read S-10 `.syx` and `.mid` files (DT1 or handshake DAT), the banks and all parameters | Complete |
| 2.2 | Play the sound on the keyboard at the S-10 rate, with its splits, roots and loops | Complete |
| 2.3 | Edit the name, the roots, the loop type and the splits. The app keeps all other settings. | Complete |
| 2.3b | Edit loop points on the waveform. Replace a bank with a WAV file. | Moved to "Later" |
| 2.4 | Exact conversion to `.qd` (the app copies each parameter) | Complete. Tested on the S-10 (X1 to X4). |
| 2.5 | Export `.qd` to `.syx` and WAV | Complete |
| 2.6 | Convert a full library folder | Complete |

## Tests that are necessary on the S-10
- Edits of the sound parameters (tuning, switches, scan, envelope, dynamics) and the audio tools.
- Library edits: change the name of a factory sound, build the disks and load them (Library test step 3).

## Later (ideas, no schedule)
- Drag loop points on the waveform.
- Replace a bank of a library sound with a WAV file.
- A keyboard preview that applies the envelope, the vibrato and the tuning.
- Loops that are longer than 65,535 samples. (Find the extra address bit of the S-10.)

## Hardware test procedure
1. Copy the disks to the USB stick of the Gotek.
2. Load the disks on the S-10.
3. Play the keys across all split points.
4. Listen to the loops.
5. Write the result in a GitHub issue (one issue for each milestone).
