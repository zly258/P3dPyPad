// -*- coding: utf-8 -*-
/**
 * 帮助与使用说明数据源（单源真相：自动汇总 ALL_NODES 图元字典 + FUNCTION_DOCS 函数白名单）
 */

import { ALL_NODES, NODE_GROUPS } from './registry.js';
import { FUNCTION_DOCS } from './expr.js';

const CATEGORY_MAP = Object.fromEntries(NODE_GROUPS.map(c => [c.id, c]));

/**
 * 返回全部内置图元/节点参考清单（由 registry.js 自动生成）
 */
export function getPrimitiveReferenceList() {
  return ALL_NODES.map(def => {
    const cat = CATEGORY_MAP[def.group];
    const paramNames = (def.params || [])
      .filter(p => p.kind !== 'hidden')
      .map(p => `${p.key}${p.default !== undefined ? `=${p.default}` : ''}`);
    return {
      type: def.type,
      title: def.title,
      titleEn: def.titleEn || def.title,
      api: def.apiName || def.api || def.type,
      category: def.group,
      categoryLabel: cat ? cat.label : def.group,
      summary: def.summary || '',
      basePoint: def.basePoint || '原点 (0,0,0)',
      axis: def.axis || '默认局部坐标系',
      params: paramNames,
      inputs: (def.inputs || []).map(i => `${i.id}:${i.type}`),
      outputs: (def.outputs || []).map(o => `${o.id}:${o.type}`)
    };
  });
}

/**
 * 按关键字过滤图元/节点 API 参考
 */
export function searchHelpPrimitives(query = '') {
  const q = String(query || '').trim().toLowerCase();
  const list = getPrimitiveReferenceList();
  if (!q) return list;
  return list.filter(item =>
    item.title.toLowerCase().includes(q) ||
    item.titleEn.toLowerCase().includes(q) ||
    item.api.toLowerCase().includes(q) ||
    item.type.toLowerCase().includes(q) ||
    item.summary.toLowerCase().includes(q) ||
    item.categoryLabel.toLowerCase().includes(q)
  );
}

/**
 * 返回真实 Plant 3D 表达式函数白名单参考表（由 expr.js 自动生成）
 */
export function getFunctionReferenceList() {
  return FUNCTION_DOCS.map(fn => ({ ...fn }));
}

/**
 * 返回帮助弹窗的结构化标签页内容
 */
