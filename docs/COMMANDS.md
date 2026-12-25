# P3dPyPad 命令参考

[English](./COMMANDS.en.md) | [返回 README](../README.md)

### AutoCAD Plant 3D 命令

| 命令 | 用途 |
|---|---|
| `PYPAD` | 打开单件构件脚本编辑器与热更新调试窗口。 |
| `PYBATCH` | 打开交互式批量测试器，递归校验目录下全部脚本。 |
| `PYBATCH_RUN` | 命令行与 LISP 无人值守批量测试入口。 |
| `PYLANG` | 切换插件界面语言（中文 / 英文）。 |
| `PYTRAYCONV` / `PYTRAYFLIP` | 桥架圆管一键转 `Sleeve(Custom)` 直段并重连端口 / 对称桥架弯通原地翻转 180°。 |
| `PYABOUT` | 查看插件版本与运行环境信息。 |

### 命令行、Web 与测试命令

| 命令 | 用途 |
|---|---|
| `npm start` | 启动本地 WebAssembly 三维工作台服务器（默认端口 `3000`，被占用时自动顺延）。 |
| `npm run sync --prefix web` | 将 `pyscripts/` 同步至 `web/public/pyscripts/` 并重建 `pyscripts_manifest.json`。 |
| `python plant3d_manifold/main.py [SCRIPT_OR_DIR]` | 启动 Manifold 桌面工作台并定位到默认目录或指定路径。 |
| `python plant3d_manifold/main.py --render-preview <SCRIPT> --output-dir <DIR>` | 通过 CLI 离屏渲染轴测预览图。 |
| `python -m unittest discover -s tests -p "test_*.py"` | 运行 Python 单元测试与沙箱兼容性回归套件。 |
| `python tests/test_all_supports.py` | 校验全量支吊架脚本的单连通 B-Rep 几何拓扑。 |
| `python tools/auto_validate/manifold_suite.py --output-dir <DIR>` | 全自动 Manifold 回归：真实建模、几何校验、逐脚本出图与失败报告。 |
| `python tools/auto_validate/plant3d_suite.py --year 2019\|2026 --output-dir <DIR>` | 全自动 Plant 3D 真机回归：拉起宿主、批量建模出图、异常堆栈回传、自动退出。 |
| `python tools/auto_validate/compare_suites.py --manifold <DIR> --p2019 <DIR> --p2026 <DIR> --output-dir <DIR>` | 三端（Manifold / Plant 3D 2019 / 2026）包围盒比对，抓退化件与跨版本尺寸不一致。 |

> 三级回归流水线的完整用法、产物与排障见 [自动回归测试](./自动回归测试.md)。
