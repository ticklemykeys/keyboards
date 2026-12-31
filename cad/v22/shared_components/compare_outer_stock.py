"""Isolated source-native wrist-tool witness; no full case construction."""
from __future__ import annotations
import argparse,hashlib,importlib.util,io,json,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
def require(cond,msg):
    if not cond:raise RuntimeError(msg)

def load(path,sha,name,git_blob_sha1):
    data=path.read_bytes()
    require(git_blob_sha1(data)==sha,"source drift: "+str(path))
    require(name not in sys.modules,"reference module collision")
    spec=importlib.util.spec_from_file_location(name,path)
    mod=importlib.util.module_from_spec(spec)
    sys.modules[name]=mod
    try:exec(compile(data,str(path),"exec",dont_inherit=True,optimize=0),mod.__dict__)
    except BaseException:
        sys.modules.pop(name,None);raise
    return mod

def witness(mod):
    # Same source's isolated wrist recess tool, not any full case or cut.
    s=mod.wrist_tool(mod.Outer())
    require(s.isValid() and len(s.Solids())==1,"native wrist tool invalid")
    b=s.BoundingBox()
    raw=io.BytesIO()
    require(s.exportBrep(raw),"native BREP export failed")
    payload=raw.getvalue()
    require(bool(payload),"empty native BREP")
    return {"volume_mm3":s.Volume(),"bounds_mm":[b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax],
       "faces":len(s.Faces()),"edges":len(s.Edges()),"valid_single_solid":True,
       "outline":mod.outline(mod.Outer()),"brep_sha256":hashlib.sha256(payload).hexdigest()},payload

def main():
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            "run with python -I -B in a fresh process")
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,required=True)
    a=p.parse_args()
    root=a.root.resolve(strict=True)
    sys.path.insert(0,str(HERE))
    from verify import load_manifest,verify,git_blob_sha1
    from outer_stock_adapter import outer_module,COMPONENT
    lock_path=HERE/"manifest.json"
    lock=load_manifest(lock_path)
    require(verify(root,lock)["passed"],"source lock failed")
    row=next(r for r in lock["components"] if r["id"]==COMPONENT)
    before=sys.path[:];bare=sys.modules.get("case_outer")
    c=outer_module(root,lock_path)
    require(sys.path==before and sys.modules.get("case_outer") is bare,"adapter leaked legacy import")
    # Canonical is the original joined source. Compact alias is independent.
    alias=load(root/row["aliases"][0],row["git_blob_sha1"],"_tmk_original_compact_outer_witness",git_blob_sha1)
    from dataclasses import asdict
    require(asdict(c.Outer())==asdict(alias.Outer()),"source param parity failed")
    ca,cb=witness(c),witness(alias)
    require(ca[0]==cb[0] and ca[1]==cb[1],"local native BREP witness differs")
    print(json.dumps({"scope":"exact source primitive only; no full stock, case cuts, assembly, slicer, or manufacturing gate",
      "source_blob":row["git_blob_sha1"],"canonical_path":row["canonical"],"reference_alias":row["aliases"][0],
      "canonical_module":c.__name__,"reference_module":alias.__name__,
      "bare_import_and_sys_path_unchanged":True,"local_brep_byte_equal":True,
      "canonical":ca[0],"compact_reference":cb[0]},indent=2,allow_nan=False))
if __name__=="__main__":main()
