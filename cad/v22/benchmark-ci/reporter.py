"""Read-only, receipt-based TMK benchmark report. No CAD engines required.
Never promotes or pools a HOLD, never sums inclusive observer timers.
Outputs machine-readable JSON to stdout; not a release/qualification gate.
"""
import argparse, hashlib, json, math, re, statistics, os, stat
from pathlib import Path
MAX_BYTES=64*1024*1024
MILESTONES=(3,6,12,18,21)
HIST_PHASES=("cap-common","cap-material-added","cap-material-removed","snapshot-copy","step-export","step-reload","stl-tessellation-export","strict-raw-audit","independent-vertex-link-audit")
CUT_PHASES=("placed-negative","serial-native-cut","native-validity","retained-marker-common")
SYN_PHASES=("build_s","step_export_s","step_read_s","signed_s","mesh_s","raw_check_s")
def need(ok,msg):
    if not ok:raise ValueError(msg)
def obj(pairs):
    out={}
    for k,v in pairs:
        need(k not in out,"duplicate JSON field")
        out[k]=v
    return out
def bad_constant(_):raise ValueError("nonfinite JSON")
def decode(raw):return json.loads(raw,object_pairs_hook=obj,parse_constant=bad_constant)
def canon(v):return json.dumps(v,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
def digest(v):return hashlib.sha256(canon(v)).hexdigest()
def sha(s,n=64):return type(s) is str and re.fullmatch("[0-9a-f]{"+str(n)+"}",s) is not None
def count(n):return type(n)is int and n>=0
def seconds(x):return type(x) in (int,float) and math.isfinite(x) and x>=0
def read(path):
    # Fail closed if the host lacks both safeguards. O_NONBLOCK prevents
    # accidentally blocking on a FIFO before fstat; O_NOFOLLOW refuses links.
    need(hasattr(os,"O_NOFOLLOW") and hasattr(os,"O_NONBLOCK"),"safe regular-file open unsupported")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|getattr(os,"O_CLOEXEC",0))
    try:
        a=os.fstat(fd)
        need(stat.S_ISREG(a.st_mode) and 0<=a.st_size<=MAX_BYTES,"nonregular or oversize input")
        chunks=[];remaining=a.st_size
        while remaining:
            b=os.read(fd,min(remaining,1024*1024));need(bool(b),"input truncated during read");chunks.append(b);remaining-=len(b)
        need(os.read(fd,1)==b"","input grew during read")
        z=os.fstat(fd)
        fields=("st_dev","st_ino","st_mode","st_size","st_mtime_ns","st_ctime_ns")
        need(all(getattr(a,k)==getattr(z,k) for k in fields),"input changed during read")
        return b"".join(chunks)
    finally:os.close(fd)
def data(path):return decode(read(path))
def log_events(path,prefix):
    # Other stdout belongs to original tools. Recognized machine events must
    # parse strictly; do not silently repair incomplete recognized JSON.
    for line in read(path).decode("utf-8",errors="replace").splitlines():
        if not line.lstrip().startswith("{"):continue
        try:e=decode(line)
        except ValueError:
            if '"event"' in line and any(k in line for k in prefix):raise
            continue
        if type(e)is dict and e.get("event") in prefix:yield e
def host(r):
    # Recorded host fingerprint, not hardware equivalence: current receipts
    # omit CPU model and contention; raw-audit receipts omit all host fields.
    values={k:r.get(k) for k in ("platform","machine","cpu_count","python")}
    return {"recorded":values,"key":digest(values) if all(x is not None for x in values.values())else None,
            "exact_hardware_equivalence":False}
def sample(rows,phase,case,*,time=None,status="MISSING",cuts=None,faces=None,temperature="unspecified",series=None,extra=None):
    need(type(phase)is str and type(case)is str,"invalid sample name")
    need(cuts is None or count(cuts),"invalid cut count")
    need(faces is None or count(faces),"invalid face count")
    need(time is None or seconds(time),"invalid wall time")
    need(status!="PASS" or time is not None,"passed phase lacks duration")
    rows.append(dict(phase=phase,case=case,seconds=time,status=status,cuts=cuts,faces=faces,
                     temperature=temperature,series=series,extra=extra or {}))
