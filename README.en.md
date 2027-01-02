<h1 align="center">P3dPyPad</h1>

<p align="center"><b>Create Plant 3D parametric parts and catalogs with AI assistance, even without coding experience: turn drawings and dimension tables into scripts, size data and thumbnails; hot-reload, validate offline, build and deploy specs.</b></p>

<p align="center"><a href="./README.md">简体中文</a> · <a href="./README.en.md">English</a></p>

<p align="center">
<a href="https://github.com/zly258/P3dPyPad/releases/latest"><img src="https://img.shields.io/badge/Download-Windows-176c82?style=for-the-badge" alt="Windows Downloads"></a>
<a href="https://zly258.github.io/P3dPyPad/"><img src="https://img.shields.io/badge/Try-Web%20Workbench-3b8791?style=for-the-badge" alt="Online Workbench"></a>
<a href="./skills/plant3d-python-cad-generator/SKILL.md"><img src="https://img.shields.io/badge/AI-Skills-546b85?style=for-the-badge" alt="AI Skills"></a>
<a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-60717f?style=for-the-badge" alt="GPL-3.0"></a>
</p>

<p align="center"><a href="./docs/images/social-preview-en.png"><img src="./docs/images/social-preview-en.png" width="820" alt="P3dPyPad: actual script authoring UI, component previews and publishing interface"></a></p>

<p align="center"><b><a href="./docs/QUICKSTART.en.md">10-minute quick start</a></b></p>

**From a manufacturer's datasheet to a usable component catalog, without learning Python first.** Give a compatible AI agent a drawing, dimension table or plain-language requirement and the included Skills guide it to generate parametric Python scripts, size CSVs and four thumbnail sizes. Test in Plant 3D with F5 hot reload, check geometry and ports in the standalone Manifold workbench, and build and deploy `.pcat`/`.acat` catalogs and `.pspc` specs as needed. Focus on engineering dimensions and quality rather than manual coding, registration and asset maintenance. AI assists authoring; engineering data and native-host results still require review.

