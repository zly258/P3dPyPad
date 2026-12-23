# -*- coding: utf-8 -*-
"""共享工具：脚本枚举、参数装配、报告写出、AutoCAD 版本探测。

被 manifold_suite.py / plant3d_suite.py / run_all.py 复用，保证三端（Manifold、Plant 3D 2019、
Plant 3D 2026）对「同一批脚本、同一套预设参数」做可比对的验证。
"""

from __future__ import annotations

import json
import os
import re
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PYSCRIPTS_DIR = os.path.join(REPO_ROOT, "pyscripts")

# 与 C# BatchRunner.IsInternalScriptFile 保持一致：插件外壳、钩子与内部脚本不参与批测。
_INTERNAL_PREFIXES = ("_", "dev_", "DEV_")
_INTERNAL_NAMES = {
    "dev_proxy.py",
    "sitecustomize.py",
    "usercustomize.py",
    "setup.py",
}


def iter_scripts(root: str):
    """递归枚举待测 .py 脚本，排除 __pycache__、隐藏目录与内部脚本。"""
    root = os.path.abspath(root)
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d != "__pycache__" and not d.startswith("."))
        for name in sorted(filenames):
            if not name.lower().endswith(".py"):
                continue
            if name.startswith(_INTERNAL_PREFIXES) or name.lower() in _INTERNAL_NAMES:
                continue
            found.append(os.path.join(dirpath, name))
    return found


def default_suite_output(name: str) -> str:
    stamp = time.strftime("%Y%m%d_%H%M")
    return os.path.join(REPO_ROOT, "test_output", "%s_%s" % (name, stamp))


def _read_csv_rows(path: str):
    """读取同名 CSV（UTF-8，容忍 BOM），返回 (header, rows)。"""
    import csv

    with open(path, "r", encoding="utf-8-sig", newline="") as fp:
        reader = csv.reader(fp)
        rows = [row for row in reader if row and any(cell.strip() for cell in row)]
    if not rows:
        return [], []
    header = [cell.strip() for cell in rows[0]]
    return header, rows[1:]


def first_preset_params(script_path: str) -> dict:
    """取同名 CSV 第一行作为本次测试参数（与 C# BatchRunner 完全一致）。

    没有 CSV 时返回空字典，由调用方退回脚本默认值。
    """
    csv_path = os.path.splitext(script_path)[0] + ".csv"
    if not os.path.isfile(csv_path):
        return {}
    try:
        header, rows = _read_csv_rows(csv_path)
    except OSError:
        return {}
    if not header or not rows:
        return {}
    row = rows[0]
    values = {}
    for index, key in enumerate(header):
        if index == 0 or not key:
            continue  # 第一列是预设名/PartNumber
        if index < len(row):
            values[key] = row[index].strip()
    return values


def coerce_params(script_path: str, params: dict) -> dict:
    """把 CSV 里的字符串转换为沙箱/宿主可接受的数值（能转数字就转）。"""
    from plant3d_manifold.catalog.model import inspect_script

    meta = {}
    try:
        job = inspect_script(script_path)
        for name, _typ in job.get("params") or []:
            meta[name] = _typ
        defaults = job.get("defaults") or {}
    except Exception:  # noqa: BLE001
        defaults = {}

    out = {}
    for key, value in (params or {}).items():
        if isinstance(value, (int, float)):
            out[key] = value
            continue
        text = str(value).strip()
        if text == "":
            continue
        try:
            number = float(text)
        except ValueError:
            out[key] = text
            continue
        out[key] = int(number) if number.is_integer() and "." not in text and "e" not in text.lower() else number
    # 补全 CSV 未覆盖的参数，避免宿主用空字符串调用
    for key, value in defaults.items():
        out.setdefault(key, value)
    return out


def write_json(path: str, payload) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fp:
        json.dump(payload, fp, ensure_ascii=False, indent=2)


_CAD_ROOTS = [
    r"C:\Program Files\Autodesk\AutoCAD {year}\acad.exe",
    r"D:\Program Files\Autodesk\AutoCAD {year}\acad.exe",
    r"C:\Autodesk\AutoCAD {year}\acad.exe",
]


def find_acad_exe(year: int) -> str | None:
    """定位指定年份的 AutoCAD / Plant 3D 主程序。"""
    env = os.environ.get("CAD_EXE_%d" % year)
    if env and os.path.isfile(env):
        return env
    for pattern in _CAD_ROOTS:
        candidate = pattern.format(year=year)
        if os.path.isfile(candidate):
            return candidate
    return None


def find_cad_years() -> list[int]:
    years = []
    for base in (r"C:\Program Files\Autodesk", r"D:\Program Files\Autodesk"):
        if not os.path.isdir(base):
            continue
        for name in os.listdir(base):
            match = re.match(r"AutoCAD (\d{4})$", name)
            if match and os.path.isfile(os.path.join(base, name, "acad.exe")):
                years.append(int(match.group(1)))
    return sorted(set(years))


def plugin_bundle_dll(year: int) -> str:
    """返回指定年份应加载的插件 DLL（2019-2024 走 net472，2025+ 走 net8）。"""
    sub = "2019-2024" if year <= 2024 else "2025-2027"
    return os.path.join(
        os.environ.get("ProgramFiles", r"C:\Program Files"),
        "Autodesk",
        "ApplicationPlugins",
        "P3dPyPad.bundle",
        "Contents",
        sub,
        "P3dPyPad.dll",
    )
