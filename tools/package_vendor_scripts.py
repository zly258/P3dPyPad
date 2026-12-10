# -*- coding: utf-8 -*-
"""把原厂提取结果打包成便于分发的 zip。

产出三个包：
  * 原厂构件包_A级目录构件.zip   —— 按 Plant 3D 分类目录组织，每个构件含
    .py 脚本 + 一张 _640 预览图 + 一份参数 XML
  * 原厂脚本包_B级遗留构件.zip   —— 按中文家族 / 原厂子包组织，仅 .py
  * 原厂库包_C级建模辅助.zip     —— 按原厂包结构组织，仅 .py

每个包根目录带一份索引 CSV 与说明文本。
"""

from __future__ import annotations

import argparse
import csv
import os
import zipfile


def read_csv(path):
    if not os.path.isfile(path):
        return []
    with open(path, "r", encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def add_file(zf, src, arcname):
    if not os.path.isfile(src):
        return False
    zf.write(src, arcname)
    return True


A_README = """AutoCAD Plant 3D 2026 原厂目录构件（A 级）%(count)d 个

目录结构与 Plant 3D 分类一致：
  01_支吊架_Supports / 02_设备_Equipment / 03_管件_PipeFittings /
  04_阀门_Valves / 05_仪表_Instruments

每个构件包含：
  <构件名>.py    反编译出的原厂脚本（Plant 3D 2026 安装包 variants.zip 字节码还原）
  <构件名>.png    原厂预览图（_640 档，每构件一张）
  <构件名>.xml    原厂参数元数据

预览图 %(img)d 张、参数 XML %(xml)d 份。
索引.csv 为 40761 行总索引（层级 / 中文名 / 名称 / 分组 / 脚本 / 图 / XML / pyc）。
"""

B_README = """AutoCAD Plant 3D 2026 原厂内部/遗留构件（B 级）%(count)d 个

带 @activate 但未进 Plant 3D 目录的真实构件脚本，主要是旧代阀门族
（CPV3/CPV4/CPVI…）的成百上千个变体实现。

目录：<中文家族>/<原厂子包>/<原厂子子包>/
这些构件没有原厂参数 XML，也没有预览图。
"""

C_README = """AutoCAD Plant 3D 2026 原厂建模辅助模块（C 级）%(count)d 个

没有 @activate，只提供几何基元、参数换算与公共函数，被 A/B 级构件 import：
  aqa/     数学与几何基元
  varmain/ primitiv、var_basic、var_util、*_util 等
"""


def package_tier_a(root, out_zip):
    reports = os.path.join(root, "reports")
    rows = read_csv(os.path.join(reports, "原厂构件清单.csv"))
    total_img = 0
    total_xml = 0
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for row in rows:
            cat = row["分类"]
            script = os.path.join(root, row["脚本"].replace("\\", os.sep))
            if not add_file(zf, script, "%s/%s" % (cat, os.path.basename(script))):
                continue
            img = row.get("预览图640", "")
            if img and add_file(zf, os.path.join(root, img.replace("\\", os.sep)),
                                "%s/%s" % (cat, os.path.basename(img))):
                total_img += 1
            xml = row.get("参数元数据", "")
            if xml and add_file(zf, os.path.join(root, xml.replace("\\", os.sep)),
                                "%s/%s" % (cat, os.path.basename(xml))):
                total_xml += 1
        zf.write(os.path.join(root, "索引.csv"), "索引.csv")
        zf.write(os.path.join(root, "统计.md"), "统计.md")
        zf.writestr("说明.txt", A_README % {"count": len(rows), "img": total_img, "xml": total_xml})
    return len(rows), total_img, total_xml


def package_generic(root, out_zip, manifest_name, arc_root, readme_text):
    reports = os.path.join(root, "reports")
    rows = read_csv(os.path.join(reports, manifest_name))
    count = 0
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for row in rows:
            script = os.path.join(root, row["脚本"].replace("\\", os.sep))
            if not os.path.isfile(script):
                continue
            rel = row["脚本"].replace("\\", "/")
            prefix = arc_root + "/"
            if rel.startswith(prefix):
                rel = rel[len(prefix):]
            zf.write(script, rel)
            count += 1
        zf.write(os.path.join(root, "索引.csv"), "索引.csv")
        zf.writestr("说明.txt", readme_text % {"count": count})
    return count


def main() -> int:
    ap = argparse.ArgumentParser(description="Package vendor scripts")
    ap.add_argument("--root", required=True, help="extraction root directory")
    ap.add_argument("--out", required=True, help="output directory for zips")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    a_zip = os.path.join(args.out, "原厂构件包_A级目录构件.zip")
    count, img, xml = package_tier_a(args.root, a_zip)
    print("A 级: %d 构件, %d 图, %d XML -> %s" % (count, img, xml, a_zip))

    b_zip = os.path.join(args.out, "原厂脚本包_B级遗留构件.zip")
    count = package_generic(args.root, b_zip, "原厂遗留构件清单.csv", "scripts_legacy", B_README)
    print("B 级: %d 脚本 -> %s" % (count, b_zip))

    c_zip = os.path.join(args.out, "原厂库包_C级建模辅助.zip")
    count = package_generic(args.root, c_zip, "原厂库模块清单.csv", "libraries", C_README)
    print("C 级: %d 模块 -> %s" % (count, c_zip))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