> [!WARNING]
> **v1.9.4 Catalog Restructuring Notice & Project Scope**: Starting with v1.9.4, the public catalog and spec matrix has been reorganized into 11 catalogs and 17 specs (splitting/merging and renaming several legacy libraries). Always back up your projects, `Piping.dcf`, `Spec Sheets\`, and custom scripts before upgrading or running `PYDEPLOY`. `PYDEPLOY` provides an opt-in (unchecked by default) option to safely archive obsolete legacy libraries to `%LOCALAPPDATA%\P3dPyPad\deploy_backup\obsolete_libs\` without deleting files (locked files are deferred to the next Plant 3D startup). The goal of this project is to lower the barrier to parametric modeling rather than maintain part libraries; going forward, no new libraries will be added and effort will focus on maintaining the plugin itself.

## Choose how to start

| Tool | Best for | Get started |
|---|---|---|
| Plant 3D plugin | Test, rebuild and deploy scripts in the native host | [Download the installer](https://github.com/zly258/P3dPyPad/releases/latest); close Plant 3D, install, then run `PYPAD` and press F5 |
| Standalone Python workbench | Inspect geometry, render previews and manage catalogs without launching AutoCAD | [Download the portable package](https://github.com/zly258/P3dPyPad/releases/latest), extract and run |
| AI Skills | Generate parametric Python scripts, or generate & validate Web block `.p3d.json` graphs | [Python script skill](./skills/plant3d-python-cad-generator/SKILL.md) \| [Block JSON skill](./skills/plant3d-block-json/SKILL.md) |
| Browser workbench | Zero-install visual **node/block modeling**, 3D measurement, 639-component preview & `.py` export | [Open Plant 3D Simulation Workbench](https://zly258.github.io/P3dPyPad/) |

**Compatibility:** the plugin requires a compatible AutoCAD Plant 3D installation. Standalone and browser previews reproduce geometry offline; they do not certify native ACIS geometry. AI-generated scripts still require dimension, port, Boolean and native-host checks.

## Selected detailed models

Four actual P3dPyPad Manifold renders, emphasizing useful engineering details rather than a large grid of simplified shapes. Three standalone demonstration scripts and the existing spring safety valve are provided below.

| Rising-stem gate valve | Horizontal pump skid |
|---|---|
| [<img src="./docs/images/readme-preview/SHOWCASE_GATE_VALVE.png" width="350" alt="Gate valve with drilled flanges, stem and handwheel">](./docs/showcase/detailed/SHOWCASE_GATE_VALVE.png) | [<img src="./docs/images/readme-preview/SHOWCASE_PUMP_SKID.png" width="350" alt="Pump casing, motor fins, coupling guard and flanges">](./docs/showcase/detailed/SHOWCASE_PUMP_SKID.png) |
| Drilled flange holes and bore, stem, spoked handwheel and bonnet fasteners. | Motor cooling fins, terminal box, coupling guard, drilled flanges and steel base. |
| [Example script](./docs/showcase/detailed/SHOWCASE_GATE_VALVE.py) | [Example script](./docs/showcase/detailed/SHOWCASE_PUMP_SKID.py) |

| Split-clamp pipe shoe | Open-bonnet spring safety valve |
|---|---|
| [<img src="./docs/images/readme-preview/SHOWCASE_PIPE_SUPPORT.png" width="350" alt="Split pipe clamps with hex fasteners and drilled base">](./docs/showcase/detailed/SHOWCASE_PIPE_SUPPORT.png) | [<img src="./docs/images/readme-preview/VALVE_SAFETY_HG20592_PN16_B.png" width="350" alt="Spring safety valve with flange holes">](./docs/showcase/detailed/VALVE_SAFETY_HG20592_PN16_B.png) |
| Separate clamp halves, hex fasteners and drilled base; X-axis host clearance verified for three pipe ODs. | Existing repository script: flange bolt holes, exposed spring and cap. |
| [Example script](./docs/showcase/detailed/SHOWCASE_PIPE_SUPPORT.py) | [Existing valve script](./pyscripts/custom_scripts/03_valves/VALVE_SAFETY_HG20592_PN16_B.py) |

[Reproduction, source and verification report](./docs/showcase/detailed/README.md) · [All parametric scripts](./pyscripts/custom_scripts/) · [Support library](./pyscripts/supports/).

Eight offline Manifold cases passed nonempty/valid geometry and port-count checks. The three new showcase models use illustrative dimensions, not certified manufacturer data; they are not catalog-ready or native Plant 3D acceptance results.

## Actual working interface

**Plant 3D plugin:** script authoring, parameter editing and F5 rebuilding.

<p align="center"><a href="./docs/images/01_csharp_script_pad_en.png"><img src="./docs/images/01_csharp_script_pad_en.png" width="760" alt="Plant 3D script editor"></a></p>

**Standalone workbench:** actual elbow preview with script and properties.

<p align="center"><a href="./docs/images/04_python_workbench_en.png"><img src="./docs/images/04_python_workbench_en.png" width="760" alt="Standalone Python workbench"></a></p>

Offline model previews demonstrate geometry only; they do not establish native Plant 3D ACIS compatibility or dimensional certification.

## Four-Step Pipeline: From Idea to Library

```mermaid
flowchart TB
    Req["Datasheet, drawing or description"]
    AI["Plant 3D AI Skills"]
    Assets["Scripts, CSV and thumbnails"]
    Plugin["Plant 3D plugin / F5"]
    Preview["Python / WebAssembly preview"]
    Deploy["Catalog / spec deployment"]
    Req --> AI
    AI --> Assets
    Assets --> Plugin
    Assets --> Preview
    Plugin --> Deploy
    Preview --> Deploy
