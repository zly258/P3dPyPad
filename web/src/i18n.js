// -*- coding: utf-8 -*-
/**
 * P3dPyPad Web - 双语国际化 (i18n) 语言引擎 (中文 / English)
 * 支持用户手动切换与 LocalStorage 本地持久化记忆，默认按系统区域探测首选语言
 */

export const LANG_ZH = 'zh';
export const LANG_EN = 'en';

const STORAGE_KEY = 'p3dpypad_lang_pref';

let currentLang = LANG_ZH;
const listeners = [];

export const DICTIONARY = {
  // 顶部标题栏
  app_title: {
    zh: 'Plant 3D 仿真工作台',
    en: 'Plant 3D Simulation Studio'
  },
  chip_wasm: {
    zh: 'Manifold-3D WASM',
    en: 'Manifold-3D WASM'
  },
  lang_zh: { zh: '中文', en: '中文' },
  lang_en: { zh: 'English', en: 'English' },

  // 三模式切换
  mode_preview: {
    zh: '案例预览',
    en: 'Preview'
  },
  mode_preview_tip: {
    zh: '预览现有构件库三维模型 (点击即看外形)',
    en: 'Browse component library (click to preview 3D shape)'
  },
  mode_editor: {
    zh: '代码测试',
    en: 'Code'
  },
  mode_editor_tip: {
    zh: '自主编写与调试 Python 代码 (带语法高亮)',
    en: 'Write/edit Python code with syntax highlighting & test'
  },
  mode_block: {
    zh: '积木搭建',
    en: 'Blocks'
  },
  mode_block_tip: {
    zh: '拖拽积木节点可视化搭建参数化构件',
    en: 'Build parametric components visually with node blocks'
  },
  blk_sync_msg: {
    zh: '积木图已更新，当前代码为手改稿',
    en: 'Block graph updated; editor holds manual changes'
  },
  blk_sync_keep: {
    zh: '保留手改稿',
    en: 'Keep Manual'
  },
  blk_sync_overwrite: {
    zh: '用积木代码覆盖',
    en: 'Overwrite from Blocks'
  },
  blk_sync_backup: {
    zh: '下载备份',
    en: 'Backup'
  },

  // 积木模式左栏 4 标签文案
  blk_tab_palette: { zh: '积木库', en: 'Blocks' },
  blk_tab_python: { zh: 'Python', en: 'Python' },
  blk_tab_inspector: { zh: '属性', en: 'Props' },
  blk_tab_diagnostics: { zh: '诊断', en: 'Diags' },
  blk_py_copy: { zh: '复制', en: 'Copy' },
  blk_py_edit: { zh: '代码模式', en: 'Code Mode' },

  // 案例树状视图
  tree_search_placeholder: {
    zh: '搜索案例 (如 弯头 / 阀门 / CD)...',
    en: 'Search cases (e.g. Elbow / Valve / CD)...'
  },
  tree_search_title: {
    zh: '输入构件位号或中文关键字即时过滤',
    en: 'Filter by component ID or keyword'
  },
  btn_tree_collapse: {
    zh: '折叠',
    en: 'Collapse'
  },
  btn_tree_collapse_tip: {
    zh: '折叠全部目录',
    en: 'Collapse all folders'
  },
  btn_tree_expand: {
    zh: '展开',
    en: 'Expand'
  },
  btn_tree_expand_tip: {
    zh: '展开全部目录',
    en: 'Expand all folders'
  },
  btn_switch_to_edit: {
    zh: '编辑代码',
    en: 'Edit Code'
  },
  btn_switch_to_edit_tip: {
    zh: '切换到代码测试模式编辑当前构件',
    en: 'Switch to editor mode to edit current component'
  },
  preview_empty_tree: {
    zh: '未找到匹配的构件案例',
    en: 'No matching component cases found'
  },

  // 代码测试模式操作区
  search_placeholder: {
    zh: '搜索构件 (如 弯头 / 阀门 / CD)...',
    en: 'Search components (e.g. Elbow / Valve / CD)...'
  },
  search_title: {
    zh: '输入构件位号或中文关键字即时过滤',
    en: 'Filter by component ID or keyword'
  },
  btn_run: {
    zh: '运行 (F5)',
    en: 'Run (F5)'
  },
  btn_run_tip: {
    zh: '执行脚本建模 (快捷键 F5 或 Ctrl+Enter)',
    en: 'Execute modeling script (F5 or Ctrl+Enter)'
  },
  btn_reset: {
    zh: '重置',
    en: 'Reset'
  },
  btn_reset_tip: {
    zh: '重置代码为当前构件初始源码',
    en: 'Reset code to initial script source'
  },
  select_preset_title: {
    zh: '选择 pyscripts 构件脚本',
    en: 'Select component from pyscripts'
  },
  select_no_match: {
    zh: '未找到匹配构件',
    en: 'No matching components'
  },
  section_code: {
    zh: 'Python 源码',
    en: 'Python Source Code'
  },
  code_placeholder: {
    zh: '在此粘贴 AutoCAD Plant 3D 构件 Python 脚本代码...',
    en: 'Paste AutoCAD Plant 3D Python component script here...'
  },
  section_params: {
    zh: '尺寸参数',
    en: 'Dimensional Parameters'
  },
  params_empty: {
    zh: '该构件无需额外调节参数',
    en: 'No adjustable parameters for this component'
  },

  // 视口工具栏
  view_iso: { zh: '轴测', en: 'Iso' },
  view_iso_tip: { zh: '正交等轴测视角', en: 'Orthographic Isometric View' },
  view_top: { zh: '俯视', en: 'Top' },
  view_top_tip: { zh: '正交俯视图 (XY 平面)', en: 'Top View (XY Plane)' },
  view_front: { zh: '正视', en: 'Front' },
  view_front_tip: { zh: '正交正视图 (XZ 平面)', en: 'Front View (XZ Plane)' },
  view_side: { zh: '侧视', en: 'Side' },
  view_side_tip: { zh: '正交侧视图 (YZ 平面)', en: 'Side View (YZ Plane)' },
  view_fit: { zh: '居中', en: 'Fit' },
  view_fit_tip: { zh: '视口自适应居中缩放', en: 'Fit View to Model' },

  // 渲染模式
  render_shaded_edges: { zh: '着色边线', en: 'Shaded with Edges' },
  render_shaded: { zh: '实体着色', en: 'Shaded Only' },
  render_wireframe: { zh: '线框模式', en: 'Wireframe' },
  render_mode_tip: { zh: '切换渲染模式', en: 'Switch Render Mode' },

  // 加载提示
  loading_wasm: {
    zh: '正在加载 Manifold-3D 几何造型内核 (WASM)...',
    en: 'Loading Manifold-3D Geometry Kernel (WASM)...'
  },
  loading_kernel_ok: {
    zh: 'Manifold-3D 几何造型内核就绪！',
    en: 'Manifold-3D Geometry Kernel Ready!'
  },
  loading_modeling: {
    zh: '正在进行 Manifold-3D 实体造型...',
    en: 'Modeling Manifold-3D Solids...'
  },
  loading_meshing: {
    zh: '正在离散剖分 B-Rep 实体与边界特征线...',
    en: 'Tessellating B-Rep Solids and Feature Edges...'
  },
  loading_default: {
    zh: '正在处理中...',
    en: 'Processing...'
  },

  // 运行日志与状态
  log_title: { zh: '运行日志', en: 'Execution Logs' },
  badge_ready: { zh: '就绪', en: 'Ready' },
  badge_running: { zh: '运行中', en: 'Running' },
  badge_success: { zh: '成功', en: 'Success' },
  badge_error: { zh: '错误', en: 'Error' },
  btn_clear_log: { zh: '清空日志', en: 'Clear Logs' },
  btn_clear_log_tip: { zh: '清空全部日志', en: 'Clear All Log Entries' },
  btn_toggle_collapse: { zh: '收起', en: 'Collapse' },
  btn_toggle_expand: { zh: '展开', en: 'Expand' },
  btn_toggle_tip: { zh: '折叠或展开日志面板', en: 'Toggle Log Panel' },
  status_ready: { zh: '准备就绪', en: 'Ready' },
  status_log_cleared: { zh: '日志已清空', en: 'Logs cleared' },
  status_reading_script: {
    zh: '正在读取构件脚本: {name}...',
    en: 'Loading component script: {name}...'
  },
  status_catalog_loaded: {
    zh: '已加载 pyscripts 构件库资产 ({count} 个构件)',
    en: 'Loaded pyscripts component library ({count} components)'
  },
  status_model_completed: {
    zh: '构件 {name} 建模完成: 耗时 {time} ms | 面数 {faces} | 三角面 {triangles} | 包络 {bbox} | 端口 {ports} | 尺寸标注 {dims}',
    en: 'Component {name} modeling completed: Time {time} ms | Faces {faces} | Triangles {triangles} | Bounding Box {bbox} | Ports {ports} | Dimensions {dims}'
  },
  status_model_error: {
    zh: '执行错误: {msg}',
    en: 'Execution error: {msg}'
  },

  // Round 8: 帮助/测量/Solo/Ask4Dist
  btn_help: { zh: '帮助', en: 'Help' },
  btn_help_tip: { zh: '查看积木搭建、图元 API、表达式与测量说明', en: 'View Block Editor, Primitive API, Expression & Measure docs' },
  btn_measure: { zh: '测量', en: 'Measure' },
  btn_measure_tip: { zh: '交互测量：点击模型表面两点测量距离 (Esc 退出)', en: 'Interactive Measure: click two points on model (Esc to exit)' },
  btn_measure_clear: { zh: '清除', en: 'Clear' },
  btn_measure_clear_tip: { zh: '清除全部测量标注', en: 'Clear all measurement annotations' },
  btn_copy_log: { zh: '复制日志', en: 'Copy Log' },
  btn_copy_log_tip: { zh: '复制全部日志内容', en: 'Copy all log entries' },
  blk_ask4dist_label: { zh: '插入时询问尺寸 (Ask4Dist)', en: 'Ask Dimension on Insert (Ask4Dist)' },
  blk_ask4dist_tip: {
    zh: '@param(..., Ask4Dist=True)：在 Plant 3D 插入/放置构件时询问该尺寸；被 setLinearDimension 绑定的参数应勾选此项',
    en: '@param(..., Ask4Dist=True): Prompt for this dimension when inserting the component in Plant 3D; check for parameters bound to setLinearDimension'
  },
  blk_solo_btn: { zh: '👁 单独预览 (Solo)', en: '👁 Solo Preview' },
  blk_solo_exit: { zh: '恢复整图', en: 'Restore Full Graph' },
  blk_solo_banner_prefix: { zh: '正在单独预览节点：', en: 'Solo previewing node: ' },

  // 关于弹窗
  about_btn: { zh: '关于', en: 'About' },
  about_btn_tip: { zh: '查看项目介绍与赞助信息', en: 'Project info & sponsorship' },
  about_title: { zh: 'P3dPyPad', en: 'P3dPyPad' },
  about_subtitle: { zh: 'AutoCAD Plant 3D 参数化构件工作台', en: 'AutoCAD Plant 3D parametric component workbench' },
  about_version: { zh: '版本 v1.9.1 · GPL-3.0', en: 'Version v1.9.1 · GPL-3.0' },
  about_desc: {
    zh: '面向 AutoCAD Plant 3D 2019–2027 的参数化构件设计、热更新调试、Manifold-3D 离线建模与 WebAssembly 三维工作台。',
    en: 'Parametric component authoring, hot-reload debugging, Manifold-3D offline modeling and a WebAssembly 3D workbench for AutoCAD Plant 3D 2019–2027.'
  },
  about_lbl_home: { zh: '项目主页', en: 'Homepage' },
  about_lbl_gitee: { zh: 'Gitee 镜像', en: 'Gitee mirror' },
  about_lbl_license: { zh: '开源协议', en: 'License' },
  about_lbl_feedback: { zh: '问题反馈', en: 'Feedback' },
  about_lbl_downloads: { zh: '下载渠道', en: 'Downloads' },
  about_dl_github: { zh: 'GitHub Releases', en: 'GitHub Releases' },
  about_dl_baidu: { zh: '百度网盘（提取码 dnwm）', en: 'Baidu Netdisk (code: dnwm)' },
  about_dl_gitee: { zh: 'Gitee 镜像', en: 'Gitee mirror' },
  about_sponsor_title: { zh: '赞助支持', en: 'Sponsor' },
  about_sponsor_desc: {
    zh: '如果这个工具有用，欢迎赞助支持作者持续维护。完全自愿，不影响任何功能。',
    en: 'If this tool is useful, consider sponsoring the author. Completely voluntary; no features are locked.'
  },
  about_qr_cap: { zh: '支付宝扫码赞助', en: 'Scan with Alipay to sponsor' },
  about_afdian: { zh: '♥ 爱发电赞助', en: '♥ Sponsor via Afdian' },
  about_sponsor_note: { zh: '完全自愿，不影响任何功能', en: 'Completely voluntary · no features locked' },
  about_close: { zh: '关闭', en: 'Close' },
  about_copyright: { zh: '© 2026 zhangly1403 · GPL-3.0', en: '© 2026 zhangly1403 · GPL-3.0' }
};

