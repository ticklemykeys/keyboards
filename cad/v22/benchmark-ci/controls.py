"""Independent synthetic controls and real-cutter / generic-stock mesh scaling lane."""
from pathlib import Path
import sys,time,json,statistics,subprocess,hashlib,math
from runner import sha,write,require,mesh_diagnostic_status
import cadquery as cq
from OCP.BOPAlgo import BOPAlgo_BOP,BOPAlgo_Operation
import numpy as np
lane=sys.argv[1];repo,work,out=map(Path,sys.argv[2:5])
sys.path.insert(0,str(repo/"cad/v22/swarm-validation"))
from raw_check import audit
def box(a,b,c,pos):return cq.Solid.makeBox(a,b,c,cq.Vector(*pos))
def cut(stock,tools):
    op=BOPAlgo_BOP();op.SetOperation(BOPAlgo_Operation.BOPAlgo_CUT);op.SetNonDestructive(True);op.SetRunParallel(False);op.AddArgument(stock.wrapped)
    for x in tools:op.AddTool(x.wrapped)
    op.Perform()
    require(not op.HasErrors() and not op.HasWarnings(),"strict Boolean warnings/errors")
    return cq.Shape.cast(op.Shape())
def valid(s):return s.isValid() and len(s.Solids())==1
def volume(s):return sum(x.Volume() for x in s.Solids())
def synthetic():
    fixtures={"A":(40,40,6,(-20,-20,-3),[(14,14,8,(-7,-7,-4))],8424.),"B":(105,70,6,(-52.5,-35,-3),[(14,14,8,(x-7,y-7,-4)) for x in (-38.1,-19.05,0,19.05,38.1) for y in (-19.05,0,19.05)],26460.),"C":(40,40,18,(-20,-20,0),[(14,14,13,(-7,-7,6)),(18,20,8,(-7,-10,-1))],24124.)}
    rows=[];report=dict(scope="synthetic planar geometry control only",rows=rows,status="HOLD")
    def save():write(out/"synthetic.json",report)
    save()
    try:
        for name,(a,b,c,pos,ts,expected) in fixtures.items():
            for grouping in (("serial","batch") if name=="B" else ("serial",)):
                for rep in range(3):
                    row=dict(case=name,grouping=grouping,rep=rep,status="HOLD");rows.append(row);save()
                    t=time.perf_counter();s=box(a,b,c,pos);tools=[box(*x) for x in ts]
                    if grouping=="batch":s=cut(s,tools)
                    else:
                        for tool in tools:s=cut(s,[tool])
                    row["build_s"]=time.perf_counter()-t;require(valid(s) and abs(s.Volume()-expected)<1e-6,"native analytic control")
                    p=work/f"{name}-{grouping}-{rep}.step";m=p.with_suffix(".stl")
                    t=time.perf_counter();cq.exporters.export(s,str(p));row["step_export_s"]=time.perf_counter()-t
                    t=time.perf_counter();ss=cq.importers.importStep(str(p)).solids().vals();row["step_read_s"]=time.perf_counter()-t;require(len(ss)==1 and valid(ss[0]),"STEP")
                    t=time.perf_counter();add=volume(cut(ss[0],[s]));rem=volume(cut(s,[ss[0]]));row.update(signed_added_mm3=add,signed_removed_mm3=rem,signed_s=time.perf_counter()-t)
                    require(max(add,rem)<1e-6,"signed STEP change")
                    t=time.perf_counter();require(s.exportStl(str(m),.035,.12,relative=False),"STL export")
                    row["mesh_s"]=time.perf_counter()-t;t=time.perf_counter();raw=audit(m,1);row.update(raw=raw,raw_check_s=time.perf_counter()-t,step_sha256=sha(p))
                    require(raw["passed"] and abs(raw["signed_volume_mm3"]-expected)<.01,"raw topology and scalar")
                    row["status"]="PASS";save()
        report["status"]="PASS"
    finally:save()
def rays(tri,p,d):
    v1=tri[:,1]-tri[:,0];v2=tri[:,2]-tri[:,0];h=np.cross(d,v2);det=np.einsum("ij,ij->i",v1,h)
    good=np.abs(det)>1e-12;inv=np.zeros_like(det);inv[good]=1/det[good];s=p-tri[:,0];u=inv*np.einsum("ij,ij->i",s,h);q=np.cross(s,v1);v=inv*np.einsum("ij,j->i",q,d);dist=inv*np.einsum("ij,ij->i",v2,q)
    mask=good&(u>=0)&(v>=0)&(u+v<=1)&(dist>1e-8)
    if np.any(mask&((u<1e-8)|(v<1e-8)|(1-u-v<1e-8))):return None
    hit=np.sort(dist[mask])
    return int(len(hit)) if len(hit)==0 or np.all(np.diff(hit)>1e-8) else None
