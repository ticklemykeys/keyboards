"""Joined native preparation identity ONLY. Not a geometry or cache admission gate.

Trust boundary: expected recipe, actual runtime inventory, and SHA of the
original completed preparation receipt must be supplied independently by a
trusted caller. A candidate manifest digest alone never establishes provenance.
The source and artifact directories are fresh sealed snapshots, not arbitrary
working trees. No imported CAD, no file writes, no caching.
"""
from pathlib import Path, PurePosixPath
import hashlib,json,math,os,re,stat
ROLES={
 "stock.step":"joined-stock",
 "left-stock.step":"left-stock","center-stock.step":"center-stock","right-stock.step":"right-stock",
 "well-tool.step":"rounded-well-negative","rim-tool.step":"rim-negative",
 "left-well.step":"left-well-stock","right-well.step":"right-well-stock",
 "lower-native-full.step":"mx-v9a-full-negative","lower-native-clipped.step":"mx-v9a-clipped-negative",
}
PRESETS={"narrow36":(3,5,"narrow",5,0),"wide36":(3,5,"original",5,9.5),
         "extended54":(4,6,"rear_extension",None,0)}
PACKAGES={"cadquery":"2.7.0","cadquery-ocp":"7.8.1.1.post1","numpy":"2.3.5","scipy":"1.17.0","vtk":"9.3.1"}
# Actual stable local module closure in the earlier exact public source tree,
# including the distinction between root and lower_v9 seat_upper.py.
REQUIRED_SOURCE={
    "joined_full_ci.py","audit_raw_stl.py","cap_well_round.py","case_outer.py","family.py",
    "family_proof.py","family_rim.py","layout_exact.py","print_geometry.py","seam_native.py",
    "seat_upper.py","split_stock.py","thumb_cleanup.py",
    *("lower_v9/"+p+".py" for p in ("assemble_negative_v9","pin_tools","rail_web_v9","seat_upper",
         "serial_ops","socket_base","socket_junctions_v5","socket_profile","wire_exit"))
}
OPS={"sequence":["native stock","native seam partition","source well and rim tools","left well subtraction",
                 "right well subtraction","source V9a full","native V9a clip"],
     "boolean":"family_proof serial OCP native defaults; no tolerance override",
     "marker_diameter_mm":"0.05","clip_box_mm":["60","60","30.1"],
     "clip_origin_mm":["-30","-30","-20"],"representation":"native STEP export; not mesh or final exchange receipt"}
STAGES=["native 3-piece joined stock","left native rounded well","right native rounded well","new source-generated exact V9a lower cutter"]
RECIPE_SCHEMA="tmk.joined-prepared-recipe.v1"
MANIFEST_SCHEMA="tmk.joined-prepared-identity.v1"
def need(ok,msg):
    if not ok:raise ValueError(msg)
def fields(d,keys):
    need(type(d)is dict and set(d)==set(keys),"unexpected or missing fields")
def h(v,n=64):return type(v)is str and re.fullmatch("[0-9a-f]{"+str(n)+"}",v) is not None
def positive_int(v):return type(v)is int and v>0
def valid_json(x):
    if x is None or type(x) in (str,bool,int):return
    if type(x)is float:
        need(math.isfinite(x) and not (x==0 and math.copysign(1,x)<0),"nonfinite or negative zero JSON");return
    if type(x)is list:
        for v in x:valid_json(v)
    elif type(x)is dict:
        need(all(type(k)is str for k in x),"non-string field")
        for v in x.values():valid_json(v)
    else:raise ValueError("unsupported value")
def canon(x):
    valid_json(x);return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=False).encode()
def same(a,b):return canon(a)==canon(b)
def digest(x):return hashlib.sha256(canon(x)).hexdigest()
def strict_load(data):
    def pairs(rows):
        out={}
        for k,v in rows:
            need(k not in out,"duplicate JSON field");out[k]=v
        return out
    def bad(_):raise ValueError("nonfinite JSON")
    value=json.loads(data,object_pairs_hook=pairs,parse_constant=bad);valid_json(value);return value
def safe_rel(s):
    need(type(s)is str and s and "\\" not in s,"invalid relative path")
    p=PurePosixPath(s)
    need(not p.is_absolute() and ".." not in p.parts and str(p)==s and s!=".","invalid relative path")
    return p
