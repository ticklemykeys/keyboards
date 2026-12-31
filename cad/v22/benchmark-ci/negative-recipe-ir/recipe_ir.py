"""Synthetic source-authoring IR research. No CAD, mesh, adapters, artifacts, or fallbacks."""
import hashlib
import json
import re
from decimal import Decimal, localcontext
from pathlib import PurePosixPath

SCHEMA = "negative-recipe.v1"
CAP_SCHEMA = "backend-contract.v1"
RUNTIME_SCHEMA = "execution-context.v1"
ROLES = ("seed", "positive_union", "exclusion_cut", "late_positive_union", "final_exclusion_cut")
CAPS = {"box", "cylinder", "revolve", "line", "arc", "arbitrary_loft", "rigid_place",
        "union", "cut", "ordered_analytic_solid"}
ID = re.compile(r"[a-z][a-z0-9_.-]{0,47}")
HEX64 = re.compile(r"[a-f0-9]{64}")
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,63}")
DEC = re.compile(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,12})?")
MAX_NODES = 256

def need(ok, msg):
    if not ok:
        raise ValueError(msg)

def obj(x, fields, label):
    need(type(x) is dict and set(x) == set(fields), label + ": missing or unknown fields")
    return x

def arr(x, lo, hi, label):
    need(type(x) is list and lo <= len(x) <= hi, label + ": wrong list size")
    return x

def ident(x, label):
    need(type(x) is str and ID.fullmatch(x), label + ": invalid identifier")
    return x

def version(x, label):
    need(type(x) is str and VERSION.fullmatch(x), label + ": invalid version token")
    return x

def digest(x, label):
    need(type(x) is str and HEX64.fullmatch(x), label + ": expected SHA256")
    return x

def scalar(x, label, *, positive=False):
    # Decimal strings only. Avoid binary float, exponent aliases, bool-as-number,
    # locale, NaN, and unbounded arithmetic. Canonical decimal zero and trailing zeros.
    need(type(x) is str and DEC.fullmatch(x), label + ": decimal string required")
    q = Decimal(x)
    need(not positive or q > 0, label + ": must be positive")
    return "0" if q == 0 else format(q, "f").rstrip("0").rstrip(".") if "." in x else x

def vec(x, n, label, *, positive=False):
    return [scalar(v,label,positive=positive) for v in arr(x,n,n,label)]

def axis(x):
    a=vec(x,3,"axis")
    with localcontext() as c:
        c.prec=80
        need(sum(Decimal(v)**2 for v in a)==1,"axis must be exact unit vector")
    return a

def angle(x, *, full=False):
    s=scalar(x,"angle_deg")
    need(Decimal(s)==360 if full else -360<=Decimal(s)<=360,"angle outside declared domain")
    return s

def source(x):
    obj(x,("kind","revision","closure_version","files"),"source")
    need(x["kind"] in ("synthetic","git"),"source kind")
    revision=x["revision"]
    if x["kind"]=="git":
        need(type(revision) is str and re.fullmatch(r"[a-f0-9]{40}",revision),"full git revision required")
    else:
        ident(revision,"synthetic revision")
    version(x["closure_version"],"source closure version")
    files=[];names=set()
    for f in arr(x["files"],1,256,"source files"):
        obj(f,("path","sha256"),"source file")
        p=f["path"]
        need(type(p) is str and len(p)<=200 and re.fullmatch(r"[A-Za-z0-9._/-]+",p),"source relative path")
        q=PurePosixPath(p)
        need(bool(q.parts) and not q.is_absolute() and str(q)==p
             and all(part not in ("",".","..") for part in q.parts),"source path escapes closure or is not a file")
        need(p not in names,"duplicate source path")
        need(not any(p.startswith(old+"/") or old.startswith(p+"/") for old in names),
             "source file/directory prefix collision")
        names.add(p);files.append({"path":p,"sha256":digest(f["sha256"],"source SHA")})
    return {**x,"files":sorted(files,key=lambda f:f["path"])}

