# P3dPyPad · 10-minute quick start

[简体中文](QUICKSTART.md) · [Home](../README.en.md) · [Downloads](https://github.com/zly258/P3dPyPad/releases/latest)

Create parametric fittings, valves, equipment and supports from drawings, manufacturer catalogs and dimensions without learning Python first. Choose one entry point. The times below are a guide for hands-on use after installation; downloads, AI generation and complex native tests may take longer.

## 0–1 minute: choose your entry point

| Your goal | Start here |
|---|---|
| Try modeling without installing software | [Web block workbench](https://zly258.github.io/P3dPyPad/) |
| Inspect geometry, change parameters, render and publish libraries locally | Standalone Python workbench |
| Create and test parts in the native CAD host | Plant 3D plugin |
| Generate scripts from drawings using AI | [AI Skills](#ai-skills-from-drawing-to-script) |

Each entry point works independently. Start with the Web or standalone preview, then check the result in Plant 3D.

## Web: visual blocks (about 3 minutes)

1. Open the [online workbench](https://zly258.github.io/P3dPyPad/) and select block modeling.
2. Select a flange or fitting template from the top menu. Explore its parameters, nodes, connections and 3D preview. You can add primitives from the left panel and wire them to transforms or Boolean nodes. Do not feed the same solid into multiple consuming Boolean operations.
3. Change a dimension in millimeters, then click Run (F5). Rotate the preview and measure the overall dimensions and ports. Review diagnostics and logs; fix node errors before exporting.
4. Save the editable `.p3d.json`, then export `.py` for Plant 3D. Native-host verification remains necessary.

<p align="center"><img src="images/quickstart-web-block.jpg" width="800" alt="Actual Web workbench screenshot (Chinese UI): nodes, parameters, run command and 3D preview"></p>

*The screenshot shows the Chinese interface; use the English language button at the top right.*

## Standalone workbench: script preview (about 3 minutes)

1. Download the Windows Portable package from [Latest Release](https://github.com/zly258/P3dPyPad/releases/latest). Extract the entire package and launch the workbench; AutoCAD is not required.
2. Open an existing script, such as the [safety valve](../pyscripts/custom_scripts/03_valves/VALVE_SAFETY_HG20592_PN16_B.py), or browse the built-in library. Modify a parameter and rebuild; rotate to inspect the body, connections and flange detail.
3. Check the envelope, pipe diameter, port directions and complete solids. Generate previews and use the publishing/catalog workspace to prepare scripts, size CSVs, thumbnails and target libraries.
4. Save a copy before changing an original script. Manifold preview is not native ACIS verification.

<p align="center"><img src="images/04_python_workbench_en.png" width="800" alt="Actual standalone Python workbench"></p>

## Plugin: native Plant 3D (about 3 minutes)

1. Download the plugin installer from [Latest Release](https://github.com/zly258/P3dPyPad/releases/latest). Save drawings and close Plant 3D / Spec Editor before installing. Open a test project.
2. Run `PYPAD`, select the script, review defaults and press F5. Change one dimension and rebuild. Verify the geometry, orientation and ports. Use `PYBATCH` for multiple scripts and inspect failure reports.
3. Back up project and library files, confirm the destination, then run `PYDEPLOY` when ready. Restart Plant 3D / Spec Editor after registration.
4. Verify size rows, previews, connections and required dimensional fields in Spec Editor. Insert the actual library part into a test drawing. For equipment, use `PYEQCREATE` and `PYEQEDIT`.

<p align="center"><img src="images/01_csharp_script_pad_en.png" width="800" alt="Actual Plant 3D single-script editor"></p>

## AI Skills: from drawing to script

Obtain the complete skill folder from the repository or the release package.

- [Python script skill](../skills/plant3d-python-cad-generator/SKILL.md): scripts, size CSVs, four thumbnail sizes and catalog deliverables.
- [Block JSON skill](../skills/plant3d-block-json/SKILL.md): editable `.p3d.json` for the Web workbench.

For an agent that supports Skills, copy the full directory to its configured Skills location and refresh it. With Gemini web task mode, WorkBuddy, Doubao or DeepSeek, the folder can also be supplied as task reference files; loading and execution depend on the client. Provide a drawing and dimension table, then use this prompt:

> Read the supplied P3dPyPad Skill. Generate a parametric component from the drawing and dimensions. Preserve the real model designation, connection type, envelope and port directions. Do not invent missing dimensions; name valves by actual model designation. Return the Python script, size CSV, four thumbnail sizes and a validation report. Check defaults, size rows, Boolean results, ports, visual geometry and native Plant 3D compatibility. Fix defects in the same script rather than replacing real geometry with approximate blocks.

<p align="center"><img src="showcase/detailed/SHOWCASE_GATE_VALVE.png" width="500" alt="Actual gate valve rendered from the repository parameterized script"></p>

## Final minute: check your result

- Web saves JSON and exports Python; the standalone workbench rebuilds the geometry; the plugin rebuilds in Plant 3D with F5.
- Port placement, orientation and overall dimensions match the size data; no unintended overlap, incomplete or extra solids.
- A catalog requires more than a script: verify registration, family and size rows, ports, thumbnails and actual insertion.
- If a part symbol is missing, inspect the target content directory, registration, catalog fields and size rows. Use `PYCHECK` where appropriate, rather than disabling security.

Next: [Command reference](COMMANDS.md) · [Scripting guide](SCRIPT-GUIDE.en.md) · [Real model examples and verification](showcase/detailed/README.md).
