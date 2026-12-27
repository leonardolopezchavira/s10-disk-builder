# S-10 Disk Builder

The S-10 Disk Builder makes **Roland S-10 Quick Disk images** (`.qd`) from one to four WAV or AIFF samples. You copy the images to a Gotek floppy emulator and load them on the S-10. You do not sample through the S-10 input, send sysex or save each bank on the S-10.

We found the disk format from disks that a real S-10 saved. We tested each part that the app writes on the S-10: names, single sounds, loops, split sets and long samples.

## Open the app

There are three versions of the app. They have the same functions.

| Version | How to get it |
|---|---|
| **Mac app** | Download **`S10_Disk_Builder-<version>.dmg`** from the [latest release](https://github.com/leonardolopezchavira/s10-disk-builder/releases/latest). Refer to "Install the Mac app". |
| **Web page** | Open **https://leonardolopezchavira.github.io/s10-disk-builder/** in Chrome. This page always shows the latest version on the `main` branch. |
| **HTML file** | Download **`S10_Disk_Builder.html`** from the [latest release](https://github.com/leonardolopezchavira/s10-disk-builder/releases/latest), or use `app/index.html` from this repository. Open the file in Chrome. |

The Mac app and the HTML file operate offline.

## Install the Mac app

The Mac app operates on Apple silicon and Intel Macs with macOS 13.3 (Ventura) or later. The download is small (approximately 5 MB), because the app uses the WebKit engine that is part of macOS.

1. Open the `.dmg` file.
2. Drag **S-10 Disk Builder** to the **Applications** folder.
3. Eject the disk image.
4. In **Applications**, open **S-10 Disk Builder**.

> **Note:** The app does not have an Apple Developer signature. Thus macOS stops the app the first time that you open it. To open it:
> 1. Click **Done** (or **OK**) in the macOS message.
> 2. Open **System Settings → Privacy & Security**.
> 3. Scroll down to the message about "S-10 Disk Builder". Click **Open Anyway**.
> 4. Type your password if macOS asks for it. Then click **Open**.
>
> You do this one time only. On macOS 14 and earlier, you can also right-click the app and select **Open**.

The Mac app saves all downloads (disks, zip files, `.syx` and WAV files) in your **Downloads** folder. After each save, a message shows the file name. Click **Show in Finder** in the message to see the file. To open the folder, select **Help → Show Downloads Folder**.

## Make a set of disks

1. Type the name (9 characters).
2. Select the sample rate: 30 kHz (1.09 s for each bank) or 15 kHz (2.18 s for each bank).
3. Drop one to four WAV or AIFF files on the sample slots.
4. Examine the root note of each sample. The app finds the root note from the file data, the pitch or the file name. You can change it.
5. Listen to the loop of each sample. The app finds loops automatically and shows alternative loops.
6. If you have two or more samples, examine the split points. You can drag them on the keyboard bar.
7. Play the keyboard to hear the 12-bit result.
8. Click **Build .qd disks**. The app reads each disk again to make sure that it is correct.
9. Download the disks and copy them to the USB stick of the Gotek.

The number of samples sets the number of disks:

| Samples | Disks |
|---|---|
| 1 | One Bank A disk |
| 2 | A 2-disk **A/B** split set |
| 3 or 4 | A 4-disk **A/B/C/D** split set |
| 1, in *Long sample* mode | One sound on 2 disks (AB) or 4 disks (ABCD) |

The **Library** section opens S-10 sound files (`.syx`, `.mid`) and `.qd` disks. You can play these sounds on the keyboard and edit them. You can convert one sound or a full folder to disks. You can also export `.syx` and WAV files.

For more data, refer to [docs/disk-builder.md](docs/disk-builder.md).

## Repository contents

| Path | Contents |
|---|---|
| `app/` | The Disk Builder web app (one self-contained HTML file) |
| `desktop/` | The Mac app: a Tauri window that shows `app/index.html` |
| `tools/rolandqd.py` | Python reader and writer for S-10 `.qd` images, with a small command-line tool (`info`, `wav`) |
| `tools/s10syx.py` | Python tool that reads S-10 `.syx` and `.mid` sound files and converts them to exact `.qd` images (`info`, `toqd`) |
| `tools/make_templates.py` | Makes the S-10 template disks that the app contains |
| `tools/make_test_signals.py` | Makes the bit-exact test signals (WAV and sysex) |
| `tools/make_icon.py` | Makes the icon of the Mac app (`desktop/build/icon.png`) from the artwork in `desktop/build/icon-source.jpg` |
| `tests/` | Regression tests against the disks that the S-10 saved (`python tests/test_format.py`) |
| `docs/` | [Format specification](docs/format-spec.md), [test protocol](docs/test-protocol.md), [app notes](docs/disk-builder.md), [roadmap](docs/roadmap.md), [writing style](docs/writing-style.md) |
| `docs/releases/` | Release notes |
| `test-data/phase0/` | Disks that a real S-10 saved during the format research, and the blank image |
| `test-data/writer/` | Disks that this project wrote and that we tested on the S-10 |
| `test-data/signals/` | Test signals for the Phase 0 disks |

## Python tools

```
pip install numpy
python tools/rolandqd.py info test-data/writer/W3_CLAUDEMS_*.qd
python tools/rolandqd.py wav  test-data/phase0/T5.qd out.wav
python tests/test_format.py
```

## Hardware

We tested the app on a Roland S-10 with a Gotek. The Gotek has Quick Disk firmware (`.qd` images in the FlashFloppy/HxC QD format). The MKS-100 and the S-220 have the same sampling architecture as the S-10. Thus the format can also apply to them, but we did not test them.

## Credits

- **HxC QuickDisk Toolkit** by Jean-François Del Nero ([jfdelnero/HXCFE_QuickDisk_Toolkit](https://github.com/jfdelnero/HXCFE_QuickDisk_Toolkit), GPL v2 or later). This toolkit was the reference for the `.qd` container, the MFM encoding, the sync words and the CRC. This project has its own code. Its sample packing and parameter map correct and extend the Roland notes of the toolkit.
- **FlashFloppy** by Keir Fraser: the Quick Disk firmware for the Gotek.
- The loop search uses ideas from [LoopAuditioneer](https://github.com/GrandOrgue/LoopAuditioneer), [Loopino](https://github.com/brummer10/Loopino), [LoopSeek](https://loopseek.app/), [aloop](https://github.com/brummer10/aloop), [LoopMyWav](https://github.com/ecashin/LoopMyWav) and [PyMusicLooper](https://github.com/arkrow/PyMusicLooper).
- The Mac app uses [Tauri](https://tauri.app/) (MIT or Apache-2.0 License).
- Interface font: [Michroma](https://github.com/googlefonts/Michroma-font) by The Michroma Project Authors, SIL Open Font License 1.1 (`app/fonts/Michroma-OFL.txt`). The app contains this font.
- We compared the S-10 sysex address map with the S-10 web editor of Espen Kraft and the S-10 Manager technical notes (sgroup.ca).

Roland and S-10 are trademarks of Roland Corporation. This project has no connection with Roland. This repository does not contain Roland firmware or manuals.

## License

GPL-3.0-or-later. Refer to [LICENSE](LICENSE).
