"""Standalone slim family native full-switch engineering proof.
Accepted rigid inverse cluster yaw and source slim contour untouched. Fresh stock,
well and lower tool generated from source; one side at a time, exact marker,
closed inner wall, rim guard and raw mesh. No prior binary geometry operands.
"""
from pathlib import Path
import argparse,hashlib,json,sys,subprocess,os,math,re,struct
from family import *
from family_proof import cut,common,valid,placed,bounds
from family_rim import build_rim
from split_stock import build_right,guard_tool
ROOT=Path(__file__).resolve().parent

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def source_digest():
 h=hashlib.sha256()
 for p in sorted(ROOT.rglob('*.py')):
  if '__pycache__' not in p.parts:h.update(str(p.relative_to(ROOT)).encode()+b'\0'+p.read_bytes()+b'\0')
 return h.hexdigest()
def write(path,o):Path(path).write_text(json.dumps(o,indent=2))
def read(path):
 def pairs(items):
  result={}
  for k,v in items:
   if k in result:raise ValueError('duplicate proof JSON key')
   result[k]=v
  return result
 return json.loads(Path(path).read_text(),object_pairs_hook=pairs,parse_constant=lambda v:(_ for _ in ()).throw(ValueError('non-finite proof JSON')))
def save_shape(s,p):assert valid(s),p;cq.exporters.export(s,str(p));return p
def load(p):
 imported=cq.importers.importStep(str(p))
 solids=imported.solids().vals()
 if len(solids)!=1:raise ValueError(f'{p}: expected exactly one STEP solid, found {len(solids)}')
 s=solids[0]
 if not valid(s):raise ValueError(f'{p}: invalid STEP solid')
 return s
def vol(s):return s.Volume() if s.Solids() else 0.
def source_commit():
 commit=os.environ.get('GITHUB_SHA','')
 if not re.fullmatch(r'[0-9a-f]{40}',commit):raise ValueError('exact immutable GITHUB_SHA required')
 return commit
def exchange_report(s,p):
 """Check both directional exact material differences of actual delivered STEP."""
 if not valid(s):raise ValueError('invalid native source solid')
 parsed=load(p);a,b=s.Volume(),parsed.Volume()
 missing=vol(cut(s,parsed));added=vol(cut(parsed,s));absolute=abs(a-b);relative=absolute/max(abs(a),1.)
 e=dict(native_source_valid=True,parsed_delivered_STEP_valid=True,parsed_STEP_solid_count=1,native_source_volume_mm3=a,parsed_STEP_volume_mm3=b,whole_exact_missing_mm3=missing,whole_exact_added_mm3=added,absolute_volume_difference_mm3=absolute,relative_volume_difference=relative,delivered_STEP_sha256=sha(p))
 e['passed']=all(math.isfinite(v) and v>=0 for v in (a,b,missing,added,absolute,relative)) and a>0 and b>0 and max(missing,added)<1e-5 and absolute<1e-4 and relative<1e-9
 return parsed,e
def require_fresh_pair(step,mesh):
 if any(p.exists() or p.is_symlink() for p in map(Path,(step,mesh))):raise ValueError('refusing to overwrite prior STEP/STL: fresh output required')
def export_delivered_mesh(s,step,mesh,report,report_path):
 """Read back authoritative STEP before tessellation; failure remains HOLD."""
 require_fresh_pair(step,mesh)
 report.update(status='native STEP exchange pending',geometry_release=False)
 write(report_path,report);save_shape(s,step)
 report['delivered_STEP_material_equivalence']=dict(passed=False,delivered_STEP_sha256=sha(step),status='exchange check started')
 write(report_path,report)
 try:parsed,e=exchange_report(s,step)
 except Exception as exc:
  report['delivered_STEP_material_equivalence']['error']=str(exc);write(report_path,report);raise
 report['delivered_STEP_material_equivalence']=e;write(report_path,report)
 if not e['passed']:raise ValueError('delivered native STEP changed material')
 report['raw_mesh_source']=dict(delivered_STEP_sha256=e['delivered_STEP_sha256'],linear_tolerance_mm=.035,angular_tolerance_rad=.12,relative=False)
 write(report_path,report)
 if Path(mesh).exists() or Path(mesh).is_symlink():raise ValueError('refusing to overwrite prior STL')
 if sha(step)!=e['delivered_STEP_sha256']:raise ValueError('delivered STEP changed before tessellation')
 parsed.exportStl(str(mesh),.035,.12,relative=False)
 report.update(status='native generated raw pending independent audit',step_sha256=sha(step),mesh_sha256=sha(mesh))
 write(report_path,report)
