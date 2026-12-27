# S-10 Disk Builder (app): v0.5

`app/index.html` is one HTML file for Chrome. It operates offline. It does not need an installation, a server or MIDI. It makes `.qd` disk images. You copy these images to the USB stick of the Gotek.

The app is also live at https://leonardolopezchavira.github.io/s10-disk-builder/.

The Mac app (`desktop/`) shows the same `app/index.html` in a Tauri window. Tauri uses the WebKit engine of macOS (the Safari engine), thus the app is small. The Mac app has these differences from the Chrome version:
- It does not need Chrome or an internet connection.
- It saves downloads in the **Downloads** folder without a dialog. If a file with the same name is there, it adds a number to the name, for example `DSKA0000 (1).QD`.
- After each save, a message shows the file name and a **Show in Finder** button.
- Error messages show at the bottom of the window, not in a dialog box.
- The **Help** menu opens the Downloads folder, the GitHub project and these notes.

The page finds the Mac app through `window.__TAURI__`. Only two functions are different: `download()` sends the file to the app command `save_download`, and `say()` shows a message in place of `alert()`. All other code is the same as in the browser.

> **Note:** The Mac app needs macOS 13.3 or later. The page uses `DecompressionStream`, which WebKit has from Safari 16.4 (macOS 13.3).

