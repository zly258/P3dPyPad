# -*- coding: utf-8 -*-
"""分块真机 ACIS 批测：把 .tmp/p3d_batch_full 切成 N 块，每块用全新 Plant 3D 会话跑
（块间正常退出 CAD，保存提示由用户处理），合并为 .tmp/p3d_batch_acis_all/batch_report.json。

用法: python tools/lightweight_baseline/run_acis_chunks.py [chunk_size]
"""
import json
import os
import shutil
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PY = sys.executable
SRC = os.path.join(REPO, ".tmp", "p3d_batch_full")
WORK = os.path.join(REPO, ".tmp", "p3d_batch_chunks")
MERGE = os.path.join(REPO, ".tmp", "p3d_batch_acis_all")
RUNNER = os.path.join(REPO, "tools", "autocad_runner", "unattended_runner.py")
DLL = os.path.join(REPO, "build", "bin", "Release", "2025-2027", "P3dPyPad.dll")

CHUNK = next((int(a) for a in sys.argv[1:] if a.isdigit()), 500)


def main():
    if "--reviewed-scripts" not in sys.argv:
        raise SystemExit("Review all scripts and dependencies, then pass --reviewed-scripts")
    stems = sorted(f[:-3] for f in os.listdir(SRC) if f.endswith(".py"))
    shutil.rmtree(WORK, ignore_errors=True)
    shutil.rmtree(MERGE, ignore_errors=True)
    os.makedirs(MERGE, exist_ok=True)
    chunks = [stems[i:i + CHUNK] for i in range(0, len(stems), CHUNK)]
    print("total=%d chunks=%d size=%d" % (len(stems), len(chunks), CHUNK), flush=True)
    all_results = []
    for ci, ch in enumerate(chunks):
        cdir = os.path.join(WORK, "chunk%02d" % ci)
        odir = os.path.join(WORK, "out%02d" % ci)
        os.makedirs(cdir, exist_ok=True)
        for stem in ch:
            shutil.copy(os.path.join(SRC, stem + ".py"), cdir)
            csvp = os.path.join(SRC, stem + ".csv")
            if os.path.isfile(csvp):
                shutil.copy(csvp, cdir)
        env = dict(os.environ)
        env.pop("P3D_DLL_PATH", None)
        env["PYTHONIOENCODING"] = "utf-8"
        t0 = time.time()
        r = subprocess.run([PY, "-u", RUNNER, "-s", cdir, "-o", odir,
                            "--reviewed-scripts", "--close-after", "--timeout", "2400"], cwd=REPO, env=env,
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=2700)
        if r.returncode not in (0, 1):
            raise RuntimeError(f"Native batch could not complete: {r.stderr}")
        rep_path = os.path.join(odir, "batch_report.json")
        n_ok = n_all = 0
        if os.path.isfile(rep_path):
            rep = json.load(open(rep_path, encoding="utf-8"))
            rs = rep.get("results", [])
            all_results += rs
            n_ok = sum(1 for x in rs if x.get("success"))
            n_all = len(rs)
        print("chunk%02d: %d/%d ok in %.0fs (rc=%d)" % (ci, n_ok, n_all,
              time.time() - t0, r.returncode), flush=True)
    out = {"total": len(all_results),
           "success": sum(1 for x in all_results if x.get("success")),
           "failed": sum(1 for x in all_results if not x.get("success")),
           "results": all_results}
    with open(os.path.join(MERGE, "batch_report.json"), "w", encoding="utf-8") as fp:
        json.dump(out, fp, ensure_ascii=False)
    print("MERGED ok=%d fail=%d -> %s" % (out["success"], out["failed"], MERGE), flush=True)


if __name__ == "__main__":
    main()
