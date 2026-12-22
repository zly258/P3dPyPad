# -*- coding: utf-8 -*-
"""测量 web 离线包体（区分 OCCT-WASM vs Manifold-WASM 路径）。

用法: python tools/lightweight_baseline/measure_web_size.py
输出: 各 wasm/js 资源体积、总包体、与基线 42.75MB libcascade 对比。
"""
import os

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WEB = os.path.join(REPO, "web")


def dirsize(d, exts=None):
    tot = 0
    n = 0
    for root, _dd, files in os.walk(d):
        for f in files:
            if exts and not f.lower().endswith(exts):
                continue
            try:
                tot += os.path.getsize(os.path.join(root, f))
                n += 1
            except Exception:
                pass
    return tot, n


def main():
    print("=== WASM 文件 ===")
    occ_total = 0
    man_total = 0
    for root, _d, files in os.walk(WEB):
        for f in files:
            if f.lower().endswith(".wasm"):
                p = os.path.join(root, f)
                sz = os.path.getsize(p)
                rel = os.path.relpath(p, WEB).replace("\\", "/")
                tag = ""
                if "libcascade" in rel or "opencascade" in rel.lower():
                    occ_total += sz
                    tag = "[OCC]"
                elif "manifold" in rel.lower():
                    man_total += sz
                    tag = "[MANIFOLD]"
                print("  %10.2f MB  %s %s" % (sz / 1e6, tag, rel))
    print("\nOCC wasm 合计: %.2f MB" % (occ_total / 1e6))
    print("Manifold wasm 合计: %.2f MB" % (man_total / 1e6))
    if occ_total and man_total:
        print("默认路径若走 Manifold，可省: %.2f MB" % ((occ_total - man_total) / 1e6))
    # JS libs
    print("\n=== JS 资源 ===")
    for sub in ("public/libs", "public/libcascade", "public/libs/manifold", "src"):
        d = os.path.join(WEB, sub)
        if os.path.isdir(d):
            tot, n = dirsize(d)
            print("  %-28s %8.2f MB (%d files)" % (sub, tot / 1e6, n))
    # 总包体（不含 pyscripts 数据、不含 node_modules）
    tot, n = 0, 0
    for root, dirs, files in os.walk(WEB):
        dirs[:] = [x for x in dirs if x not in ("node_modules", "pyscripts")]
        for f in files:
            try:
                tot += os.path.getsize(os.path.join(root, f)); n += 1
            except Exception:
                pass
    print("\nweb 代码+资源总包体(不含pyscripts/node_modules): %.2f MB (%d files)" % (tot / 1e6, n))


if __name__ == "__main__":
    main()
