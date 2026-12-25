# P3dPyPad Command Reference

[简体中文](./COMMANDS.md) | [Back to README](../README.en.md)

### AutoCAD Plant 3D Commands

| Command | Purpose |
|---|---|
| `PYPAD` | Open the single-component script editor and hot-reload pad. |
| `PYBATCH` | Open the interactive batch test runner for recursive script verification. |
| `PYBATCH_RUN` | Run unattended batch verification from the command line or LISP. |
| `PYLANG` | Toggle plugin UI language between Chinese and English. |
| `PYTRAYCONV` / `PYTRAYFLIP` | Convert routed pipes into `Sleeve(Custom)` cable tray straights / flip symmetric tray elbows 180° in place. |
| `PYABOUT` | Display plugin version and environment information. |

### CLI, Web & Test Commands

| Command | Purpose |
|---|---|
| `npm start` | Start the local WebAssembly 3D studio server on port `3000` (auto-increments if occupied). |
| `npm run sync --prefix web` | Sync `pyscripts/` into `web/public/pyscripts/` and rebuild `pyscripts_manifest.json`. |
| `python plant3d_manifold/main.py [SCRIPT_OR_DIR]` | Launch the Manifold desktop workbench on the root catalog or a target path. |
| `python plant3d_manifold/main.py --render-preview <SCRIPT> --output-dir <DIR>` | Render offscreen isometric preview images via CLI. |
| `python -m unittest discover -s tests -p "test_*.py"` | Run the Python unit and compatibility test suite. |
| `python tests/test_all_supports.py` | Validate single-connected B-Rep topology across pipe support scripts. |
