"""Bounded isolated STEP-exchange scheduling diagnostic. Never a release proof."""
from concurrent.futures import ThreadPoolExecutor
from importlib.metadata import version
import json, math, os, resource, subprocess, sys, tempfile
from pathlib import Path
from time import perf_counter, process_time
import cadquery as cq
import OCP
from OCP.STEPControl import STEPControl_Reader, STEPControl_Writer, STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.Interface import Interface_Static
from OCP.TColStd import TColStd_SequenceOfAsciiString
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopoDS import TopoDS
from directional_schedule import need, digest, make_request, worker, check_pair
from residual_classifier import _validate_solid
from qualify_context import verify_pins, fixture, JOINED
from test_probe import box, snapshot, thaw

# Pin the same runtime and source as the native contextual diagnostics.
def runtime():
    result=dict(cq=cq.__version__,ocp=OCP.__version__,ocp_package=version("cadquery-ocp"),python=list(sys.version_info[:2]))
    need(result==dict(cq="2.7.0",ocp="7.8.1.1",ocp_package="7.8.1.1.post1",python=[3,12]),"runtime drift")
    return result

def write_json(path,obj):
    path.write_text(json.dumps(obj,allow_nan=False))

def checkpoint(path,row):
    write_json(path,row)

def checks(iterator):
    rows=[]
    iterator.Start()
    while iterator.More():
        c=iterator.Value()
        rows.append(dict(entity=iterator.Number(),warnings=c.NbWarnings(),fails=c.NbFails(),
                         info=c.NbInfoMsgs()))
        iterator.Next()
    return rows

def clean(rows):
    return type(rows) is list and all(r["warnings"]==0 and r["fails"]==0 for r in rows)

def shape_observation(s):
    need(not s.wrapped.IsNull() and s.wrapped.ShapeType()==TopAbs_SOLID,"non-solid acquired root")
    return _validate_solid(TopoDS.Solid_s(s.wrapped))

def stage(name,action,row):
    t,cpu=perf_counter(),process_time()
    try:
        return action()
    finally:
        row.setdefault("phases",{})[name]=dict(wall_s=perf_counter()-t,cpu_s=process_time()-cpu)

