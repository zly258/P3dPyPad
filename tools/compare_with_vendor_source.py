# -*- coding: utf-8 -*-
"""用 Plant 3D 原厂真源码（vendor_py311.zip）校验反编译质量。

对同名词条：把原厂源码与反编译产物都归一化（去注释/空行/文档字符串，
按 AST 结构比较），给出「逐字一致 / 结构一致但写法不同 / 语义不同」。
"""

from __future__ import annotations

import argparse
import ast
import csv
import os


def strip_docstrings(tree):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Module)):
            body = getattr(node, "body", None)
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                node.body = body[1:] or [ast.Pass()]
    return tree


def normalize_decorator_strings(tree):
    """装饰器里的 tooltip 文案随 Plant 3D 版本/语言包变化，比较时统一打码。"""
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for deco in node.decorator_list:
                for sub in ast.walk(deco):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                        sub.value = "<str>"
                        sub.kind = None
    return tree


def strip_reload_header(src):
    """去掉反编译器补的 `reload(sys)` 兼容头（Plant 3D 原厂源码里没有）。"""
    lines = src.splitlines()
    out = []
    index = 0
    while index < len(lines):
        stripped = lines[index].strip()
        if stripped.startswith("#coding=utf-8"):
            index += 1
            continue
        if stripped == "import sys" and index + 1 < len(lines) \
                and lines[index + 1].strip() == "try:":
            # 跳过整个 try/except 兼容头
            index += 2
            while index < len(lines):
                sub = lines[index].strip()
                index += 1
                if sub.startswith("except"):
                    while index < len(lines) and lines[index].strip() != "pass":
                        index += 1
                    index += 1  # 跳过 pass
                    break
            continue
        out.append(lines[index])
        index += 1
    return "\n".join(out)


def normalize_augassign(tree):
    """`D2 -= x` 与 `D2 = D2 - x` 语义相同，归一化成同一种写法。"""
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if not isinstance(body, list):
            continue
        new_body = []
        for stmt in body:
            if isinstance(stmt, ast.AugAssign):
                left = stmt.target
                if isinstance(left, ast.Name):
                    left = ast.Name(id=left.id, ctx=ast.Load())
                new_body.append(ast.Assign(
                    targets=[stmt.target],
                    value=ast.BinOp(left=left, op=stmt.op, right=stmt.value),
                ))
            else:
                new_body.append(stmt)
        node.body = new_body
    return tree


def normalize_bare_return(tree):
    """去掉函数末尾多出来的 `return`（原厂无 return，反编译器补了隐式 return）。"""
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if not isinstance(body, list):
            continue
        while body and isinstance(body[-1], ast.Return) and body[-1].value is None:
            body.pop()
    return tree


def normalize(src):
    tree = ast.parse(src)
    strip_docstrings(tree)
    normalize_decorator_strings(tree)
    normalize_augassign(tree)
    normalize_bare_return(tree)
    return ast.dump(tree)


def read(path):
    with open(path, "r", encoding="utf-8", errors="ignore") as fp:
        return fp.read()


def _read_source(entry):
    """entry 可能是磁盘路径，也可能是 zip 里的源码文本。"""
    if isinstance(entry, str) and ("\n" in entry or not os.path.isfile(entry)):
        return entry
    return read(entry)


def main() -> int:
    ap = argparse.ArgumentParser(description="Compare decompiled scripts with vendor sources")
    ap.add_argument("--vendor-dir", default="",
                    help="原厂源码目录；留空则用原厂构件 zip（vendor_py311.zip）")
    ap.add_argument("--decompiled", default=r"D:\植物3D原厂提取\scripts")
    ap.add_argument("--out-csv", default=r"D:\植物3D原厂提取\reports\反编译与原厂源码对照.csv")
    args = ap.parse_args()

    vendor_files = {}
    if args.vendor_dir:
        for dirpath, _dirnames, filenames in os.walk(args.vendor_dir):
            for name in filenames:
                if name.lower().endswith(".py"):
                    vendor_files[name.lower()] = (os.path.join(dirpath, name), None)
    else:
        # 原厂真源是 zip（仿 Plant 3D 的 variants.zip）
        from plant3d_manifold.catalog.vendor_store import get_vendor_store
        store = get_vendor_store()
        for item in store.list_components():
            source = store.source_for(item["stem"])
            if source is not None:
                vendor_files[item["stem"].lower() + ".py"] = (item["entry"], source)

    rows = []
    identical = 0
    structural = 0
    different = 0
    for dirpath, _dirnames, filenames in os.walk(args.decompiled):
        for name in filenames:
            if not name.lower().endswith(".py"):
                continue
            key = name.lower()
            if key not in vendor_files:
                continue
            vpath, v_text = vendor_files[key]
            dpath = os.path.join(dirpath, name)
            v_src = v_text if v_text is not None else _read_source(vpath)
            d_src = read(dpath)
            if v_src.strip() == d_src.strip():
                verdict = "逐字一致"
                identical += 1
            else:
                try:
                    same = normalize(v_src) == normalize(strip_reload_header(d_src))
                except SyntaxError:
                    same = False
                verdict = "结构一致" if same else "语义不同"
                if same:
                    structural += 1
                else:
                    different += 1
            rows.append({
                "构件": name[:-3],
                "原厂源码": (vpath if v_text is not None
                             else os.path.relpath(vpath).replace("\\", "/")),
                "反编译脚本": os.path.relpath(dpath).replace("\\", "/"),
                "结论": verdict,
                "原厂行数": v_src.count("\n") + 1,
                "反编译行数": d_src.count("\n") + 1,
            })

    os.makedirs(os.path.dirname(os.path.abspath(args.out_csv)), exist_ok=True)
    with open(args.out_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(rows[0].keys()) if rows else ["构件"])
        writer.writeheader()
        writer.writerows(rows)

    print("可比构件 %d：逐字一致 %d，结构一致 %d，语义不同 %d"
          % (len(rows), identical, structural, different))
    for r in rows:
        if r["结论"] == "语义不同":
            print("  语义不同:", r["构件"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
