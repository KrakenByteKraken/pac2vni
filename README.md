# pac2vni — PAC → PAL+VNI Converter

A single-file Python tool that decrypts [Pin2DMD](https://pin2dmd.com/) **PAC** colorization files into the plain **PAL + VNI** (or **FSQ**) files used by color DMD plugins such as the **VNI plugin for Visual Pinball 10.8.1 / 10.9**.

## Why?

VPX 10.9's built-in plugin system (Serum, VNI) does not support encrypted `.pac` files, but the VNI plugin happily loads decrypted `.pal` + `.vni` pairs. `pac2vni.py` bridges the gap: convert once, then use the file like any other colorization.

## Requirements

- Python 3.8 or later
- No external dependencies (AES-128 is implemented in the file itself)

## Getting the key

Each PAC file uses its own decryption key. Keys are distributed by the community, for example:

- https://vpuniverse.com/forums/topic/9051-new-release-v220-final/
- https://www.vpforums.org/index.php?showtopic=56287

**This tool never bundles or stores any key.** You supply it yourself, per game.

## Usage examples

Copy `pac2vni.py` to a folder you like (for example `C:\pin2dmd`), then open a terminal in that folder.

**Basic usage (key on the command line):**

```
python pac2vni.py "C:\pin2dmd\mygame.pac" --key ***
```

Replace `C:\pin2dmd\mygame.pac` with the full path to your PAC file (keep the quotes if the path has spaces), and `0123abcd...` with the 32 hex-character key for that game.

**Recommended — key via environment variable (keeps it out of the command history):**

PowerShell:

```
$env:VNI_KEY="***"
python pac2vni.py "C:\pin2dmd\mygame.pac"
```

Command Prompt (CMD):

```
set VNI_KEY=***
python pac2vni.py "C:\pin2dmd\mygame.pac"
```

**Write the result to a specific folder and use a custom base name:**

```
python pac2vni.py "C:\pin2dmd\mygame.pac" --key *** -o "C:\VPinball\Tables\MyGame\vni" --name myrom
```

This produces `myrom.pal` and `myrom.vni` in the target folder. Without `--name`, the output files are `pin2dmd.pal` and `pin2dmd.vni` (the Pin2DMD spec names).

**Check that everything works (no key needed):**

```
python pac2vni.py --selftest
```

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

Full credit and thanks to the author of [freezy/dmd-extensions](https://github.com/freezy/dmd-extensions): the decryption algorithm implemented here is a faithful reimplementation of the public PAC loader from that project (`LibDmd/Converter/Vni/VniLoader.cs`). Without dmd-extensions — its readable, open-source implementation of the PAC format — this tool would not exist. All the merit for the format understanding and the original decryption logic belongs to the dmd-extensions author.

This tool is licensed under **GPL-3.0**, the same license as dmd-extensions.

This tool does not distribute any keys, PAC files, or game assets. You must own/have legitimate access to the colorizations you convert.
