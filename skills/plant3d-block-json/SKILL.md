---
name: plant3d-block-json
description: P3dPyPad 积木建模器 `.p3d.json`（Schema v1.2.0）参数化构件图生成与 Node 端全链路校验技能。当用户需要新建、修改或批量审查 `web/public/block_templates/*.p3d.json`（及同步 `web/src/block/templates.js`）、编写节点图 DAG / 表达式 / 变换 / 布尔 / 端口标注、或使用 `web/src/block/validator.js` + `codegen.js` + `kernel.js` 做无头几何与端口校验时使用。
---

# P3dPyPad 积木 JSON（`.p3d.json`）生成与校验指南

本技能专注 **P3dPyPad Web 积木建模器 JSON 图文档**（Schema `1.2.0`），与面向 Plant 3D 真机 Python 脚本交付的 `plant3d-python-cad-generator` 职责解耦。

## 1. 一键无头校验命令（强制门禁）

在仓库根目录执行（复用真实 `validator.js`、`codegen.js`、`transpiler.js`、`kernel.js`）：

```bash
# 校验全部内置模板并核对与 web/src/block/templates.js 完全一致
node skills/plant3d-block-json/scripts/validate_block_json.mjs --all-templates --sync-check

# 校验单个或指定文件，并打印各色壳体明细与端口坐标/方向
node skills/plant3d-block-json/scripts/validate_block_json.mjs web/public/block_templates/FLANGE_PAIR_BOLTED.p3d.json --detail

# 校验任意目录
node skills/plant3d-block-json/scripts/validate_block_json.mjs 路径/到/目录 --detail
```

判定标准：
- `validateGraph(doc)` 错误数必须为 `0`；警告须逐条确认是否合理。
- `generatePython(doc)` 成功产出兼容 Python 2.7 / 3 的脚本，不得含 `.scaleXYZ` / `.clone(` / `.copy(` / `.scale(`。
- `runPlant3dScript(code, {}, kernel)` 返回 `success: true`，包围盒、壳体数、各色分件与端口位置/外法向必须符合设计意图（`ERRORS=0` 只是底线，**必须人工/脚本核对 `--detail` 壳体位置是否悬空或错位**）。
- 修改内置模板时，`web/public/block_templates/<NAME>.p3d.json` 与 `web/src/block/templates.js` **必须逐字段同步**（由 `--sync-check` 与 `web/tests/block_ui_state.test.mjs` 强制校验）。

## 2. 文档顶层 Schema（`1.2.0`）

```json
{
  "schemaVersion": "1.2.0",
  "meta": {
    "funcName": "MY_PART",
    "group": "PipeFittings",
    "tooltipShort": "中文短标题",
    "tooltipLong": "English Long Tooltip",
    "lengthUnit": "mm",
    "ports": 2,
    "firstPortEndtypes": "FL",
    "defaultId": "MY_PART"
  },
  "parameters": [
    {
      "name": "D",
      "type": "LENGTH",
      "default": 114.3,
      "group": "MainDimensions",
      "groupTooltip": "主要尺寸",
      "tooltipShort": "管外径",
      "tooltipLong": "Pipe OD",
      "ask4Dist": false
    }
  ],
  "nodes": [],
  "edges": [],
  "viewport": { "x": 24, "y": 24, "zoom": 1 }
}
```

关键字段规则：
- `funcName` 与顶层参数 `name`、局部变量名均须符合 Python 标识符且避开关键字及 `s`、`ID`、`kw`（`@param(ID=...)` 与 `PnP3dACPAdapter.arx` 保留名冲突）。
- `meta.ports` 必须为 `0~9` 整数（`codegen.js` 统一输出字符串 `Ports="N"` 对齐 XML 属性规范；注：Plant 3D 2019/2026 实测整数 `Ports=N` 本身不阻断注册）。
- `meta.tooltipShort`、`meta.tooltipLong` 及各参数 tooltip **禁止含未转义 `<`、`>`、`&`**（防破坏 `variants.xml`）。
- `meta.group === "Support"` 时 `firstPortEndtypes` 应留空 `""`，不要设为 `"FL"`。
- `codegen.js` 必须把 `from varmain.custom import *` 写在 `from varmain.primitiv import *` 之后，且装饰器固定按 `@activate` → `@group` → `@param` 顺序输出（否则注册器报 `TypeError: activate()() takes at least 1 argument (0 given)` 或分组错位）。
- `parameters[].type` 仅允许 `LENGTH`、`ANGLE`、`INT`、`STRING`；数值参数 `default` 必须为有限数。
- `nodes[].type` 必须来自 `web/src/block/registry.js` 的 43 类节点（详见下节）。
- `edges[]` 格式：`{ "id": "e1", "from": "<nodeId>", "fromPort": "out", "to": "<nodeId>", "toPort": "base" }`。
- `nodes[].props` 中的数值/坐标表达式一律写成**字符串**（如 `"D / 2.0"`、`"90.0"`）。

## 3. 全量 43 类节点分组速查