def events(rows,es,requested,run_status):
    open_={}; seen={}; prefixes={}; cuts=set()
    for e in es:
        need(type(e)is dict,"bad prefix event")
        kind=e.get("event");n=e.get("keys");need(count(n) and n<=requested,"invalid prefix count")
        if kind in ("start","end"):
            phase=e.get("phase");need(type(phase)is str and phase,"bad phase"); k=(phase,n)
            if kind=="start":
                need(k not in open_ and k not in seen,"duplicate phase start");open_[k]=True
            else:
                need(k in open_ and seconds(e.get("wall_s")),"phase end without start/duration")
                del open_[k];seen[k]=e["wall_s"]
        elif kind=="prefix-receipt":
            need(n in MILESTONES and n not in prefixes and type(e.get("pass_"))is bool,"bad prefix receipt")
            need(sha(e.get("step_sha")) and sha(e.get("stl_sha")),"missing prefix artifact SHA")
            r=e.get("raw");l=e.get("vertex_links")
            need(type(r)is dict and type(l)is dict and count(r.get("triangles")),"missing raw receipt")
            need(e["pass_"] is (r.get("topology_pass") is True and l.get("passed") is True),"prefix gate disagreement")
            prefixes[n]=e
        elif kind=="cut":
            need(n>0 and n not in cuts and type(e.get("center")) is list and len(e["center"])==3
                 and all(type(v) in (int,float) and math.isfinite(v) for v in e["center"])
                 and seconds(e.get("retained_marker_mm3")) and e["retained_marker_mm3"]>0
                 and seconds(e.get("remaining_volume_mm3")) and e["remaining_volume_mm3"]>0,"bad/duplicate cut");cuts.add(n)
        else:raise ValueError("unknown prefix event")
    expected={(p,n) for n in range(1,requested+1) for p in CUT_PHASES}|{(p,n) for n in MILESTONES if n<=requested for p in HIST_PHASES}
    expected|={(p,0) for p in ("load-rounded-native-stock","regenerate-and-clip-V9a","original-cap-common")}
    expected|={("historical-checkpoint-step",n) for n in range(1,requested+1) if n==1 or n%5==0 or n==requested}
    expected.add(("historical-first-stl",1))
    for phase,n in sorted(expected|set(seen)|set(open_)):
        e=prefixes.get(n);face=e["raw"]["triangles"] if e else None
        # Completed observations are not geometry qualification. A failed
        # enclosing prefix means no scaling PASS for its milestone.
        gated=all(seen.get((p,n)) is not None for p in CUT_PHASES) and n in cuts if phase in CUT_PHASES else e is not None and e["pass_"]
        if phase in ("load-rounded-native-stock","regenerate-and-clip-V9a","original-cap-common","historical-checkpoint-step","historical-first-stl"):gated=True
        status=("PASS" if gated else "HOLD_UNQUALIFIED") if (phase,n) in seen else ("HOLD_INCOMPLETE" if (phase,n) in open_ else "MISSING")
        sample(rows,phase,"historical-side-prefix",time=seen.get((phase,n)),status=status,cuts=n,faces=face,
               temperature="single-progressive-process",series=phase,extra={"prefix_status":None if e is None else e["pass_"]})
    if run_status=="PASS":
        need(all(n in prefixes and prefixes[n]["pass_"] for n in MILESTONES if n<=requested),"PASS missing prefix receipt")
        need(not open_ and all(k in seen for k in expected) and cuts==set(range(1,requested+1)),"PASS missing phase or cut receipt")
def current(rows,path,stage,temperature="single-source-process"):
    stack=[]
    for e in log_events(path,("stage_call",)):
        k={x:e.get(x) for x in ("function","caller","line","context")}
        need(type(k["function"])is str and type(k["caller"])is str and count(k["line"]) and type(k["context"])is dict,"bad source call")
        state=e.get("state")
        if state=="START":stack.append(k);continue
        need(state in ("RETURN","HOLD") and stack and stack[-1]==k and seconds(e.get("wall_s")),"unbalanced source call")
        stack.pop()
        sample(rows,"call:"+k["function"],stage,time=e["wall_s"],status="PASS" if state=="RETURN" else "HOLD_CALL",temperature=temperature,extra={**k,"inclusive":True,"nesting":len(stack)})
    for k in stack:sample(rows,"call:"+k["function"],stage,status="HOLD_INCOMPLETE",temperature=temperature,extra={**k,"inclusive":True})
    if not stack and not any(x['case']==stage and x['phase'].startswith('call:') for x in rows):
        sample(rows,'source-call-observations',stage,status='MISSING',temperature=temperature)
    return bool(stack)
