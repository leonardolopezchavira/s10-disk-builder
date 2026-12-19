# S-10 Disk Builder

Turn up to four WAV samples into **Roland S-10 Quick Disk images** (`.qd`) for a Gotek floppy emulator, ready to load on the synth. No sampling through the input, no sysex transfers, no saving bank by bank.

The disk format was reverse-engineered from disks saved by a real S-10, and every part the app writes has been confirmed by loading disks on the hardware: names, single sounds, loops and 4-disk split multisamples.

## Using the app

Download **`S10_Disk_Builder.html`** from the [latest release](https://github.com/leonardolopezchavira/s10-disk-builder/releases/latest), or use **`app/index.html`** from the repository, and open it in Chrome (double-click it; it works offline). Or, once GitHub Pages is enabled for this repository, open it at `https://leonardolopezchavira.github.io/s10-disk-builder/`.

1. Set the name (9 characters) and sample rate (30 kHz ≈ 1.09 s, or 15 kHz ≈ 2.18 s per bank).
2. Drop in 1–4 WAVs. The root note is detected automatically (WAV metadata, pitch detection, filename); loops are found automatically, with alternatives to audition.
3. With 2–4 samples, set the split points (auto-set midway between roots). Play the keyboard to hear the converted 12-bit result.
4. **Build .qd disks**, download, and copy to the Gotek's USB stick. Each disk is verified by reading it back before download.

1 sample → one Bank A disk. 2 samples → a 2-disk **A/B** split set. 3–4 samples → a 4-disk **A/B/C/D** set. *Long sample* mode spreads one sound over 2 or 4 disks.

The **Library** section opens S-10 sysex libraries (`.syx`, `.mid`) and `.qd` disks: play them on the keyboard, edit name/roots/loop type/splits, and convert them to disks (singly or a whole folder), or export `.syx` / WAV.

Details: [docs/disk-builder.md](docs/disk-builder.md)

## Repository layout

| Path | Contents |
|---|---|
| `app/` | The Disk Builder web app (single self-contained HTML file) |
| `tools/rolandqd.py` | Python reader/writer for S-10 `.qd` images, with a small CLI (`info`, `wav`) |
| `tools/s10syx.py` | Reads S-10 `.syx` / `.mid` sound files and converts them to `.qd` exactly (CLI: `info`, `toqd`) |
| `tools/make_templates.py` | Regenerates the S-10 template disks embedded in the app |
| `tools/make_test_signals.py` | Regenerates the bit-exact test signals (WAV + sysex) |
| `tests/` | Regression tests against the real S-10 disks (`python tests/test_format.py`) |
| `docs/` | [Format spec](docs/format-spec.md), [test protocol](docs/test-protocol.md), [app notes](docs/disk-builder.md), [roadmap](docs/roadmap.md) |
| `test-data/phase0/` | Disks saved by a real S-10 during format discovery, plus the blank image |
| `test-data/writer/` | Disks written by this project and confirmed on the S-10 |
| `test-data/signals/` | Test signals used to make the Phase 0 disks |

## Python tools

```
pip install numpy
python tools/rolandqd.py info test-data/writer/W3_CLAUDEMS_*.qd
python tools/rolandqd.py wav  test-data/phase0/T5.qd out.wav
python tests/test_format.py
```

## Hardware

Tested on a Roland S-10 with a Gotek running Quick Disk firmware (`.qd` images in the FlashFloppy/HxC QD format). The S-10, MKS-100 and S-220 share the same sampling architecture, so the format may also apply to them, but only the S-10 has been tested.

## Credits

- **HxC QuickDisk Toolkit** by Jean-François Del Nero ([jfdelnero/HXCFE_QuickDisk_Toolkit](https://github.com/jfdelnero/HXCFE_QuickDisk_Toolkit), GPL v2 or later): reference for the `.qd` container, MFM encoding, sync words and CRC. Reimplemented here; this project's sample packing and parameter map correct and extend its Roland notes.
- **FlashFloppy** by Keir Fraser: the Gotek Quick Disk firmware.
- Loop-finding approach informed by [LoopAuditioneer](https://github.com/GrandOrgue/LoopAuditioneer), [Loopino](https://github.com/brummer10/Loopino), [LoopSeek](https://loopseek.app/), [aloop](https://github.com/brummer10/aloop), [LoopMyWav](https://github.com/ecashin/LoopMyWav) and [PyMusicLooper](https://github.com/arkrow/PyMusicLooper).
- Interface font: [Michroma](https://github.com/googlefonts/Michroma-font) by The Michroma Project Authors, SIL Open Font License 1.1 (`app/fonts/Michroma-OFL.txt`), embedded in the app.
- S-10 sysex address map cross-checked against Espen Kraft's S-10 web editor and the S-10 Manager tech notes (sgroup.ca).

Roland and S-10 are trademarks of Roland Corporation. This project is not affiliated with Roland. No Roland firmware or manuals are included.

## License

GPL-3.0-or-later. See [LICENSE](LICENSE).
