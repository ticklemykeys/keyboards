"""Run one pinned V9a native cutter in its own Python process; no global variant import changes."""
from __future__ import annotations
import argparse,json,os,subprocess,sys
from pathlib import Path
from verify import load_manifest,verify
HERE=Path(__file__).resolve().parent

def build(root: Path, out: Path, *, compare_joined: bool=False):
    root=root.resolve(strict=True)
    lock=load_manifest(HERE/"manifest.json")
    if not verify(root,lock)["passed"]:
        raise ValueError("component source lock mismatch; build refused")
    # Require a unique scratch destination, never overwrite.
    out=Path(os.path.abspath(out))
    if out.resolve()!=out or out.is_symlink():
        raise ValueError('scratch output must not be a symlink path')
    out.mkdir(parents=True,exist_ok=False)
    results={}
    for mode in ("canonical","joined_reference") if compare_joined else ("canonical",):
        d=out/mode;d.mkdir()
        env=os.environ.copy()
        env.pop("PYTHONPATH",None)
        env["OMP_NUM_THREADS"]="1";env["OPENBLAS_NUM_THREADS"]="1"
        # Child is isolated from the parent's import cache and current dir.
        log=d/"build.log"
        with log.open("w") as f:
            subprocess.run([sys.executable,"-I","-B",str(HERE/"v9a_worker.py"),str(root),str(d),mode],
                           cwd=d,env=env,stdout=f,stderr=subprocess.STDOUT,check=True)
        results[mode]=json.loads((d/"receipt.json").read_text())
    proof={"scope":"Isolated canonical V9a cutter; no variant board integration or release","results":results}
    if compare_joined:
        a,b=results["canonical"],results["joined_reference"]
        keys=["marker_diameter_mm","volume_mm3","solid_count","bounds_mm","brep_sha256","raw_mesh_sha256"]
        proof["exact_equality"]={k:a[k]==b[k]for k in keys}
        proof["passed"]=all(proof["exact_equality"].values())
    else:proof["passed"]=True
    (out/"comparison.json").write_text(json.dumps(proof,indent=2)+"\n")
    if not proof["passed"]:raise ValueError("canonical / joined reference byte or scalar mismatch; hold")
    return proof

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=HERE.parents[2])
    p.add_argument("--out",type=Path,required=True,help="new scratch directory, not a product release")
    p.add_argument("--compare-joined",action="store_true",help="diagnostic comparison against one verified joined-local copy")
    a=p.parse_args(argv)
    try:
        proof=build(a.root,a.out,compare_joined=a.compare_joined)
    except (ValueError,OSError,subprocess.CalledProcessError)as e:
        print(f"HOLD: {e}",file=sys.stderr);return 1
    print("PASS isolated V9a smoke; ",proof.get("exact_equality","canonical only"))
    return 0
if __name__=="__main__":sys.exit(main())
