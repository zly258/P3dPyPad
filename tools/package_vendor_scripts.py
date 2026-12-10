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
import zlib


MAX_PART_MB = 45.0
"""单个压缩包体积上限（MB），超过即拆分分卷。"""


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

ALL_README = """AutoCAD Plant 3D 2026 原厂脚本全量包（%(count)d 个 .py，不含图片）

目录结构：
  scripts/           A 级：原厂目录构件（Plant 3D 规格编辑器可摆放）2930 个
  scripts_legacy/    B 级：内部/遗留构件（旧代阀门族等）33512 个
  libraries/         C 级：建模辅助模块（几何基元、参数换算、公共库）4319 个

所有 .py 均由 P3dPyPad 的 py311 反编译器从 Plant 3D 2026 安装包
（PLNT3D\\ContentScripts\\variants.zip）的字节码还原，语法校验 0 错误。
预览图体积较大，未包含在本包内；需要看图请用 HTML 图文报告。
索引.csv 为 40761 行总索引。
"""

A_SCRIPTS_README = """AutoCAD Plant 3D 2026 原厂目录构件脚本（A 级）%(count)d 个

scripts/ 下按 Plant 3D 分类分目录：
  01_支吊架_Supports / 02_设备_Equipment / 03_管件_PipeFittings /
  04_阀门_Valves / 05_仪表_Instruments

这批构件在原厂 metadata 里有配套参数 XML，Plant 3D 规格编辑器可直接摆放。
本包只含脚本，不含图片与 XML（参数表见安装包 metadata 目录）。
"""

B_SCRIPTS_README = """AutoCAD Plant 3D 2026 原厂内部/遗留构件脚本（B 级）%(count)d 个

scripts_legacy/ 下按「中文家族 / 原厂子包」两级组织。
这批脚本同样带 @activate、能建出实体，但原厂未提供参数 XML 与预览图，
在 Plant 3D 规格编辑器里不显示，需要自行按脚本内的 @param 声明填参数。
本包只含脚本，不含图片。
"""

C_SCRIPTS_README = """AutoCAD Plant 3D 2026 原厂建模辅助模块（C 级）%(count)d 个

libraries/ 下保持原厂包结构：
  aqa/     数学与几何基元
  varmain/ primitiv、var_basic、var_util、各 *_util 等公共库
这些模块没有 @activate，只提供基元与参数换算，被 A/B 级构件 import。
本包只含脚本，不含图片。
"""


def package_tier_a(root, out_zip, max_mb=MAX_PART_MB):
    reports = os.path.join(root, "reports")
    rows = read_csv(os.path.join(reports, "原厂构件清单.csv"))
    total_img = 0
    total_xml = 0
    writer = PartZipWriter(os.path.dirname(out_zip), os.path.basename(out_zip), max_mb)
    for row in rows:
        cat = row["分类"]
        script = os.path.join(root, row["脚本"].replace("\\", os.sep))
        if not os.path.isfile(script):
            continue
        unit = [(script, "%s/%s" % (cat, os.path.basename(script)))]
        img = row.get("预览图640", "")
        if img and os.path.isfile(os.path.join(root, img.replace("\\", os.sep))):
            unit.append((os.path.join(root, img.replace("\\", os.sep)),
                         "%s/%s" % (cat, os.path.basename(img))))
            total_img += 1
        xml = row.get("参数元数据", "")
        if xml and os.path.isfile(os.path.join(root, xml.replace("\\", os.sep))):
            unit.append((os.path.join(root, xml.replace("\\", os.sep)),
                         "%s/%s" % (cat, os.path.basename(xml))))
            total_xml += 1
        writer.add_unit(unit)
    for extra in ("索引.csv", "统计.md"):
        path = os.path.join(root, extra)
        if os.path.isfile(path):
            writer.add_unit([(path, extra)])
    writer.writestr("说明.txt", A_README % {"count": len(rows), "img": total_img, "xml": total_xml})
    parts = writer.close()
    return len(rows), total_img, total_xml, [(p, os.path.getsize(p)) for p in parts]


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


def estimate_zip_bytes(path):
    """估算该文件写入 deflate 压缩包后的字节数（含 zip 头部开销）。"""
    compressor = zlib.compressobj(6, zlib.DEFLATED, -15)
    total = 0
    with open(path, "rb") as fp:
        while True:
            chunk = fp.read(1 << 20)
            if not chunk:
                break
            total += len(compressor.compress(chunk))
    total += len(compressor.flush())
    # zip 每个条目还有本地头+中央目录约 160 字节固定开销
    return total + 200


class PartZipWriter:
    """把若干条目写成不超过 max_mb 的多个分卷 zip（_part1/_part2…）。"""

    def __init__(self, out_dir, base_name, max_mb=MAX_PART_MB):
        self.out_dir = out_dir
        self.base_name = base_name
        self.limit = max_mb * 1024 * 1024
        self.parts = []
        self._open(1)

    def _open(self, index):
        base, ext = os.path.splitext(self.base_name)
        self.current_name = os.path.join(self.out_dir, "%s_part%d%s" % (base, index, ext))
        self.zf = zipfile.ZipFile(self.current_name, "w", zipfile.ZIP_DEFLATED, compresslevel=6)
        self.current_bytes = 0
        self.current_items = 0
        self.parts.append(self.current_name)

    def add_unit(self, files):
        """files: [(src_path, arcname), ...]，同一构件的文件不跨卷。"""
        files = [(s, a) for s, a in files if os.path.isfile(s)]
        if not files:
            return
        est = sum(estimate_zip_bytes(s) for s, _ in files)
        if self.current_items and self.current_bytes + est > self.limit * 0.93:
            self.zf.close()
            self._open(len(self.parts) + 1)
        for src, arc in files:
            self.zf.write(src, arc)
            self.current_bytes += self.zf.getinfo(arc).compress_size + 200
        self.current_items += len(files)

    def writestr(self, name, text):
        self.zf.writestr(name, text)
        self.current_bytes += len(text)

    def close(self):
        self.zf.close()
        for part in self.parts:
            size = os.path.getsize(part)
            if size > self.limit:
                print("警告: %s 体积 %.1f MB 超过上限" % (
                    os.path.basename(part), size / 1048576.0))
        return self.parts


