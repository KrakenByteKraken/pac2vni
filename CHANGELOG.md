# Changelog

## v2.0 — Batch mode, zero-argument use, bilingual output

### New
- **Batch mode**: pass a folder tree (e.g. your `altcolor` directory) instead of
  a single PAC. All `.pac` files are found recursively and converted in place
  (`pin2dmd.pal` + `pin2dmd.vni/.fsq`), and each original `.pac` is moved to a
  `pac-bak` subfolder next to it. Running the tool twice is safe: `pac-bak`
  folders are never scanned.
- **Zero-argument mode**: with no arguments, the tool looks for an `altcolor`
  folder next to the script (or in the current directory) — ideal for keeping
  `pac2vni.py` inside your VPinMAME folder and just running the launcher.
- **Bilingual output (ES/EN)**: set `lang = es|en|auto` in `pac2vni.ini` or use
  `--lang`. All runtime messages, errors and the final summary are translated.
- **Final summary in batch mode**: folders scanned, converted & moved,
  anomalies, errors and overwritten files, each with details.
- **Safety rules in batch mode**:
  - a folder containing 2+ `.pac` files is skipped untouched and reported as an
    anomaly (VPinMAME would not work correctly there anyway);
  - conversion errors (bad key, corrupted file) are logged and the run continues;
  - overwriting an existing `.pal`/`.vni` is warned about in the summary;
  - live per-file progress feedback during long runs.
- **`pac2vni.bat` Windows launcher**: finds a working Python interpreter
  (`py -3`, `python`, `python3`, with a real version check so the Microsoft
  Store stub is skipped). If no Python 3.8+ is found, it offers to install the
  latest official Python directly from python.org (auto-detects the newest
  version that ships a Windows installer, per-user silent install, added to
  PATH) and continues the conversion in the same console.

### Fixed
- Batch mode no longer prints an internal stats dict on exit and now returns
  exit code 0 on success.
- Clear bilingual error message when running with Python older than 3.8.

### Changed
- Self-test suite grown from 17 to 38 checks (batch traversal, `pac-bak`
  skipping, anomalies, errors, repeat-run no-op, language handling).

### Unchanged
- Decryption core (pure-Python AES-128, PAC v1/v2) — identical to v1.0.
- Single-file mode and all its options (`--key`, `VNI_KEY`, `--config`,
  `-o/--outdir`, `--name`).
- No external dependencies. Python 3.8+.