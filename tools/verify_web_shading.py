# -*- coding: utf-8 -*-
"""web 曲面褶皱验收：量化网格硬折比例 + CYLINDER/ARC3D2 密度对齐 + 真浏览器截图。
用法: python tools/verify_web_shading.py [--shot]
基线(fa8645f): OLET 534 tris 硬折>15°=33.5%; CYL R=50 若 32段≈128 tris。
"""
import json
import os
import subprocess
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(REPO, "web")


def node_run(code):
    r = subprocess.run(["node", "--input-type=module", "-e", code], cwd=WEB,
                       capture_output=True, text=True, timeout=180, encoding="utf-8",
                       errors="replace")
    return (r.stdout or "") + (r.stderr or "")


MESH_PROBE = r'''
const kernel = await import('./src/kernel.js');
const fs = await import('node:fs');
await kernel.initKernel();
function stats(name, shape){
  const me=(shape.manifold||shape).getMesh();
  const vp=me.vertProperties,nP=me.numProp||3,tv=me.triVerts,N=me.numTri;
  const fn=[];
  for(let i=0;i<N;i++){const a=tv[i*3],b=tv[i*3+1],c=tv[i*3+2];
    const ux=vp[b*nP]-vp[a*nP],uy=vp[b*nP+1]-vp[a*nP+1],uz=vp[b*nP+2]-vp[a*nP+2];
    const vx=vp[c*nP]-vp[a*nP],vy=vp[c*nP+1]-vp[a*nP+1],vz=vp[c*nP+2]-vp[a*nP+2];
    let nx=uy*vz-uz*vy,ny=uz*vx-ux*vz,nz=ux*vy-uy*vx;const l=Math.hypot(nx,ny,nz)||1;fn.push([nx/l,ny/l,nz/l]);}
  const emap=new Map();
  for(let i=0;i<N;i++){for(let e=0;e<3;e++){const p=tv[i*3+e],q=tv[i*3+(e+1)%3];const k=Math.min(p,q)+'_'+Math.max(p,q);const arr=emap.get(k)||[];arr.push(i);emap.set(k,arr);}}
  let pairs=0,sharp=0;for(const arr of emap.values()){if(arr.length===2){pairs++;const A=fn[arr[0]],B=fn[arr[1]];const d=Math.max(-1,Math.min(1,A[0]*B[0]+A[1]*B[1]+A[2]*B[2]));if(Math.acos(d)*180/Math.PI>15)sharp++;}}
  console.log(JSON.stringify({name,tri:N,vert:me.numVert,numProp:nP,sharpPct:Math.round(1000*sharp/Math.max(1,pairs))/10}));
}
const s=new kernel.ManifoldSession();
const cyl=kernel.CYLINDER(null,{R:50,H:100});
stats('CYL_R50',(cyl.shape||cyl));
// ARC3D2 是 web 真正用低 minSeg(32) 的放样件,桌面用 48
try { const arc=kernel.ARC3D2(null,{D:100,D2:80,R:150,A:90}); stats('ARC3D2',(arc.shape||arc)); } catch(e){ console.log(JSON.stringify({name:'ARC3D2',err:String(e).slice(0,60)})); }
const code=fs.readFileSync('../pyscripts/custom_scripts/02_pipe_fittings/OLET_LATROLET_45.py','utf8');
const transpiler=await import('./src/transpiler.js');
const res=await transpiler.runPlant3dScript(code,{D_RUN:168.3,D_BR:42.2,D_BASE:91.28,H_LEN:57.94,WT_BR:3.56},kernel);
if(res.success&&res.shape) stats('OLET',(res.shape.manifold||res.shape));
else console.log(JSON.stringify({name:'OLET',err:(res.error||'').slice(0,80)}));
'''


def browser_shot(out_png):
    from playwright.sync_api import sync_playwright
    env = dict(os.environ)
    env["PORT"] = "3183"
    node = "node"
    log = os.path.join(REPO, ".tmp", "web_srv_shade.log")
    with open(log, "w", encoding="utf-8", errors="replace") as f:
        srv = subprocess.Popen([node, "server.js"], cwd=WEB, env=env,
                               stdout=f, stderr=subprocess.STDOUT)
    try:
        import re as _re
        port = None
        for _ in range(40):
            time.sleep(0.5)
            m = _re.search(r"http://127\.0\.0\.1:(\d+)/", open(log, encoding="utf-8", errors="replace").read())
            if m:
                port = m.group(1)
                break
        assert port, "server 未就绪"
        code = open(os.path.join(REPO, "pyscripts/custom_scripts/02_pipe_fittings/OLET_LATROLET_45.py"),
                    encoding="utf-8").read()
        with sync_playwright() as p:
            b = p.chromium.launch()
            page = b.new_page(viewport={"width": 1100, "height": 850})
            errs = []
            page.on("pageerror", lambda e: errs.append(str(e)))
            page.goto("http://127.0.0.1:%s/" % port, wait_until="networkidle", timeout=60000)
            page.wait_for_selector("#btn-mode-editor", timeout=30000)
            page.click("#btn-mode-editor")
            page.wait_for_selector("#btn-run", state="visible", timeout=15000)
            page.fill("#code-editor", code)
            page.click("#btn-run")
            time.sleep(6)
            png = page.evaluate("()=>{const c=document.querySelector('canvas');return c?c.toDataURL('image/png'):''}")
            assert png.startswith("data:image"), "无 canvas 截图"
            import base64
            open(out_png, "wb").write(base64.b64decode(png.split(",", 1)[1]))
            print("截图:", out_png, "errs:", errs[:1] if errs else "无")
            b.close()
    finally:
        srv.terminate()


def main():
    print("=== 网格密度/硬折量化 (node 主线程) ===")
    out = node_run(MESH_PROBE)
    for ln in out.splitlines():
        ln = ln.strip()
        if ln.startswith("{"):
            d = json.loads(ln)
            print(" ", d)
    if "--shot" in sys.argv:
        print("=== 真浏览器 OLET 视口截图 ===")
        browser_shot(os.path.join(REPO, ".tmp", "axis_verify", "web_shading_after.png"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
