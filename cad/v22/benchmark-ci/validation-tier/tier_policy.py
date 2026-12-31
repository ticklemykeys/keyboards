"""Opt-in CAD validation planner. Never executes CAD or grants release."""
import argparse, hashlib, json, os, re, stat
from pathlib import Path, PurePosixPath

SHA=re.compile(r"[0-9a-f]{64}")
REV=re.compile(r"[0-9a-f]{40}")
NAME=re.compile(r"[a-z][a-z0-9_.-]{0,63}")
CONTEXT_KEYS={"source_closure_sha256","geometry_input_sha256","backend_identity_sha256",
              "runtime_dependencies_sha256","tolerance_sha256","validation_policy_sha256","dependency_inputs_sha256"}
GATE_STATES={"PASS","HOLD","FAIL","NOT_RUN"}

def need(v,m):
    if not v:raise ValueError(m)

def exact(o,fields,label):
    need(type(o)is dict and set(o)==set(fields),label+": unexpected or missing fields")
    return o

def ident(s):
    need(type(s)is str and NAME.fullmatch(s),"invalid identifier")
    return s

def digest(s):
    need(type(s)is str and SHA.fullmatch(s),"invalid SHA256")
    return s

def revision(s):
    need(type(s)is str and REV.fullmatch(s),"invalid full source revision")
    return s

def relpath(s):
    need(type(s)is str and len(s)<=300 and re.fullmatch(r"[A-Za-z0-9._/-]+",s),"invalid relative path")
    p=PurePosixPath(s)
    need(bool(p.parts) and not p.is_absolute() and str(p)==s and all(x not in (".","..") for x in p.parts),"noncanonical/escaping path")
    return s

def unique_list(xs,fn,*,nonempty=True):
    need(type(xs)is list and len(xs)<=4096 and (bool(xs) or not nonempty),"invalid list")
    out=[fn(x) for x in xs]
    need(len(out)==len(set(out)),"duplicate list entry")
    return out

