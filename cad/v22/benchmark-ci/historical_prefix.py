"""Actual historical Joined42 native lower-prefix timing; engineering-only."""
import sys,time,json,subprocess,resource,hashlib
from pathlib import Path
case,repo,out=map(Path,sys.argv[1:4]);side=sys.argv[4];limit=int(sys.argv[5]);assert side in ('left','right')
assert limit in (3,6,12,18,21)
assert subprocess.check_output(['git','hash-object',str(case/'lower_integration_v9.py')],text=True).strip()=='80ffbe7a0059cba2db029d9b53d2f844a4c02d7a'
for f in json.loads((Path(__file__).with_name('historical-manifest.json')).read_text()):
 assert hashlib.sha256((case/f['path']).read_bytes()).hexdigest()==f['sha256'],f
sys.path[:0]=[str(case),str(repo/'cad/v22/native-proof-ci'),str(repo/'cad/v22/overnight-mesh-qa')]
import lower_integration_v9 as m
from raw_audit import audit as raw_audit
from audit_stl import audit as link_audit
out.mkdir(exist_ok=False,parents=True)
def emit(**r):print(json.dumps(r,allow_nan=False),flush=True)
def phase(name,n,fn):
 emit(event='start',phase=name,keys=n);t=time.perf_counter();v=fn();emit(event='end',phase=name,keys=n,wall_s=time.perf_counter()-t,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss);return v
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base=phase('load-rounded-native-stock',0,lambda:m.load(case/'seam-rounded-proof'/f'{side}-rounded-upper.step'))
tool=phase('regenerate-and-clip-V9a',0,lambda:m.variant_tool(True));keys=m.layout();assert len(keys)==21
body=base;guard=m.cq.Solid.makeBox(400,250,20,m.cq.Vector(-200,-125,10.15));cap0=phase('original-cap-common',0,lambda:m.intersect(base,guard))
for n,k in enumerate(keys[:limit],1):
 t=phase('placed-negative',n,lambda:m.placing(tool,k,side));bv=body.Volume()
 f=phase('serial-native-cut',n,lambda:m.cut(body,t))
 valid=phase('native-validity',n,lambda:f.isValid() and len(f.Solids())==1 and bv-f.Volume()>0)
 assert valid,'native cut HOLD';w=m.marker(k,side);v=phase('retained-marker-common',n,lambda:m.intersect(f,w).Volume());assert abs(v/w.Volume()-1)<1e-6,'marker HOLD';body=f
 emit(event='cut',keys=n,center=[k['x'],k['y'],k['rotation']],retained_marker_mm3=v,remaining_volume_mm3=body.Volume())
 if n==1 or n%5==0 or n==limit:phase('historical-checkpoint-step',n,lambda:m.cq.exporters.export(body,str(out/f'original-{n}.step')))
 if n==1:phase('historical-first-stl',n,lambda:body.exportStl(str(out/'original-1.stl'),.025,.1))
 if n not in (3,6,12,18,21):continue
 cap=phase('cap-common',n,lambda:m.intersect(body,guard));add=phase('cap-material-added',n,lambda:m.cut(cap,cap0).Volume());rem=phase('cap-material-removed',n,lambda:m.cut(cap0,cap).Volume());assert max(add,rem)<1e-4,'cap HOLD'
 snap=phase('snapshot-copy',n,lambda:body.copy(mesh=False));step=out/f'prefix-{n}.step';stl=out/f'prefix-{n}.stl'
 phase('step-export',n,lambda:m.cq.exporters.export(snap,str(step)));parsed=phase('step-reload',n,lambda:m.load(step));assert parsed.isValid() and len(parsed.Solids())==1
 phase('stl-tessellation-export',n,lambda:snap.exportStl(str(stl),.025,.1));r=phase('strict-raw-audit',n,lambda:raw_audit(stl));l=phase('independent-vertex-link-audit',n,lambda:link_audit(stl,1));ok=r['topology_pass'] and l['passed'];emit(event='prefix-receipt',keys=n,pass_=ok,raw=r,vertex_links=l,step_sha=sha(step),stl_sha=sha(stl),step_bytes=step.stat().st_size,stl_bytes=stl.stat().st_size,scope='actual historical lower prefix only, no rim/routes/center/physical release');assert ok,'strict prefix HOLD, no repair'
