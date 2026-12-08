# CLAUDE.md

Web build of Vial for XCMKB keyboards (SoflePLUS1/2, CornePLUS2). Not an Ignition project: no
gateway, no Perspective, no ignition-copilot-kit. Read `README.md` first.

## What this repo is

- `vialgui/python/` — the Vial app (Python 3.11 + PyQt5). Vendored from superxc3/vial-gui@f737912
  and maintained **here**; upstream is frozen. Compiled to WebAssembly, there is no JS port.
- `src/` — web shell: `index.html` (page, start screen, `vialglue` JS side), `main.c` (CPython
  embed + glue exports), `worker.js` (appended to the emscripten worker), `build.sh` (the link
  step), `simpleeval.py` (copied into the bundle).
- `src/flash/` — in-browser firmware update over WebUSB (PICOBOOT). `picoboot/` and `uf2.js` are
  third-party (MIT), keep them unmodified; `flasher.js` is ours. See `src/flash/README.md`.
- `firmware/` — `.uf2` files offered by the Updates tab, plus generated `manifest.json`.
  `firmware/archive/` is neither scanned nor deployed.
- `demo/` — recorded board for `?demo` mode (replayed by `protocol/demo_device.py`).
- `vialgui/resets/*.vil` — per-family factory layouts for *Reset layout*.
- `patches/`, `version.sh`, `fetch-*.sh`, `build-deps.sh`, `prune-deps.sh` — pinned toolchain
  (emsdk 3.1.10, CPython 3.11 fork, Qt 5.14.2, PyQt5 5.15.2). Changing any of these busts the CI cache
  (~40 min rebuild).

## This is a fork — never affect the original

This checkout is `dreeves-atlas/vial-web`, a copy of **superxc3/vial-web** (itself forked from
vial-kb/vial-web). Never do anything that changes the original or its upstream:

- Push only to `origin` (`github.com/dreeves-atlas/vial-web`). Never add a push URL for superxc3 or
  vial-kb. Adding them as fetch-only remotes is fine.
- No PRs, issues, comments, releases, workflow runs or `gh api` writes against superxc3/* or
  vial-kb/*. Always pass `--repo dreeves-atlas/vial-web` to `gh pr create`.
- `.claude/hooks/guard-fork.py` enforces this on Bash commands. Do not weaken or bypass it.
- Links in the code and README to superxc3 repos and https://vial-web.xcmkb.com/ belong to the
  original product. Leave them as they are unless asked to change them.

Branches: `xcmkb` is the working branch. CI builds on every push and deploys `xcmkb` to **this
fork's** GitHub Pages, https://dreeves-atlas.github.io/vial-web/ (source: GitHub Actions; the repo is
public because the free plan has no Pages for private repos). `main` mirrors upstream
vial-kb/vial-web — do not commit to it.

The repo is public: commit as `dreeves-atlas <296883861+dreeves-atlas@users.noreply.github.com>`
(set in this clone's git config), never a work email.

The firmware source is `dreeves-atlas/vial-qmk` (private; local `../vial-qmk-dreeves-atlas`). New
`.uf2` files for `firmware/` are built there.

## Rules for code in `vialgui/python/`

The browser build has no Asyncify and runs Qt on an offscreen canvas. So:

- No nested event loops: never `exec_()` on dialogs/menus or `QEventLoop`. Open dialogs with
  `show()`/`open()` and continue from a signal. Dialogs that must sit on top: parentless +
  `Qt.ApplicationModal` (a parented dialog drew an empty frame on web).
- No blocking waits or `time.sleep` on the UI thread.
- File I/O and anything browser-side goes through `vialglue` (see `util.py`, `hidproxy.py`,
  `main_window.py`, `editor/updates.py`, and the JS side in `src/index.html`). New glue exports
  must also be added to `-sEXPORTED_FUNCTIONS` in `src/build.sh`.
- Web-only behaviour goes behind `sys.platform == "emscripten"`.
- Resources load from `/usr/local/<name>` in the bundle (`webmain.web_get_resource`). A new data
  file must be copied into `usr/local` in `src/build.sh`.
- `main.py` is the old desktop entry and still calls `exec_()`. The web entry is `webmain.py`. Some
  old `exec_()` calls remain (e.g. `textbox_window.py`). Do not copy them; convert them when you
  touch that code.
- License is GPL-2.0-or-later. Keep existing SPDX headers, and add one to new files.

## Firmware catalogue

- Never hand-edit `firmware/manifest.json` except `notes`, `date` or `latest_override`. Run
  `python3 firmware/make-manifest.py` (stdlib only). It takes no flags: any run rewrites the file and
  its `generated` timestamp. Revert the file if the only change is the timestamp.
- File names stay `xcmkb_<keyboard>_<keymap>.uf2`. The USB product string inside the UF2 decides the
  board and version (naming rule at the top of `make-manifest.py`). A same-stem `.md` is the
  release note. CI runs the generator and fails the build on a bad file.

## Build and test

Full WASM build (Linux, slow first time):

```
git clone https://github.com/vial-kb/via-keymap-precompiled.git
./fetch-emsdk.sh && ./fetch-deps.sh && ./build-deps.sh
cd src && ./build.sh          # output: src/build/, serve with COOP/COEP (coi-serviceworker.js)
```

Usually we do not build locally — push to `xcmkb` and CI builds and deploys. For a quick check,
run the Python side headless (needs `pip install PyQt5` in a venv; `simpleeval` comes from `src/`):

```
cd vialgui/python
PYTHONPATH=../../src QT_QPA_PLATFORM=offscreen python3 -m unittest discover -s test -t .
python3 -m py_compile <changed files>
```

`test_keycode` runs without PyQt5; `test_keyboard`, `test_macro` and `test_gui` need it.
WebHID/WebUSB need Chrome/Edge. Test UI without a board via `?demo`.

## Commits

- Subject: `<Area>: <what changed>` — e.g. `Updates tab: …`, `Flasher: …`, `Firmware v5.11b: …`,
  `Reset layout: …`, `Demo: …`. Body explains why, in plain user-facing terms.
- `__pycache__/`, `deps/`, `emsdk/`, `sources/`, `build/`, `via-keymap-precompiled/` are ignored;
  never commit them.
- Pushing `xcmkb` deploys this fork's Pages site. Push only when asked, and only to `origin`.
