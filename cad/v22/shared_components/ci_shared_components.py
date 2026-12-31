"""Read-only opt-in component CI; no full-board geometry or generated assets."""
from __future__ import annotations
import argparse,hashlib,json,subprocess,sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
COUNTS={"original42":21,"wide36":18,"narrow36":18,"extended54":27}
HASH_KEYS=("lock_sha256","entry_git_blob","layout_source_blob","outer_source_blob")
MODES=(("legacy",False),("canonical",False),("legacy",True),("canonical",True))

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

def run(args,cwd,*,capture=False):
    return subprocess.run([sys.executable,*map(str,args)],cwd=cwd,
                          check=True,text=True,capture_output=capture)
def main():
    require(not sys.flags.optimize,"run without Python optimization")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True,type=Path)
    root=p.parse_args().root.resolve(strict=True)
    run(["-I","-B",HERE/"verify.py","--root",root],root)
    run(["-B","-m","unittest","-v","test_verify","test_v9a_adapter",
         "test_layout_adapter","test_outer_stock_adapter"],HERE)
    reports=[]
    for mode,outer in MODES:
        cmd=["-I","-B",HERE/"joined_layout_preflight.py","--root",root,"--mode",mode]
        if outer:cmd.append("--canonical-outer")
        r=run(cmd,root,capture=True)
        # Preserve diagnostic stderr in Actions logs without contaminating JSON.
        if r.stderr: print(r.stderr,file=sys.stderr,end="")
        reports.append(json.loads(r.stdout))
    presets=validate_reports(reports)
    print(json.dumps({"status":"PASS","scope":"source-only lock, adapter tests, joined layout/outer dry-run",
                      "modes":4,"presets":presets,**{k:reports[0][k] for k in HASH_KEYS}},indent=2))
if __name__=="__main__":main()
