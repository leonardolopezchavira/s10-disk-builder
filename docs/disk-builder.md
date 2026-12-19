# S-10 Disk Builder (app) — v0.5

`app/index.html` is a single offline HTML file for Chrome. No install, no server, no MIDI: it produces `.qd` disk images to copy onto the Gotek's USB stick.

## What it does
1. **Load up to 4 samples**: WAV (8/16/24/32-bit PCM, float) and AIFF / AIFF-C (8/16/24/32-bit, big- or little-endian `sowt`, 32/64-bit float); stereo is mixed to mono. Other formats Chrome can decode work as a fallback. Drag and drop or file picker.
2. **Root note:** file metadata if present (WAV `smpl` chunk, AIFF `INST` base note; their loops are offered too), otherwise pitch detection (YIN, median of 7 frames), cross-checked against a note in the filename (`Piano_C3.wav`, `pad-F#2`, `bass_060`). Shows Hz and the cents offset. Always editable. Convention: C4 = MIDI 60 (matches the S-10 display).
3. **Conversion:** optional leading-silence trim, optional normalize, Kaiser-windowed sinc resampling to 30 or 15 kHz, 12-bit quantization (optional TPDF dither). Length is capped at 32,764 samples per bank; one-shots get a 20 ms fade if cut.
4. **Loop finding:** candidates start on rising zero crossings in the sustain. They are ranked by waveform-shape correlation across the seam (after [LoopAuditioneer](https://github.com/GrandOrgue/LoopAuditioneer)), with a mild volume-difference penalty, a bonus for whole-period lengths (after [Loopino](https://github.com/brummer10/Loopino)) and a preference for longer loops. The top 6 distinct loops are offered, plus any loop in the WAV file. Start/end nudge buttons move to the previous/next zero crossing. Optional crossfade in ms (as in [LoopSeek](https://loopseek.app/)). Loops are written with the S-10 loop type **AUTO**, with its auto-loop points set to the app's loop, so the S-10 plays exactly the loop the app chose (a MANUAL loop makes the S-10 overwrite the end of bank A on load). The seam is written identically around the start and end, so either S-10 loop convention plays seamlessly.
5. **Mode:** *Multisample* (1–4 samples, see Splits) or *Long sample*: one sound spread across 2 disks (**AB**, up to 2.18 s at 30 kHz / 4.37 s at 15 kHz) or 4 disks (**ABCD**, up to 4.37 s / 8.74 s). Long-sample mode uses the first loaded slot, finds loops anywhere in the sound (loop length ≤ 65,535 samples), and writes global addresses with the half flags (see format spec). The inspector can play a complete AB/ABCD set as one sound.
6. **Splits:** 1 sample → a single Bank A disk. 2 samples → a **2-disk A/B split set** (one split point). 3–4 samples → a 4-disk A/B/C/D split set. Samples are sorted low to high by root. Split points are auto-set midway between roots, and editable from the dropdowns or by dragging the handles in the coloured zone bar above the keyboard (snaps to keys; splits cannot cross). With 3 samples, bank D is a copy of bank C and its split point is parked at G7.
7. **Preview:** an on-screen keyboard (C1–C7, S-10 range C2–C6 highlighted, coloured by zone) and the computer keyboard play the *converted 12-bit data* at the S-10 rate, with loops and key-follow pitch.
8. **Audio & sound parameters** (per sample, after Espen Kraft's editor): drag on the waveform to select, then *Reverse*, *Normalize*, *Fade in*, *Fade out*, *Silence*, *Gain* (−24…+12 dB) or *Trim to selection* (ops apply to the whole sound when nothing is selected). Sound parameters: bank tune, loop tune, scan mode (FWD/ALT/BWD), key follow, pitch bend, vibrato, envelope (vel sens, rates 1–4, levels 1–3) and dynamics (dyn sense, auto-bend rate/depth), written into the disk. A live **envelope graph** (as in the S-10 manual: Key ON → R1 → P1 → R2 → P2 → R3 → P3 held → Key OFF → R4) redraws as the sliders move; its time axis is illustrative (fixed, square-root compressed), not the S-10's exact timing.
9. **Build:** writes `.qd` images from embedded S-10 templates, audio zeroed: T5 (single disk), M5_A–B (A/B split), M2Retest_A–D (A/B/C/D split), M3/M4 (AB/ABCD long samples). Each disk is **self-verified** by reading it back (CRCs, name, root, every sample). Downloads singly or as a zip. Optional Gotek indexed names (`DSKA0000.QD`…).
10. **Library (Phase 2):** opens S-10 sound files — `.syx`, `.mid` (sysex inside a MIDI file) and `.qd` disks, singly or a whole folder. Disks of one set are grouped into one sound. For each sound it shows name, source, structure, disk count (and missing banks), rate, roots and loop type, and can:
   - **play it on the keyboard** with its own splits, roots, rates and loops (🎹);
   - **edit** name, root per voice, loop type (switching manual → auto keeps the loop in use and avoids the bank-A click in long sounds), split points, the same audio tools and sound parameters per voice; everything else is kept exactly; edits can be reverted;
   - **convert to disks** (one sound, or *Convert all* to a zip) — every parameter copied exactly from the sysex, each disk self-verified;
   - **export `.syx`** (also from disks, in the L-series layout) and **WAV** (one per voice).

11. **Interface:** Michroma font (embedded, works offline), colours from an 80s synthwave palette (zones A–D pink / teal / salmon / steel blue, teal buttons), a **dark / light mode** button in the header (the choice is remembered), and an adaptive layout: cards reflow to the window width and long values wrap instead of overlapping.

## Verification done
- The JS writer reproduces the hardware-verified W3 disks **byte-for-byte** (all four disks).
- JS-built single and split disks validate with the Python reader; only the intended header fields differ from W3.
- Engine tests: pitch on synthetic tones accurate to <0.1 Hz; the resampler preserves pitch; loop finder results:
  - static organ tone: 500 ms loop
  - vibrato tone: 800 ms loop (4 vibrato cycles)
  - decaying tone: shorter loops near the end
- UI smoke test (jsdom): 3 WAVs load, roots detected from pitch + filename, splits auto-set, 4 disks build and self-verify at 30 and 15 kHz.

## Confirmed on hardware
- Sysex conversion: Roland L-series Piano 1 (A/B/C/D, mixed 15/30 kHz), Strings (A/B), MusicBox1 (AB), Snare (single bank B) — X1–X4, 2026-12-18; the app's output is byte-identical to these
- Single disks, one-shot and looped; 2-disk A/B split sets (W9); 4-disk A/B/C/D split sets (W1–W3, W8, user-built sets)
- Long-sample AB / ABCD sets, one-shot and looped (W4b, W5b, W7)
- 15 kHz, from a real-world long sample: "PAINVRS", 4-disk ABCD, 8.7 s (2026-12-18)

## Known limits (v0.5)
- The keyboard preview doesn't simulate the envelope, vibrato or tuning; it plays the raw sample with its loop
- Loop points can't yet be dragged on the waveform (builder: candidates + nudge buttons; library: kept from the file)
- Loop length is limited to 65,535 samples (the S-10 itself allows longer; its extra bit isn't mapped yet)

## Making a release
Releases are built on GitHub by `.github/workflows/release.yml`:
1. Update the version label in the app header (`app/index.html`, e.g. `v0.6`) and add notes as `docs/releases/v0.6.0.md`; commit to `main`.
2. On GitHub: **Actions → Release → Run workflow**, type `0.6.0`. The workflow runs the format tests, checks the header shows `v0.6`, creates the tag and the release, and attaches `S10_Disk_Builder.html`.

A release created by hand on GitHub also gets `S10_Disk_Builder.html` attached automatically.
