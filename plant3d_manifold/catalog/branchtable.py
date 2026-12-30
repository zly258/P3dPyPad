# -*- coding: utf-8 -*-
"""为 Plant 3D 等级库 (.pspc / .pspx) 生成标准 content/branchtable.xml 支管表。

严格遵循 AutoCAD Plant 3D 2019-2027 SpecificationBranchTable Schema：
- BranchSymbols：引用等级库中真实的 PartFamilyName / PartFamilyId（Tee / Reducing Tee / Olet / Reducer）
- Branches：按等级库实际包含的公称直径矩阵（Main >= Branch）自动映射可用支管连接选项
"""

from __future__ import annotations

import os
import sqlite3
import tempfile
import uuid
import xml.sax.saxutils as saxutils
import zipfile
from typing import Dict, List, Set, Tuple


def _normalize_uuid(raw_id) -> str:
    """把 SQLite 中的 PartFamilyId（16 字节 bytes_le GUID 或字符串）解码为标准小写 UUID。"""
    if not raw_id:
        return ""
    if isinstance(raw_id, (bytes, bytearray)) and len(raw_id) == 16:
        return str(uuid.UUID(bytes_le=bytes(raw_id))).lower()
    text = str(raw_id).strip().strip("{}").lower()
    if text.startswith("b'") or text.startswith('b"'):
        return ""
    return text


def _fmt_num(val: float) -> str:
    if abs(val - round(val)) < 1e-6:
        return str(int(round(val)))
    return ("%g" % val)


def _esc(val: str) -> str:
    return saxutils.escape(str(val or ""), {'"': "&quot;"})


def _collect_spec_branch_parts(pspc_path: str) -> Dict[str, object]:
    """扫描 .pspc 的 EngineeringItems，收集三通/支管座/异径管家族与全部公称通径。"""
    con = sqlite3.connect(f"file:{pspc_path.replace(os.sep, '/')}?mode=ro", uri=True, timeout=10)
    try:
        cols = {r[1].lower(): r[1] for r in con.execute("PRAGMA table_info(EngineeringItems)").fetchall()}
        col_fam_id = cols.get("partfamilyid")
        col_fam_name = cols.get("partfamilylongdesc") or cols.get("shortdescription")
        col_short = cols.get("shortdescription") or col_fam_name
        col_cat = cols.get("partcategory")
        col_nd = cols.get("nominaldiameter")
        col_unit = cols.get("nominalunit")
        if not col_nd:
            return {"sizes": [], "units": "mm", "tees": {}, "red_tees": {}, "olets": {}, "reducers": {}}

        has_p1 = False
        try:
            con.execute("SELECT 1 FROM Port LIMIT 1")
            has_p1 = True
        except Exception:
            has_p1 = False

        # 通过 PartPort 关联 Part.PnPID 读取每个构件的全部端口公称直径（含 S2+），准确区分等径/异径三通与支管座
        port_sizes_by_id: Dict[int, Set[float]] = {}
        if has_p1:
            try:
                p_cols = {r[1].lower(): r[1] for r in con.execute("PRAGMA table_info(Port)").fetchall()}
                pp_cols = {r[1].lower(): r[1] for r in con.execute("PRAGMA table_info(PartPort)").fetchall()}
                p_nd = p_cols.get("nominaldiameter")
                p_id = p_cols.get("pnpid")
                pp_part = pp_cols.get("part")
                pp_port = pp_cols.get("port")
                if p_nd and p_id and pp_part and pp_port:
                    for part_id, nd in con.execute(
                        f'SELECT pp."{pp_part}", p."{p_nd}" '
                        f'FROM PartPort pp JOIN Port p ON p."{p_id}" = pp."{pp_port}" '
                        f'WHERE p."{p_nd}" IS NOT NULL'
                    ):
                        try:
                            v = float(nd)
                            if v > 0:
                                port_sizes_by_id.setdefault(int(part_id), set()).add(round(v, 3))
                        except (TypeError, ValueError):
                            pass
            except Exception:
                pass

        sel_fields = [
            f'"{cols["pnpid"]}"',
            f'"{col_fam_id}"' if col_fam_id else "''",
            f'"{col_fam_name}"' if col_fam_name else "''",
            f'"{col_short}"' if col_short else "''",
            f'"{col_cat}"' if col_cat else "''",
            f'"{col_nd}"',
            f'"{col_unit}"' if col_unit else "'mm'",
        ]
        rows = con.execute(f"SELECT {', '.join(sel_fields)} FROM EngineeringItems").fetchall()
    finally:
        con.close()

    sizes: Set[float] = set()
    units = "mm"
    tees: Dict[Tuple[str, str], Set[float]] = {}       # (fam_id, fam_name) -> {nd}
    red_tees: Dict[Tuple[str, str], Set[Tuple[float, float]]] = {}  # (fam_id, fam_name) -> {(hdr, br)}
    olets: Dict[Tuple[str, str], Set[Tuple[float, float]]] = {}
    reducers: Dict[Tuple[str, str], Set[Tuple[float, float]]] = {}

    for pid, fam_id, fam_name, short_desc, cat, nd_raw, unit_raw in rows:
        try:
            nd = round(float(nd_raw), 3)
        except (TypeError, ValueError):
            continue
        if nd <= 0:
            continue
        sizes.add(nd)
        if unit_raw and str(unit_raw).strip().lower() in ("mm", "in"):
            units = str(unit_raw).strip().lower()

        fid = _normalize_uuid(fam_id)
        fname = str(fam_name or short_desc or "").strip()
        if not fid or not fname:
            continue
        tag = f"{cat or ''} {short_desc or ''} {fname}".lower()
        p_nds_set = set(port_sizes_by_id.get(int(pid), set())) if pid is not None else set()
        p_nds_set.add(nd)
        p_nds = sorted(p_nds_set, reverse=True)
        hdr = p_nds[0]
        br = p_nds[-1]
        key = (fid, fname)

        # 同时兼容英文、中文与德文（GF 商业库）命名
        is_tee = (
            ("tee" in tag or "三通" in tag or "t 90°" in tag or "t-90°" in tag or "abzweig" in tag or "t-stück" in tag)
            and "street" not in tag
            and "bolzen" not in tag
        )
        is_red_tee = is_tee and (
            "red" in tag or "异径" in tag or "reduziert" in tag
            or (len(p_nds) >= 2 and hdr > br + 1e-3)
        )
        is_olet = "olet" in tag or "支管座" in tag or "支管台" in tag or "马鞍" in tag or "anbohrschelle" in tag or "sattel" in tag
        is_red = ("reducer" in tag or "异径管" in tag or "大小头" in tag or "reduktion" in tag) and not is_tee

        if is_red_tee:
            red_tees.setdefault(key, set()).add((hdr, br))
        elif is_tee:
            tees.setdefault(key, set()).add(nd)
        elif is_olet:
            olets.setdefault(key, set()).add((hdr, br))
        elif is_red and len(p_nds) >= 2 and hdr > br + 1e-3:
            reducers.setdefault(key, set()).add((hdr, br))

    return {
        "sizes": sorted(sizes),
        "units": units,
        "tees": tees,
        "red_tees": red_tees,
        "olets": olets,
        "reducers": reducers,
    }


