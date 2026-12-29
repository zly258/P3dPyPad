# P3dPyPad · 10 分钟快速上手

[English](QUICKSTART.en.md) · [返回首页](../README.md) · [下载安装](https://github.com/zly258/P3dPyPad/releases/latest)

从图纸、厂家样本或尺寸表创建参数化管件、阀门、设备与支吊架。不必先学习 Python；选择适合自己的入口即可。以下时间为安装完成后的参考操作时间，下载、AI 生成和复杂真机测试不计入。

## 0–1 分钟：选择入口

| 你想做什么 | 推荐入口 |
|---|---|
| 不安装软件，先体验建模 | [Web 积木工作台](https://zly258.github.io/P3dPyPad/) |
| 本地预览、修改参数、生成图片和库 | 独立 Python 三维工作台 |
| 在真实 Plant 3D 中创建和调试 | Plant 3D 插件 |
| 不会编程，想让 AI 按图纸生成脚本 | [AI Skills](#ai-skills从图纸到脚本) |

各入口可以独立使用，也可以串联。第一次建议在 Web 或独立工作台验证外形，再用插件真机检查。

## Web：积木搭建（约 3 分钟）

1. 打开 [在线工作台](https://zly258.github.io/P3dPyPad/)，切换到「积木搭建」。
2. 从顶部模板下拉框选择一个法兰或管件，认识参数、节点、连线和右侧三维视图。也可以从左侧积木库添加图元，将输出连接到变换或布尔节点；一个实体输出不要重复连接到多个消耗它的布尔操作。
3. 修改一个尺寸，以毫米为单位，点击「运行 (F5)」。在右侧旋转视图，用测量检查包络及端口。查看「诊断」和运行日志，有错误就先修复节点。
4. 点击「保存」保留可编辑的 `.p3d.json`，点击「导出 .py」生成 Plant 3D 脚本。原生宿主测试仍必需。

<p align="center"><img src="images/quickstart-web-block.jpg" width="800" alt="Web 积木工作台真实界面，包含节点、变量、运行按钮和三维预览"></p>

## 独立工作台：脚本预览（约 3 分钟）

1. 从 [最新发布页](https://github.com/zly258/P3dPyPad/releases/latest) 下载 Windows 便携包（Portable），完整解压后启动工作台，无需安装 AutoCAD。
2. 打开已有脚本，例如 [安全阀脚本](../pyscripts/custom_scripts/03_valves/VALVE_SAFETY_HG20592_PN16_B.py)；也可从脚本库选择模型。修改参数、重新生成，旋转观察阀体、连接端、法兰和细节。
3. 检查包络、管径、端口方向及实体完整性。生成需要的预览图；打开发布或元件库管理界面，准备脚本、尺寸 CSV、缩略图及目标库。
4. 如果需要修改原脚本，先另存副本。离线 Manifold 预览不是 ACIS 真机测试，不能直接作为生产库合格证明。

<p align="center"><img src="images/04_python_workbench.png" width="800" alt="独立 Python 三维工作台实际界面"></p>

## 插件：Plant 3D 真机（约 3 分钟）

1. 在 [最新发布页](https://github.com/zly258/P3dPyPad/releases/latest) 下载插件安装程序，保存并关闭 Plant 3D / Spec Editor 后安装；打开一个测试项目。
2. 输入 `PYPAD`，选择脚本、检查默认参数，按 F5 生成。修改一个尺寸，再按 F5；确认模型更新、方向和端口正确。多份脚本使用 `PYBATCH`，检查失败报告。
3. 准备部署前先备份工程与库，确认目标项目、脚本和库目录，再运行 `PYDEPLOY`；完成注册后重启 Plant 3D / Spec Editor。
4. 在 Spec Editor 验证规格、缩略图、连接端和尺寸字段，并在测试图中从等级库实际插入零件；设备可用 `PYEQCREATE` 创建、`PYEQEDIT` 编辑。

<p align="center"><img src="images/01_csharp_script_pad.png" width="800" alt="Plant 3D 插件单脚本测试器实际界面"></p>

## AI Skills：从图纸到脚本

从仓库或发布页获取完整技能目录，而不是只复制一个提示词。

- [Python 脚本技能](../skills/plant3d-python-cad-generator/SKILL.md)：生成脚本、规格 CSV、四档缩略图及库交付物。
- [积木 JSON 技能](../skills/plant3d-block-json/SKILL.md)：生成可在 Web 工作台编辑的 `.p3d.json`。

对于支持 Skills 的 Agent，把完整技能目录放入其指定位置并刷新；对于 Gemini 网页任务模式、WorkBuddy、豆包或 DeepSeek 等，也可提供完整目录作为任务附件，实际加载和运行能力取决于客户端。上传图纸与尺寸表，再输入：

> 阅读提供的 P3dPyPad Skill，按图纸和尺寸表生成参数化构件。保持真实型号、连接类型、包络尺寸与端口方向，不虚构尺寸；阀门按真实型号命名。交付 Python 脚本、规格 CSV、四档图片和验证报告。检查默认参数与规格行、布尔结果、端口、外形及原生 Plant 3D 兼容性。遇到错误修正同一脚本，不用近似块替代真实形状。

<p align="center"><img src="showcase/detailed/SHOWCASE_GATE_VALVE.png" width="500" alt="仓库实际运行参数化脚本渲染的带法兰和手轮闸阀"></p>

## 最后 1 分钟：检查结果

- Web 能保存 JSON、导出 Python；独立工作台能重新生成并检查几何；插件能 F5 真机重建。
- 管件端口位置、方向、尺寸与规格表一致；无意外干涉、残缺或多余实体。
- 库交付不是只有脚本：检查脚本注册、族与规格行、端口数据、缩略图和实际插入。
- 若提示「找不到零件符号」，先检查目标内容目录、注册状态、库字段与尺寸行，必要时使用 `PYCHECK`，不要靠关闭安全机制解决。

深入阅读：[命令速查](COMMANDS.md) · [脚本规范](SCRIPT-GUIDE.md) · [工程师手册](工程师使用手册.md) · [实际模型与验证](showcase/detailed/README.md)。