def acquire(mode,case,root,row):
    step=root/"actual.step"
    if mode=="export":
        verify_pins()
        shape=stage("build",lambda:box() if case in ("box","box_sacrificial") else fixture(case.removesuffix("_sacrificial"))[0],row)
        row["volume_mm3"]=stage("exact_validity",lambda:shape_observation(shape),row)
        blob=stage("pre_export_snapshot",lambda:snapshot(shape),row)
        (root/"native.bin").write_bytes(blob)
        row["native_sha256"]=digest(blob)
        native=thaw(blob)
        need(snapshot(native)==blob and not shape.wrapped.IsPartner(native.wrapped),"native snapshot drift")
        # New distinct experiment: the native proof operand remains untouched.
        export_operand=native if case in ("box_sacrificial","m4_roof_sacrificial") else shape
        row["export_policy"]="independent_sacrificial" if case in ("box_sacrificial","m4_roof_sacrificial") else "shared_operand"
        need(snapshot(export_operand)==blob,"export operand pre-export identity mismatch")
        writer=STEPControl_Writer()
        need(Interface_Static.SetIVal_s("write.surfacecurve.mode",1)
             and Interface_Static.SetIVal_s("write.precision.mode",0),"writer configuration unavailable")
        row["writer_mode"]="AsIs+pcurves+precision0"
        status=stage("writer_transfer",lambda:writer.Transfer(export_operand.wrapped,STEPControl_AsIs),row)
        row["writer_transfer"]=status.name
        report=checks(writer.WS().TransferWriteCheckList());row["writer_checks"]=report
        need(status==IFSelect_RetDone and clean(report),"STEP writer transfer/reports not clean")
        status=stage("write_step",lambda:writer.Write(str(step)),row)
        row["writer_write"]=status.name
        need(status==IFSelect_RetDone,"STEP write failed")
        row["step_sha256"]=digest(step.read_bytes())
        row["step_size"]=step.stat().st_size
        need(0<row["step_size"]<=1_000_000,"STEP byte budget")
        row["export_operand_post_sha256"]=digest(snapshot(export_operand))
        row["export_operand_mutated"]=row["export_operand_post_sha256"]!=row["native_sha256"]
        row["frozen_proof_post_sha256"]=digest(snapshot(shape))
        need(row["frozen_proof_post_sha256"]==row["native_sha256"],"export mutated original native snapshot")
    else:
        expected=json.loads((root/"export.json").read_text())
        blob=step.read_bytes()
        need(digest(blob)==expected["step_sha256"],"STEP file hash mismatch")
        reader=STEPControl_Reader()
        row["step_sha256"]=digest(blob)
        row["reader_defaults"]={"kernel_length_unit":Interface_Static.CVal_s("xstep.cascade.unit"),
                                "precision_mode":Interface_Static.IVal_s("read.precision.mode")}
        need(row["reader_defaults"]==dict(kernel_length_unit="MM",precision_mode=0),"reader defaults drift")
        status=stage("read_step",lambda:reader.ReadFile(str(step)),row)
        row["reader_read"]=status.name
        need(status==IFSelect_RetDone,"STEP read failed")
        report=stage("complete_load_check",lambda:checks(reader.WS().ModelCheckList(True)),row)
        row["load_checks"]=report;need(clean(report),"STEP load reports not clean")
        u,v,z=(TColStd_SequenceOfAsciiString() for _ in range(3));reader.FileUnits(u,v,z)
        row["declared_units"]=[[i.Value(n).ToCString() for n in range(1,i.Length()+1)] for i in (u,v,z)]
        need(row["declared_units"]==[["millimetre"],["radian"],["steradian"]],"unsupported STEP units")
        row["root_count"]=reader.NbRootsForTransfer()
        need(row["root_count"]==1,"unexpected STEP root count")
        row["transfer_root"]=stage("transfer_root",lambda:reader.TransferRoot(1),row)
        row["shape_count"]=reader.NbShapes()
        row["system_length_unit_after_transfer"]=reader.SystemLengthUnit()
        row["transfer_checks"]=checks(reader.WS().TransferReader().LastCheckList())
        row["root_transfer_checks"]=checks(reader.WS().TransferReader().CheckList(reader.RootForTransfer(1),2))
        need(row["transfer_root"] is True and row["shape_count"]==1
             and row["system_length_unit_after_transfer"]==1.0
             and clean(row["transfer_checks"]) and clean(row["root_transfer_checks"]),
             "STEP transfer status/unit/report not clean")
        s=cq.Shape.cast(reader.Shape(1))
        row["volume_mm3"]=stage("exact_validity",lambda:shape_observation(s),row)
        b=stage("parsed_snapshot",lambda:snapshot(s),row)
        (root/"parsed.bin").write_bytes(b)
        row["parsed_sha256"]=digest(b)
        need(digest(step.read_bytes())==row["step_sha256"],"STEP file bytes drifted")
    row["status"]="ACQUIRED"

def original_numeric(root,row):
    verify_pins()
    sys.path.insert(0,str(JOINED))
    from family_proof import cut,valid
    a,b=(thaw((root/f"{name}.bin").read_bytes()) for name in ("native","parsed"))
    need(valid(a) and valid(b),"original analyzer refused operand")
    p,q=a.Volume(),b.Volume()
    # Fresh operand pair independently thawed for each old serial cut.
    def one(direction):
        x,y=(thaw((root/f"{name}.bin").read_bytes()) for name in ("native","parsed"))
        s=cut(x,y) if direction=="ab" else cut(y,x)
        return s.Volume() if s.Solids() else 0.0
    missing=stage("original_ab",lambda:one("ab"),row)
    added=stage("original_ba",lambda:one("ba"),row)
    v=(p,q,missing,added,abs(p-q),abs(p-q)/max(abs(p),1))
    row["original_numeric"]=dict(native_mm3=p,parsed_mm3=q,missing_mm3=missing,added_mm3=added,
         absolute_mm3=v[4],relative=v[5],native_reports_available=False)
    need(all(math.isfinite(x) for x in v) and 0<=missing<1e-5 and 0<=added<1e-5
          and v[4]<1e-4 and v[5]<1e-9,"original numeric comparison refused")
    row["status"]="ORIGINAL_NUMERIC_PASS"

