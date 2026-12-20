# SHXI-LOK 参数化构件 · 本地验收报告

- 对话：`https://gemini.google.com/app/660643cee23be313`
- 构件目录：`pyscripts/custom_scripts/08_shxi_lok/`（14 个构件集中于此）
- 原始交付 zip：同目录 `SHXI_LOK_plant3d_20261219-211947.zip`
- 验收日期：2026-12-19

## 一、交付清单（14 个构件 / 358 个真实型号）

| 分类 | 脚本名 | 中文名称 | Group | 端口 | 型号行 |
| :--- | :--- | :--- | :--- | :-: | :-: |
| 管件 | SHXI_BU | 卡套式穿板直通接头 | Coupling | 2 | 19 |
| 管件 | SHXI_C | 卡套式管帽 | Cap | 1 | 18 |
| 管件 | SHXI_FC | 卡套式内螺纹直通接头 | Coupling | 2 | 65 |
| 管件 | SHXI_MC | 卡套式外螺纹直通接头 | Coupling | 2 | 70 |
| 管件 | SHXI_RU | 卡套式异径直通接头 | Reducer | 2 | 38 |
| 管件 | SHXI_U | 卡套式直通接头 | Coupling | 2 | 20 |
| 管件 | SHXI_UCR | 卡套式四通接头 | Cross | 4 | 16 |
| 管件 | SHXI_UE | 卡套式90°弯头 | Elbow | 2 | 20 |
| 管件 | SHXI_UT | 卡套式三通接头 | Tee | 3 | 20 |
| 阀门 | SHXI_BV | 高压卡套球阀 | Valve | 2 | 18 |
| 阀门 | SHXI_CV | 卡套止回阀 | Valve | 2 | 18 |
| 阀门 | SHXI_NVF | 卡套方体针阀 | Valve | 2 | 15 |
| 过滤器 | SHXI_FL | 同轴直通过滤器 | Filter | 2 | 11 |
| 过滤器 | SHXI_FLT | 三通T型过滤器 | Filter | 2 | 10 |

同形不同材质/工况已按铁律 12 去重合并为单脚本 + 多行 CSV，台账见 `DEDUP_INDEX.csv`。

## 二、本地验收结果（全部通过）

| 验收项 | 命令/工具 | 结果 |
| :--- | :--- | :--- |
| 静态规范（UTF-8 无 BOM、无 `__future__`、`ast.parse`、Py2.7 `u` 前缀、装饰器零空行、CSV==@param、默认值==首行） | 本目录 `validate_local.py` | **14/14 通过，358 行 0 失败** |
| 发布校验（实体、端口、包围盒、端口在框内、`.clone()` 检测） | `python -m plant3d_occ.catalog.validate <目录> --json` | **14/14 通过**（实体均 1、端口数正确） |
| 全量规格回归（首行/末行/极值行逐行 OCC 跑通，BRepCheck、正体积、无 >2mm 悬空、端口） | 本地全行回归脚本 | **358 行 0 失败，无悬空浮件** |
| 握点距离（`setLinearDimension` 两点距离 == 参数值，铁律 9/15） | 本地握点核验脚本 | **358 行 0 问题**（握点名 A/K/D/L/H 均对应真实参数） |
| 预览（等轴测着色 PNG） | PIL 解码校验 | **14/14 张 640×640 PNG 有效** |

在 `pyscripts/custom_scripts/08_shxi_lok/` 原位重新跑 `plant3d_occ.catalog.validate`，**14/14 通过**。

## 三、本地环境改动

1. 为运行 `plant3d_occ` 离线校验，新建 conda 环境 `p3docc`（Python 3.11 + conda-forge `pythonocc-core=7.8.1.1` + numpy/pillow/matplotlib/numba）。
   - 说明：conda-forge `pythonocc-core 8.0.1.2-novtk_h650e609_1` 包内 4 个 `.pyd`（`_HatchGen` 等）文件头损坏，导入即崩；改用 7.8.1.1 后全部 312 个 `.pyd` 正常。
   - 期间修复了 miniconda 启动器 `cli-64.exe` 被清空（0 字节）导致的 conda 事务回滚，已从官方包恢复。
2. `plant3d_occ/catalog/model.py`：`_GROUPS` 补充 `Filter` 分类（技能文档明确 `Filter / Instrument` 是合法 Group，本机校验表此前缺项，导致过滤器脚本报「不支持的 Group: Filter」）。

## 四、已知限制（透明披露，非缺陷）

- 云端沙箱无 AutoCAD Plant 3D 宿主进程，**尚未在真实 Plant 3D 中执行** `PLANTREGISTERCUSTOMSCRIPTS` / `TESTACPSCRIPT`；已在脚本层按铁律 14 做 Py2.7/3.x 双端兼容。
- 次要造型尺寸（六角螺母长度、卡套颈部过渡、阀体阶梯分配等）为工程经验映射，已加下限保护并逐条写入 `manifest.json.known_limits` 与 `README.md`，不改动样本册主安装尺寸与端口位置。
- 本地软件光栅器在当前 OCC 版本下 `View.Dump` 触发访问违例（环境问题，非构件问题），故交付预览采用 Gemini 云端 OCP 真实 B-Rep 渲染并本地解码核验；几何有效性已由 OCC `BRepCheck_Analyzer` 逐行验证。