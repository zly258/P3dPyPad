# 09 · 原厂构件 zip 仓库与保真度校验

本分册回答两个问题：**原厂脚本放在哪、怎么取用**，以及**怎么证明反编译源码
与原厂完全对齐**。

---

## 一、原厂构件的唯一真源是 zip

AutoCAD Plant 3D 把全部原厂脚本放在 `ContentScripts\variants.zip` 里，运行时按
`import` 需求取用。P3dPyPad 采用**同构**做法：

| 项 | 值 |
|---|---|
| 真源 zip | `plant3d_manifold/vendor_libs/vendor_py311.zip`（约 3.5 MB，3101 个模块） |
| 内含 | 全部 2930 个 A 级构件本体 + 运行时依赖闭包 + `components_manifest.json` |
| zip 内路径 | 与原厂一致，例如 `varmain/arcsub/cpbdsub/cpbd.py` |
| 环境变量覆盖 | `PLANT3D_MANIFOLD_VENDOR_LIB`（旧名 `PLANT3D_OCC_VENDOR_LIB` 仍兼容） |

### 1.1 按需取源码 / 执行

```python
from plant3d_manifold.catalog.vendor_store import get_vendor_store

store = get_vendor_store()
store.available          # True（zip 可用）
store.count()            # 2930
store.categories()       # [('01_支吊架_Supports', 56), ('02_设备_Equipment', 8), ...]
store.list_components(category="03_管件_PipeFittings", query="弯头")

store.source_for("cpbd")            # 源码文本（内存，不落盘）
store.find("cpbd")                  # {'stem','module','zh','group','category','entry'}

session, entry, shapes = store.run("cpbd")   # 直接从 zip 执行
```

### 1.2 磁盘缓存（可再生，不入 git）

GUI 目录树、编辑器、发布拷贝等功能需要**物理路径**，因此 `pyscripts/system_defaults/`
被降级为**可再生缓存**：启动 GUI 时由 `app_window._ensure_vendor_cache()` 自动物化；
删掉该目录不会丢东西，下次启动自动从 zip 重建。

```python
from plant3d_manifold.catalog.vendor_store import materialize, ensure_materialized

ensure_materialized()                  # 幂等；已存在且完整则直接返回
count, path = materialize(force=True)  # 强制重建，count = 2930
```

命令行等价物：

```powershell
python tools\sync_system_defaults.py            # 从 zip 物化到缓存目录
python -m plant3d_manifold --vendor-component cpbd --output-dir out/
```

### 1.3 三条取用路径的等价性

| 路径 | 入口 | 说明 |
|---|---|---|
| zip 按需 | `store.run(stem)` | 源码来自内存 |
| 磁盘缓存 | `run_script_in_sandbox(path)` | 源码来自 `pyscripts/system_defaults` |
| pyc 现场反编译 | `VariantsZipImporter` | 找不到源码 zip 时的回落路径 |

三者必须给出**完全一致**的实体数 / 端口数 / 成败。校验方式：

```powershell
python tools\verify_vendor_zip_components.py --workers 8
```

实测：**A 级 2930 个逐个比对，2930 / 2930 完全一致（100%）**，两边同为
PASS 2928 / FAIL 2。

---

## 二、"完全对齐原厂"的可量化判据

反编译源码能不能对齐原厂，**不能靠肉眼判断**。本仓库提供一条可复现的校验链：
把反编译出的 `.py` 用 **Python 3.11** 重新编译，再与原厂 `variants.zip` 里的
`.pyc` **逐指令比对**（跳转目标按指令序号归一，忽略 `EXTENDED_ARG` / `CACHE`）。

```powershell
# 需要一个 Python 3.11 解释器（官方安装或便携版均可，不要用 3.12，`dis` 指令表不同）
python tools\verify_vendor_bytecode.py --root "D:\植物3D原厂提取" `
  --py311 "C:\Python311\python.exe" --tiers A,C
```

当前结果（A 级 2930 + C 级依赖库 4319，共 7248 个模块）：

| 指标 | 数值 |
|---|---|
| 函数体与原厂字节码完全一致 | **7186（99.1%）** |
| 存在差异（等价写法，语义相同） | 61 |
| 无法还原（模块内含 class 定义） | 1（`aqa/varmap/varindex.py`） |

差异明细：`D:\植物3D原厂提取\reports\vendor_bytecode_cmp_A.json`

### 2.1 达成该保真度的引擎级修复

`plant3d_manifold/decompiler_py311.py`：

1. **模块级 import 还原**：按原厂字节码生成 `from varmain.xxx import *`，
   不注入人为的 `import sys` / `reload` 前导；
2. **关键字实参**：`f(a, D=1)` 还原成 `D=1`，不是 `**{...}`；
3. **链式赋值**：`a = b = x` 还原为一条链；
4. **通用布尔链**：按 CFG 路径枚举还原 `if A or B:` / `if A and B:`，并区分
   "嵌套 if"与"短路链"，避免分支被拍平、条件取反；
5. **try/except、默认值元组、模块级 import 绑定**等早期修复。

运行时需要的兼容垫片（`activate()` / `group()` / `param()` 等宿主隐式名字）
改由 `plant3d_manifold/runner/sandbox.py` 在**装载时注入**，源码本身保持原厂原样。

### 2.2 剩余 2 个失败不是反编译问题

`cpr5v_pofofofofof` / `cpr5y_pofofofofof` 经字节码对拍确认与原厂**逐指令一致**：
原厂脚本把 `L15=None`、`FN=None` 直接传给 `CPR5VCORRV`，而 `CP_CORRC` 对 `xL15`
没有 None 保护，默认参数下**原厂代码同样会抛 `TypeError`**。

---

## 三、批量验收命令

```powershell
# A 级沙箱批量（只测 A 级，2930 个）
python tools\batch_run_vendor_scripts.py --root "D:\植物3D原厂提取\scripts"

# 几何体检（实体有效性 / 悬空 / 包围盒）
python tools\audit_vendor_geometry.py --root "D:\植物3D原厂提取" --workers 12

# 外形比对（与原厂缩略图算 IoU，出 HTML 报告）
python tools\compare_vendor_shapes.py --root "D:\植物3D原厂提取" `
  --previews "D:\植物3D原厂提取\预览图" `
  --out-csv "D:\植物3D原厂提取\reports\外形比对.csv" `
  --out-html "D:\植物3D原厂提取\reports\外形比对报告.html" `
  --out-images "D:\植物3D原厂提取\reports\外形比对图" --workers 8 --isolate
```

当前基线（2026-12）：

| 指标 | 数值 |
|---|---|
| A 级沙箱通过 | 2928 / 2930（99.93%） |
| 几何体检异常 | 0 |
| 外形 IoU 可比样本 | 2927 / 2929 |
| 外形 IoU 均值 / 中位数 | 0.701 / 0.710 |
| IoU < 0.5 | 109（3.7%） |
| IoU < 0.3 | 5（0.2%） |

IoU 最低的一批集中在 `CSGH003~CSGH006`（弹簧吊架，0.165~0.174）与
`CPJO*`（Adapter，0.34~0.39）——这些是**已知需要单独调形**的族，
不是反编译错误（字节码对拍已证明源码与原厂一致）。

