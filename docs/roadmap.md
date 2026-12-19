# Roadmap

**Goal:** go from up to 4 audio files to S-10-ready `.qd` images on the Gotek in one pass, with no manual sampling, sysex sending or per-bank saving on the synth.

## Phase 0: disk format (done, Nov 2026)
Reverse-engineered the Gotek `.qd` container and the S-10 block layout from known-content test disks, then confirmed by writing disks the S-10 loads. See [format-spec.md](format-spec.md) and [test-protocol.md](test-protocol.md).

## Phase 1: Disk Builder app (done, Dec 2026 — released in v0.5.0)
A single offline HTML app for Chrome; see [disk-builder.md](disk-builder.md).

| # | Feature | Status |
|---|---|---|
| 1.1 | Load up to 4 samples | done |
| 1.2 | Root note: smpl chunk / pitch detection / filename | done |
| 1.3 | Click-free loop finding, candidates, nudge, crossfade | done |
| 1.4 | Conversion to 30 / 15 kHz, 12-bit | done; 15 kHz confirmed on hardware |
| 1.5 | Split points for A/B/C/D sets | done |
| 1.6 | Export 1 or 4 `.qd` files, zip, Gotek indexed names | done |
| 1.7 | Self-verification + inspector | done |
| 1.8 | AB / ABCD long-sample structures | done; confirmed on hardware (W4/W5 one-shot, W7 looped) |
| 1.9 | 2-disk A/B split for two samples | done; confirmed on hardware (W9) |
| 1.10 | Tuning, switches, scan, envelope, dynamics editing; audio tools (reverse, normalize, fades, silence, gain, trim) | done (mapping from the S-10 MIDI implementation); hardware test pending |

## Phase 2: sysex libraries (done, Dec 2026 — released in v0.5.0)
| # | Feature | Status |
|---|---|---|
| 2.1 | Read `.syx` / `.mid` S-10 files (DT1 or handshake DAT), banks and all parameters | done |
| 2.2 | Audition on the keyboard at S-10 rate, with the sound's own splits, roots and loops | done |
| 2.3 | Edit name, roots, loop type, splits (all other settings kept) | done |
| 2.3b | Edit loop points on a waveform; replace a bank with a WAV | moved to Later |
| 2.4 | Exact conversion to `.qd` (every parameter copied) | done; confirmed on hardware (X1–X4) |
| 2.5 | `.qd` → `.syx` / WAV export | done |
| 2.6 | Batch-convert a library folder | done |

## Still to confirm on hardware
- Sound-parameter edits (tuning, switches, scan, envelope, dynamics) and the audio tools
- Library edits: rename a factory sound, build the disks, load them (Library test step 3)

## Later (ideas, not scheduled)
- Drag loop points on the waveform
- Replace a library bank with a WAV
- Keyboard preview that simulates the envelope, vibrato and tuning
- Loops longer than 65,535 samples (map the S-10's extra address bit)

## Hardware test loop
Copy the built disks to the Gotek USB stick, load them on the S-10, play across the splits, check the loops, and log the result as a GitHub issue (one per milestone).
