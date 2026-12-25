# P3dPyPad 配置与脚本规范

[English](./SCRIPT-GUIDE.en.md) | [返回 README](../README.md)

### 构建与运行环境变量

| 变量名 | 作用域 | 说明 |
|---|---|---|
| `CAD_LIB_2019` | MSBuild (`Directory.Build.props`) | 指定 AutoCAD 2019-2024 托管库目录（`accoremgd`、`acdbmgd`、`acmgd`、`AdWindows`）。 |
| `CAD_LIB_2026` | MSBuild (`Directory.Build.props`) | 指定 AutoCAD 2025-2027 (.NET 8.0) 托管库目录。 |
| `PLANT3D_LIB_2019` | MSBuild (`Directory.Build.props`) | 指定 Plant 3D 库目录（`PLNT3D`）。 |
| `PORT` | Web 工作台 (`web/server.js`) | 覆盖默认本地 HTTP 监听端口（默认 `3000`）。 |
| `PLANT3D_MANIFOLD_VENDOR_LIB` | Manifold 离线工作台 | 指定「原厂构件脚本源码包」`vendor_py311.zip` 的路径；默认使用内置 `plant3d_manifold/vendor_libs/vendor_py311.zip`（旧名 `PLANT3D_OCC_VENDOR_LIB` 仍兼容）。 |

### 原厂构件脚本的按需加载（与 Plant 3D 同构）

AutoCAD Plant 3D 把全部构件脚本放在 `ContentScripts/variants.zip` 里，运行时按
`import` 需求取用。Manifold 离线工作台采用同样的做法：

1. `plant3d_manifold/vendor_libs/vendor_py311.zip` —— 原厂 `varmain.*` / `aqa.*` 的
   **反编译源码**（保留完整包层级，按**原厂模块路径**存放），沙箱按需解压执行，
   不再每次现场反编译 `.pyc`；
2. 找不到源码包时自动回落到 `variants.zip` 现场反编译，行为不变；
3. 反编译失败（stub）的模块不进源码包，仍由回落路径用备用包补齐。

源码包里除公共库外，还收录了**全部 2930 个 A 级构件本体**（如
`varmain/arcsub/cpbdsub/cpbd.py`），并附 `components_manifest.json` 记录
stem → 模块路径 / 中文名 / 分类 / 原厂分组。`plant3d_manifold.catalog.vendor_store`
按需取用：

```python
from plant3d_manifold.catalog.vendor_store import get_vendor_store

store = get_vendor_store()
store.count()                      # 2930
store.categories()                 # [('01_支吊架_Supports', 56), ...]
store.source_for("cpbd")           # 取源码（内存，不落盘）
session, entry, shapes = store.run("cpbd")   # 直接从 zip 执行
```

> **`pyscripts/system_defaults/` 不再纳入版本库** —— 它只是 GUI 目录树用的
> **可再生缓存**，启动时从 zip 自动物化，删掉会自动重建。仓库里不再铺开
> 2930 个散文件。

```powershell
# 从 zip 取用并渲染某个原厂构件
python -m plant3d_manifold --vendor-component cpbd --output-dir out/

# 重建磁盘缓存（GUI 启动时也会自动做）
python tools\sync_system_defaults.py
```

重新生成源码包：

```powershell
# 从已提取的原厂脚本目录重建：2930 个 A 级构件本体 + 运行时依赖闭包
# （会重写 plant3d_manifold/vendor_libs/vendor_py311.zip）
python tools\build_vendor_component_zip.py --src "D:\植物3D原厂提取"

# 校验「源码包加载」与「现场反编译加载」几何一致
python tools\verify_vendor_zip_equivalence.py --root "D:\植物3D原厂提取\scripts" --limit 40

# 只测 A 级：逐个对比「从 zip 执行」与「从磁盘散文件执行」的结果
python tools\verify_vendor_zip_components.py --workers 8
```

### 反编译保真度：对拍原厂字节码

反编译源码能不能"完全对齐原厂"，不能靠肉眼判断。本仓库提供一条可量化的
校验链：把反编译出来的 `.py` 用 **Python 3.11** 重新编译，再与原厂 `variants.zip`
里的 `.pyc` 逐指令比对（跳转目标按指令序号归一，忽略 `EXTENDED_ARG`/`CACHE`）。

```powershell
# 需要一个 Python 3.11 解释器（官方安装或便携版均可，不要用 3.12，`dis` 指令表不同）
python tools\verify_vendor_bytecode.py --root "D:\植物3D原厂提取" `
  --py311 "C:\Python311\python.exe" --tiers A,C
```

当前结果（A 级 2930 + 依赖库 4319，共 7248 个模块）：

| 指标 | 数值 |
|------|------|
| 函数体与原厂字节码完全一致 | **7186 / 7248（99.1%）** |
| 存在差异（等价写法，语义相同） | 61 |
| 无法还原（模块内含 class 定义） | 1（`aqa/varmap/varindex.py`） |

为达成这个保真度，`plant3d_manifold/decompiler_py311.py` 做了这些引擎级修复：

1. **模块级 import 还原**：按原厂字节码生成 `from varmain.xxx import *`，不再
   注入 `import sys` / `reload` 兼容前导，模块级与原厂一致；
2. **关键字实参**：`f(a, D=1)` 还原成 `D=1` 而不是 `**{...}`；
3. **链式赋值**：`a = b = x` 还原成一条链式赋值；
4. **if/else 结构**：短路链（`if A or B:` / `if A and B:` / 混合）按 CFG 路径
   枚举还原成完整布尔表达式，并区分"嵌套 if"与"短路链"，避免分支被拍平；
5. **try/except、默认值元组、模块级 import 绑定**等早期修复。

运行时需要的兼容垫片（`activate()` / `group()` / `param()` 等宿主隐式名字）
改由 `plant3d_manifold/runner/sandbox.py` 在装载时注入，源码本身保持原厂原样。

A 级构件的回归（只跑 A 级，2930 个脚本）：

```powershell
python tools\batch_run_vendor_scripts.py --root "D:\植物3D原厂提取\scripts"
python tools\audit_vendor_geometry.py --root "D:\植物3D原厂提取" --workers 12
```

结果：**PASS 2928 / 2930（99.93%）**，几何体检异常 **0** 个。
剩余 2 个失败（`cpr5v_pofofofofof.py`、`cpr5y_pofofofofof.py`）经字节码对拍确认
其反编译源码与原厂**逐指令一致**，是原厂脚本自身默认参数为 `None` 所致。

同一批 A 级构件从 `vendor_py311.zip` 按需取用执行，结果与磁盘散文件**完全一致**
（2930 / 2930 逐个比对实体数、端口数与成败，100% 相同，PASS 2928 / 2930）：

```powershell
python tools\verify_vendor_zip_components.py --workers 8
```

### 双端脚本兼容规范

为保证脚本同时在 AutoCAD Plant 3D (Python 2.7/3.x) 与 Manifold 离线环境 (Python 3.x) 中稳定运行，请遵守以下约定：

1. 在每个脚本前 7 行声明 UTF-8 编码头：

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

2. `setLinearDimension` 严格传入 3 个位置参数 `(code, start_point, end_point)`，禁止使用关键字参数：

```python
s.setLinearDimension("L", (0.0, 0.0, -r_flange), (L, 0.0, -r_flange))
```

### GitHub Pages 自动部署

当推送到 `main` 分支并涉及 `web/**` 或 `.github/workflows/pages.yml` 变更时，[.github/workflows/pages.yml](../.github/workflows/pages.yml) 会自动将 `web/` 目录发布至 GitHub Pages。
