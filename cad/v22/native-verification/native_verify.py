#!/usr/bin/env python3
"""Scope-separated native CAD verification, never a manufacturing-release authority."""
from __future__ import annotations
import argparse, hashlib, json, math, multiprocessing, os, re, stat, sys, tempfile, time
from pathlib import Path
from importlib.metadata import version

ROOT = Path(__file__).resolve().parent
CAD_V22 = ROOT.parent
POLICY = "tmk-native-verify-v1"
UPSTREAM = "bf9752d5bef156a7949d22b23ef2f683c586fcc8"
STEP_LIMITS = {"bounds_mm": 1e-4, "volume_abs_mm3": 1e-3, "volume_rel": 1e-6}
CUT_SCALAR_LIMIT = 1e-4
SIGNED_LIMIT = 1e-5
HEX = re.compile(r"[0-9a-f]{64}\Z")
GIT = re.compile(r"[0-9a-f]{40}\Z")
LEGACY_PINS = {'swarm-validation/raw_check.py': '931b985989381b57e732ea77d63ee644ba498735', 'swarm-validation/step_check.py': '6b0c78ea14816da4e87a2f6f3ea42b791193f6b1', 'swarm-validation/validate.py': 'a125585a74307feead292d471d7987b30396629c', 'swarm-validation/closure_check.py': '63287d36a726607f4245466dff19d130488bec3b', 'overnight-mesh-qa/audit_stl.py': '2f33c3ba774035b45761afb7b8de262d076a4323'}