def audit_delivered_mesh(mesh,report,report_path):
 """Use original raw topology audit, retain and bind the exact raw log."""
 log=Path(report_path).parent/'raw-audit-run.log'
 if log.exists() or log.is_symlink():raise ValueError('fresh raw audit log required')
 if sha(mesh)!=report.get('mesh_sha256'):raise ValueError('mesh changed after native export')
 result=subprocess.run([sys.executable,str(ROOT/'audit_raw_stl.py'),str(mesh)],capture_output=True,text=True)
 log.write_text(result.stdout+result.stderr)
 if result.returncode!=0:raise ValueError('raw topology failed: no repair')
 # The original raw auditor emits JSON and no stderr on successful raw pass.
 if result.stderr:raise ValueError('unexpected raw audit stderr: HOLD')
 raw=json.loads(result.stdout)
 if any(type(raw.get(k)) is not int or raw[k]!=0 for k in ('degenerate','boundary','nonmanifold','winding_conflicts')) or raw.get('components')!=1 or not math.isfinite(raw.get('signed_volume_mm3',float('nan'))) or raw['signed_volume_mm3']<=0:
  raise ValueError('raw topology proof failed')
 with Path(mesh).open('rb') as f:header=f.read(84)
 if len(header)!=84:raise ValueError('invalid raw binary header')
 count=struct.unpack_from('<I',header,80)[0]
 if type(raw.get('triangles')) is not int or raw['triangles']!=count or count<=0 or Path(mesh).stat().st_size!=84+50*count:raise ValueError('raw audit triangle count mismatch')
 if sha(mesh)!=report['mesh_sha256']:raise ValueError('mesh changed during raw audit')
 report['raw_audit_sha256']=sha(log)
 report['raw_audit_triangle_count']=raw['triangles']
 write(report_path,report)
 return raw
def overlap(a,b):
 A,B=a.BoundingBox(),b.BoundingBox()
 if A.xmax<B.xmin or A.xmin>B.xmax or A.ymax<B.ymin or A.ymin>B.ymax or A.zmax<B.zmin or A.zmin>B.zmax:return 0.
 return common(a,b).Volume()
def marker(k,h):return placed(cq.Solid.makeCylinder(.025,.25,V(-.635,3.81,2.35)),k,h)
def prepare(out,name):
 commit=source_commit();p=out/'prepare';p.mkdir(parents=True,exist_ok=False);f=resolve(name);keys=build_split_layout(f);o=split_stock_parameters(f);r,meta=build_right(keys,o);assert valid(r);parts={'right':r,'left':r.mirror('YZ')};well,wmeta=build_split_rounded_well(f);rim,rmeta=build_rim(f);rim=split_native_transform(rim,f);assert valid(well) and valid(rim);save_shape(well,p/'well-tool.step');save_shape(rim,p/'rim-tool.step')
 report=dict(schema='tmk.native.split-preparation.v2',geometry_release=False,source_only=True,source_digest=source_digest(),source_commit=commit,preset=name,key_count=2*len(keys),standalone_stock=meta,well=wmeta,rim=rmeta,layout=family_spec(f,electronics=Electronics(mode='split')),stages=[])
 for h,s in parts.items():
  assert valid(s);save_shape(s,p/f'{h}-stock.step');t=well if h=='right' else well.mirror('YZ');u=cut(s,t);assert valid(u);save_shape(u,p/f'{h}-well.step');report['stages'].append(dict(hand=h,stock_volume_mm3=s.Volume(),rounded_well_volume_mm3=u.Volume(),valid=True,solids=1));print(report['stages'][-1],flush=True)
 subprocess.run([sys.executable,str(ROOT/'lower_v9/assemble_negative_v9.py'),str(p/'lower-native-full.step')],cwd=str(p),check=True);s=load(p/'lower-native-full.step');t=common(s,cq.Solid.makeBox(60,60,30.1,V(-30,-30,-20)));assert valid(t);save_shape(t,p/'lower-native-clipped.step');report.update(status='prepared',generated_inputs=[dict(path=f.name,sha256=sha(f),bytes=f.stat().st_size) for f in sorted(p.glob('*.step'))]);write(p/'manifest.json',report);print('PREPARED',name,flush=True)
