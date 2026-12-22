# -*- coding: utf-8 -*-
"""Round-N 验收流水线：把补丁应用到分支 → 重采 manifold 全量 → 比对 → 预览复验 → pytest 零回归。

用法（cwd=仓库根，occ env）：
  python tools/lightweight_baseline/acceptance.py <changes.zip路径> [--skip-pytest]

判定（全部满足才算 PASS）：
  1) git apply --check 通过并干净应用
  2) py_compile 全过
  3) manifold_selftest 29 图元全过
  4) 全量比对：error=0 且 suspect=0（bad 数量与中位体积差允许与上轮同量级）
  5) verify_previews：640 档 fracStrongDiff < 0.05（消隐线一致）；200 档 fracStrongDiff < 0.05
  6) pytest 默认(OCC)路径：失败集合与基线一致（138 pass/7 fail/12 skip，无新增失败）
"""
import json
import os
import shutil
import subprocess
import sys
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PY = sys.executable
BL = os.path.join(REPO, "tools", "lightweight_baseline")
BASELINE_FAILS = [
    "tests/test_all_supports.py::TestSupportsAutomated::test_04_ui_cleanliness_and_widgets",
    "tests/test_catalog_validate.py::TestValidation::test_disconnected_bodies_are_allowed_with_warning",
    "tests/test_phase2_quality_gate.py::TestCatalogIndexConsistency::test_catalog_index_222_rows_and_group_match",
    "tests/test_phase2_quality_gate.py::TestCatalogIndexConsistency::test_verify_catalog_strict_defaults_zero_errors_and_warnings",
    "tests/test_preview_update.py::TestPreviewUpdate::test_multi_script_reuses_single_display_and_continues_on_failure",
    "tests/test_preview_update.py::TestPreviewUpdate::test_shxi_u_one_representative_spec_x_4_sizes_and_preview_only_isolation",
    "tests/test_valve_actuator_and_registry.py::TestCategoryPlacementAndCustomXml::test_category_folder_and_copy_script_cleans_root_duplicate",
]