def package_scripts_only(root, out_zip, manifest_name, arc_prefix, readme_text,
                         max_mb=MAX_PART_MB):
    """只打包脚本（不含图片），目录结构与提取目录一致，超限自动分卷。"""
    reports = os.path.join(root, "reports")
    rows = read_csv(os.path.join(reports, manifest_name))
    writer = PartZipWriter(os.path.dirname(out_zip), os.path.basename(out_zip), max_mb)
    count = 0
    for row in rows:
        script = os.path.join(root, row["脚本"].replace("\\", os.sep))
        if not os.path.isfile(script):
            continue
        arc = row["脚本"].replace("\\", "/")
        prefix = arc_prefix + "/"
        if arc.startswith(prefix):
            arc = arc[len(prefix):]
        writer.add_unit([(script, arc)])
        count += 1
    writer.writestr("说明.txt", readme_text % {"count": count})
    writer.writestr("索引.csv", open(os.path.join(root, "索引.csv"), "rb").read().decode("utf-8-sig"))
    parts = writer.close()
    return [(p, count, os.path.getsize(p)) for p in parts]


def package_all_scripts(root, out_zip, max_mb=MAX_PART_MB):
    """全量脚本包：A 级目录构件 + B 级遗留构件 + C 级库模块，不含任何图片。"""
    reports = os.path.join(root, "reports")
    count = 0
    writer = PartZipWriter(os.path.dirname(out_zip), os.path.basename(out_zip), max_mb)
    for manifest in ("原厂构件清单.csv", "原厂遗留构件清单.csv", "原厂库模块清单.csv"):
        for row in read_csv(os.path.join(reports, manifest)):
            script = os.path.join(root, row["脚本"].replace("\\", os.sep))
            if not os.path.isfile(script):
                continue
            writer.add_unit([(script, row["脚本"].replace("\\", "/"))])
            count += 1
    for extra in ("索引.csv", "统计.md", "README.md"):
        path = os.path.join(root, extra)
        if os.path.isfile(path):
            writer.add_unit([(path, extra)])
    writer.writestr("说明.txt", ALL_README % {"count": count})
    parts = writer.close()
    return count, [(p, os.path.getsize(p)) for p in parts]


def main() -> int:
    ap = argparse.ArgumentParser(description="Package vendor scripts")
    ap.add_argument("--root", required=True, help="extraction root directory")
    ap.add_argument("--out", required=True, help="output directory for zips")
    ap.add_argument("--max-mb", type=float, default=MAX_PART_MB,
                    help="单个压缩包体积上限（MB），超过自动分卷")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    max_mb = args.max_mb

    # 清理上一轮遗留的旧包（命名规则已变）
    for name in os.listdir(args.out):
        if name.lower().endswith(".zip"):
            os.remove(os.path.join(args.out, name))

    a_zip = os.path.join(args.out, "A_原厂构件含图包.zip")
    count, img, xml, parts = package_tier_a(args.root, a_zip, max_mb)
    print("A 级(含图): %d 构件, %d 图, %d XML, %d 卷" % (count, img, xml, len(parts)))
    for p, size in parts:
        print("   %.1f MB -> %s" % (size / 1048576.0, os.path.basename(p)))

    z1 = os.path.join(args.out, "1_原厂目录构件_scripts.zip")
    for name, count, size in package_scripts_only(args.root, z1, "原厂构件清单.csv",
                                                  "scripts", A_SCRIPTS_README, max_mb):
        print("1 目录构件: %d 个, %.1f MB -> %s" % (count, size / 1048576.0, os.path.basename(name)))

    z2 = os.path.join(args.out, "2_原厂遗留构件_scripts_legacy.zip")
    for name, count, size in package_scripts_only(args.root, z2, "原厂遗留构件清单.csv",
                                                  "scripts_legacy", B_SCRIPTS_README, max_mb):
        print("2 遗留构件: %d 个, %.1f MB -> %s" % (count, size / 1048576.0, os.path.basename(name)))

    z3 = os.path.join(args.out, "3_原厂库模块_libraries.zip")
    for name, count, size in package_scripts_only(args.root, z3, "原厂库模块清单.csv",
                                                  "libraries", C_SCRIPTS_README, max_mb):
        print("3 库模块: %d 个, %.1f MB -> %s" % (count, size / 1048576.0, os.path.basename(name)))

    all_zip = os.path.join(args.out, "4_原厂脚本全量包_不含图片.zip")
    count, parts = package_all_scripts(args.root, all_zip, max_mb)
    print("全量脚本(不含图): %d, %d 卷" % (count, len(parts)))
    for p, size in parts:
        print("   %.1f MB -> %s" % (size / 1048576.0, os.path.basename(p)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
