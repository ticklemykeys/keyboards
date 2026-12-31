"""Private no-Boolean representative comparison of actual locked source aliases.
No display, firmware/matrix export, variant source modifications or CAD output.
"""
import argparse,dataclasses,hashlib,importlib.util,json
from pathlib import Path
import os,sys
from layout_adapter import layout_module
from verify import load_manifest,verify,git_blob_sha1
HERE=Path(__file__).resolve().parent
def require(ok,message):
    if not ok:
        raise RuntimeError(message)
def require_unoptimized():
    require(sys.flags.optimize==0,"comparison requires unoptimized Python")
def validate_receipt(path):
    path=path.absolute()
    parent=path.parent
    require(parent.is_dir() and parent.resolve(strict=True)==parent,
            "receipt parent must be a real canonical directory (no symlink or traversal)")
    require(not os.path.lexists(path),"receipt already exists (including symlink)")
    return path
def write_receipt(path,report):
    path=validate_receipt(path)
    with path.open("x",encoding="utf-8") as f:
        f.write(json.dumps(report,indent=2)+"\n")

def digest(o):
    return hashlib.sha256(json.dumps(o,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
def load_exact_private(path,name,sha):
    data=path.read_bytes();require(git_blob_sha1(data)==sha,"source SHA mismatch: "+str(path))
    spec=importlib.util.spec_from_file_location(name,path)
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m
    try:
        exec(compile(data,str(path),"exec",dont_inherit=True,optimize=0),m.__dict__)
    except BaseException:
        sys.modules.pop(name,None)
        raise
    return m
def main():
    require_unoptimized()
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,required=True);p.add_argument("--receipt",type=Path,required=True);a=p.parse_args()
    root=a.root.resolve(); receipt=validate_receipt(a.receipt)
    lock=load_manifest(HERE/"manifest.json");require(verify(root,lock)["passed"],"source lock failed")
    c=next(c for c in lock["components"] if c["id"]=="joined_common.layout_exact")
    before=sys.path[:];old=sys.modules.get("layout_exact")
    canon=layout_module(root)
    require(sys.path==before and sys.modules.get("layout_exact") is old,"canonical import changed legacy path or binding")
    joined=load_exact_private(root/c["canonical"],"_tmk_test_original_joined_layout_alias",c["git_blob_sha1"])
    compact=load_exact_private(root/c["aliases"][0],"_tmk_test_original_compact_layout_alias",c["git_blob_sha1"])
    report={"scope":"Pure layout import parity; no CAD Boolean, board/layout source change, firmware/display/matrix mapping, or manufacturing promotion.",
            "reference_commit":lock["reference_commit"],"canonical_path":c["canonical"],"alias":c["aliases"][0],"git_blob_sha1":c["git_blob_sha1"],"qualified_module":canon.__name__,
            "canonical_defaults":dataclasses.asdict(canon.Layout()),"pure_cases":[],"family_fixture":[]}
    for name,params in [("source_defaults",{}),("nonproduction_parameter_fixture",{"pitch":18.5,"shoulder_gap":142,"cluster_yaw":8})]:
        expected=joined.build(joined.Layout(**params))
        actual=canon.build(canon.Layout(**params))
        other=compact.build(compact.Layout(**params))
        require(actual==expected==other and len(actual)==21,"layout parity failed: "+name)
        require(canon.rotate(-11,22,6)==joined.rotate(-11,22,6)==compact.rotate(-11,22,6),"rotation parity failed: "+name)
        report["pure_cases"].append({"name":name,"parameters":params,"exact_output_equal":True,"right_source_key_count":len(actual),"source_output_sha256":digest(actual)})
    # One actual existing family consumer; private fixture binds the two imported
    # pure functions in memory, no edits or stock/seam calls. CAD is imported
    # by the old family itself but this only invokes its pure layout function.
    jroot=(root/c["canonical"]).parent
    sys.path.insert(0,str(jroot))
    try:
        import family
        require(Path(family.__file__).resolve()==jroot/"family.py","family imported from wrong path")
        require(git_blob_sha1(Path(family.__file__).read_bytes())==next(x["git_blob_sha1"]for x in lock["components"]if x["id"]=="joined_common.family"),"family SHA mismatch")
        orig={name:family.build_layout(name)for name in family.PRESETS}
        original_binding=(family.exact42,family.rotate)
        try:
            family.exact42,family.rotate=canon.build,canon.rotate
            for name in family.PRESETS:
                rows=family.build_layout(name)
                require(rows==orig[name],"family layout parity failed: "+name)
                report["family_fixture"].append({"preset":name,"right_key_count":len(rows),"exact_equal":True,"output_sha256":digest(rows)})
        finally:
            family.exact42,family.rotate=original_binding
    finally:
        sys.path[:]=before
    require(sys.path==before,"comparison path restoration failed")
    report["pass"]=True
    write_receipt(receipt,report)
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