def build_branchtable_xml(pspc_path: str) -> Tuple[str, int, int]:
    """依据 .pspc 实际内容生成 SpecificationBranchTable XML。

    返回: (xml_text, symbol_count, branch_item_count)
    """
    info = _collect_spec_branch_parts(pspc_path)
    sizes: List[float] = info["sizes"]  # type: ignore[assignment]
    units: str = info["units"]  # type: ignore[assignment]
    tees = info["tees"]
    red_tees = info["red_tees"]
    olets = info["olets"]
    reducers = info["reducers"]

    symbols: List[Tuple[str, str, List[Tuple[str, str, str]]]] = []
    # (symbol_name, description, [(PartType, PartFamilyName, PartFamilyId), ...])
    equal_pair_map: Dict[float, List[str]] = {}
    red_pair_map: Dict[Tuple[float, float], List[str]] = {}

    t_idx = 1
    for (fid, fname), nd_set in sorted(tees.items(), key=lambda kv: kv[0][1]):
        sym = f"T{t_idx:03d}"
        t_idx += 1
        symbols.append((sym, f"Tee: {fname}", [("Tee", fname, fid)]))
        for nd in nd_set:
            equal_pair_map.setdefault(nd, []).append(sym)

    tr_idx = 1
    for (fid, fname), pairs in sorted(red_tees.items(), key=lambda kv: kv[0][1]):
        sym = f"TR{tr_idx:03d}"
        tr_idx += 1
        symbols.append((sym, f"Reducing Tee: {fname}", [("Tee", fname, fid)]))
        for hdr, br in pairs:
            red_pair_map.setdefault((hdr, br), []).append(sym)

    o_idx = 1
    for (fid, fname), pairs in sorted(olets.items(), key=lambda kv: kv[0][1]):
        sym = f"O{o_idx:03d}"
        o_idx += 1
        symbols.append((sym, f"Olet: {fname}", [("Olet", fname, fid)]))
        for hdr, br in pairs:
            red_pair_map.setdefault((hdr, br), []).append(sym)

    # 若同时存在等径三通与异径管，生成 Tee + Reducer 组合符号作为异径支管兜底
    if tees and reducers:
        tfid, tfname = sorted(tees.items(), key=lambda kv: kv[0][1])[0][0]
        rfid, rfname = sorted(reducers.items(), key=lambda kv: kv[0][1])[0][0]
        sym = "R001"
        symbols.append((
            sym,
            f"Tee & Reducer: {tfname}",
            [("Tee", tfname, tfid), ("Reducer", rfname, rfid)],
        ))
        tee_nds = tees[(tfid, tfname)]
        red_pairs = reducers[(rfid, rfname)]
        for hdr, br in red_pairs:
            if hdr in tee_nds and hdr > br:
                red_pair_map.setdefault((hdr, br), []).append(sym)

    # 若某个库（如桥架或特殊件库）本身无三通，写入标准 Pipe-to-Pipe 直接连接符号避免空表
    if not symbols:
        symbols.append(("STUB", "Pipe stub-in branch", []))

    branch_items: List[Tuple[float, float, List[str]]] = []
    for hdr in sizes:
        for br in sizes:
            if br > hdr + 1e-6:
                continue
            opts: List[str] = []
            if abs(hdr - br) < 1e-6:
                opts = list(dict.fromkeys(equal_pair_map.get(hdr, [])))
                if not opts and symbols:
                    opts = [symbols[0][0]]
            else:
                opts = list(dict.fromkeys(red_pair_map.get((hdr, br), [])))
                if not opts and tees:
                    # 仅在没有精确异径三通/大小头组合时留空，避免生成错误连接
                    continue
                if not opts and symbols[0][0] == "STUB":
                    opts = ["STUB"]
            if opts:
                branch_items.append((hdr, br, opts))

    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<SpecificationBranchTable xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">',
        "  <BranchSymbols>",
    ]
    for sym, desc, refs in symbols:
        lines.append("    <BranchSymbol>")
        lines.append(f"      <Name>{_esc(sym)}</Name>")
        lines.append(f"      <Description>{_esc(desc)}</Description>")
        if refs:
            lines.append("      <BranchPartReferences>")
            for ptype, pname, pid in refs:
                lines.append("        <BranchPartReference>")
                lines.append(
                    f'          <PartReference PartType="{_esc(ptype)}" '
                    f'PartFamilyName="{_esc(pname)}" PartFamilyId="{_esc(pid)}" />'
                )
                lines.append("          <Notes />")
                lines.append("        </BranchPartReference>")
            lines.append("      </BranchPartReferences>")
        else:
            lines.append("      <BranchPartReferences />")
        lines.append("    </BranchSymbol>")
    lines.append("  </BranchSymbols>")
    lines.append("  <Branches>")
    for hdr, br, opts in branch_items:
        lines.append("    <BranchTableItem>")
        lines.append(f'      <Header Units="{_esc(units)}" Value="{_fmt_num(hdr)}" />')
        lines.append(f'      <Branch Units="{_esc(units)}" Value="{_fmt_num(br)}" />')
        lines.append("      <BranchOptions>")
        for s in opts:
            lines.append(f"        <BranchSymbol>{_esc(s)}</BranchSymbol>")
        lines.append("      </BranchOptions>")
        lines.append("    </BranchTableItem>")
    lines.append("  </Branches>")
    lines.append("</SpecificationBranchTable>")
    return "\r\n".join(lines), len(symbols), len(branch_items)


def update_pspx_branchtable(pspc_path: str, pspx_path: str) -> Tuple[int, int]:
    """根据 pspc 内容生成支管表 XML，并原子替换写入 pspx 包内 content/branchtable.xml。"""
    xml_text, sym_cnt, item_cnt = build_branchtable_xml(pspc_path)
    xml_bytes = xml_text.encode("utf-8")

    fd, tmp_path = tempfile.mkstemp(suffix=".pspx", dir=os.path.dirname(os.path.abspath(pspx_path)))
    os.close(fd)
    try:
        with zipfile.ZipFile(pspx_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED) as zout:
            wrote = False
            for item in zin.infolist():
                if item.filename.replace("\\", "/").lower() == "content/branchtable.xml":
                    zout.writestr(item, xml_bytes)
                    wrote = True
                else:
                    zout.writestr(item, zin.read(item.filename))
            if not wrote:
                zout.writestr("content/branchtable.xml", xml_bytes)
        os.replace(tmp_path, pspx_path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise
    return sym_cnt, item_cnt
