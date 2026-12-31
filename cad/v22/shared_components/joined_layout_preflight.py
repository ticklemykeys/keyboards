"""Opt-in, isolated joined preparation layout dry-run. No native geometry output."""
from __future__ import annotations
import argparse
import hashlib
import importlib
import importlib.abc
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
JOINED=Path("cad/v22/dec26-joined-family-full-source-ci")
ENTRY_SHA="da43d8bf5927a5b51d7256e7519ea61e6d7904e8"
NAMES=("layout_exact","family","family_proof","family_rim","case_outer",
       "cap_well_round","seam_native","split_stock","thumb_cleanup","joined_full_ci")

def require(ok,message):
    if not ok: raise RuntimeError(message)

def require_clean_runtime():
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            "run in a fresh process using python -I -B")
    require(not any(n in sys.modules for n in NAMES),"legacy joined namespace already loaded")

class LockedSourceFinder(importlib.abc.MetaPathFinder,importlib.abc.Loader):
    """Only the explicit joined closure; executes verified source, never pyc."""
    def __init__(self,sources):
        self.sources=sources
    def find_spec(self,fullname,path=None,target=None):
        if fullname in self.sources:
            p,_=self.sources[fullname]
            return importlib.util.spec_from_file_location(fullname,p,loader=self)
    def create_module(self,spec):return None
    def exec_module(self,module):
        path,data=self.sources[module.__name__]
        exec(compile(data,str(path),"exec",dont_inherit=True,optimize=0),module.__dict__)

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),
                                    allow_nan=False).encode()).hexdigest()