```

## Deep Dive

### 1. AI Skill Pack: `plant3d-python-cad-generator` (Flagship)

Writing a reliable Plant 3D component traditionally requires mastering primitive APIs, boolean ordering, port orientation, grip dimensions, decorator metadata, spec tables, four-size thumbnails, and catalog database schemas.

The repository's [Skills pack](./skills/plant3d-python-cad-generator/SKILL.md) distills these practices into executable rules, API references, templates, and automation scripts for AI assistants:

- **AI-driven, time-saving authoring**: Turn a dimension table, drawing, or natural-language request into dual-runtime Python scripts using allow-listed native APIs.
- **Consistent 6-file deliverables**: Generates `NAME.py`, `NAME.csv` (dimension/spec table), and `_32/_64/_200/_640.png` white-background shaded/HLR annotated previews with matching names and entry functions.
- **On-demand catalog & spec generation**: Builds and validates `.pcat/.acat`, `.pspc/.pspx`, thumbnail folders, and `manifest.json` when requested.
- **Geometry & compatibility gates**: Blocks common native pitfalls (such as using kept solids as boolean cutters) and separates offline verification from native host verification.

### 2. Hot Reload Without Restart (`PYPAD` / `PYBATCH`)

- **Interactive hot reload (`PYPAD`)**: Powered by `DEV_PROXY.py` and `PnP3dACPAdapter.arx`, press `F5` to update 3D solids live inside the viewport without restarting AutoCAD.
- **Batch verification (`PYBATCH` / `PYBATCH_RUN`)**: Recursively validates folders, captures previews, and outputs full Python tracebacks in interactive or unattended mode.

### 3. Standalone Python 3D Shape Reproduction & Web Workbench

- **Manifold offline workbench (`plant3d_manifold/`)**: Built with PySide6 + Manifold-3D for modeling, 45° isometric annotation, four-size preview rendering, and `.acat` / `.pcat` / `.peqx` / SQLite publishing without AutoCAD.
- **WebAssembly workbench (`web/`)**: Three.js + Manifold-3D WASM with a zero-dependency static server for instant browser preview and clean/annotated PNG export.

### 4. One-Click Management, Safe Cleanup & Multi-Version Support

- **One-click deploy (`PYDEPLOY`)**: Syncs scripts and previews, builds `.peqx` equipment templates, copies catalogs and specs, and rebuilds the script registry.
- **Safe cleanup & rollback (`PYROLLBACK`)**: Both installer and `PYDEPLOY` use manifest-diff cleanup to remove deleted or misplaced managed files without touching user-created scripts; snapshots support lossless rollback.
- **Dual-framework support**: Targets `net472` (Plant 3D 2019-2024) and `net8.0-windows` (2025-2027) via a standard `P3dPyPad.bundle`.

### 5. Cable Tray Conversion & Flip (`PYTRAYCONV` / `PYTRAYFLIP`)

Because Plant 3D's native `PLANTPIPEADD` hardcodes `AcDbTube` round pipes for straight runs, routing rectangular cable trays has long been painful. P3dPyPad provides a complete workflow:

- **Dedicated tray spec (`P3dPyPadCableTray`)**: Based on T/CECS 31-2017 / JB/T 10216, including straight sections and horizontal/vertical bends, tees, crosses, and reducers.
- **Batch conversion (`PYTRAYCONV`)**: Route paths as pipes, then window-select connected pipes and bends to convert them in topological order into `Sleeve(Custom)` rectangular trays while reusing existing `Connector` objects to prevent disconnects (`ESC` to exit the loop).
- **Smart elbow flip (`PYTRAYFLIP`)**: Flips bends 180° in place with neighbor orientation checks to prevent accidental flips.

### 6. Web Visual Block Workbench (Zero-Install Browser Studio)

Open [Plant 3D Simulation Workbench](https://zly258.github.io/P3dPyPad/) to build parametric components directly in the browser (Manifold-3D WASM + Three.js, no AutoCAD or local Python required):

- **Three modes**:
  - **Block Builder (default)**: 11 groups / **43 node types** and **32 built-in `.p3d.json` templates** (flanges, elbows, tees, reducers, vessel heads, valves, supports, transitions). Connect nodes, press `F5` for live 3D preview, and export Plant 3D–compatible `.py` scripts.
  - **Case Preview**: Browse **639 pure parametric component scripts** by category (`p3d_cad_ext` library and test scripts automatically excluded) with instant 3D rendering.
  - **Code Lab**: Write and test Python component scripts live in the browser.
- **Productivity & safety**:
  - **Node quick finder (`Locate` / `Ctrl+F`)**: Fuzzy-search canvas nodes by ID, variable name, title, API name, or parameter value and flash-focus them.
  - **Compact `@param` table & reference guards**: Single-row collapsed parameters with left-aligned expand toggles; renaming cascades cleanly across expressions and dimensions (single Undo step); deleting referenced parameters is blocked with clickable jump-to-reference pills.
  - **3D measurement**: Snaps with `port > vertex > surface` priority.
- **Companion AI skill (`plant3d-block-json`)**: Separated from `plant3d-python-cad-generator`, with a headless Node validator backed by the repo's real `validator.js`, `codegen.js`, and `kernel.js`:
  ```bash
  node skills/plant3d-block-json/scripts/validate_block_json.mjs --all-templates --sync-check
  ```

## Installation, source and other downloads

| Entry | Best for | How to start |
|---|---|---|
| **Plant 3D Plugin (Recommended)** | Hot reload, batch testing, and one-click deploy in Plant 3D 2019-2027 | Download `P3dPyPad-Plugin-Setup-v*.exe` and install with Plant 3D closed |
| **Standalone Python 3D Workbench** | Offline shape reproduction, previews, and catalog publishing | Extract and run `P3dPyPad-v*-Portable-x64.7z` |
| **Web Block Workbench (Online)** | Zero-install visual node modeling, 3D measurement, 639-script preview & `.py` export | Open [Plant 3D Simulation Workbench](https://zly258.github.io/P3dPyPad/) |
| **AI Skills (Dual pack)** | Generate Python scripts or block `.p3d.json` graphs with AI assistants | [plant3d-python-cad-generator](./skills/plant3d-python-cad-generator/SKILL.md) \| [plant3d-block-json](./skills/plant3d-block-json/SKILL.md) |
| **From source** | Development and debugging | `python -m plant3d_manifold.main` or `dotnet build src/P3dPyPad/P3dPyPad.csproj` |

**Downloads**: [GitHub Releases](https://github.com/zly258/P3dPyPad/releases/latest) (primary) | [Baidu Netdisk (code `dnwm`)](https://pan.baidu.com/s/1iJSH0z4QNAA484NPdoNZqA?pwd=dnwm) | [Gitee Mirror](https://gitee.com/zhangly258/P3dPyPad)

**Three-step setup**:
1. Close AutoCAD Plant 3D / Spec Editor and run `P3dPyPad-Plugin-Setup-v*.exe`;
2. Open a project, go to Ribbon → Parametric Components → One-Click Deploy (`PYDEPLOY`);
3. Restart Plant 3D / Spec Editor to use the built-in libraries or hot-reload your own scripts with `PYPAD`.

## Common Commands

| Command | Purpose |
|---|---|
| `PYPAD` | Single-script tester with `F5` hot reload in the active viewport |
| `PYBATCH` / `PYBATCH_RUN` | Interactive / unattended batch testing with full tracebacks |
| `PYDEPLOY` / `PYCHECK` / `PYROLLBACK` | One-click deploy / registry health check & repair / snapshot rollback |
| `PYLANG` / `PYABOUT` | Language switch (ZH/EN) / About & update check |
| `PYTRAYCONV` / `PYTRAYFLIP` | Batch-convert connected pipes/bends to rectangular cable trays with connector reuse / smart elbow flip |

Full command reference, environment variables, and scripting rules are in [docs/COMMANDS.md](./docs/COMMANDS.md) and [docs/SCRIPT-GUIDE.md](./docs/SCRIPT-GUIDE.md).

## Documentation

| Topic | Summary | Link |
|---|---|---|
| AI Skills | Rules, API references, 6 template guides, and delivery scripts | [skills/.../SKILL.md](./skills/plant3d-python-cad-generator/SKILL.md) |
| Engineer Manual | Installation, deployment, and troubleshooting | [docs/工程师使用手册.md](./docs/工程师使用手册.md) |
| Historical Script Gallery | Category contact sheets, index, and dimension/spec tables | [docs/SCRIPTS.zh-CN.md](./docs/SCRIPTS.zh-CN.md) |
| Command Reference | AutoCAD commands, CLI, Web, and test commands | [docs/COMMANDS.md](./docs/COMMANDS.md) |
| Configuration & Scripting | Environment variables, compatibility rules, and deployment notes | [docs/SCRIPT-GUIDE.md](./docs/SCRIPT-GUIDE.md) |
| User Feedback & Fixes | Field feedback and corresponding fixes | [docs/FEEDBACK.md](./docs/FEEDBACK.md) |
| Release Notes | Per-version changelogs | [docs/release-notes/README.md](./docs/release-notes/README.md) |
| Automated Regression | Manifold → Plant 3D validation pipeline | [docs/自动回归测试.md](./docs/自动回归测试.md) |

## Sponsorship

If this project saves you time building and debugging libraries, voluntary sponsorship is welcome (**does not affect any features**).

[View sponsors and acknowledgments](./docs/SPONSORS.md)

<p align="center">
  <img src="./docs/images/alipay_qr.png" width="150" alt="Alipay QR code">
</p>
<p align="center"><b>Alipay</b> | <a href="https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377">Afdian</a></p>

- **Feedback**: [zhangly1403@qq.com](mailto:zhangly1403@qq.com) | [GitHub Issues](https://github.com/zly258/P3dPyPad/issues)
- **Startup notices**: Sponsorship prompt shows on first launch and at most once every 7 days; dismissing it keeps update notifications enabled. Both can be managed from the About window. Only the GitHub Release API is queried, with no telemetry.

## License

Released under the [GNU General Public License v3.0 (GPL-3.0)](./LICENSE).

Copyright (c) 2026 zhangly1403 · [zhangly1403@qq.com](mailto:zhangly1403@qq.com)
