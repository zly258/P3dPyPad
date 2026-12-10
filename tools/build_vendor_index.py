# -*- coding: utf-8 -*-
"""为原厂提取目录生成总索引与统计报告。

输入（均在本工具之前生成）：
  * 原厂构件清单.csv      —— A 级目录构件 2930 行（含图片、XML）
  * 原厂遗留构件清单.csv  —— B 级内部/遗留构件 33512 行
  * 原厂库模块清单.csv    —— C 级建模辅助模块 4319 行

输出：
  * 索引.csv              —— 40761 行总索引：层级 / 中文名 / 名称 / 分组 / 脚本 / 图片 / XML / 原厂 pyc
  * 统计.md               —— 各类数量、目录规模、Top 分布
  * 统计.csv              —— 统计表（分类, 层级, 名称, 数量, 脚本数）
"""

from __future__ import annotations

import argparse
import csv
import os
from collections import Counter, defaultdict


def read_csv(path):
    if not os.path.isfile(path):
        return []
    with open(path, "r", encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))


def dir_stats(root):
    out = []
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if os.path.isdir(path):
            files = 0
            size = 0
            for dirpath, _dirs, filenames in os.walk(path):
                for filename in filenames:
                    files += 1
                    size += os.path.getsize(os.path.join(dirpath, filename))
            out.append((name, files, size))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Build vendor index and statistics")
    ap.add_argument("--root", required=True, help="extraction root directory")
    args = ap.parse_args()
    root = args.root

    reports = os.path.join(root, "reports")
    a_rows = read_csv(os.path.join(reports, "原厂构件清单.csv"))
    b_rows = read_csv(os.path.join(reports, "原厂遗留构件清单.csv"))
    c_rows = read_csv(os.path.join(reports, "原厂库模块清单.csv"))
    cn_rows = read_csv(os.path.join(reports, "原厂构件分类表.csv"))
    cn_map = {row["构件名称"].lower(): row["中文名称"] for row in cn_rows}

    index_rows = []
    for row in a_rows:
        index_rows.append(
            {
                "层级": "A 目录构件",
                "中文名称": cn_map.get(row["构件名称"].lower(), ""),
                "名称": row["构件名称"],
                "Plant3D分组": row["Plant3D分组"],
                "脚本": row["脚本"],
                "预览图640": row.get("预览图640", ""),
                "参数XML": row.get("参数元数据", ""),
                "原厂字节码": row.get("原厂字节码", ""),
            }
        )
    for row in b_rows:
        index_rows.append(
            {
                "层级": "B 内部/遗留构件",
                "中文名称": row["中文名称"],
                "名称": row["构件名称"],
                "Plant3D分组": row["Plant3D分组"],
                "脚本": row["脚本"],
                "预览图640": "",
                "参数XML": "",
                "原厂字节码": row["原厂字节码"],
            }
        )
    for row in c_rows:
        index_rows.append(
            {
                "层级": "C 建模辅助模块",
                "中文名称": row.get("角色", ""),
                "名称": os.path.basename(row["模块路径"])[:-4],
                "Plant3D分组": row["角色"],
                "脚本": row["脚本"],
                "预览图640": "",
                "参数XML": "",
                "原厂字节码": row["模块路径"],
            }
        )

    index_csv = os.path.join(root, "索引.csv")
    with open(index_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(index_rows[0].keys()))
        writer.writeheader()
        writer.writerows(index_rows)

    # all_scripts/：把三级脚本全部平铺到一个目录里，方便全局检索。
    # 原厂不同层级存在同名文件（如 A 级 cpb.py 与遗留 cpb.py），重名时给
    # 后写入者加层级前缀，保证一个目录里覆盖全部脚本且不互相覆盖。
    flat_dir = os.path.join(root, "all_scripts")
    if os.path.isdir(flat_dir):
        import shutil

        shutil.rmtree(flat_dir)
    os.makedirs(flat_dir)
    taken = set()
    tier_code = {"A 目录构件": "A", "B 内部/遗留构件": "B", "C 建模辅助模块": "C"}
    flat_rows = []
    for row in index_rows:
        src = os.path.join(root, row["脚本"].replace("\\", os.sep))
        if not os.path.isfile(src):
            continue
        stem = os.path.splitext(os.path.basename(row["脚本"]))[0]
        name = stem + ".py"
        if name.lower() in taken:
            name = "%s_%s.py" % (tier_code.get(row["层级"], "X"), stem)
            suffix = 2
            while name.lower() in taken:
                name = "%s_%s_%d.py" % (tier_code.get(row["层级"], "X"), stem, suffix)
                suffix += 1
        taken.add(name.lower())
        dst = os.path.join(flat_dir, name)
        import shutil

        shutil.copy2(src, dst)
        flat_rows.append({"扁平文件名": name, **row})
    flat_csv = os.path.join(root, "reports", "扁平脚本对照表.csv")
    with open(flat_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=list(flat_rows[0].keys()))
        writer.writeheader()
        writer.writerows(flat_rows)
    print("flat copy -> %s (%d files)" % (flat_dir, len(flat_rows)))

    # 统计
    tier_counter = Counter(r["层级"] for r in index_rows)
    a_cn = defaultdict(int)
    for row in a_rows:
        for token in (row["Plant3D分组"] or "(未分组)").split(","):
            a_cn[token.strip()] += 1
    b_cn = Counter(row["中文名称"] or "(其他)" for row in b_rows)
    c_role = Counter(row.get("角色", "") for row in c_rows)

    stat_rows = []
    for token, count in sorted(a_cn.items(), key=lambda kv: -kv[1]):
        stat_rows.append(["A 目录构件", token, count])
    for name, count in b_cn.most_common():
        stat_rows.append(["B 内部/遗留构件", name, count])
    for name, count in c_role.most_common():
        stat_rows.append(["C 建模辅助模块", name, count])

    stats_csv = os.path.join(root, "统计.csv")
    with open(stats_csv, "w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["层级", "分类/名称", "数量"])
        writer.writerows(stat_rows)

    stats_md = os.path.join(root, "统计.md")
    with open(stats_md, "w", encoding="utf-8") as fp:
        fp.write("# 原厂提取统计\n\n")
        fp.write("## 一、总览\n\n")
        fp.write("| 层级 | 数量 | 存放目录 | 说明 |\n|---|---:|---|---|\n")
        fp.write("| A 目录构件 | %d | `scripts/` | 原厂 metadata 有参数 XML，Plant 3D 规格编辑器可摆放 |\n"
                 % tier_counter.get("A 目录构件", 0))
        fp.write("| B 内部/遗留构件 | %d | `scripts_legacy/` | 带 `@activate` 但未进目录，旧代阀门族等 |\n"
                 % tier_counter.get("B 内部/遗留构件", 0))
        fp.write("| C 建模辅助模块 | %d | `libraries/` | 无 `@activate`，几何基元/参数换算/公共库 |\n"
                 % tier_counter.get("C 建模辅助模块", 0))
        fp.write("| **合计** | **%d** | | 原厂 `variants.zip` 全部 .pyc |\n\n"
                 % sum(tier_counter.values()))

        fp.write("## 二、目录规模\n\n")
        fp.write("| 目录 | 文件数 | 体积 |\n|---|---:|---:|\n")
        for name, files, size in dir_stats(root):
            fp.write("| `%s/` | %d | %.1f MB |\n" % (name, files, size / 1048576.0))

        fp.write("\n## 三、A 级目录构件（按 Plant3D 分组）\n\n")
        fp.write("| Plant3D 分组 | 数量 |\n|---|---:|\n")
        for token, count in sorted(a_cn.items(), key=lambda kv: -kv[1]):
            fp.write("| %s | %d |\n" % (token, count))

        fp.write("\n## 四、B 级遗留构件（按中文家族）\n\n")
        fp.write("| 中文家族 | 数量 |\n|---|---:|\n")
        for name, count in b_cn.most_common():
            fp.write("| %s | %d |\n" % (name, count))

        fp.write("\n## 五、C 级库模块（按角色）\n\n")
        fp.write("| 角色 | 数量 |\n|---|---:|\n")
        for name, count in c_role.most_common():
            fp.write("| %s | %d |\n" % (name, count))

    print("index -> %s (%d rows)" % (index_csv, len(index_rows)))
    print("stats -> %s / %s" % (stats_md, stats_csv))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
