# pac2vni — PAC → PAL+VNI Converter

A single-file Python tool that decrypts [Pin2DMD](https://pin2dmd.com/) **PAC** colorization files into the plain **PAL + VNI** (or **FSQ**) files used by color DMD plugins such as the **VNI plugin for Visual Pinball 10.8.1 / 10.9**.

## Why?

VPX 10.9's built-in plugin system (Serum, VNI) does not support encrypted `.pac` files, but the VNI plugin happily loads decrypted `.pal` + `.vni` pairs. `pac2vni.py` bridges the gap: convert once, then use the file like any other colorization.

Verified working: **Fish Tales (Williams 1992)** — `FT_2.0.pac` → color DMD in VPX 10.9.0.

## Requirements

- Python 3.8 or later
- No external dependencies (AES-128 is implemented in the file itself)

## Getting the key

Each PAC file uses its own decryption key. You can find it in the `DmdDevice.ini` of your legacy setup (dmdext):

1. Open `DmdDevice.ini` in a text editor.
2. Look for the line `vni.key = xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx` (32 hex characters).
3. That key is the one that works for that PAC.

**This tool never bundles or stores any key.** You supply it yourself, per game.

## Usage

Open CMD or PowerShell:

```
python pac2vni.py "C:\path\to\FT_2.0.pac" --key ***
```

Tip: to keep the key out of your command history, pass it via environment variable instead:

- PowerShell: `$env:VNI_KEY="***"; python pac2vni.py FT_2.0.pac`
- CMD: `set VNI_KEY=*** && python pac2vni.py FT_2.0.pac`

### Options

- `-o <dir>` — output folder (defaults to the PAC's folder)
- `--name <base>` — change the output base name (default: `pin2dmd`, per the Pin2DMD spec)
- `--selftest` — run the built-in test suite (12 tests, includes FIPS/SP800-38A AES vectors and PAC round-trips)

### Output

- `pin2dmd.pal` — the palette
- `pin2dmd.vni` — the animation (VPIN header). If the PAC is palette v1 with FSQ animation, it exports `.fsq` instead and warns you.

## Installation in VPX 10.9

Place the files in the table's folder:

```
<table folder>\vni\pin2dmd.pal
<table folder>\vni\pin2dmd.vni
```

or in the folder configured in the VNI plugin's "VNI Folder" setting (F12 → Plugins → VNI), with the same structure.

## Notes

- The key is per-game. If decryption fails with a clear error, the key doesn't match that PAC (or was mistyped). The tool fails loudly instead of producing garbage.
- The script only reads your PAC and writes the `.pal`/`.vni` files — nothing else on your system is touched.
- PAC v1 and v2 are both supported (v2 applies the 32-bit word bit-reversal pre-step).

## Credits & license

The decryption algorithm is a faithful reimplementation of the public PAC loader in [freezy/dmd-extensions](https://github.com/freezy/dmd-extensions) (`LibDmd/Converter/Vni/VniLoader.cs`). This tool is licensed under **GPL-3.0**, the same as dmd-extensions.

This tool does not distribute any keys, PAC files, or game assets. You must own/have legitimate access to the colorizations you convert.