def main():
    require_clean_runtime()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",required=True,type=Path)
    p.add_argument("--mode",choices=("canonical","legacy"),default="canonical")
    p.add_argument("--canonical-outer",action="store_true",
                   help="also use the canonical outer stock module in this isolated dry-run")
    display=p.add_mutually_exclusive_group()
    display.add_argument("--display-export",nargs=2,metavar=("PRESET","MODE"))
    display.add_argument("--display-validate",nargs=2,metavar=("PRESET","MODE"))
    args=p.parse_args()
    root=args.root.resolve(strict=True)
    # Only this trusted adapter directory becomes importable. No variant root
    # or lower-V9a root is put on sys.path, where bare siblings could collide.
    sys.path.insert(0,str(HERE))
    from verify import load_manifest,verify,git_blob_sha1
    from layout_adapter import layout_module
    lock_path=HERE/"manifest.json"
    lock=load_manifest(lock_path)
    require(verify(root,lock)["passed"],"source lock failed")
    rows={r["id"]:r for r in lock["components"]}
    sources={}
    for n in NAMES:
        rel=JOINED/(n+".py")
        if n=="joined_full_ci": expected=ENTRY_SHA
        else:
            row=rows["joined_common."+n]
            require(str(rel)==row["canonical"],"joined canonical path changed: "+n)
            expected=row["git_blob_sha1"]
        path=root/rel
        require(path.resolve(strict=True)==path,"noncanonical joined source: "+n)
        data=path.read_bytes()
        require(git_blob_sha1(data)==expected,"joined source drift: "+n)
        sources[n]=(path,data)
    require(not any(n in sys.modules for n in NAMES),"legacy namespace already loaded")
    if args.mode=="canonical":
        canonical=layout_module(root,lock_path)
        # Deliberate isolated-process bridge for historical bare sibling
        # imports. No production alias changes or library-process injection.
        sys.modules["layout_exact"]=canonical
        del sources["layout_exact"]
    if args.canonical_outer:
        from outer_stock_adapter import outer_module
        outer=outer_module(root,lock_path)
        require("case_outer" not in sys.modules,"unexpected legacy outer import")
        sys.modules["case_outer"]=outer
        del sources["case_outer"]
    finder=LockedSourceFinder(sources)
    sys.meta_path.insert(0,finder)
    entry=importlib.import_module("joined_full_ci")
    family=importlib.import_module("family")
    split=importlib.import_module("split_stock")
    well=importlib.import_module("cap_well_round")
    layout=sys.modules["layout_exact"]
    seam=importlib.import_module("seam_native")
    outer=sys.modules["case_outer"]
    require(family.Layout is split.Layout is entry.Layout is layout.Layout,
            "layout class identity mismatch")
    require(family.exact42 is well.layout is layout.build and
            family.rotate is split.rotate is layout.rotate,"layout function identity mismatch")
    require(entry.build_layout is family.build_layout and
            entry.family_spec is family.family_spec,"preparation consumer identity mismatch")
    # Actual unchanged current source bindings. family_spec calls
    # stock_parameters, which uses Outer defaults, and stock_outline;
    # other identities prove binding, not execution of geometry.
    require(family.Outer is split.Outer is entry.Outer is outer.Outer,
            "outer stock class identity mismatch")
    require(family.outer_build is seam.stock is outer.build and
            family.stock_outline is outer.outline and entry.build_stock is family.build_stock,
            "outer stock function identity mismatch")
    require(split.check is outer.check and split.wrist_tool is outer.wrist_tool and
            split.outer_perimeter is outer.outer_perimeter and split.uniq is outer.uniq,
            "split stock helper identity mismatch")
    require(type(family.family_spec.__defaults__[2]) is outer.Outer and
            type(family.stock_parameters.__defaults__[2]) is outer.Outer,
            "outer stock default parameter identity mismatch")
    if args.canonical_outer:
        require(outer.__name__.startswith("_tmk_shared_case_outer_"),"canonical outer module not consumed")
    else:
        require(outer.__name__=="case_outer","legacy outer fixture not consumed")
    require(not any(str(root/JOINED)==v for v in sys.path),"variant path leaked")
    if args.mode=="canonical":
        require(layout.__name__.startswith("_tmk_shared_layout_exact_"),"canonical module not consumed")
    else:
        require(layout.__name__=="layout_exact","legacy fixture not consumed")
    if args.display_export or args.display_validate:
        from cad_display import (PIN,FAMILY,LAYOUT,check_scope,export_display,
                                 validate_display,decode_json)
        require(lock["reference_commit"]==PIN and
                rows["joined_common.family"]["git_blob_sha1"]==FAMILY and
                rows["joined_common.layout_exact"]["git_blob_sha1"]==LAYOUT,
                "display source pins do not match reviewed lock")
        preset,mode=args.display_export or args.display_validate
        check_scope(preset,mode)
        # Actual locked family function. No caller-supplied locations, mapping,
        # paths, embedded source, matrix, or physical fit claims.
        locations=family.locations(preset)
        require(entry.locations is family.locations,"display source callable mismatch")
        if args.display_export:
            result=export_display(preset,mode,locations)
            require(validate_display(result,preset,mode,locations)=="display-only",
                    "export self-validation failed")
        else:
            result={"status":validate_display(decode_json(sys.stdin.read()),preset,mode,locations)}
        print(json.dumps(result,indent=2,allow_nan=False))
        return
    results={}
    for name,f in entry.PRESETS.items():
        # Same two pure calls used by actual main()/prepare(). original42 is
        # a family fixture too, notwithstanding entry CLI's narrower choices.
        keys=entry.build_layout(f)
        spec=entry.family_spec(f)
        require(len(keys)==f.rows*f.columns+3,"unexpected layout count")
        require(spec["keys_per_hand"]==len(keys),"prep layout mismatch")
        results[name]={"right_key_count":len(keys),"layout_sha256":digest(keys),
                       "preparation_family_spec_sha256":digest(spec),
                       "right_keys":keys}
    print(json.dumps({"mode":args.mode,"scope":"actual joined entry layout dry-run; no CAD generation; no firmware or display mapping",
      "lock_sha256":hashlib.sha256(lock_path.read_bytes()).hexdigest(),
      "entry_git_blob":ENTRY_SHA,"layout_source_blob":rows["joined_common.layout_exact"]["git_blob_sha1"],
      "module_identity":layout.__name__,"all_consumer_bindings_same":True,
      "canonical_outer":args.canonical_outer,"outer_module_identity":outer.__name__,
      "outer_source_blob":rows["joined_common.case_outer"]["git_blob_sha1"],
      "outer_consumer_bindings_same":True,
      "joined_source_loaded_without_variant_syspath":True,"presets":results},indent=2,allow_nan=False))

if __name__=="__main__":main()