def profile(x, *, meridian=False):
    arr(x,2,128,"closed profile")
    out=[];prior=None
    for seg in x:
        need(type(seg)is dict and seg.get("kind") in ("line","arc"),"unknown curve")
        k=seg["kind"];obj(seg,("kind","from","to") if k=="line" else ("kind","from","to","center","direction"),"curve")
        a,b=vec(seg["from"],2,"curve from"),vec(seg["to"],2,"curve to")
        need(a!=b,"zero-length curve")
        need(prior is None or prior==a,"disconnected authored profile")
        if meridian:
            need(Decimal(a[0])>=0 and Decimal(b[0])>=0,"negative meridian radius")
        row={"kind":k,"from":a,"to":b}
        if k=="arc":
            c=vec(seg["center"],2,"arc center")
            need(seg["direction"] in ("cw","ccw"),"arc direction")
            with localcontext() as ctx:
                ctx.prec=80
                d=lambda p:sum((Decimal(v)-Decimal(w))**2 for v,w in zip(p,c))
                need(d(a)>0 and d(a)==d(b),"arc endpoints not on one circle")
            row.update(center=c,direction=seg["direction"])
        out.append(row);prior=b
    need(prior==out[0]["from"],"profile not closed")
    return out

def normalize_recipe(x):
    obj(x,("schema","units","angle_units","source","shapes","construction"),"recipe")
    need(x["schema"]==SCHEMA and x["units"]=="mm" and x["angle_units"]=="deg","schema or unit mismatch")
    s=source(x["source"]);nodes={};shapes=[];edges={}
    for n in arr(x["shapes"],1,MAX_NODES,"shapes"):
        need(type(n)is dict and "id" in n and "kind" in n,"shape identity missing")
        i=ident(n["id"],"shape id");k=n["kind"];need(i not in nodes,"duplicate shape id")
        r={"id":i,"kind":k};deps=[]
        if k=="box":
            obj(n,("id","kind","origin_mm","size_mm"),k)
            r.update(origin_mm=vec(n["origin_mm"],3,"box origin"),size_mm=vec(n["size_mm"],3,"box size",positive=True))
        elif k=="cylinder":
            obj(n,("id","kind","base_mm","axis","radius_mm","height_mm"),k)
            r.update(base_mm=vec(n["base_mm"],3,"cylinder base"),axis=axis(n["axis"]),radius_mm=scalar(n["radius_mm"],"radius",positive=True),height_mm=scalar(n["height_mm"],"height",positive=True))
        elif k=="revolve":
            obj(n,("id","kind","profile_rz","angle_deg"),k)
            # World Z axis; placement is an explicit separate rigid transform.
            r.update(profile_rz=profile(n["profile_rz"],meridian=True),angle_deg=angle(n["angle_deg"],full=True))
        elif k=="arbitrary_loft":
            # Recognized authored intent; no contract in this experiment is presumed to implement it.
            obj(n,("id","kind","sections"),k);sections=[];prior=None
            for sec in arr(n["sections"],2,32,"loft sections"):
                obj(sec,("z_mm","profile_xy"),"loft section")
                z=scalar(sec["z_mm"],"section z")
                need(prior is None or Decimal(z)>Decimal(prior),"loft section order")
                sections.append({"z_mm":z,"profile_xy":profile(sec["profile_xy"])});prior=z
            r["sections"]=sections
        elif k=="rigid_place":
            obj(n,("id","kind","shape","translation_mm","axis","angle_deg"),k)
            ref=ident(n["shape"],"placed shape")
            need(ref in nodes,"unknown, forward, or cyclic placement reference")
            # Rotation about world origin, then translation: no scale/reflection/shear.
            r.update(shape=ref,translation_mm=vec(n["translation_mm"],3,"translation"),axis=axis(n["axis"]),angle_deg=angle(n["angle_deg"]))
            deps=[ref]
        else:
            raise ValueError("unknown or nonanalytic node kind")
        nodes[i]=r;shapes.append(r);edges[i]=deps
    construction=[];last=-1;used=set()
    def mark(i):
        if i not in used:
            used.add(i)
            for dep in edges[i]:mark(dep)
    for op in arr(x["construction"],1,MAX_NODES,"construction"):
        obj(op,("role","shape"),"operation");role=op["role"];ref=op["shape"]
        need(type(role)is str and role in ROLES,"unknown Boolean role")
        phase=ROLES.index(role);need(type(ref)is str and ref in nodes,"missing referenced tool")
        need((not construction and phase==0) or (bool(construction) and phase>0 and phase>=last),"ordered roles violated")
        last=phase;construction.append({"role":role,"shape":ref});mark(ref)
    need(used==set(nodes),"unreferenced shape")
    return {"schema":SCHEMA,"units":"mm","angle_units":"deg","source":s,"shapes":shapes,"construction":construction}

