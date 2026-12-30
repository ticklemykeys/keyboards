#!/usr/bin/env python3
"""Verify an existing prepared source archive by exact external pins; no native cache."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import native_verify as nv

ROLES=("left-stock.step","right-stock.step","left-well.step","right-well.step",
       "well-tool.step","rim-tool.step","lower-native-full.step","lower-native-clipped.step")
PRESETS={"split36":36,"original42":42,"extended54":54}

def strict_json(p):
    def pairs(entries):
        result={}
        for k,v in entries:
            if k in result:raise ValueError("duplicate JSON key")
            result[k]=v
        return result
    def bad(s):raise ValueError("nonfinite JSON token")
    return json.loads(p.read_text(),object_pairs_hook=pairs,parse_constant=bad)

def source_legacy_digest(root):
    h=hashlib.sha256()
    for p in sorted(root.rglob("*.py")):
        if p.is_symlink():raise ValueError("symlink in source")
        h.update(str(p.relative_to(root)).encode()+b"\0"+p.read_bytes()+b"\0")
    return h.hexdigest()

def verify_prepare(src,source_digest,commit,prepare,prepare_sha,preset):
    rows,actual=nv.source_inventory(src)
    if actual!=source_digest:raise ValueError("source archive mismatch")
    if prepare.is_symlink() or not prepare.is_dir():raise ValueError("prepare directory invalid")
    mf=prepare/"manifest.json";nv.bind(mf,prepare_sha);m=strict_json(mf)
    if (m.get("source_only") is not True or m.get("status")!="prepared" or
        m.get("source_commit")!=commit or m.get("source_digest")!=source_legacy_digest(src) or
        m.get("preset")!=preset or type(m.get("key_count")) is not int or
        m["key_count"]!=PRESETS[preset]):
        raise ValueError("prepare manifest source/model mismatch")
    found={}
    for row in m.get("generated_inputs",[]):
        name=row.get("path");h=row.get("sha256");size=row.get("bytes")
        if name not in ROLES or name in found or not isinstance(h,str) or not nv.HEX.fullmatch(h) or type(size)is not int or size<=0:
            raise ValueError("prepare role set, hash or size invalid")
        f=prepare/name;actual=nv.bind(f,h)
        if actual["bytes"]!=size:raise ValueError("prepare size mismatch")
        found[name]={"sha256":h,"bytes":size}
    if set(found)!=set(ROLES) or {p.name for p in prepare.iterdir()}!=set(ROLES)|{"manifest.json"}:
        raise ValueError("prepare roles missing or extra")
    nv.bind(mf,prepare_sha)
    return {"source_tree_sha256":source_digest,"historical_py_digest":m["source_digest"],
            "source_commit_claim":commit,"preset":preset,"key_count":m["key_count"],
            "prepare_manifest_sha256":prepare_sha,"inputs":found}

def main():
    if not __debug__:raise SystemExit("optimized Python refused")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-root",type=Path,required=True)
    p.add_argument("--source-digest",type=nv.sha_arg,required=True)
    p.add_argument("--source-commit",type=nv.git_arg,required=True)
    p.add_argument("--prepare",type=Path,required=True)
    p.add_argument("--prepare-sha256",type=nv.sha_arg,required=True)
    p.add_argument("--preset",choices=PRESETS,required=True)
    a=p.parse_args();t=time.perf_counter()
    try:
        r=verify_prepare(a.source_root,a.source_digest,a.source_commit,a.prepare,a.prepare_sha256,a.preset)
    except Exception as exc:
        print(json.dumps({"status":"HOLD","error":str(exc),"passed":False,"release_authorized":False}));return 2
    print(json.dumps({"status":"PREPARE_BYTES_VERIFIED","passed":True,**r,
                      "source_commit_authenticated":False,"native_geometry_verified":False,
                      "cache_reused":False,"release_authorized":False,
                      "seconds":time.perf_counter()-t},indent=2));return 0
if __name__=="__main__":raise SystemExit(main())
