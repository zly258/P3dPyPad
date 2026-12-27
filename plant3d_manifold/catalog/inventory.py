# -*- coding: utf-8 -*-
"""统一元件库 / 等级库数据索引层（GUI 树表与检索共用）。

设计目标：
1. 一次扫描建立统一索引：构件 -> 所在元件库 / 所在等级库 / 真实规格行数；
2. 所有 sqlite 查询按文件指纹 (路径 + mtime_ns + size) 缓存，文件未变更时零开销；
3. 脚本元数据按 (.py + 同名 .csv) 指纹缓存，避免列表刷新时反复解析 CSV；
4. 缩略图路径与 SQLite 真实规格行按需查询并缓存，供树表展开显示“真实数据”。
"""

import copy
import os
import sqlite3
import threading
import uuid
from typing import Dict, List, Optional

from . import manager as _manager
from .model import inspect_script, iter_scripts

_LOCK = threading.RLock()

_INSPECT_CACHE: Dict[tuple, dict] = {}
_INSPECT_ORDER: List[tuple] = []
_INSPECT_LIMIT = 4096

_DIR_CACHE: Dict[tuple, dict] = {}
_TEMPLATE_CACHE: Dict[tuple, dict] = {}
_CATALOG_INDEX_CACHE: Dict[tuple, dict] = {}
_SPEC_INDEX_CACHE: Dict[tuple, dict] = {}
_ROW_CACHE: Dict[tuple, list] = {}
_LIBRARY_STATS_CACHE: Dict[tuple, dict] = {}

# 真实 EngineeringItems 列中需要在规格行里展示/使用的字段
ROW_COLUMNS = (
    "PnPID", "ContentGeometryTemplate", "NominalDiameter", "NominalUnit",
    "MatchingPipeOd", "EndType", "ItemCode", "ShortDescription",
    "PartSizeLongDesc", "PartFamilyLongDesc", "ContentGeometryParamDefinition",
    "ContentIsoSymbolDefinition", "Material", "MaterialCode", "Manufacturer",
    "CompatibleStandard", "DesignStd", "DesignPressureFactor", "PressureClass",
    "Facing", "Schedule", "WallThickness", "FlangeThickness", "FlangeStd",
    "GasketStd", "Weight", "WeightUnit", "LengthUnit", "CatalogId",
    "ConnectionPortCount", "PartCategory",
)


def _norm(path: str) -> str:
    return os.path.normcase(os.path.abspath(path)) if path else ""


def file_stamp(path: str) -> tuple:
    """文件指纹：规范化绝对路径 + mtime_ns + size；不存在时归零。"""
    if not path:
        return ("", 0, 0)
    try:
        st = os.stat(path)
        return (_norm(path), int(st.st_mtime_ns), int(st.st_size))
    except OSError:
        return (_norm(path), 0, 0)


def clear_inventory_caches(clear_inspect: bool = False):
    """清空索引层内存缓存（写库后或用户点“强制重新检索”时调用）。"""
    with _LOCK:
        _TEMPLATE_CACHE.clear()
        _CATALOG_INDEX_CACHE.clear()
        _SPEC_INDEX_CACHE.clear()
        _ROW_CACHE.clear()
        _LIBRARY_STATS_CACHE.clear()
        _DIR_CACHE.clear()
        if clear_inspect:
            _INSPECT_CACHE.clear()
            _INSPECT_ORDER[:] = []


# ---------------------------------------------------------------------------
# 1. 脚本元数据缓存
# ---------------------------------------------------------------------------

def inspect_script_cached(path: str, auto_generate_sizes: bool = True) -> dict:
    """按 .py 与同名 .csv 的文件指纹缓存 inspect_script 结果。

    返回的是缓存对象，调用方只读使用，不要原地修改；需要覆盖属性时请 copy。
    """
    csv_path = os.path.splitext(path)[0] + ".csv"
    key = (_norm(path), file_stamp(path), file_stamp(csv_path), bool(auto_generate_sizes))
    with _LOCK:
        cached = _INSPECT_CACHE.get(key)
        if cached is not None:
            return cached
    job = inspect_script(path, auto_generate_sizes=auto_generate_sizes)
    with _LOCK:
        _INSPECT_CACHE[key] = job
        _INSPECT_ORDER.append(key)
        while len(_INSPECT_ORDER) > _INSPECT_LIMIT:
            old = _INSPECT_ORDER.pop(0)
            _INSPECT_CACHE.pop(old, None)
    return job