def sha_file(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
    return h.hexdigest()

def canonical(o):
    return json.dumps(o,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")

def context_id(node,context):
    ident(node);exact(context,CONTEXT_KEYS,"context")
    for v in context.values():digest(v)
    return hashlib.sha256(b"cad-tier-context.v1\0"+canonical({"node":node,"context":context})).hexdigest()

JSON_LIMIT=8_000_000

def decode_json(data):
    need(type(data)is bytes and len(data)<=JSON_LIMIT,"JSON size exceeds bound")
    def pairs(p):
        out={}
        for k,v in p:need(k not in out,"duplicate JSON key");out[k]=v
        return out
    def bad(_):raise ValueError("nonfinite JSON")
    return json.loads(data,object_pairs_hook=pairs,parse_constant=bad)

def read_checked(root,relative,expected=None,*,capture=False):
    """Open each path component no-follow, pin the same bytes used downstream."""
    relpath(relative)
    if expected is not None:digest(expected)
    root=Path(root)
    need(root.is_absolute() and root.resolve()==root,"noncanonical input root")
    parts=PurePosixPath(relative).parts
    flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC
    opened=[]
    def token(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
    try:
        parent=os.open(root,flags|os.O_DIRECTORY);opened.append(parent)
        for name in parts[:-1]:
            parent=os.open(name,flags|os.O_DIRECTORY,dir_fd=parent);opened.append(parent)
        fd=os.open(parts[-1],flags|os.O_NONBLOCK,dir_fd=parent);opened.append(fd)
        before=os.fstat(fd)
        need(stat.S_ISREG(before.st_mode),"input is not a regular file")
        if capture:need(before.st_size<=JSON_LIMIT,"JSON size exceeds bound")
        h=hashlib.sha256();buf=bytearray();count=0
        while True:
            chunk=os.read(fd,1024*1024)
            if not chunk:break
            count+=len(chunk);h.update(chunk)
            if capture:
                need(count<=JSON_LIMIT,"JSON size exceeds bound")
                buf.extend(chunk)
        after=os.fstat(fd)
        entry=os.stat(parts[-1],dir_fd=parent,follow_symlinks=False)
        path=root/relative
        need(path.resolve()==path and stat.S_ISREG(entry.st_mode)
             and count==before.st_size and token(before)==token(after)==token(entry)==token(path.stat()),
             "input changed during read")
        actual=h.hexdigest()
        if expected is not None:need(actual==expected,"byte hash mismatch: "+relative)
        return (bytes(buf) if capture else None),actual
    finally:
        for fd in reversed(opened):os.close(fd)

def read_json(path):
    """Unpinned trusted caller input helper; parse bytes only from one secure open."""
    path=Path(path).absolute()
    data,_=read_checked(path.parent,path.name,capture=True)
    return decode_json(data)

def read_pinned_json(root,relative,expected):
    data,_=read_checked(root,relative,expected,capture=True)
    return decode_json(data)

def checked_file(root,relative,expected):
    read_checked(root,relative,expected)
    return root/relative

def graph_index(graph):
    exact(graph,("schema","complete","nodes","non_geometry_paths"),"graph")
    need(graph["schema"]=="cad-tier-graph.v1" and type(graph["complete"])is bool,"graph schema")
    nongeo=set(unique_list(graph["non_geometry_paths"],relpath,nonempty=False))
    nodes={}
    need(type(graph["nodes"])is list and 0<len(graph["nodes"])<=256,"invalid graph nodes")
    for x in graph["nodes"]:
        exact(x,("id","depends_on","source_paths","required_gates","artifact_roles"),"node")
        n=ident(x["id"]);need(n not in nodes,"duplicate node")
        d=unique_list(x["depends_on"],ident,nonempty=False)
        paths=unique_list(x["source_paths"],relpath)
        need(not nongeo.intersection(paths),"nongeometry overlaps source dependency")
        gates=unique_list(x["required_gates"],ident)
        roles=unique_list(x["artifact_roles"],ident)
        nodes[n]={"depends_on":d,"source_paths":paths,"required_gates":gates,"artifact_roles":roles}
    visiting=set();done=set()
    def visit(n):
        need(n in nodes and n not in visiting,"missing dependency or cycle")
        if n in done:return
        visiting.add(n)
        for d in nodes[n]["depends_on"]:visit(d)
        visiting.remove(n);done.add(n)
    for n in nodes:visit(n)
    return nodes,nongeo

def plan_changes(graph,changes):
    nodes,nongeo=graph_index(graph)
    exact(changes,("schema","complete","base_revision","head_revision","paths"),"changes")
    need(changes["schema"]=="cad-tier-changes.v1" and type(changes["complete"])is bool,"changes schema")
    revision(changes["base_revision"]);revision(changes["head_revision"])
    paths=set(unique_list(changes["paths"],relpath,nonempty=False))
    known=nongeo|{p for n in nodes.values() for p in n["source_paths"]}
    if not graph["complete"] or not changes["complete"] or paths-known:
        return set(nodes),"unknown_or_incomplete_change_graph"
    dirty={n for n,v in nodes.items() if paths.intersection(v["source_paths"])}
    # Changed dependencies propagate upward. Uncertain graph (above) schedules all.
    while True:
        newer=dirty|{n for n,v in nodes.items() if dirty.intersection(v["depends_on"])}
        if newer==dirty:return dirty,"exact_declared_dependency_closure"
        dirty=newer

def normalize_receipt(r):
    exact(r,("schema","node","producer_revision","tier","context_id","status","gates","artifacts"),"receipt")
    need(r["schema"]=="cad-tier-receipt.v1","receipt schema")
    ident(r["node"]);revision(r["producer_revision"]);digest(r["context_id"])
    need(r["tier"] in ("edit","pr","release") and r["status"] in GATE_STATES,"receipt tier/status")
    need(type(r["gates"])is dict and type(r["artifacts"])is dict,"receipt gates/artifacts")
    for k,v in r["gates"].items():
        ident(k);exact(v,("status","evidence_path","evidence_sha256"),"gate")
        need(v["status"] in GATE_STATES,"gate status");relpath(v["evidence_path"]);digest(v["evidence_sha256"])
    for k,v in r["artifacts"].items():
        ident(k);exact(v,("path","sha256"),"artifact");relpath(v["path"]);digest(v["sha256"])
    return r

def load_receipts(root,index):
    # Index must be anchored independently by exact externally trusted SHA.
    exact(index,("schema","receipts"),"trusted index")
    need(index["schema"]=="cad-tier-index.v1","receipt index schema")
    need(type(index["receipts"])is list and len(index["receipts"])<=4096,"receipt index size")
    out=[]
    for entry in index["receipts"]:
        exact(entry,("path","sha256"),"index entry")
        r=normalize_receipt(read_pinned_json(root,entry["path"],entry["sha256"]))
        out.append((entry["sha256"],r))
    return out

def reusable(root,n,node,context,receipts):
    cid=context_id(n,context);candidates=[]
    same=[(h,r) for h,r in receipts if r["node"]==n and r["context_id"]==cid]
    # Existing failure/HOLD in the exact context is not overridden by older or
    # competing PASS. Unknown/not-run is not affirmative evidence either.
    if any(r["status"] in ("HOLD","FAIL") or any(g["status"] in ("HOLD","FAIL") for g in r["gates"].values()) for _,r in same):
        return None,"exact_context_hold"
    declared=[]
    for h,r in same:
        if r["tier"] not in ("pr","release") or r["status"]!="PASS":continue
        if set(r["gates"])!=set(node["required_gates"]) or any(g["status"]!="PASS" for g in r["gates"].values()):continue
        if set(r["artifacts"])!=set(node["artifact_roles"]):continue
        declared.append((h,r))
    # A structurally qualified trusted PASS claim conflicts even if its local
    # bytes are missing/tampered. Availability cannot silently hide the conflict.
    if len({canonical({k:v["sha256"] for k,v in r["artifacts"].items()}) for _,r in declared})>1:
        return None,"conflicting_exact_receipts"
    for h,r in declared:
        try:
            for a in r["artifacts"].values():checked_file(root,a["path"],a["sha256"])
            for g in r["gates"].values():checked_file(root,g["evidence_path"],g["evidence_sha256"])
        except (ValueError,OSError):
            continue
        candidates.append((h,r))
    if not candidates:return None,"no_exact_qualified_receipt"
    h,r=sorted(candidates,key=lambda p:p[0])[0]
    return {"receipt_sha256":h,"producer_revision":r["producer_revision"],"context_id":cid,
            "artifacts":r["artifacts"]},"exact_qualified_receipt"

def plan(tier,graph,changes,contexts,root,receipts,*,index_valid=True):
    need(tier in ("edit","pr","release"),"unknown tier")
    nodes,_=graph_index(graph)
    exact(contexts,("schema","contexts"),"contexts")
    need(contexts["schema"]=="cad-tier-contexts.v1" and set(contexts["contexts"])==set(nodes),"incomplete contexts")
    for n,c in contexts["contexts"].items():context_id(n,c)
    dirty,reason=plan_changes(graph,changes)
    r={"schema":"cad-tier-plan.v1","tier":tier,"change_scope":reason,"release_authorized":False,
       "unchanged_release_gate":True,"items":[]}
    for n,node in sorted(nodes.items()):
        c=contexts["contexts"][n];item={"node":n,"context_id":context_id(n,c)}
        if tier=="release":
            item.update(action="RUN_EXISTING_FULL_RELEASE_CHECK",reason="full_release_no_cache")
        elif tier=="edit":
            item.update(action="RUN_ADVISORY_EDIT_CHECK" if n in dirty else "NOT_RUN_EDIT_UNCHANGED",
                        reason="edit_only_no_qualification",qualification=False)
        elif n in dirty or not index_valid:
            item.update(action="RUN_EXISTING_FULL_COMPONENT_CHECK",reason=reason if n in dirty else "receipt_index_untrusted")
        else:
            cached,why=reusable(root,n,node,c,receipts)
            if cached is None:item.update(action="RUN_EXISTING_FULL_COMPONENT_CHECK",reason=why)
            else:item.update(action="REUSE_EXACT_ENGINEERING_RECEIPT",reason=why,receipt=cached)
        r["items"].append(item)
    # If a dependency reruns (even when unchanged but unqualified), dependent
    # context may no longer match the new output. Rerun dependent components.
    if tier=="pr":
        while True:
            running={x["node"] for x in r["items"] if x["action"]=="RUN_EXISTING_FULL_COMPONENT_CHECK"}
            for item in r["items"]:
                if item["action"]=="REUSE_EXACT_ENGINEERING_RECEIPT" and running.intersection(nodes[item["node"]]["depends_on"]):
                    item.pop("receipt")
                    item.update(action="RUN_EXISTING_FULL_COMPONENT_CHECK",reason="dependency_requires_fresh_check")
            if running=={x["node"] for x in r["items"] if x["action"]=="RUN_EXISTING_FULL_COMPONENT_CHECK"}:break
    return r

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--tier",choices=("edit","pr","release"),required=True)
    a.add_argument("--root",type=Path,required=True)
    a.add_argument("--pins",type=Path,required=True,help="externally trusted exact plan inputs")
    a.add_argument("--out",type=Path,required=True)
    x=a.parse_args();root=x.root.resolve()
    pin_path=x.pins.absolute()
    data,pin_sha=read_checked(pin_path.parent,pin_path.name,capture=True)
    p=decode_json(data)
    exact(p,("schema","files"),"plan input pins")
    need(p["schema"]=="cad-tier-pins.v1","pin schema")
    required={"graph.json","changes.json","contexts.json","receipt-index.json"}
    need(set(p["files"])==required,"exact input pins")
    data=[read_pinned_json(root,k,p["files"][k]) for k in ("graph.json","changes.json","contexts.json")]
    receipts=[];index_ok=True
    if x.tier=="pr":
        try:
            receipts=load_receipts(root,read_pinned_json(root,"receipt-index.json",p["files"]["receipt-index.json"]))
        except (ValueError,OSError,TypeError,KeyError):
            # Any untrusted/malformed index cannot create reuse.
            receipts=[];index_ok=False
    result=plan(x.tier,*data,root,receipts,index_valid=index_ok)
    result["input_pins_sha256"]=pin_sha
    with x.out.open("x") as f:json.dump(result,f,indent=2,allow_nan=False)

if __name__=="__main__":main()