def digest(p):
    if not p.is_file() or p.is_symlink():
        raise ValueError(f"not a regular non-symlink file: {p}")
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def canonical(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()

def source_inventory(root):
    root = Path(root)
    if root.is_symlink() or not root.is_dir():
        raise ValueError("source root must be a non-symlink directory")
    rows=[]
    for p in sorted(root.rglob("*")):
        if p.is_symlink():
            raise ValueError(f"source symlink refused: {p.relative_to(root)}")
        if p.is_dir():
            if p.name in (".git","__pycache__"):
                raise ValueError("use immutable git archive, not a checkout/cache")
            continue
        if not stat.S_ISREG(p.stat().st_mode):
            raise ValueError("nonregular source member")
        rel=p.relative_to(root).as_posix()
        if any(c in rel for c in ("\\","\n","\r")):
            raise ValueError("nonportable source member")
        rows.append({"path":rel,"bytes":p.stat().st_size,"sha256":digest(p)})
    if not rows:
        raise ValueError("empty source archive")
    return rows,hashlib.sha256(canonical(rows)).hexdigest()

def sha_arg(s):
    s=s.lower()
    if not HEX.fullmatch(s): raise argparse.ArgumentTypeError("expected 64 hexadecimal SHA256")
    return s

def git_arg(s):
    s=s.lower()
    if not GIT.fullmatch(s): raise argparse.ArgumentTypeError("expected immutable 40 hexadecimal commit")
    return s

def bind(p,h):
    actual=digest(p)
    if actual!=h: raise ValueError("input hash mismatch")
    return {"path":str(p),"sha256":actual,"bytes":p.stat().st_size}

def legacy():
    pins=LEGACY_PINS
    for rel,want in pins.items():
        p=CAD_V22/rel; b=p.read_bytes()
        if hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()!=want:
            raise ValueError(f"legacy source mismatch: {rel}")
    sys.path.insert(0,str(CAD_V22/"swarm-validation"))
    import step_check,raw_check
    return step_check,raw_check

def read_native(p,step_check):
    if p.suffix.lower() in (".step",".stp"):
        return step_check.read_step(p)
    if p.suffix.lower()!=".brep": raise ValueError("native input must be .brep/.step/.stp")
    from OCP.BRepTools import BRepTools
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Shape
    shape=TopoDS_Shape()
    if not BRepTools.Read_s(shape,str(p),BRep_Builder()) or shape.IsNull():
        raise ValueError("unable to read native BRep")
    return shape,1

def inspect_native(p,step_check):
    shape,roots=read_native(p,step_check)
    report=step_check.inspect(shape,roots,1)
    # All leaves checked before selecting a shape. Require one closed shell for these
    # product-body checkpoint scopes; a compound with extra leaves is refused.
    if report["passed"] and report["solids"][0]["shells"]!=1:
        report["passed"]=False
        report["issues"].append("checkpoint requires exactly one closed shell")
    return shape,report

def adaptive_mass(shape,eps):
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    p=GProp_GProps()
    error=BRepGProp.VolumeProperties_s(shape,p,eps,True,False)
    m=p.Mass()
    if not math.isfinite(m) or not math.isfinite(error):
        raise ValueError("nonfinite adaptive integration")
    return m,error

def boolean(a,b,op):
    import cadquery as cq
    from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut
    aa,bb=cq.Shape.cast(a),cq.Shape.cast(b)
    result=aa._bool_op((aa,),(bb,),BRepAlgoAPI_Common() if op=="common" else BRepAlgoAPI_Cut(),parallel=False)
    if not result.isValid():
        raise ValueError(f"invalid native {op} result")
    # A disjoint common may be an empty compound; non-solid intersection contacts
    # are permitted only when there is no resulting solids (zero volume).
    return result

def solid_mass(q,step_check):
    solids=q.Solids()
    if not solids:
        return 0.
    # Require each volume-bearing leaf to be valid and closed. No discarded solid.
    d=step_check.inspect(q.wrapped,1,None)
    if not d["passed"]:
        raise ValueError("Boolean result has invalid or non-solid leaves")
    return d["volume_mm3"]

def make_parser():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="scope",required=True)
    src=sub.add_parser("source-manifest",help="hash all files in immutable source archive; record digest externally")
    src.add_argument("source_root",type=Path)
    for scope in ("fast","assembly","release"):
        c=sub.add_parser(scope)
        c.add_argument("--source-root",type=Path,required=True)
        c.add_argument("--source-commit",type=git_arg,required=True)
        c.add_argument("--source-digest",type=sha_arg,required=True)
        c.add_argument("--receipt",type=Path,required=True,help="new receipt path; never overwrite a previous run")
        c.add_argument("--timeout-seconds",type=int,default=120,choices=range(1,3601),metavar="1..3600")
        if scope=="fast":
            c.add_argument("input",type=Path);c.add_argument("--sha256",type=sha_arg,required=True)
        elif scope=="assembly":
            for n in ("before","after","tool"):
                c.add_argument("--"+n,type=Path,required=True);c.add_argument("--"+n+"-sha256",type=sha_arg,required=True)
            c.add_argument("--extent",choices=("local","full"),required=True)
            c.add_argument("--adaptive-diagnostic",action="store_true")
        else:
            c.add_argument("--step",type=Path,required=True);c.add_argument("--step-sha256",type=sha_arg,required=True)
            c.add_argument("--stl",type=Path,required=True);c.add_argument("--stl-sha256",type=sha_arg,required=True)
            c.add_argument("--historical-verdict",choices=("PASS","HOLD","RED","UNVERIFIED"),required=True,
                           help="existing independent upstream gate; not a substitute for evidence")
    return p

def safe_json(path,data):
    # Own fresh run path, no symlink overwrite. Write atomically to avoid partial JSON.
    tmp=path.with_name(path.name+".tmp")
    with tmp.open("x",encoding="utf-8") as f:
        json.dump(data,f,indent=2,allow_nan=False);f.write("\n")
        f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)

