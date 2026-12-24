<p align="center">
  <img src="./docs/images/app_icon.png" width="96" alt="P3dPyPad application icon">
</p>

<h1 align="center">P3dPyPad</h1>

<p align="center">Parametric component design, hot-reload debugging, Manifold-3D offline modeling, and WebAssembly 3D workbench for AutoCAD Plant 3D 2019-2027.</p>

<p align="center">
  <a href="./README.md">简体中文</a> | <a href="./README.en.md">English</a>
</p>

<p align="center">
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-22C55E?style=flat-square" alt="License: GPL-3.0"></a> <img src="https://img.shields.io/badge/AutoCAD%20Plant%203D-2019--2026-4B5563?style=flat-square" alt="AutoCAD Plant 3D 2019-2027"> <img src="https://img.shields.io/badge/.NET-4.7.2%20%7C%208.0-3776AB?style=flat-square" alt=".NET 4.7.2 and 8.0"> <img src="https://img.shields.io/badge/Python-3.10%2B%20%7C%20Manifold--3D-3776AB?style=flat-square" alt="Python 3.10+ Manifold-3D"> <a href="https://github.com/zly258/P3dPyPad"><img src="https://img.shields.io/badge/GitHub-P3dPyPad-181717?style=flat-square&logo=github" alt="GitHub repository"></a> <a href="https://gitee.com/zhangly258/P3dPyPad"><img src="https://img.shields.io/badge/Gitee-P3dPyPad-C71D23?style=flat-square&logo=gitee" alt="Gitee repository"></a> <a href="https://zly258.github.io/P3dPyPad/"><img src="https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-0891B2?style=flat-square" alt="Live Demo on GitHub Pages"></a>
</p>

P3dPyPad is an engineering toolkit for AutoCAD Plant 3D parametric Python component development. It brings together an in-process AutoCAD Plant 3D C#/WPF plugin, a standalone Manifold-3D desktop workbench, a zero-dependency WebAssembly 3D browser studio, and a curated library of 594 parametric component scripts.

## Highlights

| Highlight | Why it matters |
|---|---|
| Zero-restart hot reload in Plant 3D (`PYPAD`) | Uses an in-memory proxy (`DEV_PROXY.py`) and `PnP3dACPAdapter.arx` so pressing `F5` regenerates 3D solids in the active viewport without restarting AutoCAD. |
| Automated batch testing (`PYBATCH` / `PYBATCH_RUN`) | Recursively validates directories of `.py` scripts, captures isometric previews, and surfaces Python stack traces for unattended CI and regression checks. |
| Standalone Manifold offline workbench (`plant3d_manifold/`) | Aligns Plant 3D geometric primitives on Python 3 + the Manifold-3D kernel and PySide6, enabling offline modeling, 45-degree architectural-tick dimensioning, and `.acat`/`.pcat`/`.peqx`/SQLite publishing without launching AutoCAD. |
| WebAssembly 3D studio (`web/`) | Runs Manifold-3D WASM and Three.js in any modern browser with zero Node.js runtime dependencies, orthographic CAD controls, bilingual UI, and dual-mode isometric PNG export. |
| 594 parametric component scripts (`pyscripts/`) | Covers custom fittings, flanges, valves, instruments, equipment, system defaults, and pipe supports (CD/ZD 2010 and HG/T 21629) with co-located `.csv` specification discovery. |
| Dual-target .NET plugin support | Multi-targets `net472` (AutoCAD Plant 3D 2019-2024) and `net8.0-windows` (AutoCAD Plant 3D 2025-2027) in a single `P3dPyPad.bundle` autoloader package. |

## Architecture

