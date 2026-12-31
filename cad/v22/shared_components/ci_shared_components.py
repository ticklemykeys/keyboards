"""Read-only opt-in component CI; no full-board geometry or generated assets."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
COUNTS={"original42":21,"wide36":18,"narrow36":18,"extended54":27}
HASH_KEYS=("lock_sha256","entry_git_blob","layout_source_blob","outer_source_blob")
MODES=(("legacy",False),("canonical",False),("legacy",True),("canonical",True))
# Verified actual source-site v2 digests, identical for joined/split nominal frames.
DISPLAY_DIGESTS={
    "original42":"80ae8f60578838a4d60cdd56c865c6a71dced7da601dd3634753dad6b603f9e4",
    "wide36":"8d48eacedde1f227f1d5ce2030bfdc7fd77108140e264714da6b22202f086962",
    "narrow36":"0c33ac62454ce202d76a2d847fa1542f9899e06b87d0c6de8c2ee884deafec64",
    "extended54":"1e22c970754565870380e5b47e8aea6443758ce81ac5ffb0a87db8da4405c9bb",
}

def require(ok,msg):
    if not ok: raise RuntimeError(msg)

def validate_reports(reports):
    require(len(reports)==len(MODES),"missing mode comparison")
    baseline=reports[0]
    for (mode,outer),r in zip(MODES,reports):
        require(r["mode"]==mode and r["canonical_outer"] is outer,"incorrect comparison mode")
        require(r["all_consumer_bindings_same"] is True and
                r["outer_consumer_bindings_same"] is True and
                r["joined_source_loaded_without_variant_syspath"] is True,
                "missing import identity proof")
        require((r["module_identity"].startswith("_tmk_shared_layout_exact_")
                 if mode=="canonical" else r["module_identity"]=="layout_exact"),
                "incorrect layout module identity")
        require((r["outer_module_identity"].startswith("_tmk_shared_case_outer_")
                 if outer else r["outer_module_identity"]=="case_outer"),
                "incorrect outer module identity")
        require(all(r[k]==baseline[k] for k in HASH_KEYS),"source identity differs")
        require(set(r["presets"])==set(COUNTS),"missing or unexpected preset")
        for name,count in COUNTS.items():
            row=r["presets"][name]
            require(row["right_key_count"]==count and len(row["right_keys"])==count,
                    "wrong key count: "+name)
            require(len({(k["x"],k["y"]) for k in row["right_keys"]})==count,
                    "duplicate key centers: "+name)
            actual=hashlib.sha256(json.dumps(row["right_keys"],sort_keys=True,separators=(",",":"),
                                     allow_nan=False).encode()).hexdigest()
            require(row["layout_sha256"]==actual,"layout digest mismatch: "+name)
        require(r["presets"]==baseline["presets"],"joined source preparation parity differs")
    return {name:{k:baseline["presets"][name][k] for k in
                 ("right_key_count","layout_sha256","preparation_family_spec_sha256")}
            for name in COUNTS}

def run(args,cwd,*,capture=False,input_text=None):
    try:
        return subprocess.run([sys.executable,*map(str,args)],cwd=cwd,input=input_text,
                              check=True,text=True,capture_output=capture)
    except subprocess.CalledProcessError as exc:
        if capture:
            if exc.stdout:print(exc.stdout,file=sys.stderr,end="")
            if exc.stderr:print(exc.stderr,file=sys.stderr,end="")
        raise

def display_report(root,preparation):
    # Real source-derived export and independent stdin validation in separate
    # isolated processes. No candidate source paths or matrix/firmware data.
    from cad_display import PIN,FAMILY,LAYOUT,SCHEMA,FRAME,digest
    base=["-I","-B",HERE/"joined_layout_preflight.py","--root",root,
          "--mode","canonical","--canonical-outer"]
    outcomes={}
    first=None
    for preset,count in COUNTS.items():
        nominal=None
        for mode in ("joined","split"):
            args=[*base,"--display-export",preset,mode]
            d=json.loads(run(args,root,capture=True).stdout)
            require(d["schema"]==SCHEMA and d["cad_commit"]==PIN and
                    d["family_blob"]==FAMILY and d["layout_blob"]==LAYOUT==
                    preparation["layout_source_blob"],"display pin mismatch")
            require(d["preset"]==preset and d["assembly_mode"]==mode and
                    d["units"]=="mm/degrees" and d["qualification"]=="display-only-unverified" and
                    d["site_frame"]==FRAME and d["firmware_mapping"] is None,
                    "display scope mismatch")
            require(len(d["sites"])==2*count and
                    d["source_geometry_sha256"]==digest(d["sites"])==DISPLAY_DIGESTS[preset],
                    "display source geometry digest mismatch")
            if nominal is None:nominal=d["sites"]
            else:require(d["sites"]==nominal,"nominal mode sites differ")
            argv=[*base,"--display-validate",preset,mode]
            validated=json.loads(run(argv,root,capture=True,input_text=json.dumps(d)).stdout)
            require(validated=={"status":"display-only"},"display validation not confirmed")
            outcomes[f"{preset}/{mode}"]={"count":len(d["sites"]),
                "source_geometry_sha256":d["source_geometry_sha256"],
                "validation":validated["status"]}
            if first is None:first=(argv,d)
    # Deliberately invalid empty nonnull mapping. Nothing resembling a valid
    # association is built, even for this negative check.
    argv,d=first
    invalid={**d,"firmware_mapping":{}}
    bad=subprocess.run([sys.executable,*map(str,argv)],cwd=root,input=json.dumps(invalid),
                       text=True,capture_output=True)
    require(bad.returncode!=0 and "firmware mappings unsupported" in bad.stderr and not bad.stdout,
            "nonnull firmware mapping was not explicitly rejected")
    return {"source_pins":{"cad_commit":PIN,"family_blob":FAMILY,"layout_blob":LAYOUT},
            "exports":outcomes,"nonnull_empty_mapping_rejected":True}
def main():
    require(not sys.flags.optimize,"run without Python optimization")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True,type=Path)
    root=p.parse_args().root.resolve(strict=True)
    run(["-I","-B",HERE/"verify.py","--root",root],root)
    run(["-B","-m","unittest","-v","test_verify","test_v9a_adapter",
         "test_layout_adapter","test_outer_stock_adapter","test_cad_display"],HERE)
    reports=[]
    for mode,outer in MODES:
        cmd=["-I","-B",HERE/"joined_layout_preflight.py","--root",root,"--mode",mode]
        if outer:cmd.append("--canonical-outer")
        r=run(cmd,root,capture=True)
        # Preserve diagnostic stderr in Actions logs without contaminating JSON.
        if r.stderr: print(r.stderr,file=sys.stderr,end="")
        reports.append(json.loads(r.stdout))
    presets=validate_reports(reports)
    display=display_report(root,reports[0])
    print(json.dumps({"status":"PASS","scope":"source-only lock, adapter tests, joined layout/outer dry-run, display-only source sites",
                      "modes":4,"presets":presets,
                      "display":display,**{k:reports[0][k] for k in HASH_KEYS}},indent=2))
if __name__=="__main__":main()