def regular_bytes(path,*,limit=None):
    need(hasattr(os,"O_NOFOLLOW") and hasattr(os,"O_NONBLOCK"),"safe file open unavailable")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|getattr(os,"O_CLOEXEC",0))
    try:
        a=os.fstat(fd);need(stat.S_ISREG(a.st_mode),"not regular file")
        if limit is not None:need(a.st_size<=limit,"oversize metadata")
        chunks=[];hash_=hashlib.sha256();remaining=a.st_size
        while remaining:
            q=os.read(fd,min(1024*1024,remaining));need(bool(q),"file truncated")
            hash_.update(q);remaining-=len(q)
            if limit is not None:chunks.append(q)
        need(os.read(fd,1)==b"","file grew")
        b=os.fstat(fd)
        attrs=("st_dev","st_ino","st_mode","st_size","st_mtime_ns","st_ctime_ns")
        need(all(getattr(a,k)==getattr(b,k) for k in attrs),"file changed during read")
        return hash_.hexdigest(),a.st_size,b"".join(chunks) if limit is not None else None
    finally:os.close(fd)
def tree(root):
    root=Path(root)
    need(root.is_dir() and not root.is_symlink(),"invalid snapshot directory")
    root=root.resolve(strict=True);files=set();dirs=set()
    for d,dd,ff in os.walk(root,followlinks=False):
        for n in [*dd,*ff]:
            p=Path(d)/n;need(not p.is_symlink(),"symlink in snapshot")
            rel=p.relative_to(root).as_posix();safe_rel(rel)
            if p.is_dir():dirs.add(rel)
            else:need(p.is_file(),"nonregular snapshot member");files.add(rel)
    return root,files,dirs
def rows_index(rows,*,artifact=False):
    need(type(rows)is list and rows,"missing file rows");out={}
    for r in rows:
        fields(r,{"path","sha256","bytes","role","kind"} if artifact else {"path","sha256","bytes"})
        p=str(safe_rel(r["path"]));need(p not in out and h(r["sha256"]) and positive_int(r["bytes"]),"invalid file identity")
        if artifact:
            need(p in ROLES and r["role"]==ROLES[p] and r["kind"]=="native-step","unknown/mixed artifact role")
        out[p]=r
    need(list(out)==sorted(out),"file rows must be canonically path sorted")
    return out
def verify_tree(root,rows):
    root,files,dirs=tree(root)
    expected_dirs={str(p) for f in rows for p in PurePosixPath(f).parents if str(p)!="."}
    need(files==set(rows) and dirs==expected_dirs,"missing/extra snapshot members")
    for name,r in rows.items():
        sha,n,_=regular_bytes(root/name)
        need(sha==r["sha256"] and n==r["bytes"],"snapshot file identity mismatch: "+name)
    return root
def validate_recipe(r):
    fields(r,{"schema","source_commit","source_digest","source_files","variant","unit","family_spec","hardware","runtime","dependency_lock_sha256","operations"})
    need(r["schema"]==RECIPE_SCHEMA and h(r["source_commit"],40) and h(r["source_digest"]),"bad source recipe pins")
    need(r["variant"] in PRESETS and r["unit"]=="mm","unsupported joined variant/unit")
    need(same(r["hardware"],{"policy":"not-integrated","references":[]}),"hardware not admitted in joined prepared scope")
    need(same(r["operations"],OPS),"operation or tolerance policy mismatch")
    need(h(r["dependency_lock_sha256"]),"bad dependency lock identity")
    rt=r["runtime"];fields(rt,{"backend","python","platform","machine","packages","thread_policy","resolved_distributions","native_backend_binary_sha256"})
    need(rt["backend"]=="cadquery-ocp" and same(rt["packages"],PACKAGES)
         and all(type(rt[k])is str and rt[k] for k in ("python","platform","machine"))
         and same(rt["thread_policy"],{"OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1"}),"runtime source policy mismatch")
    distributions=rt["resolved_distributions"]
    need(type(distributions)is dict and all(type(k)is str and k and type(v)is str and v for k,v in distributions.items())
         and all(distributions.get(k)==v for k,v in PACKAGES.items())
         and h(rt["native_backend_binary_sha256"]),"missing independent runtime closure inventory")
    f=r["family_spec"];need(type(f)is dict,"missing family specification")
    required={"preset","layout_parameters","stock_parameters","key_count","keys_per_hand","assembly_mode","usb_port_intent","electronic_intent","pointing_module_intent"}
    need(required<=set(f),"incomplete family parameters")
    rows,columns,mode,removed,offset=PRESETS[r["variant"]]
    expected={"name":r["variant"],"rows":rows,"columns":columns,"stock_mode":mode,"removed_column":removed,"outward_offset_mm":float(offset)}
    need(same(f["preset"],expected) and type(f["keys_per_hand"])is int and f["keys_per_hand"]==rows*columns+3
         and type(f["key_count"])is int and f["key_count"]==2*f["keys_per_hand"] and f["assembly_mode"]=="joined","variant/layout mismatch")
    need(all(type(f[k])is dict and bool(f[k]) for k in ("layout_parameters","stock_parameters","pointing_module_intent"))
         and type(f["usb_port_intent"])is list and bool(f["usb_port_intent"])
         and type(f["electronic_intent"])is str,"missing explicit family/intent parameters")
    source=rows_index(r["source_files"]);need(REQUIRED_SOURCE<=set(source),"missing required authored source module")
    return source