def worker(args):
    path=args.receipt
    receipt={"schema":1,"policy":POLICY,"scope":args.scope,"status":"RUNNING",
             "passed":False,"release_authorized":False,"cache_reused":False,
             "source_commit_claim":args.source_commit,"source_expected_digest":args.source_digest,
             "tool_sha256":digest(Path(__file__)),"legacy_blob_pins":LEGACY_PINS,
             "runtime_policy": {"python_optimized":not __debug__, "threads":1}, "stages":[]}
    def save():safe_json(path,receipt)
    def stage(name,fn):
        row={"name":name,"status":"RUNNING"};receipt["stages"].append(row);save()
        start=time.perf_counter()
        try:
            result=fn()
            row.update(status="PASS" if result.get("passed",True) else "HOLD",result=result)
        except Exception as exc:
            row.update(status="ERROR",error=str(exc) or type(exc).__name__)
            raise
        finally:
            row["seconds"]=time.perf_counter()-start;save()
        return result
    save()
    try:
        def provenance():
            rows,actual=source_inventory(args.source_root)
            return {"passed":actual==args.source_digest,"actual_digest":actual,"file_count":len(rows),
                    "file_manifest":rows,"source_commit_authenticated":False,
                    "runtime":{"python":sys.version.split()[0],"cadquery":version("cadquery"),
                               "cadquery_ocp":version("cadquery-ocp"),
                               "numpy":version("numpy")}}
        src=stage("source_archive_exact_inventory",provenance)
        if not src["passed"]:raise ValueError("source inventory differs from independent expected digest")
        step_check,raw_check=legacy()
        if args.scope=="fast":
            bind(args.input,args.sha256)
            def fast():
                _,res=inspect_native(args.input,step_check)
                return {**res,"input":bind(args.input,args.sha256)}
            res=stage("native_topology_only",fast)
            ok=res["passed"]
        elif args.scope=="assembly":
            receipt["extent"]=args.extent
            shapes={};reports={}
            for name in ("before","after","tool"):
                fp=getattr(args,name);ha=getattr(args,name+"_sha256")
                def check(name=name,fp=fp,ha=ha):
                    bind(fp,ha);sh,rep=inspect_native(fp,step_check)
                    shapes[name]=sh;reports[name]=rep
                    return {**rep,"input":bind(fp,ha)}
                if not stage(name+"_native_topology",check)["passed"]:
                    raise ValueError(f"{name} native shape rejected")
            def scalar():
                overlap=boolean(shapes["before"],shapes["tool"],"common")
                shapes["expected_removed"]=overlap.wrapped
                expected=solid_mass(overlap,step_check)
                before=reports["before"]["volume_mm3"];after=reports["after"]["volume_mm3"]
                residual=abs(before-after-expected)
                return {"passed":expected>0 and residual<=CUT_SCALAR_LIMIT,
                        "before_mm3":before,"after_mm3":after,"expected_removed_mm3":expected,
                        "residual_mm3":residual,"limit_mm3":CUT_SCALAR_LIMIT}
            sc=stage("unchanged_default_cut_scalar",scalar);ok=sc["passed"]
            if not ok and args.adaptive_diagnostic:
                def adaptive():
                    rows=[]
                    for eps in (1e-9,1e-10):
                        vals={n:adaptive_mass(shapes[n],eps) for n in ("before","after","expected_removed")}
                        rows.append({"eps":eps,"mass_and_error":vals,
                                     "residual_mm3":abs(vals["before"][0]-vals["after"][0]-vals["expected_removed"][0])})
                    return {"passed":False,"diagnostic_only":True,"rows":rows,
                            "can_override_default_gate":False}
                stage("adaptive_integration_diagnostic",adaptive)
            if ok:
                def signed():
                    expected=boolean(shapes["before"],shapes["tool"],"cut")
                    internal=step_check.inspect(expected.wrapped,1,1)
                    if not internal["passed"] or internal["solids"][0]["shells"]!=1:
                        raise ValueError("expected native cut invalid")
                    missing=solid_mass(boolean(expected.wrapped,shapes["after"],"cut"),step_check)
                    added=solid_mass(boolean(shapes["after"],expected.wrapped,"cut"),step_check)
                    return {"passed":max(missing,added)<SIGNED_LIMIT,"missing_mm3":missing,
                            "added_mm3":added,"limit_mm3":SIGNED_LIMIT,
                            "extent":args.extent,"local_only":args.extent=="local"}
                ok=stage("independent_directed_material",signed)["passed"]
            else:
                stage("independent_directed_material",lambda:{"passed":False,"skipped":"default scalar HOLD; no expensive retry"})
            for name in ("before","after","tool"):bind(getattr(args,name),getattr(args,name+"_sha256"))
        else:
            receipt["historical_verdict_claim"]=args.historical_verdict
            receipt["exchange_only"]=True
            def st():
                bind(args.step,args.step_sha256);r=step_check.audit(args.step,1,STEP_LIMITS)
                return {**r,"input":bind(args.step,args.step_sha256)}
            def mesh():
                bind(args.stl,args.stl_sha256);r=raw_check.audit(args.stl,1)
                return {**r,"input":bind(args.stl,args.stl_sha256)}
            s=stage("unchanged_legacy_step_exchange",st);m=stage("unchanged_legacy_raw_topology",mesh)
            ok=s["passed"] and m["passed"] and args.historical_verdict=="PASS"
            receipt["release_scope_limit"]="exchange/raw only; separate reference, assembly, physical, provenance and registry gates required"
        rows,actual=source_inventory(args.source_root)
        if actual!=args.source_digest:raise ValueError("source changed during verification")
        receipt.update(status=("EXCHANGE_AUDIT_PASS" if args.scope=="release" else "PASS") if ok else "HOLD",passed=bool(ok))
        save();return 0 if ok else 1
    except Exception as exc:
        receipt.update(status="HOLD",passed=False,error=str(exc) or type(exc).__name__)
        save();return 2