def canonical(x):
    return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")

def identity(domain, x):
    return hashlib.sha256(domain.encode("ascii")+b"\0"+canonical(x)).hexdigest()

def recipe_id(x):
    return identity("negative-recipe.v1",normalize_recipe(x))

def requirements(r):
    caps={"ordered_analytic_solid"}
    for n in r["shapes"]:
        caps.add(n["kind"])
        profiles=[n["profile_rz"]] if n["kind"]=="revolve" else [s["profile_xy"] for s in n["sections"]] if n["kind"]=="arbitrary_loft" else []
        for p in profiles:caps.update(c["kind"] for c in p)
    for o in r["construction"]:
        if o["role"] in ("positive_union","late_positive_union"):caps.add("union")
        if o["role"] in ("exclusion_cut","final_exclusion_cut"):caps.add("cut")
    return caps

def normalize_contract(c):
    obj(c,("schema","backend","version","representation","capabilities"),"backend contract")
    need(c["schema"]==CAP_SCHEMA,"contract schema")
    ident(c["backend"],"backend");version(c["version"],"backend version")
    need(c["representation"] in ("native_brep","mesh_preview"),"representation")
    cap=c["capabilities"]
    need(type(cap)is dict and set(cap)==CAPS and all(v in ("supported","unsupported","unknown") for v in cap.values()),"explicit complete capability declaration required")
    # A mesh preview cannot be declared an exact native ordered solid.
    if c["representation"]=="mesh_preview":
        need(cap["ordered_analytic_solid"]!="supported","mesh/native contract mixing")
    return c

def normalize_runtime(r):
    obj(r,("schema","platform","runtime_version","dependency_pins","tolerance","policy_sha256"),"runtime")
    need(r["schema"]==RUNTIME_SCHEMA,"runtime schema")
    ident(r["platform"],"platform");version(r["runtime_version"],"runtime version")
    deps=r["dependency_pins"];need(type(deps)is dict and len(deps)<=64,"dependency pins")
    for k,v in deps.items():ident(k,"dependency");version(v,"dependency version")
    t=r["tolerance"];obj(t,("linear_mm","angular_deg"),"tolerance")
    return {**r,"tolerance":{"linear_mm":scalar(t["linear_mm"],"linear tolerance",positive=True),"angular_deg":scalar(t["angular_deg"],"angular tolerance",positive=True)},"policy_sha256":digest(r["policy_sha256"],"policy digest")}

def plan(recipe, contract, runtime):
    r=normalize_recipe(recipe);c=normalize_contract(contract);t=normalize_runtime(runtime)
    req=requirements(r)
    missing={k:c["capabilities"][k] for k in sorted(req) if c["capabilities"][k]!="supported"}
    if c["representation"]!="native_brep":missing["representation"]="native_brep required"
    rid=identity("negative-recipe.v1",r);cid=identity("backend-contract.v1",c);tid=identity("execution-context.v1",t)
    # Identity of intended execution, explicitly not a cache hit or output artifact.
    eid=identity("execution-intent.v1",{"recipe_id":rid,"contract_id":cid,"runtime_id":tid})
    return {"status":"DECLARED_FEASIBLE_UNEXECUTED" if not missing else "UNSUPPORTED_OR_UNKNOWN",
            "recipe_id":rid,"contract_id":cid,"runtime_id":tid,"execution_intent_id":eid,
            "required_capabilities":sorted(req),"missing":missing,
            "artifact":None,"fallback":False,"geometry_validated":False}

def parse_json(text):
    need(type(text)is str and len(text)<=1_000_000,"bounded JSON text required")
    def pairs(xs):
        out={}
        for k,v in xs:need(k not in out,"duplicate JSON key");out[k]=v
        return out
    def bad(x):raise ValueError("nonfinite JSON")
    return json.loads(text,object_pairs_hook=pairs,parse_constant=bad)