# ---------------------------------------------------------------------------
# 2. 目录 / 缩略图索引
# ---------------------------------------------------------------------------

def _dir_listing(dirpath: str) -> dict:
    key = file_stamp(dirpath)
    with _LOCK:
        cached = _DIR_CACHE.get(key)
        if cached is not None:
            return cached
    listing = {}
    try:
        for fn in os.listdir(dirpath):
            full = os.path.join(dirpath, fn)
            listing.setdefault(fn.lower(), full)
    except OSError:
        pass
    with _LOCK:
        _DIR_CACHE[key] = listing
    return listing


def _content_dirs(content_dir: str) -> List[str]:
    """CPak Common 及其可能嵌套的 CPak Common 子目录（去重）。"""
    dirs = []
    for base in (content_dir, os.path.join(content_dir or "", "CPak Common")):
        if base and os.path.isdir(base):
            norm = _norm(base)
            if norm not in {_norm(d) for d in dirs}:
                dirs.append(base)
    return dirs


def find_script_thumbnail_cached(content_dir: str, stem: str, explicit_path: str = "") -> str:
    """O(1) 目录索引版缩略图定位，优先 640 大图，避免逐行 isfile/getsize。"""
    if not stem:
        return explicit_path if explicit_path and os.path.isfile(explicit_path) else ""
    for base in _content_dirs(content_dir):
        cs_dir = os.path.join(base, "CustomScripts")
        if not os.path.isdir(cs_dir):
            continue
        listing = _dir_listing(cs_dir)
        for suffix in ("_640.png", "_200.png", "_64.png", "_32.png"):
            path = listing.get((stem + suffix).lower())
            if path:
                try:
                    if os.path.getsize(path) > 0:
                        return path
                except OSError:
                    pass
    if explicit_path and os.path.isfile(explicit_path):
        return explicit_path
    return ""


def local_preview_for_script(script_path: str) -> str:
    """脚本同目录的 _640/_200/_64/_32 预览图（含目录索引）。"""
    if not script_path:
        return ""
    folder = os.path.dirname(script_path)
    stem = os.path.splitext(os.path.basename(script_path))[0]
    listing = _dir_listing(folder)
    for suffix in ("_640.png", "_200.png", "_64.png", "_32.png"):
        path = listing.get((stem + suffix).lower())
        if path and os.path.isfile(path):
            return path
    return ""


# ---------------------------------------------------------------------------
# 3. 库文件枚举与模板元数据
# ---------------------------------------------------------------------------

def list_catalog_files(content_dir: str) -> List[dict]:
    """列出 CPak Common 下的 .pcat/.acat 元件库文件。"""
    found = []
    seen = set()
    for d in _content_dirs(content_dir):
        listing = _dir_listing(d)
        for low_name in sorted(listing):
            if not low_name.endswith((".pcat", ".acat")):
                continue
            path = listing[low_name]
            if not os.path.isfile(path) or os.path.getsize(path) <= 0:
                continue
            norm = _norm(path)
            if norm in seen:
                continue
            seen.add(norm)
            found.append({"file": os.path.basename(path), "path": path})
    return found


def list_all_spec_files(content_dir: str, project_spec_dir: str = "") -> List[dict]:
    """列出项目等级库目录与 CPak Common 下的全部 .pspc。"""
    return _manager.list_spec_files(
        content_dir=content_dir,
        project_spec_dir=project_spec_dir,
        include_content_dir=True,
    )


def _normalize_family_id(raw_id) -> str:
    if not raw_id:
        return ""
    if isinstance(raw_id, (bytes, bytearray)) and len(raw_id) == 16:
        return str(uuid.UUID(bytes_le=bytes(raw_id))).lower()
    return str(raw_id).strip().strip("{}").lower()


