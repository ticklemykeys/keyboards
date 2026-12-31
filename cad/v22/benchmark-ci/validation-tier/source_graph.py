"""Conservative planning graph for the reviewed public native CAD source tree.

This is not a receipt producer, cache admission, CAD run, or release gate.
The output is intentionally incomplete: an independent caller must first
attest product scope, dependency completeness and every actual gate context.
"""
import argparse
import json
import re
import subprocess
from pathlib import Path

REV = "de4b448d85098906a2c27c49f44d09f434846ec9"
TREE = "3df70fdc3e019a9434e9203801f1ca2da3528350"
CAD = "cad/v22/"
JOINED = CAD + "dec26-joined-family-full-source-ci/"
COMPACT = CAD + "dec26-compact-full-source-ci/"
V9A = CAD + "dec25-swarm/case-full-42/lower-v9a/"
DFM = CAD + "dec26-dfm-qa/"
REQ = DFM + "requirements.txt"
WORKFLOWS = ".github/workflows/"
RAW = CAD + "swarm-validation/raw_check.py"
RAW_TOPOLOGY = CAD + "overnight-mesh-qa/audit_stl.py"
NEGATIVE_NAMES = {
    "assemble_negative_v9.py","pin_tools.py","rail_web_v9.py",
    "seat_upper.py","serial_ops.py","socket_base.py","socket_junctions_v5.py",
    "socket_profile.py","wire_exit.py",
}
PREP_STEPS = {
    "stock", "left-stock", "center-stock", "right-stock", "well-tool",
    "rim-tool", "left-well", "right-well", "lower-native-full",
    "lower-native-clipped",
}
COMPACT_STEPS = {
    "shared-route","shared-route-guard","center-hardware-shared-route",
    "battery-without-original-insert-local","battery-m4-exact-cone-local",
    "battery-m4-roof-flat-world","reset-unblended",
    "original-front-insert-benchmark","power-v2-native-local",
    "power-tool-positioned","measured-pack-clearance-world",
}

def need(ok, message):
    if not ok:
        raise ValueError(message)

def inventory(data):
    """Parse complete git ls-tree -r -z output; reject ambiguous paths/modes."""
    need(type(data) is bytes and data.endswith(b"\0"), "incomplete tree inventory")
    files = {}
    for row in data[:-1].split(b"\0"):
        header, sep, name = row.partition(b"\t")
        need(bool(sep), "invalid tree inventory row")
        mode, kind, oid = header.decode("ascii").split(" ")
        path = name.decode("utf-8")
        need(re.fullmatch(r"[A-Za-z0-9._/-]+", path) and
             not any(x in ("", ".", "..") for x in path.split("/")),
             "ambiguous path")
        need(mode in ("100644","100755") and kind == "blob" and
             re.fullmatch(r"[0-9a-f]{40}", oid) and path not in files,
             "nonregular, malformed or duplicate tree row")
        files[path] = oid
    return files

def read_git(repo):
    def git(*args):
        return subprocess.run(["git","--no-replace-objects","-C",str(repo),*args],
                              check=True, capture_output=True, timeout=15).stdout
    need(git("rev-parse",REV+"^{commit}").decode().strip()==REV, "source commit mismatch")
    need(git("rev-parse",REV+"^{tree}").decode().strip()==TREE, "source tree mismatch")
    return inventory(git("ls-tree","-r","-z",TREE))

def build_graph(files):
    """Map exact paths; caller owns source tree provenance and completeness."""
    paths=set(files)
    def py(root,count):
        result={p for p in paths if p.startswith(root) and p.endswith(".py")}
        need(len(result)==count, "source closure changed: "+root)
        return result
    joined=py(JOINED,22)
    compact=py(COMPACT,34)
    dfm=py(DFM,3)
    v9a=py(V9A,10)
    # These are currently separate source copies. Any change to a same-role
    # negative invalidates all lanes rather than assuming their parity.
    common={r+f for r in (JOINED+"lower_v9/",COMPACT+"lower_v9/",V9A)
            for f in NEGATIVE_NAMES}
    need(common<=paths, "missing logical negative alias")
    nodes=[]
    def node(i, deps, sources, gates, roles):
        need(set(sources)<=paths, "missing exact path: "+i)
        nodes.append({"id":i,"depends_on":deps,"source_paths":sorted(set(sources)),
                      "required_gates":sorted(gates),"artifact_roles":sorted(roles)})
    for variant, root, source, lane in [
        ("narrow36",JOINED,joined,"joined"),("wide36",JOINED,joined,"joined"),
        ("extended54",JOINED,joined,"joined"),("compact289",COMPACT,compact,"compact")]:
        prep=variant+".prepare"
        steps=set(PREP_STEPS)
        gates=["native-stock","native-well","lower-v9a","generated-input-hashes"]
        roles={"prepare-manifest"}
        if lane=="compact":
            steps |= COMPACT_STEPS
            gates+=["route-hardware-guards"]
            roles |= {"route-proof","hardware-proof"}
        node(prep,[],source|common|{REQ,WORKFLOWS+lane+"-prepare-migration.yml"},
             gates, roles|{"step-"+s for s in steps})
        driver=root+lane+"_full_ci.py"
        for hand in ("left","center","right"):
            part=variant+"."+hand
            node(part,[prep],{driver,root+"audit_raw_stl.py","tests/test_joined_step_exchange.py"},
                 ["native-feature-guards","delivered-step-signed","raw-topology"],
                 ["native-step","raw-stl","proof"])
            node(part+".dfm",[part],dfm|{REQ,RAW,RAW_TOPOLOGY,WORKFLOWS+"dfm-core-migration.yml"},
                 ["raster-support-screen"], ["dfm-report"])
    node("v9a.smoke",[],v9a|common|{RAW,RAW_TOPOLOGY,REQ,WORKFLOWS+"v9a-migration.yml"},
         ["native-single-solid","raw-topology"],["smoke-stl","smoke-report"])
    return {"schema":"cad-tier-graph.v1","complete":False,
            "nodes":nodes,"non_geometry_paths":[]}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo",required=True,type=Path)
    args=ap.parse_args()
    print(json.dumps(build_graph(read_git(args.repo)),indent=2))

if __name__=="__main__":
    main()

