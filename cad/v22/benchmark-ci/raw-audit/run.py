"""Experimental auditor differential checks only; original 1M cap remains binding."""
from pathlib import Path
import argparse,hashlib,struct,json,subprocess,sys,time,math,os,importlib.metadata
a=argparse.ArgumentParser()
for n in ("repo","binary","work","out"):a.add_argument("--"+n,type=Path,required=True)
a.add_argument("--above-limit",action="store_true");x=a.parse_args()
repo,b,work,out=(getattr(x,n).resolve()for n in ("repo","binary","work","out"));work.mkdir(parents=True,exist_ok=False);out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(repo/"cad/v22/swarm-validation"))
from raw_check import audit
import numpy as np,cadquery as cq,manifold3d as m
H=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def require(v,msg):
 if not v:raise ValueError(msg)
def write(p,v):
 t=p.with_suffix(".tmp");t.write_text(json.dumps(v,indent=2,allow_nan=False));t.replace(p)
report=dict(scope="experimental auditor differential benchmark; existing release gate unchanged",status="HOLD",adversarial=[],generated=[],source_commit=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip(),auditor_source_sha256=H(Path(__file__).with_name("scalable_raw_stl.rs")),binary_sha256=H(b),runtime={k:importlib.metadata.version(k)for k in ["cadquery","cadquery-ocp","manifold3d","numpy","scipy","vtk"]})
def save():write(out/"receipt.json",report)
save()
def tetra(scale=1,shift=(0,0,0),reverse=False):
 v=[(0,0,0),(1,0,0),(0,1,0),(0,0,1)]
 v=[tuple(scale*p[j]+shift[j] for j in range(3)) for p in v]
 f=[(0,2,1),(0,1,3),(0,3,2),(1,2,3)]
 if (scale<0)^reverse:f=[(i,k,j) for i,j,k in f]
 return [tuple(v[j] for j in q) for q in f]
def raw(f):return bytes(80)+struct.pack("<I",len(f))+b"".join(struct.pack("<12fH",0,0,1,*sum((tuple(v) for v in q),()),0) for q in f)
base=tetra()
def flip(q):return(q[0],q[2],q[1])
cases=[
 ("tetra",raw(base),1,True),
 ("flip-one",raw([flip(base[0])]+base[1:]),1,False),
 ("missing",raw(base[:-1]),1,False),
 ("duplicate",raw(base+[base[0]]),1,False),
 ("repeat-vertex",raw(base+[(base[0][0],base[0][0],base[0][2])]),1,False),
 ("collinear",raw(base+[((1,0,0),(2,0,0),(3,0,0))]),1,False),
 ("nonfinite-normal",raw(base)[:84]+struct.pack("<f",float("nan"))+raw(base)[88:],1,False),
 ("nonfinite-coord",raw(base)[:96]+struct.pack("<f",float("nan"))+raw(base)[100:],1,False),
 ("trailing",raw(base)+b"x",1,False),("truncated",raw(base)[:-1],1,False),
 ("signed-zero",raw([tuple(tuple(-0.0 if z==0 else z for z in v) for v in q) for q in base]),1,True),
 ("bowtie",raw(base+tetra(-1)),2,False),
 ("disjoint",raw(base+tetra(1,(3,0,0))),2,True),
 ("inward-component",raw(tetra(2)+tetra(1,(3,0,0),True)),2,False),
 ("huge-count",bytes(80)+struct.pack("<I",3000001),1,False)]
def rust(p,expected):
 t=time.perf_counter();q=subprocess.run([str(b),str(p),str(expected)],capture_output=True,text=True,timeout=120)
 return q,time.perf_counter()-t
def save_stl(obj,p):
 a=obj.to_mesh64();v=np.array(a.vert_properties[:,:3],dtype=np.float64)[a.tri_verts];n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.linalg.norm(n,axis=1)[:,None]
 ar=np.zeros(len(v),dtype=np.dtype([("n","<f4",(3,)),("v","<f4",(3,3)),("a","<u2")]));ar["v"]=v;ar["n"]=n
 with p.open("xb")as f:f.write(bytes(80));f.write(struct.pack("<I",len(ar)));f.write(ar.tobytes())
 return len(ar)