def _index_catalog_thumbs(db_path: str) -> dict:
    """索引元件库同名子目录 (<catalog_stem>/{640,200,64,32}) 的缩略图。"""
    thumb_map = {}
    if not db_path or not os.path.isfile(db_path):
        return thumb_map
    cat_dir = os.path.splitext(db_path)[0]
    if not os.path.isdir(cat_dir):
        return thumb_map
    for sz in ("640", "200", "64", "32"):
        sub = os.path.join(cat_dir, sz)
        if not os.path.isdir(sub):
            continue
        for fn in sorted(_dir_listing(sub)):
            if not fn.endswith(".png"):
                continue
            parts = fn[:-4].split("_")
            if len(parts) >= 2:
                fam_id = parts[-2].strip().lower()
                if fam_id and fam_id not in thumb_map:
                    full = os.path.join(sub, fn)
                    try:
                        if os.path.getsize(full) > 0:
                            thumb_map[fam_id] = full
                    except OSError:
                        pass
    return thumb_map


def read_catalog_templates(catalog_path: str) -> Dict[str, dict]:
    """读取元件库中每个构件族的真实元数据（含库内规格行数与缩略图）。

    返回 {STEM_UPPER: {stem, count, title, group, thumb, fam_id}}。
    """
    stamp = file_stamp(catalog_path)
    with _LOCK:
        cached = _TEMPLATE_CACHE.get(stamp)
        if cached is not None:
            return cached
    info: Dict[str, dict] = {}
    if not stamp[1] or not stamp[2]:
        with _LOCK:
            _TEMPLATE_CACHE[stamp] = info
        return info
    thumb_map = _index_catalog_thumbs(catalog_path)
    fn = os.path.basename(catalog_path)
    for row in _manager._read_catalog_family_rows(catalog_path):
        tpl, cnt, fam_desc, short_desc, _min_nd, _max_nd, _unit, _param, fam_blob = row
        if not tpl:
            continue
        key = str(tpl).upper()
        fid = _normalize_family_id(fam_blob)
        title = str(fam_desc or short_desc or tpl).strip()
        info[key] = {
            "stem": str(tpl),
            "count": int(cnt or 0),
            "title": title,
            "group": _manager._infer_domain(fn, str(tpl)),
            "thumb": thumb_map.get(fid, ""),
            "fam_id": fid,
        }
    with _LOCK:
        _TEMPLATE_CACHE[stamp] = info
    return info


# ---------------------------------------------------------------------------
# 4. 元件库 / 等级库归属索引（带缓存）
# ---------------------------------------------------------------------------

def _catalog_signature(catalog_paths: List[str]) -> tuple:
    return tuple(file_stamp(p) for p in sorted(catalog_paths, key=lambda x: _norm(x)))


def build_catalog_index(content_dir: str, on_progress=None) -> Dict[str, List[dict]]:
    """{STEM_UPPER: [{script_name, catalog_file, catalog_path, size_count, description, domain}]}"""
    catalogs = list_catalog_files(content_dir)
    paths = [c["path"] for c in catalogs]
    sig = _catalog_signature(paths)
    with _LOCK:
        cached = _CATALOG_INDEX_CACHE.get(sig)
        if cached is not None:
            return copy.deepcopy(cached)
    index = _manager.build_catalog_membership_index(
        content_dir, catalog_files=paths or None, on_progress=on_progress)
    with _LOCK:
        _CATALOG_INDEX_CACHE[sig] = copy.deepcopy(index)
    return index


def build_spec_index(dirs: List[str], on_progress=None) -> Dict[str, dict]:
    """{STEM_UPPER: {spec_path: {file, count, unit}}}，覆盖给所有等级库。"""
    spec_paths = []
    seen = set()
    for d in dirs:
        if not d or not os.path.isdir(d):
            continue
        listing = _dir_listing(d)
        for fn in sorted(listing):
            if not fn.endswith(".pspc"):
                continue
            p = listing[fn]
            if not os.path.isfile(p) or os.path.getsize(p) <= 0:
                continue
            norm = _norm(p)
            if norm in seen:
                continue
            seen.add(norm)
            spec_paths.append(p)
    sig = _catalog_signature(spec_paths)
    with _LOCK:
        cached = _SPEC_INDEX_CACHE.get(sig)
        if cached is not None:
            return copy.deepcopy(cached)
    index = _manager.build_spec_membership_index(
        dirs, on_progress=on_progress, files=spec_paths or None)
    with _LOCK:
        _SPEC_INDEX_CACHE[sig] = copy.deepcopy(index)
    return index