def child(mode,case,root,suffix):
    row=dict(status="HOLD",pid=os.getpid(),runtime=runtime(),mode=mode,case=case,
             thread_env={k:os.environ.get(k) for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS")})
    need(all(v=="1" for v in row["thread_env"].values()),"thread environment drift")
    start=perf_counter()
    try:
        if mode in ("export","read"):
            acquire(mode,case,root,row)
        elif mode=="original":
            original_numeric(root,row)
        else:
            req=json.loads((root/f"request-{mode}.json").read_text())
            result=stage("strict_direction_worker",lambda:worker(req),row)
            row["result"]=result
            need(result["status"]=="DIRECTION_OBSERVED","strict worker refused")
            row["status"]="STRICT_OBSERVED"
    except Exception as exc:
        row.update(status="HOLD",reason=type(exc).__name__+": "+str(exc))
    finally:
        usage=resource.getrusage(resource.RUSAGE_SELF)
        row["resources"]=dict(wall_s=perf_counter()-start,user_cpu_s=usage.ru_utime,system_cpu_s=usage.ru_stime,
                              peak_rss_kib=usage.ru_maxrss)
        checkpoint(root/f"{suffix}.json",row)
    return row["status"]!="HOLD"

def run_child(mode,case,root,suffix):
    start=perf_counter()
    try:
        p=subprocess.run([sys.executable,"-B",str(Path(__file__).resolve()),"--child",mode,case,str(root),suffix],
            stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=30,
            env={**os.environ,"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1"})
        report=json.loads((root/f"{suffix}.json").read_text())
        report["wall_including_import_s"]=perf_counter()-start
        need(p.returncode==0 and report["status"]!="HOLD",str(report))
        return report
    except subprocess.TimeoutExpired:
        raise RuntimeError("child timeout: "+suffix)

def pair(case,root,parallel):
    def run(d):return run_child(d,case,root,("parallel" if parallel else "serial")+"-"+d)
    t=perf_counter()
    if parallel:
        with ThreadPoolExecutor(max_workers=2) as ex:rows=list(ex.map(run,("ab","ba")))
    else:
        rows=[run("ab"),run("ba")]
    return rows,perf_counter()-t

def execute(case):
    with tempfile.TemporaryDirectory(prefix="step-exchange-diagnostic-") as temp:
        root=Path(temp)
        a=run_child("export",case,root,"export")
        b=run_child("read",case,root,"read")
        need(a["step_sha256"]==b["step_sha256"],"input acquisition hash drift")
        vols=(a["volume_mm3"],b["volume_mm3"])
        need(abs(vols[0]-vols[1])<1e-4 and abs(vols[0]-vols[1])/max(abs(vols[0]),1)<1e-9,
             "acquired mass discrepancy")
        orig=run_child("original",case,root,"original")
        native,parsed=(thaw((root/f"{name}.bin").read_bytes()) for name in ("native","parsed"))
        requests=[make_request(native,parsed,d) for d in ("ab","ba")]
        for req in requests:
            need(req["hashes"]==dict(a=a["native_sha256"],b=b["parsed_sha256"]),"snapshot identity mismatch")
            write_json(root/f"request-{req['direction']}.json",req)
        serial,s=pair(case,root,False)
        check_pair([r["result"] for r in serial],requests,0)
        concurrent,p=pair(case,root,True)
        check_pair([r["result"] for r in concurrent],requests,0)
        for x,y in zip(serial,concurrent):
            x,y=x["result"],y["result"]
            for k in ("runtime","policy","classification","result_sha256"):
                need(x[k]==y[k],"direction results drift: "+k)
        need(len({r["pid"] for r in [a,b,orig,*serial,*concurrent]})==7,"phase worker process independence not observed")
        return dict(case=case,status="DIAGNOSTIC_STEP_PAIR_MATCH",release_authority=False,
             source=a,parsed=b,original=orig,serial=serial,parallel=concurrent,
             serial_wall_s=s,parallel_wall_s=p)

if __name__=="__main__":
    if len(sys.argv)==6 and sys.argv[1]=="--child":
        _,_,mode,case,root,suffix=sys.argv
        raise SystemExit(0 if child(mode,case,Path(root),suffix) else 2)
    need(sys.argv[1:] in (["box"],["box_sacrificial"],["m4_roof"],["m4_roof_sacrificial"]),"choose exactly one bounded fixture; box must be run first")
    print(json.dumps(execute(sys.argv[1]),allow_nan=False),flush=True)
