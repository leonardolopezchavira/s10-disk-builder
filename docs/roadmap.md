# Roadmap

**Goal:** go from up to 4 audio files to S-10-ready `.qd` images on the Gotek in one pass, with no manual sampling, sysex sending or per-bank saving on the synth.

## Phase 0: disk format (done, Nov 2026)
Reverse-engineered the Gotek `.qd` container and the S-10 block layout from known-content test disks, then confirmed by writing disks the S-10 loads. See [format-spec.md](format-spec.md) and [test-protocol.md](test-protocol.md).

## Phase 1: Disk Builder app (v0.1 released, hardware testing in progress)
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
| 1.9 | 2-disk A/B split for two samples | built (format from M5); hardware test W9 pending |
| 1.10 | Bank tune, envelope, level editing | needs parameter mapping |

## Phase 2: sysex libraries
| # | Feature |
|---|---|
| 2.1 | Import `.syx` S-10 dumps (vintage libraries), parse banks and parameters |
| 2.2 | Waveform view and audition at S-10 rate and bit depth |
| 2.3 | Edit loop points, root, splits, trim, normalize; replace a bank with a WAV |
| 2.4 | Convert to `.qd` (reuses the Phase 1 writer) |
| 2.5 | `.qd` → sysex / WAV export for archiving |
| 2.6 | Batch-convert a library folder |

## Hardware test loop
Copy the built disks to the Gotek USB stick, load them on the S-10, play across the splits, check the loops, and log the result as a GitHub issue (one per milestone).