def spec_dirs_for(content_dir: str, project_spec_dir: str = "") -> List[str]:
    dirs = []
    if project_spec_dir and os.path.isdir(project_spec_dir):
        dirs.append(project_spec_dir)
    for d in _content_dirs(content_dir):
        if _norm(d) not in {_norm(x) for x in dirs}:
            dirs.append(d)
    return dirs


# ---------------------------------------------------------------------------
# 5. 脚本扫描与统一库存构建
# ---------------------------------------------------------------------------

def custom_script_paths(content_dir: str, scripts_root: str = "") -> Dict[str, str]:
    """递归索引 CustomScripts（及 scripts_root 兜底）下的 .py：{STEM_UPPER: path}。"""
    index = {}
    roots = []
    for base in _content_dirs(content_dir):
        cs_dir = os.path.join(base, "CustomScripts")
        if os.path.isdir(cs_dir):
            roots.append(cs_dir)
    if scripts_root and os.path.isdir(scripts_root):
        roots.append(scripts_root)
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in sorted(dirnames) if not d.startswith((".", "__", "_"))]
            for fn in sorted(filenames):
                if not fn.lower().endswith(".py") or fn.startswith("__"):
                    continue
                stem = os.path.splitext(fn)[0]
                key = stem.upper()
                if key not in index:
                    index[key] = os.path.join(dirpath, fn)
    return index


def _fallback_script_roots() -> List[str]:
    import sys
    roots = []
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        roots.append(os.path.join(sys._MEIPASS, "pyscripts", "custom_scripts"))
    pkg_repo = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    roots.append(os.path.join(pkg_repo, "pyscripts", "custom_scripts"))
    return roots


def _make_script_item(job: dict, path: str, content_dir: str) -> Optional[dict]:
    if (job.get("domain") or "") == "equipment":
        return None
    if not (job.get("group") or "").strip():
        return None
    stem = (job.get("stem") or os.path.splitext(os.path.basename(path))[0]).strip()
    title = (job.get("tooltip_short") or job.get("tooltip") or stem).strip()
    local_preview = local_preview_for_script(path)
    thumb = find_script_thumbnail_cached(content_dir, stem, explicit_path=local_preview)
    return {
        "stem": stem,
        "path": path,
        "display_name": title,
        "description": title,
        "group": (job.get("group") or "").strip(),
        "domain": job.get("domain") or "piping",
        "script_sizes": len(job.get("sizes") or []),
        "error": job.get("skip_reason") or "",
        "source": "workspace",
        "thumb": thumb,
        "has_py": True,
        "skip_reason": job.get("skip_reason") or "",
    }


def scan_workspace_scripts(scripts_root: str, extra_paths=None, content_dir: str = "",
                           on_progress=None, token=None) -> Dict[str, dict]:
    """扫描工作区脚本 + 附加脚本路径（排除 system_defaults 与设备脚本）。"""
    items_by_stem: Dict[str, dict] = {}
    count = 0

    def _collect(scan_paths):
        nonlocal count
        for path in scan_paths:
            if token is not None:
                token.check()
            if "system_defaults" in path.replace("\\", "/"):
                continue
            job = inspect_script_cached(path, auto_generate_sizes=True)
            item = _make_script_item(job, path, content_dir)
            if item is None:
                continue
            items_by_stem[item["stem"].upper()] = item
            count += 1
            if on_progress and count % 25 == 0:
                on_progress("正在扫描脚本... 已解析 %d 个" % count)

    cand_paths = []
    if scripts_root and os.path.isdir(scripts_root):
        cand_paths.extend(iter_scripts(scripts_root))
    for ep in extra_paths or []:
        if ep and os.path.isfile(ep):
            cand_paths.append(ep)
    _collect(cand_paths)

    if not items_by_stem:
        for fb in _fallback_script_roots():
            if os.path.isdir(fb) and _norm(fb) != _norm(scripts_root or "."):
                _collect(iter_scripts(fb))
                if items_by_stem:
                    break
    return items_by_stem