def run_worker(args,child_path):
    # Child has no access to the public receipt path. Parent owns publication.
    args.receipt=child_path
    os.environ["OPENBLAS_NUM_THREADS"]="1"
    os.environ["OMP_NUM_THREADS"]="1"
    with open(os.devnull,"w") as sink:
        os.dup2(sink.fileno(),1);os.dup2(sink.fileno(),2)
        raise SystemExit(worker(args))

def main():
    args=make_parser().parse_args()
    if args.scope=="source-manifest":
        rows,h=source_inventory(args.source_root);print(json.dumps({"source_digest":h,"files":rows},indent=2));return 0
    # Explicitly refuse optimized Python: historical source primitives use asserts.
    if not __debug__:
        print(json.dumps({"scope":args.scope,"status":"HOLD","passed":False,
                          "release_authorized":False,"error":"optimized Python refused"}));return 2
    initial={"schema":1,"policy":POLICY,"scope":args.scope,"status":"RUNNING","passed":False,
             "release_authorized":False,"stages":[]}
    if args.receipt.with_name(args.receipt.name+".tmp").exists():
        print(json.dumps({**initial,"status":"HOLD","error":"stale temporary receipt exists"}));return 2
    try:
        with args.receipt.open("x",encoding="utf-8") as f:json.dump(initial,f)
    except OSError as exc:
        print(json.dumps({**initial,"status":"HOLD","error":str(exc)}));return 2
    with tempfile.TemporaryDirectory(prefix=".native-verify-",dir=args.receipt.parent) as temporary:
        child_path=Path(temporary)/"child.json"
        process=multiprocessing.get_context("spawn").Process(target=run_worker,args=(args,child_path))
        process.start();process.join(args.timeout_seconds)
        timed_out=process.is_alive()
        if timed_out:
            process.terminate();process.join(2)
            if process.is_alive():process.kill();process.join()
        code=process.exitcode
        r=json.loads(child_path.read_text()) if child_path.is_file() else initial.copy()
        if timed_out or code is None or code<0 or r.get("status")=="RUNNING":
            code=2;r.update(status="HOLD",passed=False,
                            error="native verification timeout" if timed_out else "worker interrupted")
        if code!=0:r["passed"]=False;r["status"]="HOLD"
        r["release_authorized"]=False
        safe_json(args.receipt,r)
    print(json.dumps(r,indent=2,allow_nan=False));return code

if __name__=="__main__":raise SystemExit(main())