/**
 * 分类名称双语对照表
 */
export const CATEGORY_NAMES_EN = {
  '01 法兰与垫片 (Flanges & Gaskets)': '01 Flanges & Gaskets',
  '02 管道管件 (Pipe Fittings)': '02 Pipe Fittings',
  '03 阀门与执行机构 (Valves & Actuators)': '03 Valves & Actuators',
  '04 仪表与取源 (Instruments)': '04 Instruments',
  '05 定制支吊架 (Custom Supports)': '05 Custom Supports',
  '06 工艺设备 (Equipment)': '06 Equipment',
  '07 特种管件 (Specialty)': '07 Specialty',
  '08 SHXI-LOK 卡套件 (SHXI-LOK Fittings & Valves)': '08 SHXI-LOK Fittings & Valves',
  '09 电缆桥架 (Cable Trays)': '09 Cable Trays',
  '10 PE 承插热熔管件 (PE Socket Fusion)': '10 PE Socket Fusion Fittings',
  '11 管骨架 PE 管件 (PE Electrofusion)': '11 PE Electrofusion Fittings',
  '12 玻璃钢管件 HG/T 21633 (FRP Fittings)': '12 FRP Fittings (HG/T 21633)',
  '13 佑利 UPVC/CPVC 管件 (YOULI UPVC/CPVC)': '13 YOULI UPVC/CPVC Fittings',
  '14 电力标准 CD/ZD 2010 支吊架 (Power Supports)': '14 Power Supports (CD/ZD 2010)',
  '15 化工标准 HG/T 21629 支吊架 (HG/T 21629 Supports)': '15 HG/T 21629 Supports',
  '99 其他构件 (Others)': '99 Others',
  '通用构件': 'General Components'
};