def build_inventory(content_dir: str, scripts_root: str = "", extra_paths=None,
                    project_spec_dir: str = "", on_progress=None, token=None) -> dict:
    """一次性构建完整库存索引，供元件库页与等级库页共用。

    返回字典包含：
      items          工作区/自定义构件列表（含所在元件库与等级库归属）
      items_by_stem  {STEM_UPPER: item}
      catalog_index  {STEM_UPPER: [membership...]}
      spec_index     {STEM_UPPER: {spec_path: {file,count,unit}}}
      catalog_files / spec_files / libraries / summary
    """
    def _tell(msg):
        if on_progress:
            on_progress(msg)

    _tell("正在扫描 CustomScripts 与构件脚本...")
    items_by_stem = scan_workspace_scripts(
        scripts_root, extra_paths=extra_paths, content_dir=content_dir,
        on_progress=on_progress, token=token)
    if token is not None:
        token.check()

    custom_py_map = custom_script_paths(content_dir, scripts_root=scripts_root)
    if token is not None:
        token.check()

    def _on_cat(done, total, fn):
        if token is not None:
            token.check()
        if on_progress:
            on_progress("正在检索元件库 %d/%d: %s" % (done, total, fn))

    catalog_index = build_catalog_index(content_dir, on_progress=_on_cat)
    if token is not None:
        token.check()

    # 合并仅存在于 CustomScripts 且已入库的自定义构件（确保已部署构件一个不漏）
    for su, cat_entries in catalog_index.items():
        if su in items_by_stem or su not in custom_py_map:
            continue
        py_path = custom_py_map[su]
        first = cat_entries[0]
        stem = first.get("script_name") or os.path.splitext(os.path.basename(py_path))[0]
        dom_label = first.get("domain") or "Piping"
        grp = "Support" if "support" in dom_label.lower() else (
            "Instrument" if "instrument" in dom_label.lower() else "Piping"
        )
        title = first.get("description") or stem
        items_by_stem[su] = {
            "stem": stem,
            "path": py_path,
            "display_name": title,
            "description": title,
            "group": grp,
            "domain": "support" if grp == "Support" else "piping",
            "script_sizes": int(first.get("size_count") or 0),
            "error": "",
            "source": "custom_scripts",
            "thumb": find_script_thumbnail_cached(content_dir, stem),
            "has_py": True,
            "skip_reason": "",
        }

    _tell("正在检索等级库归属...")
    spec_dirs = spec_dirs_for(content_dir, project_spec_dir)
    spec_index = build_spec_index(spec_dirs, on_progress=_on_spec_progress(token, on_progress))
    if token is not None:
        token.check()

    items = []
    summary = {
        "total": 0, "in_catalog": 0, "not_in_catalog": 0, "multi_catalog": 0,
        "in_spec": 0, "not_in_spec": 0, "multi_spec": 0,
        "in_custom_scripts": 0,
        "categories": {}, "catalog_counts": {}, "spec_counts": {},
    }
    for su, item in items_by_stem.items():
        cats = catalog_index.get(su) or []
        spec_map = spec_index.get(su) or {}
        specs = []
        for sp_path, meta in sorted(spec_map.items(), key=lambda kv: (kv[1].get("file") or "").lower()):
            specs.append({
                "path": sp_path,
                "file": meta.get("file") or os.path.basename(sp_path),
                "count": int(meta.get("count") or 0),
                "unit": meta.get("unit") or "",
            })
        item = dict(item)
        item["catalogs"] = cats
        item["specs"] = specs
        item["in_custom_scripts"] = su in custom_py_map
        item["catalog_rows"] = sum(int(c.get("size_count") or 0) for c in cats)
        item["spec_rows_total"] = sum(s["count"] for s in specs)
        items_by_stem[su] = item
        items.append(item)

        summary["total"] += 1
        if cats:
            summary["in_catalog"] += 1
            if len(cats) > 1:
                summary["multi_catalog"] += 1
            for c in cats:
                key = c.get("catalog_path") or c.get("catalog_file") or ""
                summary["catalog_counts"][key] = summary["catalog_counts"].get(key, 0) + 1
        else:
            summary["not_in_catalog"] += 1
        if specs:
            summary["in_spec"] += 1
            if len(specs) > 1:
                summary["multi_spec"] += 1
            for s in specs:
                key = s["path"]
                summary["spec_counts"][key] = summary["spec_counts"].get(key, 0) + 1
        else:
            summary["not_in_spec"] += 1
        if item.get("in_custom_scripts"):
            summary["in_custom_scripts"] += 1
        grp = (item.get("group") or "Other").strip() or "Other"
        summary["categories"][grp] = summary["categories"].get(grp, 0) + 1

    items.sort(key=lambda it: (
        (it.get("group") or "ZZZ").upper(),
        (it.get("stem") or "").upper(),
    ))

    catalog_files = list_catalog_files(content_dir)
    spec_files = list_all_spec_files(content_dir, project_spec_dir)
    libraries = build_library_summaries(catalog_files, spec_files, catalog_index, spec_index)

    return {
        "items": items,
        "items_by_stem": items_by_stem,
        "catalog_index": catalog_index,
        "spec_index": spec_index,
        "catalog_files": catalog_files,
        "spec_files": spec_files,
        "spec_dirs": spec_dirs,
        "custom_py_map": custom_py_map,
        "libraries": libraries,
        "summary": summary,
    }


