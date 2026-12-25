#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成 pyscripts/index.html 离线交互式自定义扩展元件库浏览器。

从 pyscripts/custom_scripts/CATALOG_INDEX.csv 及各构件同名 .csv / _iso.png
生成单文件交互式 HTML，支持：
- 按大类（法兰/管件/阀门/仪表/支吊架/设备/特殊件）与 Plant3DGroup 筛选
- 关键词实时检索（脚本名、中文描述、标准号、规格）
- 卡片缩略图预览与点击弹窗查看完整规格表、参数与 TESTACPSCRIPT 命令
"""
import csv
import json
import os
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PYSCRIPTS = REPO / "pyscripts"
CUSTOM_ROOT = PYSCRIPTS / "custom_scripts"
INDEX_CSV = CUSTOM_ROOT / "CATALOG_INDEX.csv"
OUT_HTML = PYSCRIPTS / "index.html"

CATEGORY_LABELS = {
    "01_flanges": "01 法兰与垫片",
    "02_pipe_fittings": "02 管道管件",
    "03_valves": "03 阀门与执行机构",
    "04_instruments": "04 仪表与取源",
    "05_supports": "05 定制支吊架",
    "06_equipment": "06 工艺设备",
    "07_specialty": "07 特种管件",
    "08_shxi_lok": "08 SHXI-LOK 卡套件",
    "09_cable_tray": "09 电缆桥架",
    "10_PE_socket_fusion": "10 PE 承插热熔管件",
    "11_PE_pipe_rack": "11 管骨架 PE 管件",
    "12_FRP_HGT21633": "12 玻璃钢管件 (HG/T 21633)",
    "13_GF_Hershey": "13 GF / Hershey 塑料管件",
}


def load_catalog_items():
    items = []
    if not INDEX_CSV.is_file():
        raise FileNotFoundError(f"未找到索引文件: {INDEX_CSV}")
    with open(INDEX_CSV, "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            cat = row["Category"].strip()
            code = row["ComponentCode"].strip()
            csv_rel = row["CatalogCSV"].strip()
            csv_path = CUSTOM_ROOT / csv_rel
            spec_headers = []
            spec_rows = []
            if csv_path.is_file():
                with open(csv_path, "r", encoding="utf-8", newline="") as cf:
                    cr = csv.reader(cf)
                    all_r = list(cr)
                    if all_r:
                        spec_headers = all_r[0]
                        spec_rows = all_r[1:21]
            items.append({
                "cat": cat,
                "catLabel": CATEGORY_LABELS.get(cat, cat),
                "code": code,
                "desc": row["ShortDesc"].strip(),
                "group": row["Plant3DGroup"].strip(),
                "ports": row["Ports"].strip(),
                "rows": int(row.get("SpecRows") or 0),
                "source": row.get("DataSource", "").strip(),
                "img": "custom_scripts/" + row["PreviewPNG"].strip().replace("\\", "/"),
                "script": "custom_scripts/" + row["ScriptFile"].strip().replace("\\", "/"),
                "headers": spec_headers,
                "specs": spec_rows,
            })
    return items


def build_html():
    items = load_catalog_items()
    supports_count = sum(1 for _ in (PYSCRIPTS / "supports").rglob("*.py")) if (PYSCRIPTS / "supports").is_dir() else 0
    payload = json.dumps(items, ensure_ascii=False)
    cats = sorted({(it["cat"], it["catLabel"]) for it in items})
    cat_buttons = "\n".join(
        f'<button class="chip" data-cat="{c}">{lbl} <span class="cnt">{sum(1 for x in items if x["cat"]==c)}</span></button>'
        for c, lbl in cats
    )

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>P3dPyPad 通用自定义扩展元件库与等级库浏览手册</title>
<style>
  :root {{
    --bg: #f4f6f9;
    --card: #ffffff;
    --text: #1e293b;
    --muted: #64748b;
    --accent: #2563eb;
    --accent-soft: #eff6ff;
    --border: #e2e8f0;
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: "Microsoft YaHei", "Segoe UI", sans-serif; background: var(--bg); color: var(--text); }}
  header {{ background: linear-gradient(135deg, #1e3a8a, #2563eb); color: #fff; padding: 20px 28px; }}
  header h1 {{ margin: 0 0 6px; font-size: 22px; }}
  header p {{ margin: 0; opacity: 0.9; font-size: 13px; }}
  .toolbar {{ position: sticky; top: 0; z-index: 10; background: #fff; border-bottom: 1px solid var(--border); padding: 12px 28px; display: flex; flex-wrap: wrap; gap: 10px; align-items: center; }}
  .search-box {{ flex: 1 1 280px; max-width: 420px; padding: 8px 12px; border: 1px solid var(--border); border-radius: 6px; font-size: 14px; }}
  .chips {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .chip {{ border: 1px solid var(--border); background: #fff; color: var(--text); padding: 6px 12px; border-radius: 999px; font-size: 12px; cursor: pointer; }}
  .chip.active {{ background: var(--accent); color: #fff; border-color: var(--accent); }}
  .chip .cnt {{ opacity: 0.75; margin-left: 4px; }}
  .stats {{ padding: 10px 28px 0; font-size: 13px; color: var(--muted); }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; padding: 16px 28px 40px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; overflow: hidden; cursor: pointer; transition: transform .15s, box-shadow .15s; display: flex; flex-direction: column; }}
  .card:hover {{ transform: translateY(-2px); box-shadow: 0 8px 20px rgba(15, 23, 42, 0.08); border-color: #93c5fd; }}
  .thumb {{ background: #fff; height: 185px; display: flex; align-items: center; justify-content: center; border-bottom: 1px solid var(--border); padding: 8px; }}
  .thumb img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
  .card-body {{ padding: 12px 14px; flex: 1; display: flex; flex-direction: column; gap: 6px; }}
  .code {{ font-family: Consolas, monospace; font-size: 13px; font-weight: 700; color: var(--accent); word-break: break-all; }}
  .desc {{ font-size: 13px; line-height: 1.4; flex: 1; }}
  .meta {{ display: flex; justify-content: space-between; font-size: 11px; color: var(--muted); padding-top: 6px; border-top: 1px dashed var(--border); }}
  .badge {{ background: var(--accent-soft); color: var(--accent); padding: 2px 7px; border-radius: 4px; font-weight: 600; }}
  dialog {{ border: none; border-radius: 12px; max-width: 960px; width: 92vw; max-height: 88vh; padding: 0; box-shadow: 0 24px 48px rgba(15, 23, 42, 0.25); }}
  dialog::backdrop {{ background: rgba(15, 23, 42, 0.55); }}
  .dlg-head {{ padding: 16px 20px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; background: #f8fafc; }}
  .dlg-body {{ padding: 18px 20px; overflow-y: auto; max-height: calc(88vh - 64px); }}
  .dlg-top {{ display: grid; grid-template-columns: 280px 1fr; gap: 18px; margin-bottom: 16px; }}
  .dlg-img {{ border: 1px solid var(--border); border-radius: 8px; padding: 10px; background: #fff; display: flex; align-items: center; justify-content: center; height: 220px; }}
  .dlg-img img {{ max-width: 100%; max-height: 100%; }}
  .cmd-box {{ background: #0f172a; color: #e2e8f0; padding: 10px 12px; border-radius: 6px; font-family: Consolas, monospace; font-size: 12px; display: flex; justify-content: space-between; align-items: center; gap: 10px; margin-top: 10px; }}
  .btn {{ background: var(--accent); color: #fff; border: none; border-radius: 5px; padding: 5px 10px; font-size: 12px; cursor: pointer; }}
  .close-btn {{ background: transparent; border: 1px solid var(--border); border-radius: 6px; padding: 4px 10px; cursor: pointer; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; margin-top: 8px; }}
  th, td {{ border: 1px solid var(--border); padding: 6px 8px; text-align: left; white-space: nowrap; }}
  th {{ background: #f8fafc; position: sticky; top: 0; }}
  .tbl-wrap {{ overflow-x: auto; max-height: 300px; border: 1px solid var(--border); border-radius: 6px; }}
  @media (max-width: 700px) {{ .dlg-top {{ grid-template-columns: 1fr; }} }}
</style>
</head>
<body>
<header>
  <h1>P3dPyPad 通用自定义扩展元件库与等级库（v1.6.0）</h1>
  <p>内置 {len(items)} 个标准参数化自定义构件（custom_scripts）+ {supports_count} 个标准支吊架图集脚本（supports）· 支持 Plant 3D 2019–2027</p>
</header>
<div class="toolbar">
  <input id="q" class="search-box" type="search" placeholder="搜索脚本名、中文名称、标准号 (如 API 6D / 液下泵 / ELBOLET)..." />
  <div class="chips" id="chips">
    <button class="chip active" data-cat="ALL">全部 <span class="cnt">{len(items)}</span></button>
    {cat_buttons}
  </div>
</div>
<div class="stats" id="stats"></div>
<div class="grid" id="grid"></div>

<dialog id="dlg">
  <div class="dlg-head">
    <div>
      <strong id="dCode" class="code" style="font-size:16px"></strong>
      <span id="dDesc" style="margin-left:10px;font-size:14px"></span>
    </div>
    <button class="close-btn" onclick="document.getElementById('dlg').close()">关闭</button>
  </div>
  <div class="dlg-body">
    <div class="dlg-top">
      <div class="dlg-img"><img id="dImg" alt="" /></div>
      <div>
        <p><strong>分类：</strong><span id="dCat"></span> ｜ <strong>Plant 3D Group：</strong><span id="dGroup"></span> ｜ <strong>端口数：</strong><span id="dPorts"></span></p>
        <p><strong>规范与数据来源：</strong><span id="dSrc"></span></p>
        <p><strong>脚本路径：</strong><code id="dScript"></code></p>
        <div class="cmd-box">
          <span id="dCmd"></span>
          <button class="btn" onclick="navigator.clipboard.writeText(document.getElementById('dCmd').textContent)">复制命令</button>
        </div>
      </div>
    </div>
    <strong>规格表预览（最多显示前 20 行，完整规格见同名 .csv）：</strong>
    <div class="tbl-wrap"><table id="dTbl"></table></div>
  </div>
</dialog>

<script>
const DATA = {payload};
let activeCat = "ALL";
const grid = document.getElementById("grid");
const stats = document.getElementById("stats");
const q = document.getElementById("q");

function render() {{
  const kw = q.value.trim().toLowerCase();
  const list = DATA.filter(it => {{
    if (activeCat !== "ALL" && it.cat !== activeCat) return false;
    if (!kw) return true;
    return (it.code + " " + it.desc + " " + it.group + " " + it.source + " " + it.catLabel).toLowerCase().includes(kw);
  }});
  stats.textContent = `当前显示 ${{list.length}} / 共 ${{DATA.length}} 个自定义扩展构件（点击任意卡片查看规格表与测试命令）`;
  grid.innerHTML = list.map((it, idx) => `
    <div class="card" onclick='openDetail(${{DATA.indexOf(it)}})'>
      <div class="thumb"><img loading="lazy" src="${{it.img}}" alt="${{it.code}}" /></div>
      <div class="card-body">
        <div class="code">${{it.code}}</div>
        <div class="desc">${{it.desc}}</div>
        <div class="meta">
          <span class="badge">${{it.group}}</span>
          <span>端口 ${{it.ports}} · 规格 ${{it.rows}} 行</span>
        </div>
      </div>
    </div>
  `).join("");
}}

function openDetail(idx) {{
  const it = DATA[idx];
  document.getElementById("dCode").textContent = it.code;
  document.getElementById("dDesc").textContent = it.desc;
  document.getElementById("dImg").src = it.img;
  document.getElementById("dCat").textContent = it.catLabel;
  document.getElementById("dGroup").textContent = it.group;
  document.getElementById("dPorts").textContent = it.ports;
  document.getElementById("dSrc").textContent = it.source || "-";
  document.getElementById("dScript").textContent = it.script;
  document.getElementById("dCmd").textContent = `TESTACPSCRIPT "${{it.code}}"`;
  const tbl = document.getElementById("dTbl");
  if (it.headers.length) {{
    const thead = "<thead><tr>" + it.headers.map(h => `<th>${{h}}</th>`).join("") + "</tr></thead>";
    const tbody = "<tbody>" + it.specs.map(r => "<tr>" + r.map(c => `<td>${{c}}</td>`).join("") + "</tr>").join("") + "</tbody>";
    tbl.innerHTML = thead + tbody;
  }} else {{
    tbl.innerHTML = "<tr><td>暂无规格数据</td></tr>";
  }}
  document.getElementById("dlg").showModal();
}}

document.getElementById("chips").addEventListener("click", e => {{
  const btn = e.target.closest(".chip");
  if (!btn) return;
  document.querySelectorAll(".chip").forEach(b => b.classList.remove("active"));
  btn.classList.add("active");
  activeCat = btn.dataset.cat;
  render();
}});
q.addEventListener("input", render);
render();
</script>
</body>
</html>
"""
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"[ok] Generated {OUT_HTML} ({len(items)} items, {OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    build_html()