def source_digest(root,source):
    # Matches current joined_full_ci.py's source_digest over *.py, but full
    # sealed closure membership and byte hashes are checked separately.
    hsh=hashlib.sha256()
    for p in sorted((x for x in source if x.endswith(".py")),key=PurePosixPath):
        sha,n,b=regular_bytes(root/p,limit=16*1024*1024)
        need(sha==source[p]["sha256"] and n==source[p]["bytes"],"source changed")
        hsh.update(p.encode()+b"\0"+b+b"\0")
    return hsh.hexdigest()
def manifest_keys(recipe,receipt_sha,artifacts):
    rk=digest(recipe)
    return rk,digest({"recipe_key":rk,"preparation_receipt_sha256":receipt_sha,"artifacts":artifacts})
def validate(manifest,*,expected_recipe,current_runtime,expected_receipt_sha256,source_root,artifact_root,dependency_lock,receipt_path):
    """Return exact identity only, trust supplied expected_* anchors."""
    source=validate_recipe(expected_recipe)
    need(same(current_runtime,expected_recipe["runtime"]),"runtime differs from expected recipe")
    fields(manifest,{"schema","status","recipe","recipe_key","artifact_set_key","preparation_receipt_sha256","artifacts"})
    need(manifest["schema"]==MANIFEST_SCHEMA and manifest["status"]=="prepared","HOLD or unrecognized manifest")
    need(same(manifest["recipe"],expected_recipe),"recipe mismatches independently expected identity")
    need(h(expected_receipt_sha256) and manifest["preparation_receipt_sha256"]==expected_receipt_sha256,"receipt anchor mismatch")
    rk,ak=manifest_keys(expected_recipe,expected_receipt_sha256,manifest["artifacts"])
    need(manifest["recipe_key"]==rk and manifest["artifact_set_key"]==ak,"artifact key mismatch")
    src=verify_tree(source_root,source)
    need(source_digest(src,source)==expected_recipe["source_digest"],"source digest algorithm mismatch")
    need(regular_bytes(dependency_lock)[0]==expected_recipe["dependency_lock_sha256"],"dependency lock changed")
    receipt_sha,_,raw=regular_bytes(receipt_path,limit=8*1024*1024)
    need(receipt_sha==expected_receipt_sha256,"original preparation receipt bytes changed")
    prep=strict_load(raw)
    need(type(prep)is dict and prep.get("source_only") is True and prep.get("status")=="prepared"
         and prep.get("source_commit")==expected_recipe["source_commit"] and prep.get("source_digest")==expected_recipe["source_digest"]
         and prep.get("variant")==expected_recipe["variant"] and same(prep.get("layout"),expected_recipe["family_spec"]),"unqualified/mismatched preparation receipt")
    stages=prep.get("stages");need(type(stages)is list and all(type(x)is dict for x in stages)
        and [x.get("stage") for x in stages]==STAGES and all(x.get("valid") is True for x in stages)
        and same(stages[-1].get("marker_diameter_mm"),.05),"incomplete/failed source preparation stage receipts")
    bare=rows_index(prep["generated_inputs"]);arts=rows_index(manifest["artifacts"],artifact=True)
    need(set(bare)==set(arts)==set(ROLES),"incomplete/extra prepared artifact roles")
    for p in bare:need(same(bare[p],{k:arts[p][k] for k in ("path","sha256","bytes")}),"artifact/receipt mismatch")
    verify_tree(artifact_root,arts)
    return {"status":"IDENTITY_ONLY_PASS","recipe_key":rk,"artifact_set_key":ak,"artifact_count":len(arts),
            "scope":"exact joined preparation bytes only; no CAD/material/exchange/release or cache admission"}
