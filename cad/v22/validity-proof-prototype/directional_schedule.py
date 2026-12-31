"""Tiny synthetic independent-direction scheduling diagnostic; no release use.

Both serial/parallel arms launch two independent interpreters with fresh
in-memory native operands. No STEP data, production shapes, or geometry
outputs. The low-level BOP operation is diagnostic, not the old CQ wrapper.
"""
from concurrent.futures import ThreadPoolExecutor
import base64, hashlib, io, json, math, os, subprocess, sys
from pathlib import Path
from time import perf_counter
import cadquery as cq
import OCP
from importlib.metadata import version
from OCP.BOPAlgo import BOPAlgo_BOP, BOPAlgo_CUT
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopoDS import TopoDS
from residual_classifier import classify_result, _validate_solid
from test_probe import snapshot, thaw, box

def need(ok,msg):
    if not ok:
        raise RuntimeError(msg)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def capture_report(op):
    def dump(f):
        stream=io.BytesIO()
        f(stream)
        return stream.getvalue().decode(errors="replace")
    return dict(errors=op.HasErrors(),warnings=op.HasWarnings(),
                error_text=dump(op.DumpErrors),warning_text=dump(op.DumpWarnings))

def worker(request):
    row={"status":"HOLD","pid":os.getpid(),"direction":request.get("direction")}
    try:
        need(request["direction"] in ("ab","ba"),"invalid direction")
        runtime=dict(cq=cq.__version__,ocp=OCP.__version__,ocp_package=version("cadquery-ocp"),python=list(sys.version_info[:2]))
        need(runtime==dict(cq="2.7.0",ocp="7.8.1.1",ocp_package="7.8.1.1.post1",python=[3,12]),"runtime drift")
        row["runtime"]=runtime
        need(set(request["blobs"])=={"a","b"} and set(request["hashes"])=={"a","b"},
             "unexpected operands")
        files={k:base64.b64decode(v,validate=True) for k,v in request["blobs"].items()}
        need(all(len(v)<=1_000_000 for v in files.values()),"input size cap")
        need({k:digest(v) for k,v in files.items()}==request["hashes"],"input bytes drift")
        a,b=(thaw(files[k]) for k in "ab")
        need(not a.wrapped.IsPartner(b.wrapped),"aliased root")
        pre={k:digest(snapshot(s)) for k,s in (("a",a),("b",b))}
        need(pre==request["hashes"],"thawed byte drift")
        for s in (a,b):
            need(s.wrapped.ShapeType()==TopAbs_SOLID,"operand not pure solid")
            _validate_solid(TopoDS.Solid_s(s.wrapped))
        x,y=(a,b) if request["direction"]=="ab" else (b,a)
        op=BOPAlgo_BOP()
        op.SetOperation(BOPAlgo_CUT)
        op.AddArgument(x.wrapped)
        op.AddTool(y.wrapped)
        op.SetNonDestructive(True)
        op.SetRunParallel(False)
        op.SetUseOBB(False)
        row["policy"]=dict(non_destructive=op.NonDestructive(),parallel=op.RunParallel(),
            obb=op.UseOBB(),fuzzy=op.FuzzyValue(),glue=op.Glue().name,inversion=op.CheckInverted())
        need(row["policy"]["non_destructive"] is True and row["policy"]["parallel"] is False
             and row["policy"]["obb"] is False and row["policy"]["glue"]=="BOPAlgo_GlueOff"
             and row["policy"]["inversion"] is True,"operation policy drift")
        start=perf_counter()
        op.Perform()
        row["cut_s"]=perf_counter()-start
        report=capture_report(op)
        row.update(report=report,hashes=request["hashes"],pre=pre)
        post={k:digest(snapshot(s)) for k,s in (("a",a),("b",b))}
        row["post"]=post
        need(pre==post,"operand serialized mutation, HOLD")
        r=classify_result(op.Shape(),native_report=report)
        row["classification"]=r
        need(r["status"] in ("EMPTY","SINGLE_SOLID"),"result classification refused")
        row["result_sha256"]=digest(snapshot(cq.Shape.cast(op.Shape())))
        row["status"]="DIRECTION_OBSERVED"
    except Exception as exc:
        row.update(status="HOLD",reason=type(exc).__name__+": "+str(exc))
    return row

