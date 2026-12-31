"""Read-only opt-in local hardware reference lock; never imports CAD."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
from types import MappingProxyType
from verify import load_manifest,verify,git_blob_sha1,_relative_path

HERE=Path(__file__).resolve().parent
SCHEMA="tmk.shared_fastener_reference_lock.v1"
BASE="cad/v22/shared_components/fastener_reference"
MANIFEST=BASE+"/source-pins.json"
ORIGIN="WaylonWalker/zmk-config-42block"
COMMIT="bf9752d5bef156a7949d22b23ef2f683c586fcc8"
NATIVE=MappingProxyType({
    "hardware_reference.m4_shcs_nominal":("m4_shcs.py","cad/v22/dec26-common-native-m4/m4_shcs.py"),
    "hardware_reference.m4_insert_measured6":("measured_insert.py","cad/v22/dec26-measured-insert6-source/measured_insert.py"),
})
# Immutable reviewed anchors from the historical source commit; manifest is a
# record to compare, never an authority to repin these exact references.
NATIVE_PINS=MappingProxyType({
    "hardware_reference.m4_shcs_nominal":("6777af71b201bb5cd06940ceadcb9aa15f3998e5","f9872425abcc471cc0c3d725b8db6b0d08c573987420533ea7a4aa166b0e937b",3485),
    "hardware_reference.m4_insert_measured6":("637c3713045a30214b8f29fd644415756e21512d","8cbf6c21ba57b76fe33a63f900638ff0304621b751513a1b2347dca32093279b",3129),
})
LEGACY="hardware_reference.m4_insert_legacy4"
ROLES=[
    {"id":"hardware_reference.m4_shcs_nominal","kind":"native_nominal_reference","nominal_diameter_mm":4.0,"nominal_axial_mm":8.0,"source_file":"m4_shcs.py"},
    {"id":"hardware_reference.m4_insert_measured6","kind":"native_measured_sample_reference","measured_od_mm":6.01,"measured_axial_mm":6.0,"source_file":"measured_insert.py"},
    {"id":LEGACY,"kind":"historical_metadata_only","nominal_od_mm":6.3,"nominal_axial_mm":4.0,"native_source_admitted":False},
]

def _duplicates_refused(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError(f"duplicate reference manifest key: {k}")
        d[k]=v
    return d

def _source_file(root,raw):
    p=root/_relative_path(raw)
    if p.resolve(strict=True)!=p or not p.is_file() or any(x.is_symlink() for x in (p,*p.parents)):
        raise ValueError(f"symlink or nonregular reference path: {raw}")
    return p

def _validate_reference_lock(m:dict):
    if m.get("schema")!=SCHEMA or m.get("repo")!=ORIGIN or m.get("commit")!=COMMIT:
        raise ValueError("invalid historical reference lock anchor")
    if m.get("roles")!=ROLES:
        raise ValueError("fastener role distinction mismatch")
    rows=m.get("files")
    if not isinstance(rows,list) or len(rows)!=len(NATIVE):raise ValueError("wrong native reference set")
    seen=set()
    for r in rows:
        ident=r.get("component_id")
        if ident in seen or ident not in NATIVE:raise ValueError("invalid/duplicate native component reference")
        seen.add(ident);name,path=NATIVE[ident]
        if r.get("local_name")!=name or r.get("upstream_path")!=path or r.get("canonical")!=BASE+"/"+name or "aliases" in r:
            raise ValueError("unexpected canonical-only reference source/path")
        if type(r.get("bytes"))is not int or (r.get("git_blob_sha1"),r.get("sha256"),r.get("bytes"))!=NATIVE_PINS[ident]:
            raise ValueError(f"immutable historical reference pin mismatch: {ident}")
    return m

def load_reference_lock(root:Path):
    root=root.resolve(strict=True)
    m=json.loads(_source_file(root,MANIFEST).read_text(encoding="utf-8"),object_pairs_hook=_duplicates_refused)
    return _validate_reference_lock(m)

def verify_references(root:Path,manifest:dict):
    # Also validate direct callers' in-memory manifests. File checks below use
    # trusted anchors, not merely the supplied manifest's expected values.
    _validate_reference_lock(manifest)
    root=root.resolve(strict=True);rows=[]
    for r in manifest["files"]:
        raw=r["canonical"];ident=r["component_id"];g,h,n=NATIVE_PINS[ident]
        row={"id":ident,"path":raw,"expected_git_blob":g,"expected_sha256":h,"expected_bytes":n}
        try:
            b=_source_file(root,raw).read_bytes()
            row.update(actual_git_blob=git_blob_sha1(b),actual_sha256=hashlib.sha256(b).hexdigest(),actual_bytes=len(b))
            row["pass"]=all(row["actual_"+k]==row["expected_"+k]for k in ("git_blob","sha256","bytes"))
        except (OSError,ValueError) as e:
            row.update(error=str(e),pass_=False)
            row["pass"]=row.pop("pass_")
        rows.append(row)
    return {"schema":SCHEMA,"origin_repository":manifest["repo"],"origin_commit":manifest["commit"],
            "native_reference_count":len(rows),"metadata_only_reference":LEGACY,
            "passed":all(x["pass"]for x in rows),"files":rows}

def verify_opt_in(root:Path):
    root=root.resolve(strict=True)
    ordinary=load_manifest(root/"cad/v22/shared_components/manifest.json")
    alias_report=verify(root,ordinary)
    reference=load_reference_lock(root)
    refs=verify_references(root,reference)
    return {"scope":"source-only existing alias lock and opt-in local reference lock; no native invocation",
            "passed":alias_report["passed"] and refs["passed"],"alias_lock":alias_report,"reference_lock":refs}

def resolve_reference(root:Path,component_id:str):
    # Never map a metadata-only role to a different source. Require both locks.
    if component_id==LEGACY:
        raise ValueError("legacy4 historical metadata only; no native source admitted")
    if component_id not in NATIVE:
        raise ValueError("unknown native fastener reference")
    result=verify_opt_in(root)
    if not result["passed"]:raise ValueError("source lock mismatch; reference resolution refused")
    row=next(r for r in result["reference_lock"]["files"] if r["id"]==component_id)
    return root.resolve(strict=True)/_relative_path(row["path"])

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,default=HERE.parents[2])
    p.add_argument("--resolve",metavar="REFERENCE_ID",help="resolve a verified native reference source path, not native CAD")
    p.add_argument("--json",action="store_true")
    args=p.parse_args(argv)
    try:
        if args.resolve:
            print(resolve_reference(args.root,args.resolve));return 0
        report=verify_opt_in(args.root)
        if args.json:print(json.dumps(report,indent=2))
        else:print(f"{'PASS' if report['passed'] else 'FAIL'}: existing alias lock plus {report['reference_lock']['native_reference_count']} native reference sources; legacy4 metadata only")
        return 0 if report["passed"] else 1
    except (OSError,ValueError,KeyError,TypeError)as exc:
        print(f"ERROR {exc}",file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