try:
 require(not subprocess.check_output(["git","-C",str(repo),"status","--porcelain","--untracked-files=no"],text=True).strip(),"tracked native source changed")
 require(report["auditor_source_sha256"]=="e4a5d3fe662b430b787a5b6b085771dd80303fef28c617b5a8aa4a179871e571","auditor source not exact reviewed experimental source")
 require(report["runtime"]=={"manifold3d":"4.0.0","cadquery":"2.7.0","cadquery-ocp":"7.8.1.1.post1","numpy":"2.3.5","scipy":"1.17.0","vtk":"9.3.1"},"dependency pin")
 for name,content,count,want in cases:
  p=work/(name+".stl");p.write_bytes(content);q,elapsed=rust(p,count)
  try:old=audit(p,count)["passed"]
  except Exception:old=False
  row=dict(case=name,expected=want,rust=q.returncode==0,prior=old,returncode=q.returncode,elapsed_s=elapsed,detail=q.stdout.strip()or q.stderr.strip());report["adversarial"].append(row);save()
  expected_code=0 if want else 2 if name in ("nonfinite-normal","nonfinite-coord","trailing","truncated","huge-count") else 1
  require(row["rust"]==want and q.returncode==expected_code,f"adversarial {name}: expected code {expected_code}")
 sys.path.insert(0,str(repo/"cad/v22/dec25-swarm/case-full-42/lower-v9a"))
 from assemble_negative_v9 import build
 t=time.perf_counter();s=build(marker_diameter=.05);require(s.isValid() and len(s.Solids())==1,"native cutter")
 native_s=time.perf_counter()-t;t=time.perf_counter();cutter=work/"current-source-v9a.stl"
 require(s.exportStl(str(cutter),.025,.1,relative=False),"source STL export")
 report["native_cutter_build_s"]=native_s;report["native_cutter_mesh_s"]=time.perf_counter()-t
 data=np.fromfile(cutter,offset=84,dtype=np.dtype([("n","<f4",(3,)),("v","<f4",(3,3)),("a","<u2")]))
 # Exact equality for previously validated float32 coordinates, not fuzzy healing.
 v,ix=np.unique(data["v"].reshape(-1,3).astype(np.float64),axis=0,return_inverse=True)
 tool=m.Manifold(m.Mesh64(np.ascontiguousarray(v),np.ascontiguousarray(ix.reshape(-1,3).astype(np.uint64))))
 require(tool.status()==m.Error.NoError,"mesh import")
 def check_mesh(name,p,gen_s,expect_above=False):
  row=dict(case=name,sha256=H(p),bytes=p.stat().st_size,generation_s=gen_s,status="RUNNING")
  report["generated"].append(row);save()
  t=time.perf_counter()
  try:old=audit(p,1);row["prior"]=old
  except Exception as e:row["prior_error"]=repr(e);old=None
  row["prior_s"]=time.perf_counter()-t
  q,elapsed=rust(p,1);row["rust_s"]=elapsed;row["returncode"]=q.returncode
  row["rust"]=json.loads(q.stdout)if q.stdout else None;row["rust_stderr"]=q.stderr;save()
  require(q.returncode==0 and row["rust"]["pass"],f"experimental auditor {name}")
  if expect_above:
   require(old is None and row["rust"]["faces"]>1_000_000 and "1,000,000" in row["prior_error"],"old gate expected cap refusal; not lowered")
   row["production_gate"]="HOLD_ORIGINAL_1M_LIMIT"
  else:
   require(old is not None and old["passed"] and old["faces"]==row["rust"]["faces"],"old gate disagreement")
   row["signed_volume_delta_mm3"]=row["rust"]["signed_volume_mm3"]-old["signed_volume_mm3"]
   require(abs(row["signed_volume_delta_mm3"])<1e-6,"signed volume comparison")
   row["production_gate"]="UNCHANGED_PRIOR_AUDIT_PASS; no release claim"
  row["status"]="BENCHMARK_PASS";save()
 check_mesh("actual source V9a cutter",cutter,native_s+report["native_cutter_mesh_s"])
 for label,nx,ny,w,h,above in [("D3",3,1,80,40,False),("D15",5,3,120,85,False)]+([("D21",7,3,160,85,True),("D42",7,6,160,145,True)]if x.above_limit else []):
  t=time.perf_counter();stock=m.Manifold.cube((w,h,18),center=True).translate((0,0,9))
  cuts=[tool.translate(((i-(nx-1)/2)*19.05,(j-(ny-1)/2)*19.05,0))for i in range(nx)for j in range(ny)]
  result=m.Manifold.batch_boolean([stock]+cuts,m.OpType.Subtract);require(result.status()==m.Error.NoError,"mesh Boolean")
  p=work/(label+".stl");save_stl(result,p);check_mesh(label,p,time.perf_counter()-t,above)
 report["status"]="PASS_EXPERIMENT_ONLY"
except BaseException as e:report["error"]=repr(e);raise
finally:save()
print(json.dumps({"status":report["status"],"adversarial":len(report["adversarial"]),"generated":[(r["case"],r["status"])for r in report["generated"]]}))
