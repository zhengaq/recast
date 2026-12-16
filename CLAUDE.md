# Recast

A Windows hotkey tool that turns a rough thought (Chinese, English or mixed) into clean English in place. One Python file, `recast.py` (tkinter and ctypes, no pip dependency by default), started by `Start Recast.bat`. `README.md` is the user's manual and ships with the program.

## The main branch is what every installed copy runs

Installed copies (version 9 and later) update themselves from this repository. Each one reads `release.json` on `main` through the GitHub API with a read-only token, and if its `version` is higher than its own, downloads the files listed there, checks each against the listed SHA-256, starts the new `recast.py` once with `--self-check`, swaps the files and restarts. So **a push to `main` that raises the version is a release to every PC**, with no further step and no way to call it back except releasing a higher version.

To release:

1. Raise `VERSION` in `recast.py` by one (a whole number; it never goes down).
2. Run the tests that cover what changed (see below). The owner requires every version to be tested before it goes out.
3. `python tools/release.py "One sentence on what changed"`. The sentence is shown in a tray bubble on each PC, so write it for the user, under 200 characters.
4. Commit `release.json` together with the files it describes, and push to `main`. `python tools/release.py --check` fails if they do not match.

Work that is not ready goes on a branch. Nothing on a branch reaches a PC.

`python tools/release.py --zip Recast.zip` packs the shipped files for a first install on a new PC.

## Do not break the handover

The version being replaced starts the new one and watches it, so two things are a promise to copies that are already installed. Change either and every PC rolls the update back:

- the `--after-update N` argument, with which the old version starts the new one;
- the file `%APPDATA%\Recast\update-ok.json` with `{"version": <new version>}`, which the new version writes a few seconds after it is up.

Also keep `--self-check <file>` writing `Recast <version>` to that file and exiting with 0, and keep `release.json` in the shape `read_manifest` accepts. Only top-level `.py`, `.bat`, `.md` and `.txt` files can be shipped; add a new one to `SHIPPED` in `tools/release.py`.

The logo is `assets/logo.svg` (`logo-mark.svg` is the same without the tile). The tray icon is that drawing again in code, `icon_pixels` in `recast.py`, because Recast has no SVG reader: change the two together. `assets/` is not shipped to PCs.

Files are served byte for byte (`.gitattributes` turns off line-ending conversion). The `.bat` files use CRLF.

## Tests

All in `tests/`. They need Linux with `python3-tk`, `xvfb`, `openbox`, `xdotool` and `imagemagick`; the Wine ones also need `wine`, `stalonetray` and a Windows Python (`uv python install cpython-3.12-windows-x86_64-none`, linked as `/tmp/winpy/py`).

- Updates: `test_update.py <repo> <scratch>` (the updater against `fake_github.py`), `update_ui.py <repo> <scratch> <shots> [light|dark]` (the Updates page in Settings, ends with a real install), `update_linux.sh <repo> good|crash|hang|ask` and `update_wine.sh <repo> good|crash|hang|ask` (a whole update with real processes, including the roll back). Run them one at a time: they find their processes by name.
- Screens: `fit_linux.sh <repo> [shots]` runs `fit_screens.py` on 17 screens (1024x768 to 4K, 100% to 225% scaling) and fails if any view leaves the screen; `fit_wine.sh <repo>` checks the same on the Windows path, with the work area Windows reports. Run it after any change to the layout, to Settings rows or to fonts.
- Everything else: `test_core.py`, `test_claude_code.py`, `test_wsl.py`, `test_voice.py`, `ui_linux.py`, and the `*_wine.sh` scripts for the Windows path (hotkeys, tray, pin, transparency, voice, the start script).

Recast itself only runs on Windows; never on WSL or in a container.
