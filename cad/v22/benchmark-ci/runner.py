"""Opt-in CAD performance runner. Source-only; no published CAD, no qualification override."""
from pathlib import Path
import argparse, hashlib, importlib.metadata, json, os, platform, shutil, signal, subprocess, sys, time
HERE=Path(__file__).resolve().parent
HIST="0989d33044b78c8971b11deb6ee480182a7f092d"
SUB=Path("cad/v22/dec25-swarm/case-full-42")
PREFIXES=(3,6,12,18,21)
TIMEOUTS={"seam":300,"upper":900,"rounded":600,"prefix":2700,"prepare":1200,"component":2700,"synthetic":180,"mesh":900}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def git(repo,*a):return subprocess.check_output(["git","-C",str(repo),*a],text=True).strip()
def exact_checkout(p,commit=None):
    got=git(p,"rev-parse","HEAD")
    if commit is not None and got!=commit:raise ValueError(f"source checkout mismatch: {got} != {commit}")
    if git(p,"status","--porcelain","--untracked-files=no"):raise ValueError("tracked source checkout dirty")
    return got
def new_dir(p):
    p=Path(p).resolve();p.mkdir(parents=True,exist_ok=False);return p
def versions():
    out={}
    for name in ("cadquery","cadquery-ocp","numpy","scipy","vtk"):
        try:out[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:out[name]="missing"
    expected={"cadquery":"2.7.0","cadquery-ocp":"7.8.1.1.post1","numpy":"2.3.5","scipy":"1.17.0","vtk":"9.3.1"}
    if out!=expected:raise ValueError(f"unexpected native package pin: {out}")
    return out
def write(p,v):
    t=p.with_suffix(".tmp");t.write_text(json.dumps(v,indent=2,allow_nan=False)+"\n");t.replace(p)
def checked_copy(src,dest,rows):
    for row in rows:
        rel=Path(row["path"])
        if rel.is_absolute() or ".." in rel.parts:raise ValueError("invalid source manifest path")
        a=src/rel;b=dest/rel
        if not a.is_file() or sha(a)!=row["sha256"]:raise ValueError(f"source digest mismatch: {rel}")
        b.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(a,b)
def kill_group(p):
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    p.wait()
def key_request(lane,preset,parts,keys):
    """Historical --keys is a prefix limit; current parts use the full preset."""
    if lane=="historical":
        return {"requested_keys":keys}
    if lane in ("joined","compact"):
        sides=set(parts.split(",")) & {"left","right"}
        count=27 if lane=="joined" and preset=="extended54" else 18
        return {"requested_keys_per_side":count if sides else None}
    return {}
def mesh_diagnostic_status(bounds_pass,removed,marker,void):
    # A closed but uncut stock retains marker points; both positive removal and
    # nonempty, successfully absent source-interior void witnesses are required.
    return "MESH_DIAGNOSTIC_PASS" if bounds_pass and removed>1e-6 and marker and void and all(x["passed"] for x in marker+void) else "HOLD_BOUNDS_OR_WITNESS"
def run_stage(label,argv,cwd,timeout,receipt,output,env):
    log=output/f"{label}.log";row=dict(stage=label,status="RUNNING",timeout_s=timeout,log=log.name)
    receipt["stages"].append(row);write(output/"receipt.json",receipt);t=time.perf_counter()
    try:
        with log.open("xb") as f:
            p=subprocess.Popen(list(map(str,argv)),cwd=cwd,stdout=f,stderr=subprocess.STDOUT,env=env,start_new_session=True)
            try:rc=p.wait(timeout=timeout);row["returncode"]=rc;row["status"]="PASS" if rc==0 else "HOLD_EXIT"
            except subprocess.TimeoutExpired:
                kill_group(p);row.update(returncode=p.returncode,status="HOLD_TIMEOUT")
            except BaseException:
                if p.poll() is None:kill_group(p)
                raise
    except BaseException as e:
        row.update(status="HOLD_EXCEPTION",error=repr(e));raise
    finally:
        row["wall_s"]=time.perf_counter()-t;write(output/"receipt.json",receipt)
    if row["status"]!="PASS":raise RuntimeError(f"{label}: {row['status']}")
def require(v,why):
    if not v:raise ValueError(why)
def copy_json(path,out,name):
    value=json.loads(path.read_text());write(out/name,value);return value
def hist(a,historical,out,work,receipt,env):
    require(exact_checkout(historical,HIST)==HIST,"historical source")
    case=work/"historical-case";case.mkdir()
    rows=json.loads((HERE/"historical-manifest.json").read_text())
    checked_copy(historical/SUB,case,rows)
    receipt["historical_source"]=HIST;receipt["historical_manifest_sha256"]=sha(HERE/"historical-manifest.json")
    # Only freshly generated same-run STEP files exist in this case directory.
    for n,script,args,limit in [("seam","seam_native.py",[],TIMEOUTS["seam"]),("upper","seam_upper_integration.py",[a.side],TIMEOUTS["upper"]),("rounded","cap_rounded_integration.py",[a.side],TIMEOUTS["rounded"])]:
        run_stage(n,[sys.executable,"-B","-u",case/script,*args],case,limit,receipt,out,env)
    seam=copy_json(case/"seam-proof/native-seam-proof.json",out,"seam-proof.json")
    require(len(seam["parts"])==3 and all(x["valid"] for x in seam["parts"]),"seam proof")
    up=copy_json(case/f"seam-upper-proof/{a.side}-exact-seam-upper-proof.json",out,"upper-proof.json")
    require(len(up["cuts"])==21 and up["reload_valid"] and all(x["valid"] and x["solids"]==1 and x["removed_mm3"]>0 for x in up["cuts"]),"upper proof")
    ro=copy_json(case/f"seam-rounded-proof/{a.side}-rounded-proof.json",out,"rounded-proof.json")
    require(ro["valid"] and ro["reload_valid"] and ro["solids"]==1,"rounded proof")
    prefix=work/"prefix"
    run_stage("historical-prefix",[sys.executable,"-B","-u",HERE/"historical_prefix.py",case,historical,prefix,a.side,str(a.keys)],case,TIMEOUTS["prefix"],receipt,out,env)
    events=[]
    for line in (out/"historical-prefix.log").read_text().splitlines():
        try:events.append(json.loads(line))
        except json.JSONDecodeError:continue
    found=[e["keys"] for e in events if isinstance(e,dict) and e.get("event")=="prefix-receipt" and e.get("pass_") is True]
    require(found==[n for n in PREFIXES if n<=a.keys],f"missing/hung prefix receipt: {found}")
    write(out/"prefix-events.json",events)
    if a.keys==21:
        proofdir=case/"lower-v9a-proof";proofdir.mkdir()
        f=prefix/"prefix-21.step";dest=proofdir/f"{a.side}-lower-21.step"
        shutil.copyfile(f,dest);require(sha(f)==sha(dest),"final guard input changed")
        run_stage("historical-final-marker-guard",[sys.executable,"-B","-u",case/"final_marker_guard.py",a.side],case,TIMEOUTS["rounded"],receipt,out,env)
        guard=copy_json(proofdir/f"{a.side}-final-marker-guard.json",out,"historical-final-marker-guard.json")
        require(guard["solid_count"]==21 and len(guard["rows"])==21 and all(abs(x["fraction"]-1)<1e-6 and x["guard_solids"]==1 for x in guard["rows"]),"final all-neighbor marker guard")
    receipt["scope"]="historical actual side lower prefix, no current rim/routing or center integration"
def current(a,repo,out,work,receipt,env):
    lane=a.lane
    base=repo/"cad/v22"/("dec26-compact-full-source-ci" if lane=="compact" else "dec26-joined-family-full-source-ci")
    script=base/("compact_full_ci.py" if lane=="compact" else "joined_full_ci.py")
    source=work/"current"
    # current source's own manifest checks same checkout SHA and generated STEP hashes.
    for p in ["prepare",*a.parts.split(",")]:
        args=[p]+([] if lane=="compact" else [a.preset])+["--output",str(source)]
        try:
            run_stage("current-"+p,[sys.executable,"-B","-u",HERE/"current_profile.py",script,*args],base,TIMEOUTS["prepare" if p=="prepare" else "component"],receipt,out,env)
        except BaseException:
            partials=[source/"prepare/preparation-progress.json",source/"prepare/route-proof.json"] if p=="prepare" else [source/p/"proof.json"]
            for partial in partials:
                if partial.is_file():
                    try:copy_json(partial,out,f"partial-{p}-{partial.name}")
                    except (OSError,ValueError):pass  # child may have been interrupted during JSON write; original stage log stays
            raise
        if p=="prepare":
            m=copy_json(source/"prepare/manifest.json",out,"current-preparation.json")
            require(m["status"]=="prepared" and m["source_commit"]==receipt["source_commit"],"current preparation receipt")
            if lane=="compact":copy_json(source/"prepare/route-proof.json",out,"compact-route-proof.json")
        else:
            proof=copy_json(source/p/"proof.json",out,f"current-{p}-proof.json")
            require(proof["status"]=="native engineering proof exact raw topology pass" and proof["delivered_STEP_material_equivalence"]["passed"],f"{p} current production source proof did not finish")
            if p in ("left","right"):
                count=key_request(lane,a.preset,a.parts,a.keys)["requested_keys_per_side"]
                require(len([x for x in proof["rows"] if x.get("stage")=="native key cut"])==count,"current key count")
    receipt["scope"]="current compact source actual route/rim/center" if lane=="compact" else "current joined source lower/rim/center; route not integrated"
def main():
    a=argparse.ArgumentParser()
    a.add_argument("--repo",type=Path,required=True);a.add_argument("--historical",type=Path)
    a.add_argument("--lane",choices=["historical","joined","compact","synthetic","mesh"],required=True)
    a.add_argument("--side",choices=["right","left"],default="right");a.add_argument("--keys",type=int,choices=PREFIXES,default=21)
    a.add_argument("--preset",choices=["narrow36","wide36","extended54"],default="narrow36")
    a.add_argument("--parts",choices=["right","left","center","right,center","left,right,center"],default="right,center")
    a.add_argument("--output",type=Path,required=True);a.add_argument("--work",type=Path,required=True)
    a.add_argument("--sculta",type=Path)
    a=a.parse_args();out=new_dir(a.output);work=new_dir(a.work);repo=a.repo.resolve()
    if out==work or out in work.parents or work in out.parents:raise ValueError("artifact and working geometry must be disjoint")
    receipt=dict(schema="tmk.cad.bench.v1",lane=a.lane,status="HOLD",scope="measurement only, no release",stages=[])
    write(out/"receipt.json",receipt)
    try:
        require(not sys.flags.optimize,"assertions must be enabled")
        receipt.update(source_commit=exact_checkout(repo),python=platform.python_version(),platform=platform.platform(),machine=platform.machine(),cpu_count=os.cpu_count(),runtime=versions(),preset=a.preset,side=a.side,parts=a.parts)
        receipt.update(key_request(a.lane,a.preset,a.parts,a.keys))
        env=dict(os.environ,OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",MKL_NUM_THREADS="1",PYTHONDONTWRITEBYTECODE="1",GITHUB_SHA=receipt["source_commit"],TMK_NATIVE_TIMING="1")
        env.pop("PYTHONOPTIMIZE",None)
        if a.lane=="historical":
            require(a.historical is not None,"historical checkout required");hist(a,a.historical.resolve(),out,work,receipt,env)
        elif a.lane in ("joined","compact"):current(a,repo,out,work,receipt,env)
        else:
            args=[sys.executable,"-B","-u",HERE/"controls.py",a.lane,repo,work,out]
            if a.lane=="mesh":require(a.sculta is not None,"pinned Sculta binary required");args.append(a.sculta.resolve())
            run_stage(a.lane,args,work,TIMEOUTS[a.lane],receipt,out,env)
        receipt["status"]="PASS"
    except BaseException as e:
        receipt["error"]=repr(e);raise
    finally:write(out/"receipt.json",receipt)
if __name__=="__main__":main()
