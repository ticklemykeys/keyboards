"""Build LOCAL advisory/all-rerun inputs from the reviewed public source snapshot.

No CAD, external trust, real geometry/runtime contexts, reuse, or release.
Place next to the reviewed source_graph.py and tier_policy.py.
"""
import argparse, hashlib, json, re
from pathlib import Path
import source_graph
import tier_policy

CONTEXT_FIELDS=tier_policy.CONTEXT_KEYS
UNKNOWN_FIELDS=CONTEXT_FIELDS-{"source_closure_sha256"}

def need(ok,msg):
    if not ok:raise ValueError(msg)

def hash_json(domain,value):
    b=json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
    return hashlib.sha256(domain.encode("ascii")+b"\0"+b).hexdigest()

def build_inputs(tier,files,graph):
    need(tier in ("edit","pr"),"local advisory has no release mode")
    need(graph.get("complete") is False,"local graph must remain incomplete")
    nodes,_=tier_policy.graph_index(graph)
    closure={}
    def paths(n):
        if n not in closure:
            ps=set(nodes[n]["source_paths"])
            for d in nodes[n]["depends_on"]:ps.update(paths(d))
            closure[n]=ps
        return closure[n]
    contexts={}
    for n in sorted(nodes):
        members=[]
        for p in sorted(paths(n)):
            oid=files.get(p)
            need(type(oid)is str and re.fullmatch(r"[a-f0-9]{40}",oid),"missing or invalid public tree blob: "+p)
            members.append({"path":p,"git_blob":oid})
        # This is only the known public source inventory, not an attested complete closure.
        ctx={"source_closure_sha256":hash_json("local-advisory-public-source-inventory.v1",members)}
        # Context schema demands SHA256 strings. These explicit domain-separated
        # sentinel IDs are NOT real geometry/backend/runtime/tolerance/dependency evidence.
        # Empty index + incomplete graph make every PR item a rerun and no reuse possible.
        for field in sorted(UNKNOWN_FIELDS):
            ctx[field]=hash_json("SYNTHETIC-UNVERIFIED-LOCAL-ADVISORY-v1",{"node":n,"field":field})
        contexts[n]=ctx
    # No complete diff is claimed: the graph's pinned reviewed public snapshot
    # may be available in a checkout at a different HEAD. Schedule all known nodes.
    changes={"schema":"cad-tier-changes.v1","complete":False,"base_revision":source_graph.REV,
             "head_revision":source_graph.REV,"paths":[]}
    return {"graph.json":graph,"changes.json":changes,
            "contexts.json":{"schema":"cad-tier-contexts.v1","contexts":contexts},
            "receipt-index.json":{"schema":"cad-tier-index.v1","receipts":[]}}

def write_inputs(out,tier,files,graph):
    data=build_inputs(tier,files,graph)
    # Compute actual planner actions before creating any files.
    result=tier_policy.plan(tier,data["graph.json"],data["changes.json"],data["contexts.json"],
                            out.resolve(),[],index_valid=False)
    action={"edit":"RUN_ADVISORY_EDIT_CHECK","pr":"RUN_EXISTING_FULL_COMPONENT_CHECK"}[tier]
    need(result["release_authorized"] is False and len(result["items"])==len(graph["nodes"])
         and all(x["action"]==action and "receipt" not in x for x in result["items"]),"unexpected local planner result")
    out.mkdir(parents=True,exist_ok=False)
    def write(name,value):
        with (out/name).open("x") as f:json.dump(value,f,indent=2,allow_nan=False);f.write("\n")
    for name,value in data.items():write(name,value)
    # Byte pins identify these local inputs only. They are not an externally
    # trusted index, and the synthetic context fields cannot qualify receipts.
    pins={"schema":"cad-tier-pins.v1","files":{name:tier_policy.sha_file(out/name) for name in data}}
    write("LOCAL-PINS.json",pins)
    meta={"schema":"cad-local-advisory.v1","tier":tier,"scope":"LOCAL_ADVISORY_OR_ALL_RERUN_ONLY",
          "public_snapshot_revision":source_graph.REV,"public_snapshot_tree":source_graph.TREE,
          "graph_complete":False,"changes_complete":False,"qualified_receipts":0,
          "source_context":"known public source path/Git blob inventory only, not complete closure attestation",
          "synthetic_unverified_context_fields":sorted(UNKNOWN_FIELDS),
          "external_trust":False,"release_authorized":False,
          "note":"LOCAL-PINS are same-run byte identities, not externally trusted proof. No geometry/runtime/backend/tolerance/dependency evidence."}
    write("LOCAL-ONLY.json",meta)
    result.update(local_advisory_only=True,context_provenance="SYNTHETIC_UNVERIFIED_EXCEPT_PUBLIC_INVENTORY",
                  input_pins_sha256=tier_policy.sha_file(out/"LOCAL-PINS.json"))
    write("plan.json",result)
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo",type=Path,required=True,help="checkout containing reviewed public commit; no network fetch")
    p.add_argument("--tier",choices=("edit","pr"),default="edit")
    p.add_argument("--out",type=Path,required=True,help="fresh local output directory")
    a=p.parse_args()
    files=source_graph.read_git(a.repo.resolve())
    g=source_graph.build_graph(files)
    result=write_inputs(a.out,a.tier,files,g)
    print(json.dumps({"scope":"LOCAL_ADVISORY_ONLY","tier":a.tier,
                      "planned_items":len(result["items"]),"release_authorized":False}))

if __name__=="__main__":main()
