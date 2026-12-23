# -*- coding: utf-8 -*-
"""web 坐标轴 gizmo 真浏览器验收（走真实 DOM 流程，不依赖补丁加钩子）。
流程: 起 server → Playwright 打开 → 编辑器模式贴入简单构件脚本并运行 → 点 #btn-snapshot
      → 读 #snapshot-img.src(dataURL) → 解码 → 左下角 RGB 色簇断言。
用法: python tools/verify_axis_web_browser.py
"""
import base64
import io
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 3179  # 高位端口，避免与既有服务冲突

DEMO_CODE = r'''
import sys
from aqa.math import *
from varmain.primitiv import *
from varmain.custom import *

@activate(Group="Support", FirstPortEndtypes="BW", Ports="1")
@group("MainDimensions")
def WEBAXIS_DEMO(s, L=120.0, W=60.0, H=80.0, **kw):
    b = BOX(s, L=L, W=W, H=H)
    c = CYLINDER(s, R=25.0, H=100.0)
    c.rotateX(90.0)
    b.uniteWith(c)
    c.erase()
    s.setPoint((0, 0, H), (0, 0, 1))
'''


def corner_colors(png_bytes):
    from PIL import Image
    im = Image.open(io.BytesIO(png_bytes)).convert("RGB")
    W, H = im.size
    m = int(max(4, min(W, H) * 0.22))
    crop = im.crop((0, H - m, m, H)).load()
    red = green = blue = 0
    for y in range(m):
        for x in range(m):
            r, g, b = crop[x, y]
            if r > 150 and g < 120 and b < 120: red += 1
            elif g > 120 and r < 120 and b < 130: green += 1
            elif b > 150 and r < 120 and g < 140: blue += 1
    return red, green, blue


def find_node():
    for cand in ("node", r"D:\tools\nodejs\node.exe", r"D:\tools\node\node.exe"):
        try:
            r = subprocess.run([cand, "-v"], capture_output=True, timeout=10)
            if r.returncode == 0:
                return cand
        except (OSError, subprocess.TimeoutExpired):
            continue
    raise RuntimeError("未找到 node")


def main():
    env = dict(os.environ)
    env["PORT"] = str(PORT)
    node = find_node()
    log_path = os.path.join(REPO, ".tmp", "web_srv_verify.log")
    with open(log_path, "w", encoding="utf-8", errors="replace") as logf:
        srv = subprocess.Popen([node, "server.js"], cwd=os.path.join(REPO, "web"),
                               env=env, stdout=logf, stderr=subprocess.STDOUT)
    try:
        # 等 server 就绪并探测实际端口（占用时 server 自动 +1）
        actual = None
        for _ in range(40):
            time.sleep(0.5)
            try:
                txt = open(log_path, "r", encoding="utf-8", errors="replace").read()
            except OSError:
                txt = ""
            import re as _re
            m = _re.search(r"http://127\.0\.0\.1:(\d+)/", txt)
            if m:
                actual = int(m.group(1))
                break
            if srv.poll() is not None:
                print("!! server 退出:", txt[-300:]); return 1
        if actual is None:
            print("!! server 未就绪"); return 1
        PORT_ = actual
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={"width": 1400, "height": 900})
            js_errors = []
            page.on("pageerror", lambda e: js_errors.append(str(e)))
            page.goto("http://127.0.0.1:%d/" % PORT_, wait_until="networkidle", timeout=60000)
            page.wait_for_selector("#btn-snapshot", timeout=30000)
            # 切到代码测试模式，注入简单构件脚本并运行，让场景有实体
            page.click("#btn-mode-editor")
            time.sleep(0.5)
            page.fill("#code-editor", DEMO_CODE)
            page.click("#btn-run")
            time.sleep(4.0)  # 等 WASM 建模 + 渲染完成
            # 触发快照（generatePreviewSnapshot 会把 dataURL 写进 #snapshot-img.src）
            page.click("#btn-snapshot")
            page.wait_for_function(
                "() => { const i=document.querySelector('#snapshot-img'); return i && i.src && i.src.startsWith('data:image'); }",
                timeout=30000)
            src = page.evaluate("() => document.querySelector('#snapshot-img').src")
            ok = False
            if src and src.startswith("data:image"):
                raw = base64.b64decode(src.split(",", 1)[1])
                os.makedirs(os.path.join(REPO, ".tmp", "axis_verify"), exist_ok=True)
                open(os.path.join(REPO, ".tmp", "axis_verify", "web_clean.png"), "wb").write(raw)
                r, g, bl = corner_colors(raw)
                print("web 快照角部色簇: 红=%d 绿=%d 蓝=%d" % (r, g, bl))
                ok = r > 3 and g > 3 and bl > 3
            else:
                print("!! 未取到快照 dataURL（可能场景无实体/快照失败）:", (src or "")[:80])
            if js_errors:
                print("!! 页面 JS 错误:", js_errors[:3])
                ok = False
            b.close()
        print("web 真浏览器验收:", "PASS" if ok else "FAIL")
        return 0 if ok else 1
    finally:
        srv.terminate()


if __name__ == "__main__":
    sys.exit(main())