def mesh():
    binary=Path(sys.argv[5]);require(sha(binary)=="91d11f6c9a3937fb8270a67e3764d97b7f7d05cb6aa3e0a5afdb641c952fcd9c","Sculta exact binary")
    sys.path.insert(0,str(repo/"cad/v22/dec25-swarm/case-full-42/lower-v9a"))
    from assemble_negative_v9 import build
    report=dict(scope="current source cutter STL on generic stock; not actual board, no BREP equivalence",binary_sha256=sha(binary),version="0.6.0",rows=[],status="HOLD")
    def save():write(out/"mesh.json",report)
    save()
    t=time.perf_counter();s=build(marker_diameter=.05);require(valid(s),"native cutter")
    report["native_build_s"]=time.perf_counter()-t;t=time.perf_counter()
    # Derive finite source-void witnesses from the actual newly generated BREP:
    # all six .05mm cardinal offsets must also lie inside native source cutter.
    candidates=[(x,y,z) for z in (4.,6.,8.,12.) for x,y in ((0.,0.),(2.,0.),(-2.,0.),(0.,2.),(0.,-2.))]
    clearance=[(0.,0.,0.),(.05,0.,0.),(-.05,0.,0.),(0.,.05,0.),(0.,-.05,0.),(0.,0.,.05),(0.,0.,-.05)]
    void_points=[p for p in candidates if all(s.isInside(cq.Vector(*(p[i]+d[i] for i in range(3))),1e-7) for d in clearance)]
    require(len(void_points)>=3,"native cutter interior witness selection failed");report["native_void_witnesses"]=void_points
    m=work/"actual-v9a.stl";require(s.exportStl(str(m),.025,.1,relative=False),"cutter STL")
    report["cutter_mesh_s"]=time.perf_counter()-t;report["cutter_raw"]=audit(m,1);save();require(report["cutter_raw"]["passed"],"raw cutter")
    grid=lambda nx,ny,dx,dy:[(round((i-(nx-1)/2)*dx,5),round((j-(ny-1)/2)*dy,5),0) for j in range(ny) for i in range(nx)]
    fixtures=[("real-three",80,40,grid(3,1,19.05,19.05),None),("real-four",90,90,grid(2,2,19.05,19.05),None),("disjoint-four",90,90,grid(2,2,24,34),None),("real-six-batch",90,90,grid(3,2,19.05,19.05),None),("real-six-rows",90,90,grid(3,2,19.05,19.05),3),("disjoint-six",90,90,grid(3,2,24,34),None),("real-fifteen",120,85,[(x,y,0) for x in (-38.1,-19.05,0,19.05,38.1) for y in (-19.05,0,19.05)],None)]
    for label,w,h,places,group in fixtures:
        groups=[places] if group is None else [places[i:i+group]for i in range(0,len(places),group)]
        script='units("mm")\ncutter = load("actual-v9a.stl", union=false)\npart = box(%s,%s,18) | move(0,0,9)'%(w,h)+''.join(" | cut(cutter,at=["+",".join(map(str,g))+"])" for g in groups)+"\n"
        f=work/(label+".sculta");f.write_text(script);target=work/(label+".stl")
        row=dict(case=label,places=places,groups=groups,stock=[w,h,18],source_sha256=sha(f),status="HOLD");report["rows"].append(row);save()
        t=time.perf_counter()
        try:
            with (out/(label+".log")).open("x") as log:
                q=subprocess.run([str(binary),"eval","--strict","--unit","mm","--json","--allow-import-dir",str(work),"--out",str(target),str(f)],cwd=work,stdout=log,stderr=subprocess.STDOUT,timeout=25)
            row.update(returncode=q.returncode,wall_s=time.perf_counter()-t)
            if q.returncode!=0 or not target.is_file():row["status"]="HOLD_REFUSAL";continue
            row["raw"]=audit(target,1)
            if not row["raw"]["passed"]:row["status"]="HOLD_RAW";continue
            tri=np.fromfile(target,offset=84,dtype=np.dtype([("n","<f4",(3,)),("v","<f4",(3,3)),("a","<u2")]))["v"].astype(float)
            dirs=[np.array(x,dtype=float) for x in [(1,.12345,.35413),(.24171,1,.51718),(-.17239,.31831,1)]]
            probes=[]
            for x,y,_ in places:
                for dx,dy in ((0,0),(.01,0),(-.01,0),(0,.01),(0,-.01)):
                    for z in (2.40,2.55):
                        p=[x-.635+dx,y+3.81+dy,z];rr=[rays(tri,np.array(p),d) for d in dirs];probes.append(dict(point=p,rays=rr,passed=all(v is not None and v%2 for v in rr)))
            row["marker_witnesses"]=probes
            bounds=[*tri.reshape(-1,3).min(axis=0),*tri.reshape(-1,3).max(axis=0)]
            expected=[-w/2,-h/2,0,w/2,h/2,18]
            row["stock_bounds"]=bounds;row["expected_stock_bounds"]=expected
            bounds_pass=max(abs(x-y)for x,y in zip(bounds,expected))<1e-4
            row["raw_removed_mm3"]=w*h*18-row["raw"]["signed_volume_mm3"]
            voids=[]
            for x,y,_ in places:
                for p in void_points:
                    pose=[p[0]+x,p[1]+y,p[2]]
                    require(-w/2<pose[0]<w/2 and -h/2<pose[1]<h/2 and 0<pose[2]<18,"void witness not inside stock")
                    rr=[rays(tri,np.array(pose),d)for d in dirs]
                    voids.append(dict(point=pose,source_point=p,rays=rr,passed=all(v is not None and v%2==0 for v in rr)))
            row["void_witnesses"]=voids
            row["status"]=mesh_diagnostic_status(bounds_pass,row["raw_removed_mm3"],probes,voids)
        except subprocess.TimeoutExpired:row.update(status="HOLD_TIMEOUT",wall_s=time.perf_counter()-t)
        except Exception as e:row.update(status="HOLD_EXCEPTION",error=repr(e))
        finally:save()
    report["status"]="PASS" if all(x["status"]=="MESH_DIAGNOSTIC_PASS" for x in report["rows"])else "HOLD";save()
    require(report["status"]=="PASS","mesh scaling has explicit HOLD rows; no geometry release")
if lane=="synthetic":synthetic()
elif lane=="mesh":mesh()
else:raise ValueError(lane)