def make_request(a,b,direction):
    blobs={k:snapshot(s) for k,s in (("a",a),("b",b))}
    return dict(direction=direction,
                blobs={k:base64.b64encode(v).decode() for k,v in blobs.items()},
                hashes={k:digest(v) for k,v in blobs.items()})

def launch(request):
    try:
        p=subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),"--worker"],
            input=json.dumps(request,allow_nan=False),capture_output=True,text=True,
            timeout=25,env={**os.environ,"OMP_NUM_THREADS":"1",
                       "OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1"})
    except subprocess.TimeoutExpired:
        return dict(status="HOLD",direction=request["direction"],reason="child timeout")
    try:
        row=json.loads(p.stdout)
        need(type(row) is dict,"malformed child output")
        if p.returncode!=0:
            # Preserve parsed child diagnostics, but never let nonzero exit
            # produce an accepted observation.
            return dict(status="HOLD",direction=request["direction"],
                        reason="child nonzero exit",exit_code=p.returncode,child=row)
        need(row.get("status")=="DIRECTION_OBSERVED","unexpected worker status")
        return row
    except Exception as exc:
        return dict(status="HOLD",direction=request["direction"],reason=str(exc))

def schedule(requests,parallel):
    start=perf_counter()
    if parallel:
        # Threads supervise distinct processes; no shared OCCT solids or analyzers.
        with ThreadPoolExecutor(max_workers=2) as ex:
            rows=list(ex.map(launch,requests))
    else:
        rows=[]
        for r in requests:
            row=launch(r)
            rows.append(row)
            if row.get("status")!="DIRECTION_OBSERVED":
                break
    return rows,perf_counter()-start

def check_pair(rows,requests,expected):
    need(len(rows)==2,"incomplete directional pair")
    need(all(type(r.get("pid")) is int and r["pid"]>0 for r in rows)
         and len({r["pid"] for r in rows})==2,"worker independence unavailable")
    for row,req in zip(rows,requests):
        need(row.get("status")=="DIRECTION_OBSERVED",str(row))
        need(row["direction"]==req["direction"] and row["hashes"]==req["hashes"]
             and row["pre"]==row["post"]==req["hashes"],"receipt identity mismatch")
        need(row["report"].get("errors") is False and row["report"].get("warnings") is False,
             "native report nonclean")
        c=row["classification"]
        need(c["solid_count"]==(0 if expected==0 else 1),"wrong residual count")
        need(c["status"]==("EMPTY" if expected==0 else "SINGLE_SOLID"),"topology mismatch")
        need(math.isfinite(c["signed_mm3"]) and abs(c["signed_mm3"]-expected)<1e-5,
             "direction residual mismatch")

def main():
    if sys.argv[1:]==["--worker"]:
        request=json.loads(sys.stdin.read(3_000_000))
        row=worker(request)
        print(json.dumps(row,allow_nan=False),flush=True)
        raise SystemExit(0 if row["status"]=="DIRECTION_OBSERVED" else 2)
    for case,dx,expected in (("equal",0,0),("partial",4,400)):
        a,b=box(),box().translate((dx,0,0)) if dx else box()
        requests=[make_request(a,b,d) for d in ("ab","ba")]
        need(requests[0]["hashes"]==requests[1]["hashes"],"pair input hash drift")
        serial,serial_s=schedule(requests,False)
        check_pair(serial,requests,expected)
        concurrent,concurrent_s=schedule(requests,True)
        check_pair(concurrent,requests,expected)
        for s,p in zip(serial,concurrent):
            need(s["runtime"]==p["runtime"] and s["policy"]==p["policy"],"runtime/policy drift")
            need(s["classification"]==p["classification"]
                 and s["result_sha256"]==p["result_sha256"],"serial/parallel result drift")
        print(json.dumps(dict(case=case,status="DIAGNOSTIC_PAIR_MATCH",
                  serial=serial,parallel=concurrent,serial_wall_s=serial_s,
                  parallel_wall_s=concurrent_s,release_authority=False),allow_nan=False),
              flush=True)
    print("SYNTHETIC_SCHEDULING_DIAGNOSTICS_ONLY",flush=True)
if __name__=="__main__":
    main()
