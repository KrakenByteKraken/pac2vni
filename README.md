# pac2vni — From PAC to PAL+VNI converter for VPX

A single-script Python tool (with a small `pac2vni.ini` config file for the key) that decrypts Pin2DMD **PAC** colorization files into the plain **PAL + VNI** files used by color DMD plugins such as the **VNI plugin for [Visual Pinball](https://github.com/vpinball/vpinball) 10.8.1 / 10.9**.

Since **v2.0** it can convert a whole `altcolor` folder tree in one go (batch mode), with a bilingual Spanish/English interface and a Windows launcher (`pac2vni.bat`) that even installs Python for you if it is missing.

## Why?

Visual Pinball X (VPX) 10.9's built-in plugin system (Serum, VNI) does not support encrypted `.pac` files, but the VNI plugin happily loads decrypted `.pal` + `.vni` pairs. `pac2vni.py` bridges the gap: convert once, then use the file like any other colorization.

## Requirements

- Python 3.8 or later
- No external dependencies (AES-128 is implemented in the file itself)

## Getting the key

All PAC files use the same decryption key, which is part of the PAC technology itself.

**This tool never bundles or stores any key.** You supply it yourself, in a local config file (see below).

## Usage

Copy `pac2vni.py`, `pac2vni.bat` and `pac2vni.ini` to a folder you like (for example your `VPinMAME` folder), then open a terminal in that folder.

**Step 1 — put the key in the config file (one-time setup):**

The `pac2vni.ini` file included in this repository already has the right structure. Open it with any text editor and replace the placeholder key with the real 32 hex-character PAC key:

```
[pac2vni]
; the key to decrypt PAC files, in hex (32 chars). Replace the value below with yours.
vni.key = ***
; output language: es, en or auto (default: es)
lang = es
```

The tool looks for `pac2vni.ini` next to the script first, then in the current folder. You can also point anywhere with `--config "C:\path\mine.ini"`.

> Keep your edited config file private: it stores the key in plain text. Never share it.

**Step 2 — convert:**

*Batch mode (recommended):* pass a folder tree, e.g. your VPinball `altcolor` directory:

```
python pac2vni.py "D:\Pinball Virtual\VPinMAME\altcolor"
```

Every `.pac` found is decrypted recursively and the results (`pin2dmd.pal` + `pin2dmd.vni/.fsq`) are written next to it; each original `.pac` is moved to a `pac-bak` subfolder in its game folder. Running it twice is safe — `pac-bak` folders are never scanned. A folder containing 2+ `.pac` files is skipped untouched and reported as an anomaly. At the end you get a full summary (converted, anomalies, errors, overwrites).

*Zero-argument mode:* with the script inside your `VPinMAME` folder (and `altcolor` inside it), just run:

```
python pac2vni.py
```

It auto-locates the `altcolor` folder next to the script (or in the current directory).

*Single file (as in v1.0):*

```
python pac2vni.py "C:\pin2dmd\mygame.pac"
```

*Windows launcher:* double-click (or run) `pac2vni.bat` — it finds a usable Python 3.8+, and if none is found it offers to install the latest official Python from python.org automatically (per-user, no admin needed), then runs the conversion. Any arguments you pass are forwarded to the script.

### Options

- `<folder>` — directory: batch mode (recursive conversion, originals archived in `pac-bak`)
- `<file.pac>` — single PAC file
- *(no argument)* — auto-locate an `altcolor` folder next to the script or in the current directory
- `-o <dir>` — output folder, single-file mode (defaults to the PAC's folder)
- `--name <base>` — change the output base name (default: `pin2dmd`, per the Pin2DMD spec)
- `--config <file>` — explicit path to the config file (default: `pac2vni.ini` next to the script)
- `--lang <es|en|auto>` — output language (default: `es`; also settable via `lang` in the config file; `auto` detects the system language)
- `--key <hex>` or `VNI_KEY` env var — key overrides (the config file is the recommended way)
- `--selftest` — run the built-in test suite (38 checks: FIPS/SP800-38A AES vectors, PAC round-trips, config parsing, batch traversal and safety rules)

### Output

- `pin2dmd.pal` — the palette
- `pin2dmd.vni` — the animation (VPIN header).

## Notes

- If decryption fails with a clear error, the key is wrong or was mistyped. The tool fails loudly instead of producing garbage.
- The config file accepts the same `vni.key = ***` line you already have in DmdDevice.ini — copy-paste it as is. A flat file without a section header works, and so do `[vni]`/`[VNI]` sections with `key = ***`.
- The script only reads your PAC and writes the `.pal`/`.vni` files — nothing else on your system is touched.
- PAC v1 and v2 are both supported (v2 applies the 32-bit word bit-reversal pre-step).

## Credits & license

Full credit and thanks to [freezy](https://github.com/freezy), the author of [DMD Extensions](https://github.com/freezy/dmd-extensions): the decryption algorithm implemented here is a faithful reimplementation of the public PAC loader from that project (`LibDmd/Converter/Vni/VniLoader.cs`). Without DMD Extensions — its readable, open-source implementation of the PAC format — this tool would not exist. All the merit for the format understanding and the original decryption logic belongs to @freezy.

This tool is licensed under **GPL-3.0**, the same license as dmd-extensions.

This tool does not distribute any keys, PAC files, or game assets. You must own/have legitimate access to the colorizations you convert.

## About

**pac2vni** v2.0 — © 2026 KrakenByte. Released under the GPL-3.0 license. See [CHANGELOG.md](CHANGELOG.md) for the full list of changes.