To run the Mac app from the source code:
1. Install Node.js 22 or later and Rust (https://rustup.rs).
2. Go to the `desktop/` folder.
3. Type `npm install`.
4. Type `npm run dev`.

To make the `.dmg` file on a Mac:
1. Type `rustup target add aarch64-apple-darwin x86_64-apple-darwin`.
2. Type `npm run dist`.

The file goes to `desktop/src-tauri/target/universal-apple-darwin/release/bundle/dmg/`. To make the app icons again from `desktop/build/icon.png`, type `npm run icons`.

## Functions

### 1. Load samples
- The app loads up to 4 samples.
- WAV: 8, 16, 24 or 32-bit PCM, or float.
- AIFF and AIFF-C: 8, 16, 24 or 32-bit, big-endian or little-endian (`sowt`), or 32-bit or 64-bit float.
- The app mixes stereo files to mono.
- Chrome can decode some other formats. The app uses Chrome for these formats.
- To load a file, drop it on a slot or click the slot.

### 2. Root note
The app finds the root note in this sequence:
1. The file data: the WAV `smpl` chunk or the AIFF `INST` base note. The app also shows the loops from these chunks.
2. Pitch detection: YIN, the median of 7 frames.
3. A note in the file name, for example `Piano_C3.wav`, `pad-F#2` or `bass_060`. The app uses this note to make sure that the pitch result is correct.

The app shows the frequency in Hz and the difference in cents. You can always change the root note. C4 is MIDI note 60, as on the S-10 display.

### 3. Conversion
1. The app can remove the silence at the start (optional).
2. The app can normalize the sound (optional).
3. The app resamples the sound to 30 kHz or 15 kHz with a Kaiser-windowed sinc filter.
4. The app quantizes the sound to 12 bits. TPDF dither is optional.

The maximum length is 32,764 samples for each bank. If the app cuts a one-shot sound, it adds a 20 ms fade.

### 4. Loop search
- Each loop candidate starts on a rising zero crossing in the sustain part.
- The app compares the shape of the waveform at the two sides of the loop seam. This method comes from [LoopAuditioneer](https://github.com/GrandOrgue/LoopAuditioneer).
- A large difference in level decreases the score of a loop.
- A loop length that is a whole number of periods increases the score. This method comes from [Loopino](https://github.com/brummer10/Loopino).
- The app prefers longer loops.
- The app shows the 6 best loops that are different, and the loop from the WAV file if there is one.
- The start and end buttons move a loop point to the previous or next zero crossing.
- An optional crossfade (in ms) is available, as in [LoopSeek](https://loopseek.app/).

The app writes all loops with the S-10 loop type **AUTO**. It sets the auto-loop points to its own loop. Thus the S-10 plays the loop that the app selected.

> **Note:** Do not use the loop type MANUAL for long sounds. With MANUAL, the S-10 writes over the end of bank A when it loads the disk. This causes a click.

The app writes the same data around the loop start and the loop end. Thus the loop plays without a click with the two S-10 loop conventions.

### 5. Mode
- **Multisample:** 1 to 4 samples. Refer to "Split points".
- **Long sample:** one sound on 2 disks or 4 disks:
  - **AB:** up to 2.18 s at 30 kHz, or 4.37 s at 15 kHz.
  - **ABCD:** up to 4.37 s at 30 kHz, or 8.74 s at 15 kHz.

In *Long sample* mode, the app uses the first loaded slot. It searches for loops in all of the sound. The maximum loop length is 65,535 samples. The app writes global addresses and the half flags (refer to the format specification). The inspector can play a full AB or ABCD set as one sound.

### 6. Split points
- 1 sample: one Bank A disk.
- 2 samples: a **2-disk A/B split set** with one split point.
- 3 or 4 samples: a 4-disk A/B/C/D split set.

The app sorts the samples from the lowest root to the highest root. It sets each split point halfway between two roots. To change a split point, use the menus or drag the handles in the colored bar above the keyboard. The handles move to the nearest key. One split point cannot move past another split point.

With 3 samples, bank D is a copy of bank C. Its split point is G7.

### 7. Preview
The keyboard shows C1 to C7. The S-10 range (C2 to C6) is highlighted. Each zone has its own color. You can play the keyboard with the mouse or with the computer keyboard.

The preview plays the *converted 12-bit data* at the S-10 sample rate. It uses the loops and the key-follow pitch.

### 8. Audio tools and sound parameters
These functions come from the editor of Espen Kraft. They are available for each sample.

**Audio tools:** Drag on the waveform to select a part of the sound. Then use one of these tools: *Reverse*, *Normalize*, *Fade in*, *Fade out*, *Silence*, *Gain* (−24 to +12 dB) or *Trim to selection*. If there is no selection, the tool changes all of the sound.

**Sound parameters:** The app writes these parameters to the disk:
- Bank tune, loop tune
- Scan mode (FWD, ALT, BWD)
- Key follow, pitch bend, vibrato
- Envelope: velocity sensitivity, rates 1 to 4, levels 1 to 3
- Dynamics: dynamics sensitivity, auto-bend rate, auto-bend depth

A live **envelope graph** shows the envelope as in the S-10 manual: Key ON, R1, P1, R2, P2, R3, P3 (hold), Key OFF, R4. The graph changes when you move a slider.

> **Note:** The time axis of the graph is only an example. It does not show the exact timing of the S-10.

### 9. Build
- The app writes `.qd` images from S-10 templates that it contains. The templates have no audio data:
  - T5: single disk
  - M5_A to M5_B: A/B split set
  - M2Retest_A to M2Retest_D: A/B/C/D split set
  - M3 and M4: AB and ABCD long samples
- The app reads each disk again to make sure that it is correct. It examines the CRCs, the name, the root and each sample.
- You can download each disk or a zip file of all the disks.
- Gotek indexed names (`DSKA0000.QD` and up) are optional.

### 10. Library (Phase 2)
The Library opens S-10 sound files: `.syx`, `.mid` (sysex in a MIDI file) and `.qd` disks. You can open one file or a full folder. The app puts the disks of one set into one sound.

For each sound, the app shows the name, the source, the structure and the number of disks. It also shows missing banks, the rate, the roots and the loop type. You can do these tasks:
- **Play the sound on the keyboard** (🎹). The app uses the splits, roots, rates and loops of the sound.
- **Edit the sound:**
  - Name, root of each voice, loop type, split points
  - The same audio tools and sound parameters as the builder, for each voice

  The app keeps all other data. If you change the loop type from manual to auto, the app keeps the current loop. This prevents the bank-A click in long sounds. You can undo all edits with *Revert*.
- **Convert to disks:** one sound, or all sounds to a zip file (*Convert all*). The app copies each parameter exactly from the sysex. It reads each disk again to make sure that it is correct.
- **Export `.syx`** (also from disks, in the L-series layout) and **WAV** (one file for each voice).

### 11. Interface
- Font: Michroma. The app contains the font, thus it operates offline.
- Colors come from an 80s synthwave palette:
  - Zones A to D: pink, teal, salmon, steel blue
  - Buttons and check boxes: teal
- A button in the header changes between **dark mode** and **light mode**. The app keeps your selection.
- The layout adapts to the width of the window. The cards move to new rows. Long values go to a new line. They do not go over other text.

## Tests in software
- The JavaScript writer makes the W3 disks again, and they are the same **byte for byte** (all four disks). We tested W3 on the S-10.
- The Python reader examined the single disks and split disks from the JavaScript writer. Only the header fields that we changed are different from W3.
- Engine tests:
  - Pitch detection on synthetic tones: the error is less than 0.1 Hz.
  - The resampler keeps the pitch.
  - Loop search results: a static organ tone gives a 500 ms loop. A vibrato tone gives an 800 ms loop (4 vibrato cycles). A tone that decays gives shorter loops near the end.
- Interface test (jsdom): the app loads 3 WAV files. It finds the roots from the pitch and the file names. It sets the split points. It builds 4 disks and reads them again correctly, at 30 kHz and at 15 kHz.
- Layout test (Chrome): no text goes outside its card at window widths from 420 px to 1600 px.
- WebKit test (the Tauri app on Linux, WebKitGTK): the app loads 2 WAV files, finds the roots, builds an A/B set and saves a disk through `save_download`. The Python reader shows that the disk is correct. Audio buffers at 15 kHz and 30 kHz, the Library, the messages and light mode also operate correctly.

## Tests on the S-10
- Sysex conversion of Roland L-series sounds (X1 to X4, 2026-12-18):
  - Piano 1 (A/B/C/D, mixed 15 kHz and 30 kHz)
  - Strings (A/B)
  - MusicBox1 (AB)
  - Snare (single bank B)

  The output of the app is the same byte for byte as these disks.
- Single disks, one-shot and looped.
- 2-disk A/B split sets (W9).
- 4-disk A/B/C/D split sets (W1 to W3, W8, and sets that the user made).
- Long-sample AB and ABCD sets, one-shot and looped (W4b, W5b, W7).
- 15 kHz with a real long sample: "PAINVRS", 4-disk ABCD, 8.7 s (2026-12-18).

## Known limits (v0.5)
- The keyboard preview does not apply the envelope, the vibrato or the tuning. It plays the sample and its loop only.
- You cannot drag loop points on the waveform. In the builder, use the loop candidates and the start and end buttons. In the Library, the app keeps the loop points from the file.
- The maximum loop length is 65,535 samples. The S-10 can use longer loops, but we did not find the extra address bit.

## Make a release
The workflow `.github/workflows/release.yml` builds releases on GitHub.

1. In `app/index.html`, change the version label in the header, for example to `v0.6`.
2. Write the release notes in `docs/releases/v0.6.0.md`.
3. Commit the changes to `main`.
4. On GitHub, go to **Actions → Release → Run workflow**.
5. Type the version number, for example `0.6.0`, and start the workflow.

The workflow does these steps:
1. It runs the format tests.
2. It makes sure that the header shows `v0.6`.
3. It makes the tag and the release.
4. It attaches `S10_Disk_Builder.html` to the release.
5. It builds the Mac app on a macOS computer and attaches `S10_Disk_Builder-0.6.0.dmg` to the release.

If you make a release manually on GitHub, the workflow also attaches the two files to it.

The workflow **Desktop app** builds the `.dmg` file each time that `app/` or `desktop/` changes on `main`. To test a `.dmg` file before a release, open the workflow run on GitHub (**Actions → Desktop app**). Download the file from **Artifacts**.