export function initLanguage() {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved === LANG_ZH || saved === LANG_EN) {
      currentLang = saved;
      return currentLang;
    }
  } catch (e) {
    // 忽略 localStorage 异常
  }

  const navLang = (navigator.language || navigator.userLanguage || '').toLowerCase();
  currentLang = navLang.startsWith('zh') ? LANG_ZH : LANG_EN;
  return currentLang;
}

export function getLanguage() {
  return currentLang;
}

export function setLanguage(lang) {
  if (lang !== LANG_ZH && lang !== LANG_EN) return;
  currentLang = lang;
  try {
    localStorage.setItem(STORAGE_KEY, lang);
  } catch (e) {
    // 忽略 localStorage 异常
  }
  for (const fn of listeners) {
    try {
      fn(currentLang);
    } catch (e) {
      console.warn('i18n listener error:', e);
    }
  }
}

export function onLanguageChange(fn) {
  if (typeof fn === 'function' && !listeners.includes(fn)) {
    listeners.push(fn);
  }
}

export function t(key, params = {}) {
  const item = DICTIONARY[key];
  if (!item) return key;
  let text = item[currentLang] || item[LANG_ZH] || key;
  if (params && typeof params === 'object') {
    for (const [k, v] of Object.entries(params)) {
      text = text.replace(new RegExp(`\\{${k}\\}`, 'g'), v);
    }
  }
  return text;
}