SYN_IDENTITIES={(case,group,rep) for case,group in (("A","serial"),("B","serial"),("B","batch"),("C","serial")) for rep in range(3)}
MESH_CASES={"real-three":(3,1,[80,40,18]),"real-four":(4,1,[90,90,18]),"disjoint-four":(4,1,[90,90,18]),"real-six-batch":(6,1,[90,90,18]),"real-six-rows":(6,2,[90,90,18]),"disjoint-six":(6,1,[90,90,18]),"real-fifteen":(15,1,[120,85,18])}
def finite_vector(v,n):return type(v) is list and len(v)==n and all(type(q) in (int,float) and math.isfinite(q) for q in v)
def mesh_places(name):
    # Literal reviewed controls.py fixture order; not a layout inference.
    grid=lambda nx,ny,dx,dy:[[round((i-(nx-1)/2)*dx,5),round((j-(ny-1)/2)*dy,5),0] for j in range(ny) for i in range(nx)]
    params={"real-three":(3,1,19.05,19.05),"real-four":(2,2,19.05,19.05),"disjoint-four":(2,2,24,34),"real-six-batch":(3,2,19.05,19.05),"real-six-rows":(3,2,19.05,19.05),"disjoint-six":(3,2,24,34)}
    return [[x,y,0] for x in (-38.1,-19.05,0,19.05,38.1) for y in (-19.05,0,19.05)] if name=="real-fifteen" else grid(*params[name])
def marker_points(places):
    return [[x-.635+dx,y+3.81+dy,z] for x,y,_ in places for dx,dy in ((0,0),(.01,0),(-.01,0),(0,.01),(0,-.01)) for z in (2.40,2.55)]
def native_void_points(vpoints):
    # Native BREP chooses a subset; exact candidate positions and ordering
    # are source-controlled. Do not invent BREP containment evidence here.
    candidates=[[x,y,z] for z in (4.,6.,8.,12.) for x,y in ((0.,0.),(2.,0.),(-2.,0.),(0.,2.),(0.,-2.))]
    return type(vpoints) is list and len(vpoints)>=3 and all(finite_vector(v,3) for v in vpoints) and vpoints==[v for v in candidates if v in vpoints]
def placed_void_points(places,vpoints):
    return [([p[0]+x,p[1]+y,p[2]],p) for x,y,_ in places for p in vpoints]
def witness_set(items,points,odd,sources=None):
    if type(items) is not list or len(items)!=len(points) or len({tuple(p) for p in points})!=len(points):return False
    for i,(v,p) in enumerate(zip(items,points)):
        if not (type(v) is dict and finite_vector(v.get("point"),3) and v["point"]==p and v.get("passed") is True and type(v.get("rays")) is list and len(v["rays"])==3 and all(count(q) and q%2==odd for q in v["rays"])):return False
        if sources is not None and (not finite_vector(v.get("source_point"),3) or v["source_point"]!=sources[i]):return False
    return True
