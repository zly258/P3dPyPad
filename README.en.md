<p align="center">
  <img src="./docs/images/app_icon.png" width="88" alt="P3dPyPad application icon">
</p>

<h1 align="center">P3dPyPad</h1>

<p align="center">End-to-end open-source toolkit for AutoCAD Plant 3D parametric libraries: centered on AI skill-driven script authoring, paired with hot reload without restart, standalone Python 3D shape reproduction, WebAssembly browser preview, one-click deploy/rollback management, and a complete solution for rectangular cable tray conversion — shipping with 594 ready-to-use scripts.</p>

<p align="center">
  <a href="./README.md">简体中文</a> | <a href="./README.en.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/zly258/P3dPyPad/releases/latest"><img src="https://img.shields.io/github/v/release/zly258/P3dPyPad?style=flat-square&color=F59E0B&label=Release" alt="Latest Release"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-22C55E?style=flat-square" alt="License: GPL-3.0"></a>
  <img src="https://img.shields.io/badge/AutoCAD%20Plant%203D-2019--2027-4B5563?style=flat-square" alt="AutoCAD Plant 3D 2019-2027">
  <img src="https://img.shields.io/badge/.NET-4.7.2%20%7C%208.0-3776AB?style=flat-square" alt=".NET 4.7.2 / 8.0">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <a href="https://zly258.github.io/P3dPyPad/"><img src="https://img.shields.io/badge/Live%20Demo-GitHub%20Pages-0891B2?style=flat-square" alt="Live Demo"></a>
</p>

**Want to build custom AutoCAD Plant 3D libraries, but stuck on hard parametric scripting, slow restarts, and tedious publishing?**

P3dPyPad connects the entire workflow: **its centerpiece is the AI-driven `plant3d-python-cad-generator` skill pack (Skills)** — feed it a dimension table, drawing, or short description, and AI generates production-ready parametric scripts and deliverables. Combined with **hot reload without restart**, **standalone Python 3D shape reproduction**, and **one-click library management & publishing**, it removes the pain of building Plant 3D libraries. Ships with **594 open-source parametric scripts** ready to use or adapt.

## Core Advantages

- **AI Skills Driven (Flagship Feature)**: Saves time and effort with high-quality output. AI follows curated native API rules, templates, and geometry gates to generate scripts, dimension tables, and four-size preview images directly.
- **Hot Reload Without Restart**: Press `F5` inside Plant 3D to rebuild and replace the 3D solid in the active viewport without restarting AutoCAD.
- **Standalone Python 3D Shape Reproduction**: Model, inspect geometry, and render standard previews offline in Python or in the browser without AutoCAD.
- **One-Click Management & Publishing**: `PYDEPLOY` syncs scripts, generates `.peqx` equipment templates, deploys `.acat/.pcat/.pspc/.pspx`, and rebuilds registries, with health checks, lossless rollback, and safe manifest-diff cleanup.
- **594 Open-Source Parametric Scripts**: Covers flanges, pipe fittings, valves, instruments, supports, equipment, and cable trays with matching dimension/spec tables.
- **Rectangular Cable Tray Solution**: Works around Plant 3D's native `PLANTPIPEADD` round-tube limit via the `P3dPyPadCableTray` spec plus `PYTRAYCONV` / `PYTRAYFLIP`, batch-converting connected runs to rectangular trays while reusing existing connectors to avoid disconnects.

## Four-Step Pipeline: From Idea to Library

```mermaid
flowchart TB
    subgraph AI["1. AI Skill-Driven Authoring"]
        A["Dimension Table / Drawing / Description"]
        B["plant3d-python-cad-generator Skills"]
        A --> B
    end
    subgraph Assets["2. Shared Asset Library (pyscripts/)"]
        C["594 Parametric Scripts + 434 Spec Tables<br/>4-Size Previews (_32/_64/_200/_640)"]
    end
    subgraph Tools["3. Debug & Reproduce"]
        D["Plant 3D Plugin (C#/WPF)<br/>Hot Reload · Batch Test"]
        E["Standalone Python 3D Workbench<br/>PySide6 + manifold3d"]
        F["WebAssembly Workbench<br/>Three.js + manifold-3d"]
    end
    subgraph Publish["4. Manage & Publish"]
        G["PYDEPLOY Deploy / Check / Rollback<br/>.acat · .pcat · .pspc · .peqx"]
    end
    B --> C
    C --> D
    C --> E
    C --> F
    D --> G
    E --> G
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

## Screenshots

| AutoCAD Plant 3D Hot Reload (`PYPAD`) | Standalone Python 3D Workbench (`plant3d_manifold`) |
|---|---|
| ![PYPAD window](./docs/images/01_csharp_script_pad.png) | ![Manifold workbench](./docs/images/04_python_workbench.png) |

![Manifold shaded and edge-outlined isometric preview](./docs/images/05_exact_hlr_preview.png)

## Quick Start

| Entry | Best for | How to start |
|---|---|---|
| **Plant 3D Plugin (Recommended)** | Hot reload, batch testing, and one-click deploy in Plant 3D 2019-2027 | Download `P3dPyPad-Plugin-Setup-v*.exe` and install with Plant 3D closed |
| **Standalone Python 3D Workbench** | Offline shape reproduction, previews, and catalog publishing | Extract and run `P3dPyPad-v*-Portable-x64.7z` |
| **WebAssembly Workbench** | Zero-install browser preview | Open [GitHub Pages Live Demo](https://zly258.github.io/P3dPyPad/) |
| **AI Skills** | Generating new components with skill-capable AI assistants | Load [skills/plant3d-python-cad-generator](./skills/plant3d-python-cad-generator/SKILL.md) |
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
| 594 Scripts Gallery | Category contact sheets, index, and dimension/spec tables | [docs/SCRIPTS.zh-CN.md](./docs/SCRIPTS.zh-CN.md) |
| Command Reference | AutoCAD commands, CLI, Web, and test commands | [docs/COMMANDS.md](./docs/COMMANDS.md) |
| Configuration & Scripting | Environment variables, compatibility rules, and deployment notes | [docs/SCRIPT-GUIDE.md](./docs/SCRIPT-GUIDE.md) |
| User Feedback & Fixes | Field feedback and corresponding fixes | [docs/FEEDBACK.md](./docs/FEEDBACK.md) |
| Release Notes | Per-version changelogs | [docs/release-notes/README.md](./docs/release-notes/README.md) |
| Automated Regression | Manifold → Plant 3D validation pipeline | [docs/自动回归测试.md](./docs/自动回归测试.md) |

## Sponsorship

If this project saves you time building and debugging libraries, voluntary sponsorship is welcome (**does not affect any features**).

<p align="center">
  <img src="./docs/images/alipay_qr.png" width="150" alt="Alipay QR code">
</p>
<p align="center"><b>Alipay</b> | <a href="https://ifdian.net/order/create?user_id=3db8e630e6dc11f1b37452540025c377">Afdian</a></p>

- **Feedback**: [zhangly1403@qq.com](mailto:zhangly1403@qq.com) | [GitHub Issues](https://github.com/zly258/P3dPyPad/issues)
- **Startup notices**: Sponsorship prompt shows on first launch and at most once every 7 days; dismissing it keeps update notifications enabled. Both can be managed from the About window. Only the GitHub Release API is queried, with no telemetry.

## License

Released under the [GNU General Public License v3.0 (GPL-3.0)](./LICENSE).

Copyright (c) 2026 zhangly1403 · [zhangly1403@qq.com](mailto:zhangly1403@qq.com)