export function getHelpSections(lang = 'zh') {
  const isEn = lang === 'en';
  return [
    {
      id: 'quickstart',
      title: isEn ? 'Quick Start & Shortcuts' : '快速上手与快捷键',
      items: isEn
        ? [
            { heading: '3-Step Workflow', body: '1) Pick a built-in block template from the toolbar dropdown or drag blocks from Block Library onto the canvas; 2) Connect solid/profile ports and edit parameters/ACI colors in Inspector; 3) Press F5 (or click Run) to compile Python and render 3D.' },
            { heading: 'Canvas Operations', body: 'Drag nodes (16px snap + alignment guides), wheel to zoom, drag blank canvas to pan, double-click any edge to delete it directly (supports Undo), or right-click / select and press Delete.' },
            { heading: 'Shortcuts', body: 'F5: Run 3D preview · Ctrl/Cmd+Z: Undo · Ctrl/Cmd+Y / Ctrl+Shift+Z: Redo · Delete: Remove selected node/edge · Esc: Cancel wire / Exit Measure mode.' }
          ]
        : [
            { heading: '三步上手流程', body: '1) 在顶部下拉加载内置积木模板，或从左侧「积木库」双击/拖拽添加节点；2) 连接实体/截面端口并在「属性/参数」中修改尺寸与 ACI 颜色；3) 按 F5 或点击「运行」实时生成 Python 并渲染 3D 实体。' },
            { heading: '画布与连线交互', body: '拖拽节点自动 16px 吸附并显示对齐参考线；滚轮缩放、拖拽空白处平移；双击任意连线可直接删除（支持 Ctrl+Z 撤销），也可右键选择「删除连线」或选中后按 Delete 键删除。' },
            { heading: '常用快捷键', body: 'F5：运行 3D 预览 · Ctrl/Cmd+Z：撤销 · Ctrl/Cmd+Y / Ctrl+Shift+Z：重做 · Delete：删除选中节点或连线 · Esc：取消连线或退出测量模式。' }
          ]
    },
    {
      id: 'blocks',
      title: isEn ? 'Blocks, Color & Units' : '积木、颜色与单位约定',
      items: isEn
        ? [
            { heading: 'Length & Angle Units', body: 'All lengths are in millimeters (mm). Node rotation/arc angles (rotX/rotY/rotZ, ARC3D A) use degrees (deg). Expression trig functions sin/cos/tan/asin/acos/atan/atan2 use radians (rad) — use asRadiants(deg) and asDegrees(rad).' },
            { heading: 'ACI Entity Color (setColor)', body: 'Any solid or boolean node supports optional AutoCAD Color Index (ACI 1–255). When set, generated Python emits o_xxx.setColor(N); leave empty for default material.' },
            { heading: 'Single-Consumer & Validation', body: 'Each solid/profile output can be consumed by at most one boolean or LOFT operation (Plant 3D erases consumed operands). Check the Diagnostics tab for real-time errors and one-click fixes.' },
            { heading: 'Ask Dimension on Insert (Ask4Dist)', body: 'Checking "Ask Dimension on Insert (Ask4Dist)" on a top-level @param emits Ask4Dist=True, prompting the user for that dimension when placing the component in Plant 3D. Always enable it for parameters bound to setLinearDimension.' },
            { heading: 'Single-Node Solo Preview', body: 'Right-click any solid, boolean, or transform node (or click Solo Preview in Inspector) to preview only that node and its upstream dependencies in 3D without altering the main graph. Press Esc or click Restore Full Graph to exit.' },
            { heading: 'Connection Ports (setPoint)', body: 'Add "Connection Port (setPoint)" blocks manually from the Block Library to define flange/pipe mating points and unit normal vectors (e.g. (0,0,0) facing (-1,0,0) and (L,0,0) facing (1,0,0)).' },
            { heading: 'Inspector Primitive Info & Quick Locate', body: 'Select any node to view its complete Primitive Info card in the Props tab (API signature, base point, axis, parameters, ports, validation rules, and ACI color). Use the top Quick Search box (Chinese/API/aliases) to jump to & cycle matching nodes on the canvas or add missing primitives in one click.' }
          ]
        : [
            { heading: '长度与角度单位约定（重要）', body: '所有长度默认毫米（mm）。节点变换与弧角参数（rotX/rotY/rotZ、ARC3D 的 A）使用角度制（deg）；表达式三角函数 sin/cos/tan/asin/acos/atan/atan2 使用弧度制（rad），请使用 asRadiants(deg) 与 asDegrees(rad) 换算。' },
            { heading: '积木颜色设置（ACI 1~255）', body: '所有生成实体与布尔节点均支持设置 AutoCAD 颜色索引（ACI 1~255）。设置后节点头部显示色块，生成代码自动附带 o_xxx.setColor(N)；保持「默认」则不生成 setColor。' },
            { heading: '端口校验与诊断', body: '实体/截面输出在布尔或 LOFT 中为单次消费（被消费后自动 erase()）。右侧「诊断」面板会实时检查环路、端口类型、负尺寸与非法 ACI 颜色。' },
            { heading: '插入时询问尺寸 (Ask4Dist)', body: '在顶层参数表 @param 中勾选「插入时询问尺寸 (Ask4Dist)」会生成 Ask4Dist=True，表示在 AutoCAD Plant 3D 插入/放置该构件时向用户询问该尺寸；凡被 setLinearDimension 绑定的主控尺寸参数应勾选此项。' },
            { heading: '单节点单独预览 (Solo)', body: '右键任意实体/布尔/变换节点，或在右侧属性面板点击「单独预览 (Solo)」，可仅渲染该节点及其上游依赖子图，方便逐步排查复杂构件；不修改主图或历史栈，按 Esc 或点击「恢复整图」即可退出。' },
            { heading: '连接端口 (setPoint) 配置', body: '如需为构件定义管道连接口，请从积木库拖入「连接端口 (setPoint)」节点并填写端口坐标与单位法向向量（例如入口 (0,0,0) 朝 (-1,0,0)，出口 (L,0,0) 朝 (1,0,0)）。' },
            { heading: '属性面板「图元信息」与快速搜索定位', body: '选中任意节点即可在左侧「属性」标签展开查看该图元的完整资料卡（API 签名、基准点/轴向、参数单位与默认值、端口定义、校验规则及 ACI 着色说明）；顶部搜索框支持按中文/API 名/别名实时搜索全部图元，画布已有时自动居中高亮并支持循环定位，画布尚无时可一键添加到画布。' }
          ]
    },
    {
      id: 'measure_export',
      title: isEn ? 'Measure Tool & Export' : '3D 测量工具与导出',
      items: isEn
        ? [
            { heading: 'Interactive 3D Measure', body: 'Click Measure in the 3D viewport toolbar (pointer cursor stays normal), hover to preview port/vertex snap highlights (ports take priority over vertices), and left-click two points for exact distance (mm) and ΔX/ΔY/ΔZ. Dragging still orbits freely; press Esc to exit.' },
            { heading: 'Model Info & Axis Gizmo', body: 'Bounding box (X×Y×Z mm), face/triangle counts, and port/dimension counts are reported directly in the bottom execution log. The transparent bottom-left XYZ axis gizmo rotates in real time in all modes.' },
            { heading: 'Export & Code Sync', body: 'Export .py (Plant 3D compatible Python 2.7/3), .p3d.json (re-importable block graph), or inspect live Python in the left Python tab. Manual edits in Code mode are protected from silent overwrite.' }
          ]
        : [
            { heading: '3D 交互式测量', body: '点击视口工具条「测量」按钮（保持普通指针光标），悬停模型实时高亮吸附环与预览虚线（优先吸附端口 > 顶点），依次左键点击两点即可按吸附精确坐标测量距离（mm）及 ΔX/ΔY/ΔZ 分量。拖拽仍可自由旋转视角，按 Esc 退出。' },
            { heading: '模型信息与左下角坐标轴', body: '当前模型包围盒（X×Y×Z mm）、面数、三角面与端口数量统一输出在底部运行日志中；左下角透明 XYZ 坐标轴在所有模式下始终可见并随视角同步旋转。' },
            { heading: '导出与代码同步', body: '支持导出 Plant 3D 兼容 .py 脚本与可还原的 .p3d.json 工程文件，亦可在左侧「Python」标签随时浏览或复制代码；代码模式手改稿受状态机保护，不会被静默覆盖。' }
          ]
    }
  ];
}
