# -*- coding: utf-8 -*-
"""设备模板（.peqx）离线体检：逐脚本重打包并核对关键元数据。

验证：
  1. 脚本能被解析为设备模板（会出现在 Plant 3D 创建设备列表里）；
  2. 生成的 <Name>/<SubType>/<PartType>/<PartSubType> 合法且 Name 为纯 ASCII 并等于脚本名；
  3. Parameters 默认值与脚本签名一致；
  4. Nozzles 非空且不含 Name="LOC"（Type C 红线）。

用法：
    python tools/auto_validate/equipment_peqx_check.py --output-dir test_output/peqx_check
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

CUR_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(CUR_DIR))
for _p in (CUR_DIR, REPO_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from common import PYSCRIPTS_DIR, default_suite_output, write_json  # noqa: E402


def _read_xml_from_peqx(path):
    with zipfile.ZipFile(path, "r") as zf:
        name = "content/EquipmentType.xml"
        if name not in zf.namelist():
            return None
        return ET.fromstring(zf.read(name))


def _is_ascii(text):
    try:
        text.encode("ascii")
        return True
    except UnicodeEncodeError:
        return False


def check_one(script_path):
    from plant3d_manifold.catalog.equipment import build_peqx, parse_script

    result = {
        "script": script_path,
        "name": os.path.splitext(os.path.basename(script_path))[0],
        "ok": False,
        "issues": [],
        "warnings": [],
        "part_type": "",
        "part_sub_type": "",
        "params": {},
        "nozzles": 0,
    }
    info = parse_script(script_path)
    if not info.get("group"):
        result["issues"].append("没有 @activate")
        return result

    with tempfile.TemporaryDirectory(prefix="peqx_") as tmp:
        out = os.path.join(tmp, result["name"] + ".peqx")
        try:
            build_peqx(script_path, out)
        except Exception as exc:  # noqa: BLE001
            result["issues"].append("打包失败: %s: %s" % (type(exc).__name__, exc))
            return result
        root = _read_xml_from_peqx(out)
        if root is None:
            result["issues"].append("peqx 缺少 content/EquipmentType.xml")
            return result

    result["part_type"] = root.get("PartType") or ""
    result["part_sub_type"] = root.get("PartSubType") or ""
    name_attr = root.get("Name") or ""
    sub_type = root.get("SubType") or ""
    if name_attr != result["name"]:
        result["issues"].append("EquipmentType/@Name=%r 与脚本名不一致" % name_attr)
    if not _is_ascii(name_attr):
        result["issues"].append("EquipmentType/@Name 不是纯 ASCII（红线）")
    if sub_type not in ("H", "V"):
        result["issues"].append("SubType=%r 必须是 H 或 V" % sub_type)
    if not result["part_type"] or not result["part_sub_type"]:
        result["issues"].append("PartType/PartSubType 为空")

    params = {}
    params_el = root.find("Parameters")
    if params_el is not None:
        for item in params_el.findall("ParameterInfo"):
            params[item.get("Name")] = item.get("DefaultValue")
    result["params"] = params
    defaults = {}
    for _group_name, params_list in info.get("groups") or []:
        for pname, _ptype, default, _tip in params_list:
            defaults[pname] = default
    for key, value in defaults.items():
        if key in ("ID", "kw"):
            continue
        if key not in params:
            result["warnings"].append("参数 %s 未写入 .peqx" % key)
            continue
        try:
            if abs(float(params[key]) - float(value)) > 1e-6:
                result["issues"].append("参数 %s 默认值 %s != 脚本 %s" % (key, params[key], value))
        except (TypeError, ValueError):
            pass

    nozzles_el = root.find("Nozzles")
    nozzles = list(nozzles_el.findall("NozzleInfo")) if nozzles_el is not None else []
    result["nozzles"] = len(nozzles)
    if root.get("Type") == "C":
        if not nozzles:
            result["issues"].append("Type=C 但没有 NozzleInfo（红线）")
        if any((n.get("Name") or "") == "LOC" for n in nozzles):
            result["issues"].append("Type=C 的 Nozzle 使用了 Name=LOC（红线）")
        if nozzles:
            port_names = [n.get("PortName") for n in nozzles]
            if len(set(port_names)) != len(port_names):
                result["issues"].append("管嘴 PortName 重复: %s" % port_names)

    result["ok"] = not result["issues"]
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="设备 .peqx 模板体检")
    parser.add_argument("--root", default=os.path.join(PYSCRIPTS_DIR, "custom_scripts", "06_equipment"))
    parser.add_argument("--output-dir", default="")
    args = parser.parse_args(argv)

    root = os.path.abspath(args.root)
    scripts = sorted(
        os.path.join(root, n) for n in os.listdir(root)
        if n.endswith(".py") and not n.startswith("_")
    )
    out_dir = os.path.abspath(args.output_dir or default_suite_output("peqx"))
    os.makedirs(out_dir, exist_ok=True)

    results = [check_one(p) for p in scripts]
    ok = [r for r in results if r["ok"]]
    failed = [r for r in results if not r["ok"]]
    payload = {
        "root": root,
        "total": len(results),
        "success": len(ok),
        "failed": len(failed),
        "results": results,
    }
    write_json(os.path.join(out_dir, "peqx_report.json"), payload)

    lines = ["设备模板 .peqx 体检", "=" * 60,
             "脚本数: %d，通过: %d，失败: %d" % (len(results), len(ok), len(failed)), ""]
    for r in results:
        tag = "OK  " if r["ok"] else "FAIL"
        lines.append("%s %-34s %s / %s  管嘴 %d" % (
            tag, r["name"], r["part_type"], r["part_sub_type"], r["nozzles"]))
        for issue in r["issues"]:
            lines.append("      ! " + issue)
        for warn in r["warnings"]:
            lines.append("      ~ " + warn)
    text = "\n".join(lines) + "\n"
    with open(os.path.join(out_dir, "peqx_report.txt"), "w", encoding="utf-8") as fp:
        fp.write(text)
    print(text)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