P3dPyPad separates shared parametric script assets from three execution frontends that consume the same `pyscripts/` catalog:

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                 Shared Assets & Agent Skills (pyscripts/ , skills/)          │
│  ┌───────────────────────────────────┐   ┌────────────────────────────────┐  │
│  │ 594 Parametric Scripts            │   │ plant3d-python-cad-generator   │  │
│  │ custom_scripts / supports /       │   │ Dual-end Python 2.7 / 3.x      │  │
│  │ system_defaults + co-located CSV  │   │ modeling rules & templates     │  │
│  └─────────────────┬─────────────────┘   └───────────────┬────────────────┘  │
└────────────────────┼─────────────────────────────────────┼───────────────────┘
                     │                                     │
        ┌────────────┴──────────────────┬──────────────────┴────────────┐
        │                               │                               │
        ▼                               ▼                               ▼
┌───────────────────────────┐  ┌────────────────────────────┐  ┌──────────────────────────┐
│AutoCAD Plant 3D Plugin    │  │Manifold Desktop Workbench  │  │WebAssembly 3D Studio     │
│src/P3dPyPad/ (C# / WPF)   │  │plant3d_manifold (Py/Qt)    │  │web/ (Node.js / WASM)     │
├───────────────────────────┤  ├────────────────────────────┤  ├──────────────────────────┤
│Ribbon: PYPAD, PYBATCH,    │  │3-Column PySide6 Studio     │  │Zero-dep server.js &      │
│PYLANG, PYABOUT            │  │(Tree + Props + 3D View)    │  │sync_pyscripts.js mirror  │
│           │               │  │           │                │  │           │              │
│           ▼               │  │           ▼                │  │           ▼              │
│DEV_PROXY.py ──▶           │  │1:1 Primitives & CSG        │  │transpiler.js ──▶         │
│PnP3dACPAdapter.arx        │  │manifold3d (Mesh Kernel)    │  │manifold-3d (WASM)+Three  │
│           │               │  │           │                │  │           │              │
│           ▼               │  │           ▼                │  │           ▼              │
│Single Pad & Batch Runner  │  │Offscreen Render & Catalog  │  │Clean & Annotated PNG     │
│(AvalonEdit + CSV)         │  │(.acat/.pcat/.peqx/SQLite)  │  │Export + GitHub Pages     │
└───────────────────────────┘  └────────────────────────────┘  └──────────────────────────┘
```

## Open-Source Script Library & 3D Model Gallery (594 Scripts · 14,745 Specs)

P3dPyPad open-sources **594** parametric component scripts and **434** co-located `.csv` specification tables (**14,745** parameter size rows in total) under [`pyscripts/`](./pyscripts/), all verified with Manifold-3D offscreen 3D solid rendering and Plant 3D catalog inspection. See the standalone [Open-Source 594-Script Illustrated Catalog (`docs/SCRIPTS.md`)](./docs/SCRIPTS.md) for the complete per-script index and all contact sheets.

| Total Scripts | Co-Located CSVs | Total Spec Rows | Custom Chemical Library | Power Supports CD/ZD 2010 | Chemical Supports HG/T 21629 | Plant 3D System Defaults |
|---:|---:|---:|---:|---:|---:|---:|
| **594** | **434** | **14,745** | **192** scripts / 1,914 rows | **83** scripts / 8,337 rows | **159** scripts / 4,494 rows | **160** scripts |

![P3dPyPad Open-Source Parametric Script Library Showcase](docs/images/scripts_showcase.png)

### Category Contact Sheets & Quantified Breakdown

| Category | Scripts | Spec Rows | Coverage | Illustrated Index |
|---|---:|---:|---|---|
| **01 Flanges, Blinds & Gaskets** (`01_flanges/`) | **28** | **381** | WN/SO/PL/SW/TH/LWN/LJ/jacket/insulating/orifice flanges, figure-8 & paddle blinds, spiral/camprofile/PTFE gaskets | [View all 28](./docs/SCRIPTS.md#11-flanges-blinds--gaskets-01_flanges-28) |
| **02 Pipe Fittings & Olets** (`02_pipe_fittings/`) | **30** | **878** | LR/SR elbows, 3D/5D bends, equal/reducing tees & crosses, concentric/eccentric reducers, stub ends, olets | [View all 30](./docs/SCRIPTS.md#12-pipe-fittings--olets-02_pipe_fittings-30) |
| **03 Industrial Valves** (`03_valves/`) | **30** | **343** | Gate, globe, ball, butterfly, check, plug, diaphragm, pinch, safety, reducing, steam trap & angle valves (`FL`/`SW`/`BW`/`TH`) | [View all 30](./docs/SCRIPTS.md#13-industrial-valves-03_valves-30) |
| **04 Process Instruments** (`04_instruments/`) | **22** | **90** | Coriolis/mag/vortex/orifice/venturi flowmeters, radar/magnetic/displacer level, pressure/DP transmitters, thermowells | [View all 22](./docs/SCRIPTS.md#14-process-instruments-04_instruments-22) |
| **05 Pipe Supports** (`05_supports/`) | **19** | **95** | Constant/variable spring hangers, cryogenic shoes, portal frames, guide/slide shoes, U-bolts, knee brackets | [View all 19](./docs/SCRIPTS.md#15-pipe-supports-05_supports-19) |
| **06 Process Equipment** (`06_equipment/`) | **39** | **39** | Vertical/horizontal vessels, trayed towers, AES/BEM/BES/BEU/BKU heat exchangers, fired heaters, pumps, compressors | [View all 39](./docs/SCRIPTS.md#16-process-equipment-06_equipment-39) |
| **07 Specialty Components** (`07_specialty/`) | **24** | **88** | Expansion joints, breather valves, flame arresters, rupture discs, sight glasses, strainers, silencers, loading arms | [View all 24](./docs/SCRIPTS.md#17-specialty-components-07_specialty-24) |
| **Power Supports CD/ZD 2010** (`cd_zd2010/`) | **83** | **8,337** | Vol.1-Vol.8: pipe clamps, integral attachments, connectors, variable/constant springs, dynamic loads, structural frames | [View all 83](./docs/SCRIPTS.md#2-power-industry-pipe-supports---cdzd-2010-83-scripts) |
| **Chemical Supports HG/T 21629** (`hgt_21629/`) | **159** | **4,494** | Series A-Y: rigid hangers, springs, embedments, guides, trunnions, pipe shoes, cold/hot supports, snubbers | [View all 159](./docs/SCRIPTS.md#3-chemical-industry-pipe-supports---hgt-21629-159-scripts) |
| **Plant 3D System Defaults** (`system_defaults/`) | **160** | **0** | Supports (49), fittings (36), valves/actuators (33), flanges/gaskets/blinds (15), pipes/nozzles (10), instruments (9), equipment (8) | [View all 160](./docs/SCRIPTS.md#4-autocad-plant-3d-system-defaults-160-scripts) |

| 01 Flanges, Blinds & Gaskets (28 scripts / 381 rows) | 02 Pipe Fittings & Olets (30 scripts / 878 rows) |
|---|---|
| ![Flanges, Blinds and Gaskets contact sheet](docs/images/scripts/custom_01_flanges.png) | ![Pipe Fittings and Olets contact sheet](docs/images/scripts/custom_02_pipe_fittings.png) |

| 03 Industrial Valves (30 scripts / 343 rows) | 04 Process Instruments (22 scripts / 90 rows) |
|---|---|
| ![Industrial Valves contact sheet](docs/images/scripts/custom_03_valves.png) | ![Process Instruments contact sheet](docs/images/scripts/custom_04_instruments.png) |

| 05 Pipe Supports (19 scripts / 95 rows) | 06 Process Equipment (39 scripts / 39 rows) |
|---|---|
| ![Pipe Supports contact sheet](docs/images/scripts/custom_05_supports.png) | ![Process Equipment contact sheet](docs/images/scripts/custom_06_equipment.png) |

| 07 Specialty Components (24 scripts / 88 rows) | Power Supports CD/ZD 2010 (83 scripts / 8,337 rows) |
|---|---|
| ![Specialty Components contact sheet](docs/images/scripts/custom_07_specialty.png) | ![Power Supports CD/ZD 2010 contact sheet](docs/images/scripts/05_supports_cd_zd2010.png) |

> See all remaining 242 pipe supports (HG/T 21629) and 160 system default contact sheets in the [Open-Source 594-Script Illustrated Catalog (`docs/SCRIPTS.md`)](./docs/SCRIPTS.md), the [Plant 3D 2026 Bundle Guide](./docs/%E4%BD%BF%E7%94%A8%E8%AF%B4%E6%98%8E(AutoCAD%20Plant%203D%202026).md), or the [Online 3D Workbench](https://zly258.github.io/P3dPyPad/).

## Usage Example

### AutoCAD Plant 3D Hot Reload (`PYPAD`) & Manifold Offline Workbench

Press `F5` inside AutoCAD Plant 3D to regenerate 3D solids live, or inspect models offline in the standalone Manifold workbench and export isometric dimension drawings:

| AutoCAD Plant 3D Hot-Reload Pad (`PYPAD`) | Manifold Standalone 3D Workbench |
|---|---|
| ![AutoCAD Plant 3D single component script pad window](docs/images/01_csharp_script_pad_en.png) | ![Manifold standalone desktop workbench with 3D viewport](docs/images/04_python_workbench_en.png) |

![Manifold shaded and edge silhouette isometric preview](docs/images/05_exact_hlr_preview.png)

## Quick Install

Clone the repository first:

```bash
# GitHub
git clone https://github.com/zly258/P3dPyPad.git
# Gitee (mirror for mainland China)
git clone https://gitee.com/zhangly258/P3dPyPad.git
cd P3dPyPad
```

- GitHub repository: [https://github.com/zly258/P3dPyPad](https://github.com/zly258/P3dPyPad)
- Gitee repository: [https://gitee.com/zhangly258/P3dPyPad](https://gitee.com/zhangly258/P3dPyPad)

Choose the environment you need:

### 1. WebAssembly 3D Studio (Browser / Node.js)

No npm packages are required (`web/server.js` uses built-in Node.js modules only). Prerequisites: Node.js 18+.

- Online demo (no local install): [https://zly258.github.io/P3dPyPad/](https://zly258.github.io/P3dPyPad/)

### 2. Manifold Offline Desktop Workbench (Python 3)

Prerequisites: Python 3.10+ with `manifold3d` (pure-Python wheel, installs via `pip`, no conda needed), PySide6, numpy and Pillow.

```bash
pip install -r requirements.txt
```

Core Python dependencies in [requirements.txt](./requirements.txt): `manifold3d>=3.0`, `numpy>=1.24.0`, `PySide6>=6.5.0`, `matplotlib>=3.7.0`, and `Pillow>=9.5.0`. Install `manifold3d` directly via `pip install manifold3d` (~1.2MB, no conda / OpenCASCADE needed).
The viewport rasterizer optionally JIT-compiles through `numba` (roughly 20-60x faster per frame on large models) and transparently falls back to the pure NumPy path when it is unavailable, with identical output.

### 3. AutoCAD Plant 3D Plugin (Windows / .NET)

Prerequisites: Windows x64, AutoCAD Plant 3D 2019-2027, and .NET SDK (supporting `net472` and/or `net8.0-windows`).

```powershell
dotnet build P3dPyPad.sln -c Release
```

Building `src/P3dPyPad/P3dPyPad.csproj` automatically deploys `P3dPyPad.bundle` to `C:\Program Files\Autodesk\ApplicationPlugins\P3dPyPad.bundle` (set `-p:SkipBundleDeploy=true` to skip automatic deployment).

To build Windows installers with Inno Setup:

```powershell
# Standalone AutoCAD plugin installer
pwsh -File installer/Publish-PluginExe.ps1

# Standalone Manifold workbench (portable ZIP + installer EXE)
pwsh -File installer/Publish-PadExe.ps1

# Full release packages (plugin + workbench + 7z/ZIP + Skills/CustomCatalog extras)
pwsh -File installer/Publish-AllRelease.ps1 -IncludeExtras
```

## Quick Start

### Launch the WebAssembly 3D Studio

Start the local server from the repository root:

```bash
npm start
```

Open `http://127.0.0.1:3000/` in a modern browser. Select any component from the 594-script catalog (or filter by keyword), adjust `@param` values or Python code, and press `F5` to render the 3D B-Rep solid.

### Launch the Pure-Python Desktop Workbench

```bash
# Open the full pyscripts/ catalog tree
python plant3d_manifold/main.py

# Or open a specific component script directly
python plant3d_manifold/main.py pyscripts/custom_scripts/03_valves/VALVE_GATE_GBT12221.py
```

### Run inside AutoCAD Plant 3D

After deploying `P3dPyPad.bundle` and launching AutoCAD Plant 3D:

1. Type `PYPAD` on the AutoCAD command line (or use the P3dPyPad Ribbon tab).
2. Load a script such as `pyscripts/custom_scripts/03_valves/VALVE_GATE_GBT12221.py`.
3. Press `F5` to generate or hot-reload the 3D component solid in the active drawing.

## Commands

### AutoCAD Plant 3D Commands

| Command | Purpose |
|---|---|
| `PYPAD` | Open the single-component script editor and hot-reload pad. |
| `PYBATCH` | Open the interactive batch test runner for recursive script verification. |
| `PYBATCH_RUN` | Run unattended batch verification from the command line or LISP. |
| `PYLANG` | Toggle plugin UI language between Chinese and English. |
| `PYTRAYCONV` / `PYTRAYFLIP` | Convert routed pipes into `Sleeve(Custom)` cable tray straights / flip symmetric tray elbows 180° in place. |
| `PYDUCTCONV` / `PYDUCTFLIP` | HVAC ductwork (`14_hvac` / `HVAC` library): convert routed pipes to rectangular ducts & fittings / flip elbows and eccentric reducers in place. |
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

## Configuration and Integrations

### Build & Runtime Environment Variables

| Variable | Scope | Description |
|---|---|---|
| `CAD_LIB_2019` | MSBuild (`Directory.Build.props`) | Override AutoCAD 2019-2024 managed DLL directory (`accoremgd`, `acdbmgd`, `acmgd`, `AdWindows`). |
| `CAD_LIB_2026` | MSBuild (`Directory.Build.props`) | Override AutoCAD 2025-2027 (.NET 8.0) managed DLL directory. |
| `PLANT3D_LIB_2019` | MSBuild (`Directory.Build.props`) | Override Plant 3D library directory (`PLNT3D`). |
| `PORT` | Web studio (`web/server.js`) | Override default local HTTP port (`3000`). |

### Dual-End Script Compatibility Rules

To keep parametric scripts compatible across both AutoCAD Plant 3D (Python 2.7) and pure Python (Python 3.x):

1. Declare UTF-8 encoding within the first 7 lines of each script:

```python
# -*- coding: utf-8 -*-
#coding=utf-8
import sys
try:
    reload(sys)
    sys.setdefaultencoding('utf-8')
except (NameError, AttributeError):
    pass
```

2. Call `setLinearDimension` with exactly 3 positional arguments `(code, start_point, end_point)` and no keyword arguments:

```python
s.setLinearDimension("L", (0.0, 0.0, -r_flange), (L, 0.0, -r_flange))
```

### GitHub Pages CI/CD

Pushes to `main` touching `web/**` or `.github/workflows/pages.yml` automatically deploy the `web/` directory to GitHub Pages via [.github/workflows/pages.yml](./.github/workflows/pages.yml).

## Documentation

| Topic | What it covers | Link |
|---|---|---|
| Open-source 594-script illustrated catalog | Complete illustrated index of all 594 parametric scripts with category contact sheets and CSV specs | [Open SCRIPTS.md](./docs/SCRIPTS.md) |
| Parametric script authoring skill | Dual-end Python 2.7/3.x Plant 3D modeling rules, API references, and script templates | [Open SKILL.md](./skills/plant3d-python-cad-generator/SKILL.md) |
| C# plugin build configuration | Multi-target .NET build paths, `CAD_LIB_*` overrides, and output layout | [Open Directory.Build.props](./Directory.Build.props) |
| AutoCAD Autoloader manifest | Bundle registration for AutoCAD Plant 3D 2019-2027 | [Open PackageContents.xml](./installer/PackageContents.xml) |
| WPF view rendering utility | Headless/offscreen WPF view verification helper for plugin UI | [Open wpf_render README](./tools/wpf_render/README.md) |
| GitHub Pages deployment workflow | Static site CI/CD configuration for the WebAssembly 3D studio | [Open pages.yml](./.github/workflows/pages.yml) |

## User Feedback & Fixes

Real-world feedback collected during Plant 3D engineering use and the corresponding fixes (newest first):

| Version | Feedback | Resolution | Status |
|---|---|---|---|
| **v1.7.0** | Needed vendor-catalog compression fittings; the standalone GUI could not refresh previews alone; preview naming was inconsistent (`_iso`/`_hd`/`_640`) with alpha and aliasing | Added 14 SHXI-LOK components (358 specs); added the `Update script previews only` button and the `preview_update` CLI; standardized the whole library on four `<stem>_32/64/200/640.png` images (32/64/200 shaded-with-edges, white RGB without alpha, supersampled AA; 640 is HLR hidden-line + parameter annotation), removed 290 `_iso.png`, `_hd.png` and the `previews/` folder; repointed `CATALOG_INDEX.csv` to `_640.png`; SHXI CSVs now use `PartNumber`+`DataSource` and are registered in the index; `verify_catalog --strict` is clean; fixed custom scripts missing in Create New Component -> Plant 3D Parametric Shapes: no longer hand-writes ScriptGroup/variants.map, registration now runs synchronously via Editor.Command with variants.xml read-back, new PYCHECK diagnose-and-repair command; SHXI 14 CSVs now carry Material=SUS316L / SKEY / EndType=PL, catalogs and specs rebuilt (358 SHXI rows); Filter group maps to the official Strainer class; skills preview standard synced to the 4-size set | Implemented |
| **v1.6.7** | Interference (clashing solids) in 4 fittings (45°/90° forged threaded elbows, eccentric reducer, eccentric swage nipple); vertical-pipe supports perpendicular to the mother pipe; some equipment nozzle ports offset or swallowed | Fixed the `CONE` eccentricity `E` sign in `SWAGE_NIPPLE_ECC`, equal-radius transition spheres in threaded elbows, segmented inner cavity of the eccentric reducer, removed redundant end cutters in `ELBOW_90_LR`; corrected 15+2 riser-support port normals to `(0,0,-1)`, `HG_F19` inclined-pipe port aligned with its axis, `ZD_213` elbow-seat port moved onto the end face; 7 equipment nozzle ports restored onto their faces (incl. the `ELLIPSOIDHEAD` `A=` parameter misuse); new specs now auto-create the `Valve_PNP` view when valves are added | Fixed |
| **v1.6.6** | After publishing self-built valves: clicking 6 of 7 valve families crashed Spec Editor and left Part Family / Size properties empty (only the pneumatic diaphragm valve worked) | Fixed `model.py::_build_size`: STRING parameters such as `@param(ID=STRING)` are no longer written into `ContentGeometryParamDefinition` (previously emitted as an unquoted `ID=...`, breaking Spec Editor parsing); added regression tests | Fixed |
| **v1.6.6** | After the catalog split, a spec whose `CatalogId` pointed to a missing / legacy single catalog hid a whole valve class in Spec Editor | Added pre-packaging `validate_spec_catalog_links()` gate: every spec `CatalogId` / `CatalogPartFamilyId` must resolve inside the bundle CPak Common; packaging aborts otherwise | Fixed |
| **v1.6.5** | All specs (including user-owned specs) were duplicated multiple times in Project Manager after One-Click Deploy | Removed non-deduplicating `CreateSpecItemsFromSpecFolder()`, added XML + API existence checks before `AddPnPSpecFile`, and backed up `PipingPart.xml / Project.xml` | Fixed |
| **v1.6.5** | Spec Editor showed an empty spec sheet, missing valves in catalog browser, and "missing thumbnail" in the 640 dimension preview | Auto-created missing `Valve_PNP` & `Support_PNP` views, cleaned corrupted `BlindFlange_b'` dirs, bundled 640 HLR diagrams for all 290 scripts; verified with native Plant 3D 2026 `PnP3dPartsRepository.dll` | Fixed |
| **v1.6.5** | Custom Python scripts did not appear in Spec Editor "Create New Component -> Plant 3D Parametric Graphics" | Added `RegisterCustomScriptsMetadata()` in One-Click Deploy to generate `<Script>.xml`, merge `ScriptGroup.xml` & `variants.map` (preserving user scripts), and copy thumbnails | Fixed |
| **v1.6.5** | Upgrading over v1.6.3 caused `PYROLLBACK` to restore old v1.6.3 files instead of cleaning them | Separated P3dPyPad-owned assets (`PrepareOwnedFileWrite`) from shared files so rollback/uninstall cleanly removes all plugin assets even after in-place upgrades | Fixed |
| **v1.6.5** | Request to split catalog into Pipes & Fittings + Valves (matching stock `CPak ASME`), enrich PyGUI batch fields, and click icons to zoom | Split into `P3dPyPad Pipes and Fittings Catalog.pcat` + `P3dPyPad Valves Catalog.pcat`; populated `FlangeThickness / FlangeStd / DesignStd / MaterialCode / PartCategory='Flanges'`; added 640 large-image preview dialog on icon click | Implemented |
| **v1.6.4** | Wafer valves used `WAF` end type, causing Plant 3D 2026 connection errors (`WAF` undefined in default joint config) | Standardized wafer butterfly/check valve CSVs and catalog/spec rows to `WF`, with automatic `WAF/WAFER -> WF` normalization | Fixed |
| **v1.6.4** | Opening `P3dPyPadCustom.pcat` in Plant 3D 2026 Spec Editor showed incomplete valves (only 7 instrument control valves) | Aligned `.pcat` `Valve` table to the exact 17-column `PnPProperties` schema (keeping 23 columns for `.pspc`) and populated `ValveAlignment / ValveDetail / ValveBodyType` on all 417 rows | Fixed |
| **v1.6.4** | Routing flanged valves in Plant 3D 2026 still reported missing `BoltSet` | Replaced `NULL` `BoltSet.IsLugSet` with `0`, added matching `IsLugSet=1` lug/wafer bolt sets (546 total), set `PartCategory='Fasteners'`, and normalized integer `NumberInSet` | Fixed |
| **v1.6.4** | Batch publishing multiple components in the standalone GUI produced blank `_32 / _64 / _200` thumbnails (single worked, batch failed, `_640` OK) | Switched offscreen preview rendering to pure-CPU software rasterizer by default to eliminate headless OpenGL FBO reuse white frames, and cropped 6px borders in blank-frame detection | Fixed |
| **v1.6.4** | Request for uninstalling to restore AutoCAD Plant 3D to its exact pre-install state without affecting existing work | Added deployment snapshot tracking (`deploy_backup\manifest.tsv`) with automatic pre-install restore on uninstall (including `variants.map` and added files) plus in-CAD `PYROLLBACK` command | Implemented |
| **v1.6.3** | Custom component thumbnails were missing in Tool Palettes and Spec Editor | Bundled and auto-deployed `P3dPyPadCustom\32\|64\|200\|640` thumbnails during one-click deploy | Fixed |
| **v1.6.3** | Missing `BoltSet` on flange/valve joints, hidden items in Spec Editor, and legacy `ChemicalPlant170` residue | Copied `BoltSet` rows into specs, cleared `ComponentDesignation='Custom'` and `ChemicalPlant170` residue, and prioritized `.pcat` in GUI publish target list | Fixed |
| **v1.6.2** | Duplicate identical specs appeared in Project Manager after one-click deploy | Deduplicated spec attachment during one-click deployment | Fixed |
| **v1.6.2** | Standalone GUI failed on 5 equipment scripts with garbled Chinese logs | Added datum ports (`Ports="1"` / `setPoint`) to those scripts and fixed UTF-8 IPC logging for `--publish-json` | Fixed |
| **v1.6.2** | Many components rendered as generic placeholder boxes in ISO drawings | Normalized `ContentIsoSymbolDefinition` across all catalogs/specs against Plant 3D 2026 `IsoSkeyAcadBlockMap.xml` (0 placeholder boxes) | Fixed |
| **v1.6.1** | Equipment registration failed despite valid geometry; new equipment lacked 640 HLR diagrams and some HLR dimensions drifted far out | Packaged `.peqx` strictly per OPC spec; tuned HLR dimension offsets/hidden edges and regenerated all 75 equipment `*_640.png` diagrams | Fixed |

## Contributing

Issues and Pull Requests are welcome. Before submitting changes:

1. Run the regression suite: `python -m unittest discover -s tests -p "test_*.py"`.
2. If you add or modify scripts in `pyscripts/`, run `npm run sync --prefix web` to update the web catalog mirror and manifest.
3. Follow the Python 2.7 / 3.x compatibility rules above so scripts work in both AutoCAD Plant 3D and pure Python.

## Community & Support

- GitHub Issues & Pull Requests: [https://github.com/zly258/P3dPyPad/issues](https://github.com/zly258/P3dPyPad/issues)
- Gitee Issues & Pull Requests: [https://gitee.com/zhangly258/P3dPyPad/issues](https://gitee.com/zhangly258/P3dPyPad/issues)
- GitHub repository: [https://github.com/zly258/P3dPyPad](https://github.com/zly258/P3dPyPad)
- Gitee repository: [https://gitee.com/zhangly258/P3dPyPad](https://gitee.com/zhangly258/P3dPyPad)
- Live Web Demo: [https://zly258.github.io/P3dPyPad/](https://zly258.github.io/P3dPyPad/)
- Author: [zly258](https://github.com/zly258) / [Gitee](https://gitee.com/zhangly258)
- Sponsor: [Afdian](https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377)

## Startup Notices, Updates & Sponsorship

- **Downloads**: [GitHub Releases](https://github.com/zly258/P3dPyPad/releases) (primary) | [Gitee mirror](https://gitee.com/zhangly1403/P3dPyPad) | [Baidu Netdisk (code: dnwm)](https://pan.baidu.com/s/{1iJSH0z4QNAA484NPdoNZqA}?pwd=dnwm)
- **Feedback**: [zhangly1403@qq.com](mailto:zhangly1403@qq.com)
- **Sponsor**: Alipay QR code (shown in the in-app About window) | [Afdian](https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377)
- **Startup notice rules**: The sponsor prompt appears on first launch and at most once every 7 days. The "Don't show sponsor prompt again" checkbox only hides sponsor prompts; update notices still appear. You can re-enable prompts or click "Check now" in the About window. Offline/timeout failures are silent; only the GitHub Release API is requested, with no telemetry.

## License

This project is licensed under the [GNU General Public License v3.0 (GPL-3.0)](./LICENSE).