def verify(out,name):
 p=out/'prepare';mp=p/'manifest.json'
 if p.is_symlink() or not mp.is_file() or mp.is_symlink():raise ValueError('missing or unsafe preparation manifest')
 m=read(mp)
 if not (m.get('schema')=='tmk.native.split-preparation.v2' and m.get('geometry_release') is False and m.get('source_only') is True and m.get('source_digest')==source_digest() and m.get('source_commit')==source_commit() and m.get('preset')==name and m.get('status')=='prepared'):
  raise ValueError('wrong or stale preparation proof')
 expected={'well-tool.step','rim-tool.step','left-stock.step','right-stock.step','left-well.step','right-well.step','lower-native-full.step','lower-native-clipped.step'}
 rows=m.get('generated_inputs',[]);seen=set()
 if not isinstance(rows,list):raise ValueError('invalid preparation member list')
 for r in rows:
  if not isinstance(r,dict) or set(r)!={'path','bytes','sha256'} or r['path'] not in expected or r['path'] in seen or type(r['bytes']) is not int or r['bytes']<=0 or not re.fullmatch(r'[0-9a-f]{64}',r['sha256']):
   raise ValueError('unexpected, duplicate or unsafe preparation member')
  f=p/r['path'];seen.add(r['path'])
  if not f.is_file() or f.is_symlink() or f.stat().st_size!=r['bytes'] or sha(f)!=r['sha256']:
   raise ValueError('preparation member hash mismatch')
 if seen!=expected or {f.name for f in p.glob('*.step')}!=expected:raise ValueError('incomplete or extra preparation members')
 return p,m

def component(out,name,h):
 p,m=verify(out,name);d=out/h;d.mkdir(exist_ok=False);f=resolve(name);keys=build_split_layout(f);o=split_stock_parameters(f);s=load(p/f'{h}-well.step');t=common(load(p/'lower-native-full.step'),cq.Solid.makeBox(60,60,30.1,V(-30,-30,-20)));assert valid(t);rows=[];report=dict(schema='tmk.native.split-proof.v2',geometry_release=False,source_only=True,source_digest=m['source_digest'],source_commit=m['source_commit'],preset=name,part=h,key_count=len(keys),status='running',rows=rows,source_prepare_manifest_sha256=sha(p/'manifest.json'));q=d/'proof.json'
 def log(r):rows.append(r);write(q,report);print(r,flush=True)
 for i,k in enumerate(keys):
  a=placed(t,k,h);w=marker(k,h);b=overlap(s,w);bv=s.Volume();z=cut(s,a);assert valid(z);e=overlap(z,w);assert abs(b-e)<1e-7 and abs(e-w.Volume())<1e-7 and bv-z.Volume()>1e-6
  log(dict(stage='actual native lower cut',index=i+1,removed_mm3=bv-z.Volume(),marker_before_mm3=b,marker_after_mm3=e,marker_expected_mm3=w.Volume(),valid=True,solids=1));s=z
  if (i+1)%3==0 or i+1==len(keys):save_shape(s,d/f'checkpoint-{i+1:02}.step')
 s=load(d/f'checkpoint-{len(keys):02}.step');r,_=build_rim(f);r=split_native_transform(r,f);r=r if h=='right' else r.mirror('YZ');assert r.BoundingBox().zmin>2.6;bv=s.Volume();a=cut(s,r);assert valid(a);log(dict(stage='actual native rim',removed_mm3=bv-a.Volume(),marker_change_mm3=0.,proof='strictly disjoint source rim and retained marker Z ranges',valid=True,solids=1));s=a
 # Actual source stock/complete-case inside protected strip (not just a representative).
 w=guard_tool(keys,o);w=w if h=='right' else w.mirror('YZ');stock=load(p/f'{h}-stock.step');before=common(stock,w);after=common(s,w);added=cut(after,before).Volume();removed=cut(before,after).Volume();assert max(added,removed)<1e-5;log(dict(stage='complete standalone preserved 4mm inside wall',stock_guard_volume_mm3=before.Volume(),added_mm3=added,removed_mm3=removed,valid=True))
 export_delivered_mesh(s,d/f'{h}.step',d/f'{h}.stl',report,q)
 audit_delivered_mesh(d/f'{h}.stl',report,q)
 if sha(d/f'{h}.step')!=report['step_sha256'] or sha(p/'manifest.json')!=report['source_prepare_manifest_sha256']:raise ValueError('delivered STEP/preparation changed during component proof')
 report.update(status='native engineering proof exact raw topology pass',final_volume_mm3=s.Volume(),geometry_release=False);write(q,report);print('COMPLETE',name,h,flush=True)
def main():
 if sys.flags.optimize:raise RuntimeError('native proof assertions cannot be disabled')
 source_commit()
 a=argparse.ArgumentParser();a.add_argument('command',choices=['prepare','left','right']);a.add_argument('preset',choices=list(SPLIT_PRESETS));a.add_argument('--output',type=Path,required=True);x=a.parse_args();out=x.output.resolve();out.mkdir(parents=True,exist_ok=True)
 if x.command=='prepare':prepare(out,x.preset)
 else:component(out,x.preset,x.command)
if __name__=='__main__':main()