def _on_spec_progress(token, on_progress):
    def _cb(done, total, fn):
        if token is not None:
            token.check()
        if on_progress:
            on_progress("正在检索等级库 %d/%d: %s" % (done, total, fn))
    return _cb


def build_library_summaries(catalog_files, spec_files, catalog_index, spec_index) -> List[dict]:
    """根据索引汇总每个库文件的真实构件数与规格行数。"""
    cat_stats = {}
    for entries in catalog_index.values():
        for c in entries or []:
            p = _norm(c.get("catalog_path") or "")
            st = cat_stats.setdefault(p, {"families": 0, "rows": 0})
            st["families"] += 1
            st["rows"] += int(c.get("size_count") or 0)
    spec_stats = {}
    for spec_map in spec_index.values():
        for p, meta in (spec_map or {}).items():
            st = spec_stats.setdefault(_norm(p), {"families": 0, "rows": 0})
            st["families"] += 1
            st["rows"] += int(meta.get("count") or 0)

    libs = []
    seen = set()
    for item in catalog_files or []:
        p = item["path"]
        norm = _norm(p)
        if norm in seen:
            continue
        seen.add(norm)
        st = cat_stats.get(norm, {"families": 0, "rows": 0})
        libs.append({
            "file": item["file"], "path": p, "kind": "catalog", "type": "元件库",
            "families": st["families"], "rows": st["rows"],
            "mtime": file_stamp(p)[1], "size": file_stamp(p)[2],
        })
    for item in spec_files or []:
        p = item["path"]
        norm = _norm(p)
        if norm in seen:
            continue
        seen.add(norm)
        st = spec_stats.get(norm, {"families": 0, "rows": 0})
        libs.append({
            "file": item["file"], "path": p, "kind": "spec", "type": "等级库",
            "families": st["families"], "rows": st["rows"],
            "is_project": bool(item.get("is_project")),
            "mtime": file_stamp(p)[1], "size": file_stamp(p)[2],
        })
    return libs


# ---------------------------------------------------------------------------
# 6. 真实规格行查询（树表展开 / 详情面板）
# ---------------------------------------------------------------------------

def _sqlite_available_columns(con, table="EngineeringItems") -> List[str]:
    try:
        return [r[1] for r in con.execute("PRAGMA table_info(%s)" % table).fetchall()]
    except Exception:
        return []


