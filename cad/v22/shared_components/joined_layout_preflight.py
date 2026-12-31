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
    finder=LockedSourceFinder(sources)
    sys.meta_path.insert(0,finder)
    entry=importlib.import_module("joined_full_ci")
    family=importlib.import_module("family")
    split=importlib.import_module("split_stock")
    well=importlib.import_module("cap_well_round")
    layout=sys.modules["layout_exact"]
    require(family.Layout is split.Layout is entry.Layout is layout.Layout,
            "layout class identity mismatch")
    require(family.exact42 is well.layout is layout.build and
            family.rotate is split.rotate is layout.rotate,"layout function identity mismatch")
    require(entry.build_layout is family.build_layout and
            entry.family_spec is family.family_spec,"preparation consumer identity mismatch")
    require(not any(str(root/JOINED)==v for v in sys.path),"variant path leaked")
    if args.mode=="canonical":
        require(layout.__name__.startswith("_tmk_shared_layout_exact_"),"canonical module not consumed")
    else:
        require(layout.__name__=="layout_exact","legacy fixture not consumed")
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
      "joined_source_loaded_without_variant_syspath":True,"presets":results},indent=2,allow_nan=False))

if __name__=="__main__":main()