| 分组 | 节点类型 |
| :--- | :--- |
| `native` | `prim.box`, `prim.cylinder`, `prim.cone`, `prim.torus`, `prim.halfsphere`, `prim.pyramid` |
| `ext_elbow` | `ext.arc3d`, `ext.arc3d2`, `ext.arc3ds` |
| `ext_head` | `ext.ellipsoidhead`, `ext.ellipsoidhead2`, `ext.torispherichead`, `ext.torispherichead2`, `ext.torisphericheadh` |
| `ext_sphere` | `ext.sphere`, `ext.spheresegment`, `ext.ellipsoidsegment` |
| `ext_transition` | `ext.roundrect`, `ext.ellipse`, `ext.loft`, `ext.loft_pair` |
| `var_basic` | `basic.pipe`, `basic.cornerbox`, `basic.con_of`, `basic.con_om`, `basic.con_mj`, `basic.con_pl` |
| `structural` | `struct.cste`, `struct.adapt_sq2ro`, `struct.adapt_sq2sq`, `struct.fastener` |
| `transform` | `xform.transform`, `xform.translate`, `xform.rotate_x`, `xform.rotate_y`, `xform.rotate_z` |
| `boolean` | `bool.unite`, `bool.subtract`, `bool.intersect` |
| `annotation` | `port.point`, `dim.linear` |
| `logic` | `logic.var`, `logic.query_param` |

端口与拓扑铁律：
1. **单消费约束**：同一 `solid` 或 `profile` 输出端口原则上只能连入一个消费节点（禁止把同一个保留部件同时连作 `unite` 的 `base` 与另一个节点的 `tool`）；需要多个相同零件（如 4 颗螺栓）时，须分别建实例节点。
2. **布尔与放样释放**：`codegen.js` 自动在 `bool.subtract` 发出 `o_base.subtractFrom(o_tool); o_tool.erase()`，在 `ext.loft` 发出 `e1.erase(); e2.erase()`；不要把永久零件接到 `tool` 口。
3. **变换顺序**：`xform.transform` 固定按 `.rotateX(rotX).rotateY(rotY).rotateZ(rotZ).translate((tx, ty, tz))` 顺序发射，旋转始终绕原点先于平移。

## 4. 高频轴向与参数防坑表（实测核准）

| 原语 / 节点 | 原生生长轴向与基准 | 高频错误与正确写法 |
| :--- | :--- | :--- |
| `BOX` (`prim.box`) | 质心 `(0,0,0)`；**`L→Y`，`W→Z`，`H→X`** | 容易按直觉把 `L/W/H` 当 `X/Y/Z`；需要角点 `(0,0,0)` 且 `L/W/H→X/Y/Z` 时优先用 `basic.cornerbox` |
| `CYLINDER` / `CONE` / 封头 | 底面圆心 `(0,0,0)`，沿 **`+Z`** 生长 | 沿 `+X` 管道轴线布置时须 `rotY: "90.0"`；`CONE` 的偏心距 `E` 在 `.rotateY(90)` 后沿 **`-Z`** 偏移 |
| `ARC3D` / `ARC3D2` / `ARC3DS` | 原点 `(0,0,0)` 为**切线交点**，在 XY 平面弯曲；圆心在 `(T, R, 0)`（$T=R\tan(A/2)$） | **`D`、`D2` 传管外半径（`OD / 2.0`）而非直径**；须 `R > max(D, D2)`；90° 弯头**零平移**，端口为 `(R, 0, 0)→(1, 0, 0)` 与 `(0, R, 0)→(0, 1, 0)` |
| `CSTE_H/T/RECT/F/Z` (`struct.cste`) | 原生沿 **`+X`** 轴生长 | **竖向立柱（沿 `+Z`）须 `rotY: "-90.0"`**；向下悬伸用 `rotY: "90.0"` |
| `CBOLT6_001` (`struct.fastener`) | 原生沿 **`+X`** 轴生长（头 `[0, headH]`，杆 `[headH, headH+L]`，`headH=0.65*D`） | 沿 `+X` 穿法兰时 **`rotY: "0.0"`**，只需 `tx: "-headH"`；误加 `rotY: "90.0"` 会转成沿 **`-Z` 竖直挂在法兰外**！地脚螺栓（头朝上、杆朝下）才用 `rotY: "90.0", tz: "BASE_T + headH"` |
| `xform.transform` 颜色 | 通过节点 `props.color`（ACI `1..255`）设置 | 异色零件不要跨色 `uniteWith`；未设色保持默认灰 |

## 5. 表达式白名单（`web/src/block/expr.js`）

- 禁止 `eval`、`__`、未白名单函数；三角函数均为**弧度制**。
- 允许常量：`pi`。
- 允许函数：`sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `atan2`, `sqrt`, `asRadiants`（别名 `radians`）, `asDegrees`（别名 `degrees`）, `abs`, `min`, `max`, `pow`, `exp`, `log`, `floor`, `ceil`, `round`, `hypot`, `areEqual`。

## 6. 新增/修改模板标准流程

1. 编写或修改 `web/public/block_templates/<NAME>.p3d.json`（含 `meta`、`parameters`、`nodes`、`edges`、`viewport`）。
2. 如为内置模板，同步更新 `web/src/block/templates.js` 中对应条目。
3. 运行：
   ```bash
   node skills/plant3d-block-json/scripts/validate_block_json.mjs --all-templates --sync-check
   node skills/plant3d-block-json/scripts/validate_block_json.mjs web/public/block_templates/<NAME>.p3d.json --detail
   ```
4. 逐项核对 `--detail` 输出的**各色壳体数量、包围盒范围与端口坐标/方向**（例如：双法兰螺栓是否沿 `+X`、支架肋板是否与背板/顶板熔合为 1 壳体）。
5. 回归全套 Web 测试：`node --test web/tests/*.test.mjs`。