def query_db_rows(db_path: str, script_name: str, limit: int = 500) -> List[dict]:
    """查询 SQLite 库 (.acat/.pcat/.pspc) 中某构件的真实规格行（含工程数据与 ISO 符号）。"""
    if not db_path or not os.path.isfile(db_path) or not script_name:
        return []
    stamp = file_stamp(db_path)
    key = (stamp, script_name.upper(), int(limit))
    with _LOCK:
        cached = _ROW_CACHE.get(key)
        if cached is not None:
            return cached
    rows: List[dict] = []
    try:
        con = sqlite3.connect("file:%s?mode=ro" % db_path.replace("\\", "/"), uri=True, timeout=5)
        try:
            cols = _sqlite_available_columns(con)
            col_lookup = {c.lower(): c for c in cols}
            wanted = [col_lookup[c.lower()] for c in ROW_COLUMNS if c.lower() in col_lookup]
            if wanted and col_lookup.get("contentgeometrytemplate"):
                sel = ",".join('"%s"' % c for c in wanted)
                order = " ORDER BY NominalDiameter, PnPID" if col_lookup.get("nominaldiameter") else " ORDER BY rowid"
                cur = con.execute(
                    'SELECT %s FROM EngineeringItems WHERE UPPER("ContentGeometryTemplate")=UPPER(?)%s LIMIT ?'
                    % (sel, order),
                    (script_name, int(limit)),
                )
                names = wanted
                for values in cur.fetchall():
                    rows.append({names[i]: values[i] for i in range(len(names))})
        finally:
            con.close()
    except Exception:
        rows = []
    with _LOCK:
        _ROW_CACHE[key] = rows
    return rows


def query_script_rows(script_path: str) -> List[dict]:
    """从脚本同名 CSV / 默认参数得到真实规格行（字段名与数据库行对齐）。"""
    if not script_path or not os.path.isfile(script_path):
        return []
    job = inspect_script_cached(script_path, auto_generate_sizes=True)
    rows = []
    for idx, size in enumerate(job.get("sizes") or [], 1):
        noms = size.get("nominals") or []
        ods = size.get("ods") or []
        ends = size.get("ends") or []
        rows.append({
            "PnPID": idx,
            "preset": size.get("preset") or "",
            "NominalDiameter": noms[0] if noms else "",
            "MatchingPipeOd": ods[0] if ods else "",
            "EndType": ends[0] if ends else "",
            "ItemCode": size.get("item_code") or "",
            "ShortDescription": size.get("short") or "",
            "PartSizeLongDesc": size.get("long") or "",
            "ContentGeometryParamDefinition": size.get("param_def") or "",
            "ContentIsoSymbolDefinition": size.get("iso") or "",
            "Material": size.get("material") or "",
            "MaterialCode": size.get("material_code") or "",
            "Manufacturer": size.get("manufacturer") or "",
            "CompatibleStandard": size.get("standard") or "",
            "DesignStd": size.get("design_std") or "",
            "PressureClass": size.get("pressure") or "",
            "Facing": size.get("facing") or "",
            "Schedule": size.get("schedule") or "",
            "Weight": size.get("weight"),
            "WeightUnit": size.get("weight_unit") or "",
            "ContentGeometryTemplate": job.get("stem") or "",
        })
    return rows


def query_item_rows(source_path: str, script_name: str, limit: int = 500) -> List[dict]:
    """按来源路径返回真实规格行：.py 走脚本/CSV，其余按 SQLite 库读取。"""
    if not source_path:
        return []
    low = source_path.lower()
    if low.endswith((".py", ".csv")):
        return query_script_rows(source_path)
    return query_db_rows(source_path, script_name, limit=limit)


def item_row_sources(content_dir: str, item: dict, preferred_paths: Optional[List[str]] = None) -> List[dict]:
    """返回构件可用的真实数据来源列表（元件库 / 等级库 / 脚本）。"""
    sources = []
    preferred = {_norm(p) for p in (preferred_paths or []) if p}
    cats = list(item.get("catalogs") or [])
    specs = list(item.get("specs") or [])

    def _add(label, kind, path):
        if not path or not os.path.isfile(path):
            return
        if any(_norm(s["path"]) == _norm(path) for s in sources):
            return
        sources.append({"label": label, "kind": kind, "path": path})

    # 优先页面指定的源（当前选中的目标库 / 等级库）
    for c in cats:
        if _norm(c.get("catalog_path")) in preferred:
            _add("元件库 " + c.get("catalog_file", ""), "catalog", c.get("catalog_path"))
    for s in specs:
        if _norm(s.get("path")) in preferred:
            _add("等级库 " + s.get("file", ""), "spec", s.get("path"))
    for c in cats:
        _add("元件库 " + c.get("catalog_file", ""), "catalog", c.get("catalog_path"))
    for s in specs:
        _add("等级库 " + s.get("file", ""), "spec", s.get("path"))
    py_path = item.get("path") or ""
    if py_path and os.path.isfile(py_path):
        csv_path = os.path.splitext(py_path)[0] + ".csv"
        if os.path.isfile(csv_path):
            _add("脚本规格表 " + os.path.basename(csv_path), "script", py_path)
        else:
            _add("脚本默认参数 " + os.path.basename(py_path), "script", py_path)
    return sources