def field_rows(rows,d,lane):
    need(type(d.get("rows"))is list and d.get("status") in ("PASS","HOLD"),"invalid control receipt")
    seen=set()
    for x in d["rows"]:
        name=x["case"];need(type(name)is str,"bad case")
        if lane=="synthetic":
            group=x["grouping"];rep=x["rep"];need(group in ("serial","batch") and count(rep) and rep<3 and name in ("A","B","C"),"bad synthetic case")
            key=(name,group,rep);need(key in SYN_IDENTITIES and key not in seen,"unknown/duplicate replicate");seen.add(key)
            status=x.get("status");need(status in ("PASS","HOLD"),"bad synthetic status")
            if status=="PASS":
                expected={"A":8424.,"B":26460.,"C":24124.}[name]
                need(x["raw"]["passed"] is True and sha(x["step_sha256"]) and abs(x["raw"]["signed_volume_mm3"]-expected)<.01
                     and all(seconds(x.get(k)) and x[k]<1e-6 for k in ("signed_added_mm3","signed_removed_mm3")),"synthetic gate disagreement")
            for p in SYN_PHASES:
                t=x.get(p);sample(rows,p,name+":"+group,time=t,status="PASS" if status=="PASS" else ("HOLD" if t is not None else "MISSING"),cuts={"A":1,"B":15,"C":2}[name],faces=x.get("raw",{}).get("faces"),temperature="initial-replicate" if rep==0 else "subsequent-warm",series=p,extra={"rep":rep})
        else:
            need(name in MESH_CASES and name not in seen and type(x.get("places"))is list and sha(x.get("source_sha256")),"bad mesh fixture");seen.add(name)
            n,ng,stock=MESH_CASES[name]
            need(len(x["places"])==n and all(finite_vector(v,3) for v in x["places"])
                 and x["places"]==mesh_places(name) and x.get("stock")==stock
                 and type(x.get("groups")) is list and len(x["groups"])==ng
                 and all(type(g) is list for g in x["groups"])
                 and x["groups"]==([x["places"][:3],x["places"][3:]] if name=="real-six-rows" else [x["places"]]),"mesh fixture dimensions/placement/grouping mismatch")
            status=x.get("status");need(type(status)is str and (status=="MESH_DIAGNOSTIC_PASS" or status.startswith("HOLD")),"bad mesh status")
            if status=="MESH_DIAGNOSTIC_PASS":
                w,h,z=stock;bounds=[-w/2,-h/2,0,w/2,h/2,z]
                vpoints=d.get("native_void_witnesses");need(native_void_points(vpoints),"native void witness source missing or invalid")
                void=placed_void_points(x["places"],vpoints)
                need(x.get("returncode")==0 and x["raw"]["passed"] is True
                     and seconds(x["raw"].get("signed_volume_mm3")) and x["raw"]["signed_volume_mm3"]>0
                     and x.get("expected_stock_bounds")==bounds and finite_vector(x.get("stock_bounds"),6)
                     and max(abs(a-b) for a,b in zip(x["stock_bounds"],bounds))<1e-4
                     and seconds(x.get("raw_removed_mm3")) and x["raw_removed_mm3"]>1e-6
                     and abs(x["raw_removed_mm3"]-(w*h*z-x["raw"]["signed_volume_mm3"]))<1e-6
                     and witness_set(x.get("marker_witnesses"),marker_points(x["places"]),1)
                     and witness_set(x.get("void_witnesses"),[v[0] for v in void],0,[v[1] for v in void]),"mesh bounds/removal/witness disagreement")
            sample(rows,"mesh-engine-wall",name,time=x.get("wall_s"),status="PASS" if status=="MESH_DIAGNOSTIC_PASS" else status,cuts=len(x["places"]),faces=x.get("raw",{}).get("faces"),temperature="fresh-engine-process",series="mesh-engine-wall",extra={"groups":len(x["groups"]),"stock":x["stock"],"source_sha256":x["source_sha256"]})
            sample(rows,"mesh-raw-audit",name,status="MISSING",cuts=len(x["places"]),faces=x.get("raw",{}).get("faces"),temperature="fresh-engine-process")
    if d["status"]=="PASS":
        need(seen==(SYN_IDENTITIES if lane=="synthetic" else set(MESH_CASES)),"PASS missing/unknown fixture rows")
        need(all(x["status"]==("PASS" if lane=="synthetic" else "MESH_DIAGNOSTIC_PASS") for x in d["rows"]),"PASS includes HOLD")
