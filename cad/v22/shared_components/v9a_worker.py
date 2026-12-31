"""Private child-process V9a build. Invoke via v9a_adapter.py, never import into a variant process."""
import hashlib
import inspect
import json
import os
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
RAW_LOCK={
 "cad/v22/swarm-validation/raw_check.py":"931b985989381b57e732ea77d63ee644ba498735",
 "cad/v22/overnight-mesh-qa/audit_stl.py":"2f33c3ba774035b45761afb7b8de262d076a4323",
 "cad/v22/dec26-dfm-qa/requirements.txt":"25b191b5762085e402e9c9842cbe199b144e672e",
}
def sha256(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def require(ok, message):
    if not ok:
        raise RuntimeError(str(message))

def absent(path):
    # lexists also catches dangling symlinks.
    if os.path.lexists(path):
        raise FileExistsError(f"refusing existing output: {path.name}")

def preflight_output(raw, mode):
    if mode not in ("canonical", "joined_reference"):
        raise ValueError("unsupported isolated source selection")
    out=Path(os.path.abspath(raw))
    require(out.is_dir() and out.resolve(strict=True)==out,
            "worker output must be a real directory, not a symlink")
    require(Path.cwd().resolve(strict=True)==out and out.name==mode,
            "worker output must be its current fresh mode directory")
    for entry in out.iterdir():
        # Parent opens build.log before child. Its presence is not authority;
        # all other paths (including dangling symlinks) are disallowed.
        require(entry.name=="build.log" and entry.is_file() and not entry.is_symlink(),
                f"worker output directory is occupied or unsafe: {entry.name}")
    return out

def main():
    if sys.flags.optimize != 0:
        raise RuntimeError("V9a worker refuses optimized Python; use -I -B without -O")
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        raise RuntimeError("V9a worker requires isolated Python -I -B")
    if len(sys.argv)!=4:
        raise ValueError("worker requires root, output directory and mode")
    mode=sys.argv[3]
    out=preflight_output(sys.argv[2],mode)
    root=Path(sys.argv[1]).resolve(strict=True)
    sys.path.insert(0,str(HERE))
    from verify import load_manifest,verify,git_blob_sha1
    lock=load_manifest(HERE/"manifest.json")
    require(verify(root,lock)["passed"],"source identity mismatch")
    expected={}
    for c in lock["components"]:
        if not c["id"].startswith("mx_v9a.") or c["id"]=="mx_v9a.audit_raw_stl":continue
        path=c["canonical"] if mode=="canonical" else next(p for p in c["aliases"] if "dec26-joined-family" in p)
        expected[c["id"].split(".")[1]]=root/path
    dirs={p.parent for p in expected.values()}
    require(len(dirs)==1, 'expected one isolated source directory')
    src=dirs.pop()
    # No variant directory in this interpreter's path. Do not silently
    # replace stale names; fail closed if any module was preloaded.
    conflict=set(expected)&set(sys.modules)
    require(not conflict, f"unexpected preloaded sibling names: {sorted(conflict)}")
    sys.path.insert(0,str(src))
    import assemble_negative_v9 as v9a
    from importlib.metadata import version
    marker=inspect.signature(v9a.build).parameters["marker_diameter"].default
    require(marker==.05, "original marker default changed")
    shape=v9a.build()
    require(shape.isValid() and len(shape.Solids())==1 and shape.Volume()>0, "invalid native cutter")
    loaded={}
    for name,path in expected.items():
        if name=="audit_raw_stl" and name not in sys.modules:continue
        mod=sys.modules[name]
        actual=Path(mod.__file__).resolve(strict=True)
        require(actual==path, (name,actual,path))
        loaded[name]={"path":str(actual.relative_to(root)),"git_blob_sha1":git_blob_sha1(actual.read_bytes())}
    require(len(loaded)==9 and "seat_upper"in loaded,"unexpected loaded source set")
    require(loaded["seat_upper"]["git_blob_sha1"]=="9905bb7ccf527f3a49b8f617766e242e0bacf38c","lower seat source mismatch")
    for p,sha in RAW_LOCK.items():
        require(git_blob_sha1((root/p).read_bytes())==sha,p)
    bp=out/"V9a-ISOLATED-ENGINEERING-NOT-PRINT.brep";mesh=out/"V9a-ISOLATED-ENGINEERING-NOT-PRINT.stl"
    receipt=out/"receipt.json"
    for path in (bp,mesh,receipt):absent(path)
    require(shape.exportBrep(str(bp)), "native BREP export failed")
    absent(mesh)
    require(shape.exportStl(str(mesh),.025,.1,relative=False), "raw STL export failed")
    # Exact current main's independent smoke auditor.
    require("raw_check" not in sys.modules and "audit_stl" not in sys.modules,"unexpected preloaded raw checker")
    sys.path.insert(0,str(root/"cad/v22/swarm-validation"))
    from raw_check import audit
    require(Path(sys.modules["raw_check"].__file__).resolve()==root/"cad/v22/swarm-validation/raw_check.py","raw checker source mismatch")
    require(Path(sys.modules["audit_stl"].__file__).resolve()==root/"cad/v22/overnight-mesh-qa/audit_stl.py","raw checker dependency source mismatch")
    raw=audit(mesh,1);require(raw["passed"],raw)
    bb=shape.BoundingBox()
    r={"scope":"Isolated native V9a cutter smoke, not a variant body or print release","mode":mode,
       "reference_commit":lock["reference_commit"],"marker_diameter_mm":marker,"native_valid":True,"solid_count":1,
       "volume_mm3":shape.Volume(),"bounds_mm":[bb.xmin,bb.ymin,bb.zmin,bb.xmax,bb.ymax,bb.zmax],
       "brep_sha256":sha256(bp),"raw_mesh_sha256":sha256(mesh),"raw":raw,
       "raw_export":{"linear_mm":.025,"angular_rad":.1,"relative":False},
       "loaded":loaded,"requirements_blob":RAW_LOCK["cad/v22/dec26-dfm-qa/requirements.txt"],
       "runtime":{"python":sys.version.split()[0],**{x:version(x)for x in ("cadquery","cadquery-ocp","numpy","scipy")}}}
    with receipt.open("x",encoding="utf-8") as f:f.write(json.dumps(r,indent=2)+"\n")
    print(json.dumps({k:r[k]for k in ("mode","marker_diameter_mm","volume_mm3","brep_sha256","raw_mesh_sha256","raw")},indent=2),flush=True)
if __name__=="__main__":main()