def _row_to_display(row: dict) -> dict:
    """把数据库/CSV 行映射成树表规格行展示字段。"""
    nd = row.get("NominalDiameter")
    od = row.get("MatchingPipeOd")
    end = row.get("EndType") or ""
    nd_txt = ("DN %g" % nd) if isinstance(nd, (int, float)) else ("DN %s" % nd if nd not in (None, "") else "DN -")
    od_txt = ("OD %g" % od) if isinstance(od, (int, float)) else ("OD %s" % od if od not in (None, "") else "OD -")
    item_code = str(row.get("ItemCode") or "").strip()
    long_desc = str(row.get("PartSizeLongDesc") or row.get("ShortDescription") or "").strip()
    preset = str(row.get("preset") or "").strip()
    name = long_desc or preset or item_code or ("PnPID %s" % row.get("PnPID", ""))
    if preset and preset not in name:
        name = "%s · %s" % (preset, name) if long_desc or item_code else name

    material = str(row.get("Material") or "").strip()
    mat_code = str(row.get("MaterialCode") or "").strip()
    std = str(row.get("CompatibleStandard") or "").strip()
    pressure = str(row.get("PressureClass") or "").strip()
    facing = str(row.get("Facing") or "").strip()
    eng_parts = []
    if material or mat_code:
        eng_parts.append(material or mat_code)
    if std:
        eng_parts.append(std)
    if pressure:
        eng_parts.append(pressure)
    if facing:
        eng_parts.append(facing)
    iso = str(row.get("ContentIsoSymbolDefinition") or "").strip()
    param_def = str(row.get("ContentGeometryParamDefinition") or "").strip()
    status_parts = [p for p in (iso, param_def) if p]
    status = "  |  ".join(status_parts) if status_parts else "-"

    tip_lines = [
        "PnPID: %s" % row.get("PnPID", ""),
        "通径: %s  %s  EndType=%s" % (nd_txt, od_txt, end or "-"),
        "ItemCode: %s" % (item_code or "-"),
        "规格说明: %s" % (long_desc or "-"),
        "工程数据: %s" % ("; ".join(eng_parts) if eng_parts else "-"),
        "ISO 符号: %s" % (iso or "-"),
        "几何参数: %s" % (param_def or "-"),
    ]
    if row.get("Weight") not in (None, ""):
        tip_lines.append("重量: %s %s" % (row.get("Weight"), row.get("WeightUnit") or ""))
    return {
        "name": name,
        "category": "%s · %s · %s" % (nd_txt, od_txt, end or "-"),
        "count": item_code or str(row.get("PnPID", "")),
        "libraries": " · ".join(eng_parts) if eng_parts else "-",
        "status": status,
        "tip": "\n".join(tip_lines),
        "fg": "",
    }


def rows_for_tree(source_path: str, script_name: str, limit: int = 500) -> List[dict]:
    """供树表 fetchMore 使用的真实规格行（已转成展示字段）。"""
    rows = query_item_rows(source_path, script_name, limit=limit)
    return [_row_to_display(r) for r in rows[:limit]]


def format_memberships(item: dict) -> tuple:
    """返回 (所在元件库文本, 所在等级库文本)。"""
    cats = item.get("catalogs") or []
    specs = item.get("specs") or []
    cat_text = " + ".join("%s(%d)" % (c.get("catalog_file", ""), int(c.get("size_count") or 0)) for c in cats)
    if len(cats) > 2:
        cat_text = "%s 等 %d 库" % (cats[0].get("catalog_file", ""), len(cats))
    spec_text = " + ".join("%s(%d)" % (s.get("file", ""), int(s.get("count") or 0)) for s in specs)
    if len(specs) > 2:
        spec_text = "%s 等 %d 库" % (specs[0].get("file", ""), len(specs))
    return cat_text, spec_text