def raw_rows(rows,r):
    need(type(r.get("generated"))is list and type(r.get("adversarial"))is list,"invalid raw benchmark")
    need(sha(r.get("auditor_source_sha256")) and sha(r.get("binary_sha256")),"invalid auditor source/binary pin")
    seen=set()
    for x in r["generated"]:
        name=x["case"];need(name in {"actual source V9a cutter","D3","D15","D21","D42"} and name not in seen and sha(x.get("sha256")),"invalid raw case");seen.add(name)
        rust=x.get("rust") or {};old=x.get("prior") or {};faces=rust.get("faces",old.get("faces"));gate=x.get("production_gate")
        ok=x.get("status")=="BENCHMARK_PASS"
        if ok:
            need((gate=="HOLD_ORIGINAL_1M_LIMIT") == (name in ("D21","D42")),"raw case/cap mismatch")
            need(count(faces) and 0<faces<=3_000_000 and type(x.get("bytes")) is int and x["bytes"]==84+50*faces and rust.get("pass") is True and type(x.get("returncode")) is int and x["returncode"]==0
                 and seconds(rust.get("signed_volume_mm3")) and rust["signed_volume_mm3"]>0,"raw experimental receipt mismatch")
            if gate=="HOLD_ORIGINAL_1M_LIMIT":need(faces>1_000_000 and not old and "1,000,000" in x.get("prior_error",""),"cap mismatch")
            else:need(gate=="UNCHANGED_PRIOR_AUDIT_PASS; no release claim" and old.get("passed") is True and old.get("faces")==faces and seconds(old.get("signed_volume_mm3")) and old["signed_volume_mm3"]>0
                      and ("sha256" not in old or old["sha256"]==x["sha256"]) and abs(rust["signed_volume_mm3"]-old["signed_volume_mm3"])<1e-6 and faces<=1_000_000,"prior audit mismatch")
        cuts={"D3":3,"D15":15,"D21":21,"D42":42}.get(name)
        common=dict(cuts=cuts,faces=faces,temperature="single-run-fresh-auditor",extra={"mesh_sha256":x["sha256"],"production_gate":gate})
        for phase,key in (("raw-generation","generation_s"),("prior-audit","prior_s"),("experimental-rust-audit","rust_s")):
            t=x.get(key);status="PASS" if ok else ("HOLD" if t is not None else "MISSING")
            if phase=="prior-audit" and gate=="HOLD_ORIGINAL_1M_LIMIT":status=gate
            sample(rows,phase,name,time=t,status=status,series=phase,**common)
    if r.get("status")=="PASS_EXPERIMENT_ONLY":
        expected={"tetra":0,"flip-one":1,"missing":1,"duplicate":1,"repeat-vertex":1,"collinear":1,"nonfinite-normal":2,"nonfinite-coord":2,"trailing":2,"truncated":2,"signed-zero":0,"bowtie":1,"disjoint":0,"inward-component":1,"huge-count":2}
        got={}
        for a in r["adversarial"]:
            k=a.get("case");need(k in expected and k not in got,"invalid adversarial case")
            need(type(a.get("returncode")) is int and a["returncode"]==expected[k] and a.get("expected") is (expected[k]==0) and a.get("rust") is (expected[k]==0),"adversarial disagreement")
            got[k]=a["returncode"]
        base={"actual source V9a cutter","D3","D15"}
        need(seen in (base,base|{"D21","D42"}) and got==expected and all(x.get("status")=="BENCHMARK_PASS" for x in r["generated"]),"experimental PASS includes missing/HOLD cases")
def summarize(rows):
    groups={}
    for x in rows:
        # Never infer across differing cases or temperature. Current function
        # callsites grouped by exact caller/line; child wall is inclusive.
        ex=x["extra"];k=canon([x["phase"],x["case"],x["cuts"],x["faces"],x["temperature"],ex.get("caller"),ex.get("line"),ex.get("context")])
        groups.setdefault(k,[]).append(x)
    out=[]
    for subset in groups.values():
        first=subset[0];times=[r["seconds"] for r in subset if r["status"]=="PASS"]
        median=statistics.median(times) if times else None
        out.append({**{k:first[k] for k in ("phase","case","cuts","faces","temperature","series")},"source_callsite":{k:first["extra"].get(k) for k in ("caller","line","context")} if first["phase"].startswith("call:") else None,"samples":len(subset),"pass_samples":len(times),"median_s":median,"range_s":[min(times),max(times)] if times else None,"statuses":sorted({r["status"] for r in subset}),"normalization_cut_count":1 if first["phase"] in CUT_PHASES else first["cuts"],"seconds_per_cut":median/(1 if first["phase"] in CUT_PHASES else first["cuts"]) if median is not None and first["cuts"] else None,"seconds_per_face":median/first["faces"] if median is not None and first["faces"] else None})
    # Scale within a single run only. Different cases/stock/geometry may
    # vary, so ratios are descriptive workload observations, not speedups.
    for x in out:
        axis="faces" if x["case"] in ("D3","D15","D21","D42") else "cuts" if x["case"]=="historical-side-prefix" else None
        if axis and x[axis] and x["median_s"] is not None:
            candidates=[q for q in out if q["phase"]==x["phase"] and q["temperature"]==x["temperature"] and q["median_s"] is not None and q[axis] and (q["case"]=="historical-side-prefix" if axis=="cuts" else q["case"] in ("D3","D15","D21","D42"))]
            base=min(candidates,key=lambda q:q[axis]);x["scaling_axis"]=axis;x["baseline_input"]=base[axis];x["input_ratio"]=x[axis]/base[axis];x["time_ratio"]=x["median_s"]/base["median_s"] if base["median_s"] else None
    return out
