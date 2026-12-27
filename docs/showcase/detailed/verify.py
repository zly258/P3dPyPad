"""Run offline examples with the original P3dPyPad Manifold backend."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/'pyscripts/custom_scripts')]
from plant3d_manifold import run_script_in_sandbox
import manifold3d as m
here=Path(__file__).resolve().parent
results=[]
cases=[('SHOWCASE_PUMP_SKID.py',{'SIZE':x}) for x in (750.0,1000.0,1250.0)]
cases += [('SHOWCASE_PIPE_SUPPORT.py',{'PIPE_OD':x}) for x in (88.9,114.3,168.3)]
cases += [('SHOWCASE_GATE_VALVE.py',{})]
safety=ROOT/'pyscripts/custom_scripts/03_valves/VALVE_SAFETY_HG20592_PN16_B.py'
cases += [(str(safety),{})]
for name,params in cases:
 path=Path(name) if Path(name).is_absolute() else here/name
 s,n,sh=run_script_in_sandbox(str(path),params)
 valid=bool(sh) and all(h.is_valid() for h in sh)
 out={'script':path.name,'parameters':params,'root_count':len(sh),'all_manifold_valid':valid,'shell_count':sum(h.shell_count() for h in sh),'port_count':len(s.ports),'triangle_count':sum(h.num_tri() for h in sh)}
 assert valid,out
 assert len(s.ports)==(1 if path.name=='SHOWCASE_PIPE_SUPPORT.py' else 2),out
 if path.name=='SHOWCASE_PIPE_SUPPORT.py':
  od=params['PIPE_OD'];k=od/114.3
  host=m.Manifold.cylinder(300*k,od/2,od/2,128).rotate((0,90,0)).translate((-150*k,0,153*k))
  # Positive intersection volume with the cylindrical host envelope.
  intersections=[(o.manifold ^ host).volume() for o in sh]
  out['host_pipe_penetration_mm3']=max(intersections,default=0.0)
  assert out['host_pipe_penetration_mm3'] < 1e-4,out
 results.append(out)
 print(json.dumps(out,ensure_ascii=False),flush=True)
(here/'verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
