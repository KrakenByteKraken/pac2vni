# pac2vni — From PAC to PAL+VNI converter for VPX

A single-script Python tool (with a small `pac2vni.ini` config file for the key) that decrypts Pin2DMD **PAC** colorization files into the plain **PAL + VNI** files used by color DMD plugins such as the **VNI plugin for [Visual Pinball](https://github.com/vpinball/vpinball) 10.8.1 / 10.9**.

Since **v2.0** the recommended workflow is dead simple: copy the three files (`pac2vni.py`, `pac2vni.bat`, `pac2vni.ini`) into your `VPinMAME` folder, put your key in the `.ini`, and run `pac2vni.bat` with **no arguments** — it converts the whole `altcolor` tree in one go. The interface is bilingual (Spanish/English) and the Windows launcher even installs Python for you if it is missing. On Linux, use `pac2vni.sh` instead of `pac2vni.bat` (see [Linux](#linux)).

## Why?

Visual Pinball X (VPX) 10.9's built-in plugin system (Serum, VNI) does not support encrypted `.pac` files, but the VNI plugin happily loads decrypted `.pal` + `.vni` pairs. `pac2vni.py` bridges the gap: convert once, then use the file like any other colorization.

## Requirements

- Python 3.8 or later
- No external dependencies (AES-128 is implemented in the file itself)

## Getting the key

All PAC files use the same decryption key, which is part of the PAC technology itself.

**This tool never bundles or stores any key.** You supply it yourself, in a local config file (see below).

## Usage (recommended: everything inside VPinMAME, run the BAT with no arguments)

**Step 1 — put the three files in your `VPinMAME` folder:**

Copy `pac2vni.py`, `pac2vni.bat` and `pac2vni.ini` into your `VPinMAME` folder — the folder that contains your `altcolor` subfolder. Nothing else is needed.

```
D:\Pinball Virtual\VPinMAME\
├── altcolor\          <- your colorizations (scanned recursively)
├── pac2vni.py
├── pac2vni.bat
└── pac2vni.ini
```

**Step 2 — put the key in the config file (one-time setup):**

The `pac2vni.ini` file included in this repository already has the right structure. Open it with any text editor and replace the placeholder key with the real 32 hex-character PAC key:

```
[pac2vni]
; La clave para descifrar archivos PAC, en formato hexadecimal (32 caracteres). Sustituye el valor de abajo por la tuya.
; The key to decrypt PAC files, in hex (32 chars). Replace the value below with yours.
vni.key = YOUR_PAC_KEY_GOES_HERE_IN_HEX
; Idioma de salida: es, en o auto (por defecto: es)
; Output language: es, en or auto (default: es)
lang = es
```

The tool looks for `pac2vni.ini` next to the script first, then in the current folder. You can also point anywhere with `--config "C:\path\mine.ini"`.

> Keep your edited config file private: it stores the key in plain text. Never share it.

**Step 3 — convert:**

Run `pac2vni.bat` (double-click it, or launch it from a terminal) with **no arguments**:

```
pac2vni.bat
```

It auto-locates the `altcolor` folder (next to the script, or in the current directory) and converts every `.pac` it finds, recursively. Results (`pin2dmd.pal` + `pin2dmd.vni/.fsq`) are written in each game's folder; each original `.pac` is moved to a `pac-bak` subfolder there. Running it twice is safe — `pac-bak` folders are never scanned. A folder containing 2+ `.pac` files is skipped untouched and reported as an anomaly. At the end you get a full summary (converted, anomalies, errors, overwrites).

The launcher finds a usable Python 3.8+ on its own (`py -3`, `python`, `python3`, with a real version check so the Microsoft Store stub is skipped). If no Python is found, it offers to install the latest official Python from python.org automatically (per-user, no admin needed) and continues the conversion in the same console.

### Linux

Copy `pac2vni.sh` instead of `pac2vni.bat` into the folder that contains your `altcolor` subfolder, next to `pac2vni.py` and `pac2vni.ini`. Set the key as in step 2, then run:

```
./pac2vni.sh                      # same zero-argument auto-detection
./pac2vni.sh /path/to/altcolor    # explicit folder tree
```

If you get "Permission denied", run `chmod +x pac2vni.sh` once.

- Folder names are case-sensitive on Linux: auto-detection only finds a folder named exactly `altcolor`. If yours is named differently (e.g. `AltColor`), pass its path.
- If no Python 3.8+ is found, the launcher shows the install command for common distributions instead of installing it for you.

### Other ways to use it (optional)

*Pass any folder tree instead of relying on auto-detection* — e.g. a VPinball `altcolor` directory somewhere else:

```
pac2vni.bat "D:\Pinball Virtual\VPinMAME\altcolor"
```

*Run the script directly* (if you prefer not to use a launcher, or on Mac):

```
python pac2vni.py            # same zero-argument auto-detection
python pac2vni.py "D:\...\altcolor"   # batch mode with explicit path
```

*Single file (as in v1.0):*

```
python pac2vni.py "C:\pin2dmd\mygame.pac"
```

Any arguments you pass to `pac2vni.bat` or `pac2vni.sh` are forwarded to the script unchanged.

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