def key_provenance(r,lane):
    if lane=="historical":
        need("requested_keys_per_side" not in r,"historical receipt contains current side count")
        return {"requested_keys":r.get("requested_keys"),"key_request_source":"historical-prefix"}
    if lane in ("joined","compact"):
        per_side=27 if lane=="joined" and r.get("preset")=="extended54" else 18
        expected=per_side if set(r["parts"].split(",")) & {"left","right"} else None
        if "requested_keys_per_side" in r:
            supplied=r["requested_keys_per_side"]
            need("requested_keys" not in r and (supplied is None if expected is None else type(supplied)is int and supplied==expected),"current side count mismatch")
            return {"requested_keys_per_side":expected,"key_request_source":"explicit-current-receipt"}
        # v1 old producers emitted the historical --keys default even on
        # full current sides. Retain it solely as source metadata, not a count.
        return {"requested_keys_per_side":expected,"legacy_requested_keys_not_used":r.get("requested_keys"),"key_request_source":"derived-from-reviewed-legacy-preset"}
    need("requested_keys_per_side" not in r,"non-side receipt contains current side count")
    return {"legacy_requested_keys_not_used":r.get("requested_keys")} if "requested_keys" in r else {}
def analyze(directory):
    r=data(directory/"receipt.json");need(type(r)is dict,"invalid receipt")
    rows=[];status=r.get("status")
    if r.get("schema")=="tmk.cad.bench.v1":
        lane=r.get("lane")
        if lane is None and status=="HOLD":return {"status":"HOLD","provenance":"preflight missing","rows":[],"summary":[]}
        need(lane in ("historical","joined","compact","synthetic","mesh") and status in ("PASS","HOLD"),"unsupported benchmark")
        if status=="HOLD" and ("source_commit" not in r or "runtime" not in r):return {"lane":lane,"status":"HOLD","provenance":"incomplete preflight","rows":[],"summary":[]}
        need(sha(r.get("source_commit"),40) and type(r.get("runtime"))is dict,"missing benchmark pins")
        seen=set()
        need(type(r.get("stages")) is list,"invalid stage list")
        if lane=="historical":
            need(r.get("side") in ("right","left") and type(r.get("requested_keys")) is int and r["requested_keys"] in MILESTONES,"bad historical parameters")
            expected_stages=["seam","upper","rounded","historical-prefix"]+(["historical-final-marker-guard"] if r["requested_keys"]==21 else [])
        elif lane in ("joined","compact"):
            need(r.get("parts") in ("right","left","center","right,center","left,right,center"),"bad current parts")
            if lane=="joined":need(r.get("preset") in ("narrow36","wide36","extended54"),"bad current preset")
            expected_stages=["current-prepare",*["current-"+k for k in r["parts"].split(",")]]
        else:expected_stages=[lane]
        jobs=r.get("part_jobs",1)
        need(type(jobs)is int and jobs in (1,2) and (jobs==1 or lane in ("joined","compact")),"bad part jobs")
        if jobs==2:
            active=r.get("parallel_max_active",0);need(type(active)is int and 0<=active<=2,"bad parallel active count")
            if status=="PASS":need(active>=1 and seconds(r.get("parallel_schedule_wall_s")),"PASS without child execution/duration")
            if "parallel_schedule_wall_s" in r:
                sample(rows,"parallel-schedule-wall","current-independent-parts",time=r["parallel_schedule_wall_s"],
                       status="PASS" if status=="PASS" else "HOLD_UNQUALIFIED",temperature="concurrent-process-group",
                       extra={"max_active":active,"scope":"scheduler launch-through-exit; excludes parent proof adjudication"})
        actual_stages=[x.get("stage") for x in r["stages"]]
        need(actual_stages==expected_stages[:len(actual_stages)],"unexpected stage identities/order")
        if status=="PASS":need(actual_stages==expected_stages,"PASS missing required stage")
        for stage in r["stages"]:
            name=stage["stage"]
            expected_log="part-scheduler/"+name+"/stage.log" if jobs==2 and name!="current-prepare" else name+".log"
            need(type(name)is str and name not in seen and stage["log"]==expected_log and "/" not in name and "\\" not in name,"invalid stage")
            seen.add(name);st=stage["status"];need(st=="PASS" or st=="RUNNING" or st.startswith("HOLD"),"bad stage status")
            if st=="PASS":need(stage.get("returncode")==0,"stage exit mismatch")
            child_parallel=jobs==2 and name!="current-prepare"
            temperature="concurrent-source-process" if child_parallel else "single-source-process"
            sample(rows,"process-wall",name,time=stage.get("wall_s"),status="HOLD_INCOMPLETE" if st=="RUNNING" else st,
                   temperature="concurrent-process" if child_parallel else "separate-process")
            if lane in ("joined","compact"):
                if (directory/stage["log"]).exists():
                    before=len(rows);incomplete=current(rows,directory/stage["log"],name,temperature)
                    if st=="PASS":need(not incomplete and any(x["phase"].startswith("call:") for x in rows[before:]),"PASS with incomplete/missing calls")
                else:
                    need(st!="PASS","PASS missing call log")
                    sample(rows,"source-call-observations",name,status="MISSING",temperature=temperature)
        if lane=="historical":
            need(r.get("historical_source")=="0989d33044b78c8971b11deb6ee480182a7f092d" and sha(r.get("historical_manifest_sha256")) and r.get("requested_keys") in MILESTONES,"missing/mismatched historical pin")
            path=directory/"prefix-events.json"
            es=data(path) if path.exists() else list(log_events(directory/"historical-prefix.log",("start","end","cut","prefix-receipt"))) if (directory/"historical-prefix.log").exists()else []
            events(rows,es,r["requested_keys"],status)
        if lane in ("synthetic","mesh"):
            path=directory/(lane+".json")
            if path.exists():
                child=data(path);need(status!="PASS" or child.get("status")=="PASS","parent PASS with child HOLD")
                field_rows(rows,child,lane)
            else:need(status!="PASS","PASS missing controls")
        if status=="PASS":
            need(all(x["status"]=="PASS" for x in r["stages"]),"PASS includes failed process")
            if lane in ("joined","compact"):
                prep=data(directory/"current-preparation.json")
                need(prep.get("status")=="prepared" and prep.get("source_commit")==r["source_commit"],"current preparation mismatch")
                for part in r["parts"].split(","):
                    proof=data(directory/f"current-{part}-proof.json")
                    need(proof.get("status")=="native engineering proof exact raw topology pass"
                         and proof.get("source_commit")==r["source_commit"]
                         and proof.get("delivered_STEP_material_equivalence",{}).get("passed") is True,"current component proof mismatch")
                    if part in ("left","right"):
                        expected=27 if lane=="joined" and r["preset"]=="extended54" else 18
                        keys=[q.get("key") for q in proof.get("rows",[]) if q.get("stage")=="native key cut"]
                        need(keys==list(range(1,expected+1)),"current component key rows incomplete")
    elif type(r.get("generated"))is list and type(r.get("adversarial"))is list:
        lane="raw-audit";need(status in ("HOLD","PASS_EXPERIMENT_ONLY") and sha(r.get("source_commit"),40) and type(r.get("runtime"))is dict,"invalid raw provenance");raw_rows(rows,r)
    elif status=="HOLD":return {"status":"HOLD","provenance":"preflight missing","rows":[],"summary":[]}
    else:raise ValueError("unsupported receipt")
    prov={k:r.get(k) for k in ("source_commit","historical_source","historical_manifest_sha256","runtime","auditor_source_sha256","binary_sha256","preset","side","parts")}
    prov.update(key_provenance(r,lane))
    if lane in ("joined","compact"):prov["part_jobs"]=r.get("part_jobs",1)
    report_status="INCOMPLETE_MEASUREMENTS" if status in ("PASS","PASS_EXPERIMENT_ONLY") and any(x["status"]=="MISSING" for x in rows) else status
    return {"lane":lane,"source_status":status,"status":report_status,"run_state":"RUNNING_SNAPSHOT" if any(x.get("status")=="RUNNING" for x in r.get("stages",[])) else "RECORDED", "provenance":prov,"provenance_key":digest(prov),"host":host(r),"rows":rows,"summary":summarize(rows),"no_cross_run_pooling":True}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("directories",nargs="+",type=Path);a=p.parse_args()
    reports=[];seen=set()
    for d in a.directories:
        d=d.resolve();need(d not in seen,"duplicate input directory");seen.add(d);reports.append(analyze(d))
    print(json.dumps({"schema":"tmk.cad.benchmark-report.v1","scope":"diagnostic only; no production qualification","runs":reports},indent=2,allow_nan=False))
if __name__=="__main__":main()