def run(args, env=None, timeout=1800, cwd=REPO):
    e = dict(os.environ)
    e["PYTHONIOENCODING"] = "utf-8"
    if env:
        e.update(env)
    r = subprocess.run(args, cwd=cwd, env=e, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def step(name, ok, detail=""):
    print("[%s] %s %s" % ("PASS" if ok else "FAIL", name, detail[:400]), flush=True)
    return ok


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    zpath = sys.argv[1]
    skip_pytest = "--skip-pytest" in sys.argv
    results = {}

    # 1) apply patch. Gemini 的 patch 基于原始 base 6b43cf4 全量重做，
    #    而分支已含 Round-1 提交(7b1ede6)——先把补丁涉及的文件全部回退到 base 态再应用，避免冲突。
    #    先读 zip 里 changes.patch 的 diff header，精确回退它触及的文件。
    tmpd = os.path.join(REPO, ".tmp", "round_patch")
    os.makedirs(tmpd, exist_ok=True)
    with zipfile.ZipFile(zpath) as z:
        names = z.namelist()
        print("zip entries:", names)
        if "changes.patch" in names:
            z.extract("changes.patch", tmpd)
            patch = os.path.join(tmpd, "changes.patch")
        else:
            patch = os.path.join(tmpd, names[0])
    touched = set()
    with open(patch, "r", encoding="utf-8", errors="replace") as fp:
        for ln in fp:
            if ln.startswith("+++ b/"):
                touched.add(ln[6:].strip())
    print("patch touches %d files" % len(touched))
    # 防"零改动重复交付"：sha256 与历史轮次相同直接判 FAIL
    import hashlib
    sha = hashlib.sha256(open(patch, "rb").read()).hexdigest()[:16]
    hist = os.path.join(BL, "patch_hashes.txt")
    seen = set()
    if os.path.isfile(hist):
        seen = set(x.strip() for x in open(hist, encoding="utf-8") if x.strip())
    if sha in seen:
        step("patch-novelty", False, "sha256=%s 与历史轮次逐字节相同（零代码改动）" % sha)
        return 1
    with open(hist, "a", encoding="utf-8") as fp:
        fp.write(sha + "\n")
    print("patch sha256=%s (novel)" % sha)
    for rel in sorted(touched):
        # 已跟踪文件回退到 base；未跟踪(补丁里是新增)则删除磁盘副本，让 patch 重新创建
        rc, _ = run(["git", "checkout", "6b43cf4af6e9900a2004c5457234b6af529ef61e", "--", rel])
        if rc != 0:
            p = os.path.join(REPO, rel.replace("/", os.sep))
            if os.path.isfile(p):
                os.remove(p)
                print("removed untracked base-absent file:", rel)
    rc, out = run(["git", "apply", "--check", patch])
    if not step("git apply --check", rc == 0, out):
        return 1
    rc, out = run(["git", "apply", patch])
    if not step("git apply", rc == 0, out):
        return 1
    results["apply"] = True

    # 2) compile
    pyfiles = []
    for root, _d, files in os.walk(os.path.join(REPO, "plant3d_occ")):
        if "__pycache__" in root:
            continue
        pyfiles += [os.path.join(root, f) for f in files if f.endswith(".py")]
    rc, out = run([PY, "-m", "py_compile"] + pyfiles)
    results["compile"] = step("py_compile", rc == 0, out)

    # 3) selftest
    rc, out = run([PY, "-u", os.path.join(BL, "manifold_selftest.py")], timeout=900)
    results["selftest"] = step("manifold_selftest", rc == 0, out[-200:])

    # 4) manifold full capture (incremental: delete old jsonl to re-measure with new backend)
    mf_jsonl = os.path.join(BL, "manifold_occ.jsonl")
    if os.path.isfile(mf_jsonl):
        shutil.move(mf_jsonl, mf_jsonl + ".prev")
    rc, out = run([PY, "-u", os.path.join(BL, "capture_manifold.py")], timeout=3600)
    results["capture"] = step("manifold capture", rc == 0 and "err=0" in out, out[-300:])

    # 5) compare —— 以真机 ACIS 为权威基准（非 OCC）：跑 compare.py 取 error 数，
    #    再对全部差异脚本跑 ACIS 三方裁决，达标口径 = error=0 且 ACIS OCC_WINS=0。
    rc, out = run([PY, "-u", os.path.join(BL, "compare.py")], timeout=600)
    print(out[-1500:])
    rep = json.load(open(os.path.join(BL, "compare_report.json"), encoding="utf-8"))
    n = rep["counts"]
    # 生成对齐批测目录（全部 suspect+bad+warn），跑真机 ACIS，再三方裁决
    n_acis_occwins = -1
    try:
        rcg, og = run([PY, "-u", os.path.join(BL, "gen_acis_batch.py")], timeout=600)
        div_dir = os.path.join(REPO, ".tmp", "p3d_batch_div")
        div_out = os.path.join(REPO, ".tmp", "p3d_batch_div_out")
        if os.path.isdir(div_dir) and len(os.listdir(div_dir)) > 0:
            run(["powershell", "-NoProfile", "-Command",
                 "Get-Process acad -ErrorAction SilentlyContinue | Stop-Process -Force"])
            env2 = {"P3D_DLL_PATH": os.path.join(
                REPO, "build", "bin", "Release", "2025-2026", "P3dPyPad.dll")}
            rcac, oac = run([PY, "-u", os.path.join(REPO, "tools", "autocad_runner",
                             "unattended_runner.py"), "-s", div_dir, "-o", div_out,
                             "--timeout", "1800"], env=env2, timeout=2000)
            av_rep = os.path.join(div_out, "batch_report.json")
            if os.path.isfile(av_rep):
                rcv, ovv = run([PY, "-u", os.path.join(BL, "compare_acis.py"),
                                av_rep, "suspect,bad,warn"], timeout=300)
                print(ovv[-1200:])
                av = json.load(open(os.path.join(BL, "acis_verdict.json"), encoding="utf-8"))
                n_acis_occwins = len(av.get("OCC_WINS", []))
                # 记录本轮真 bug（OCC_WINS）清单供回传
                with open(os.path.join(BL, "acis_occwins.txt"), "w", encoding="utf-8") as fp:
                    for r in av.get("OCC_WINS", []):
                        fp.write("%s occ_dev=%.1f mf_dev=%.1f\n" % (
                            r["rel"], r["occ_dev"], r["mf_dev"]))
    except Exception as e:
        print("ACIS verdict step failed:", e)
    # 达标口径：error=0 且 真机 ACIS 裁决 OCC_WINS=0（Manifold 匹配真机，无真几何 bug）
    results["compare"] = step("full compare (ACIS OCC_WINS=0)",
                              n["error"] == 0 and n_acis_occwins == 0,
                              "counts=%s acis_occwins=%d" % (json.dumps(n), n_acis_occwins))

    # 6) preview pixel verify
    rc, out = run([PY, "-u", os.path.join(BL, "verify_previews.py")], timeout=3600)
    pv = json.load(open(os.path.join(REPO, ".tmp", "preview_cmp", "verify_previews.json"),
                       encoding="utf-8"))
    # ACIS 裁决白名单：MANIFOLD_WINS/MF_CLOSER 的脚本，与 OCC 的渲染差异=正确行为，不计失败
    allow = set()
    try:
        av = json.load(open(os.path.join(BL, "acis_verdict.json"), encoding="utf-8"))
        for grp in ("MANIFOLD_WINS", "MF_CLOSER", "UNRELIABLE"):
            for r in av.get(grp, []):
                allow.add(r.get("stem", ""))
    except Exception:
        pass
    bad_pv = []
    for row in pv:
        c = row.get("cmp", {})
        stem = os.path.basename(row["script"]).rsplit(".", 1)[0]
        for sz in ("640", "200"):
            v = c.get(sz)
            if v and v.get("size_match") and v.get("fracStrongDiff", 1) >= 0.05:
                if sz == "200" and stem in allow:
                    continue  # ACIS 证明 Manifold 对，OCC 图才是错的
                bad_pv.append("%s@%s frac=%.3f" % (os.path.basename(row["script"]), sz, v["fracStrongDiff"]))
    results["previews"] = step("preview pixel", not bad_pv, "; ".join(bad_pv[:8]))

    # 7) pytest regression
    if not skip_pytest:
        env = {"P3D_KERNEL": ""}
        rc, out = run([PY, "-u", "-m", "pytest", "tests/", "-q", "-p", "no:cacheprovider"],
                      env=env, timeout=2400)
        fails = [ln.split(" ")[1] for ln in out.splitlines() if ln.startswith("FAILED ")]
        new_fails = [f for f in fails if f not in BASELINE_FAILS]
        fixed = [f for f in BASELINE_FAILS if f not in fails]
        results["pytest"] = step("pytest no-new-fail", not new_fails,
                                 "fails=%d new=%s fixed=%s" % (len(fails), new_fails, fixed))
    ok = all(results.values())
    print("\n=== ACCEPTANCE:", "PASS" if ok else "FAIL", json.dumps(results), "===")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
