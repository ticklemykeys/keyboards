"""Read-only joined side pre-rim marker A/B; never a native build/release gate."""
import argparse, hashlib, importlib.metadata, json, math, platform, re, statistics, subprocess, sys, time
from pathlib import Path

LANE = "cad/v22/dec26-joined-family-full-source-ci"
MARKER_TOL = 1e-7
REMOVAL_MIN = 1e-6
RUNTIME_PINS = {"cadquery":"2.7.0", "cadquery-ocp":"7.8.1.1.post1",
                "numpy":"2.3.5", "scipy":"1.17.0", "vtk":"9.3.1"}
RESERVED_IMPORTS = {"cadquery", "OCP", "numpy", "scipy", "vtk", "vtkmodules"}

def runtime_snapshot():
    return {"platform":platform.system(), "machine":platform.machine(),
            "python":platform.python_version(),
            "packages":{name:importlib.metadata.version(name) for name in RUNTIME_PINS}}

def verify_runtime(runtime):
    need(runtime.get("platform")=="Linux" and runtime.get("machine")=="x86_64"
         and re.fullmatch(r"3\.12\.\d+",runtime.get("python",""))
         and runtime.get("packages")==RUNTIME_PINS,"runtime differs from pinned hosted lane")

def verify_invocation():
    need(not sys.flags.optimize and sys.dont_write_bytecode and sys.flags.isolated
         and sys.flags.no_user_site and sys.flags.ignore_environment,
         "use python -I -B, not -O")

def need(ok, message):
    if not ok:
        raise ValueError(message)

def number(v):
    return type(v) in (int, float) and math.isfinite(v)

def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def unique_pairs(pairs):
    out = {}
    for key, value in pairs:
        need(key not in out, "duplicate JSON key")
        out[key] = value
    return out

def read_json(path):
    def bad(_): raise ValueError("nonfinite JSON literal")
    return json.loads(path.read_text(), object_pairs_hook=unique_pairs, parse_constant=bad)

def checked_file(root, rel, digest):
    need(isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest), "invalid SHA256 pin")
    p = root / rel
    need(p.resolve() == root / rel and p.is_file(), "missing or linked input")
    need(sha(p) == digest, "input digest mismatch: " + rel)
    return p

def source_digest(lane):
    h = hashlib.sha256()
    for p in sorted(lane.rglob("*.py")):
        if "__pycache__" not in p.parts:
            need(not p.is_symlink(), "linked source input")
            h.update(str(p.relative_to(lane)).encode() + b"\0" + p.read_bytes() + b"\0")
    return h.hexdigest()

def git(source, *args):
    return subprocess.check_output(["git", "-C", str(source), *args], text=True).strip()

def verify_source(source, commit, expected_digest):
    need(type(commit) is str and re.fullmatch(r"[0-9a-f]{40}", commit), "full git revision required")
    need(git(source, "rev-parse", "HEAD") == commit, "source revision mismatch")
    # No dirty tracked source nor untracked Python modules in admitted lane.
    need(not git(source, "status", "--porcelain", "--untracked-files=all", "--", LANE), "dirty source lane")
    lane = source / LANE
    # Exact whole lane inventory, including ignored files. -B alone does not
    # prevent loading stale bytecode; reject any cached/compiled module or link.
    tree = {}
    for line in git(source, "ls-tree", "-r", commit, "--", LANE).splitlines():
        meta, rel = line.split("\t", 1)
        mode, kind, blob = meta.split()
        need(kind == "blob" and mode in ("100644", "100755"), "non-regular source entry")
        tree[rel] = blob
    files = {}
    for p in lane.rglob("*"):
        need(not p.is_symlink(), "linked lane entry")
        need(p.name != "__pycache__" and p.suffix.lower() not in (".pyc",".pyo",".so",".pyd",".dll",".dylib"),
             "cached or compiled lane module")
        if p.is_file():
            files[str(p.relative_to(source))] = p
        else:
            need(p.is_dir(), "non-regular lane entry")
    need(set(files) == set(tree), "source lane inventory mismatch")
    for rel,p in files.items():
        b = p.read_bytes()
        need(hashlib.sha1(b"blob " + str(len(b)).encode() + b"\0" + b).hexdigest() == tree[rel], "source blob mismatch")
        need(not (p.suffix==".py" and p.stem in RESERVED_IMPORTS), "lane shadows pinned runtime module")
    need(source_digest(lane) == expected_digest, "source digest mismatch")
    return lane

def admit_rows(proof, side, count):
    rows = proof.get("rows", [])[:count]
    need(len(rows) == count, "missing prior source rows")
    for i, row in enumerate(rows, 1):
        need(row.get("stage") == "native key cut" and row.get("hand") == side
             and type(row.get("key")) is int and row["key"] == i
             and row.get("valid") is True and type(row.get("solids")) is int
             and row["solids"] == 1, "invalid prior source row")
        before, after, expected, removed = (row.get(k) for k in (
            "marker_before_mm3", "marker_after_mm3", "marker_expected_mm3", "removed_mm3"))
        need(all(number(v) for v in (before, after, expected, removed)), "invalid prior scalar")
        need(expected > MARKER_TOL and before > 0 and after > 0
             and removed > REMOVAL_MIN and abs(before-after) < MARKER_TOL
             and abs(after-expected) < MARKER_TOL, "prior marker/loss gate")
    return rows

def classify(value, expected):
    return number(value) and number(expected) and expected > MARKER_TOL and value > 0 and abs(value-expected) < MARKER_TOL

def global_status(proof):
    gate = proof.get("delivered_STEP_material_equivalence")
    if isinstance(gate, dict):
        if gate.get("passed") is False:
            return "GLOBAL_HOLD_OR_UNFINISHED_EXCHANGE", gate
        if gate.get("passed") is True:
            return "GLOBAL_EXCHANGE_REPORTED_PASS_NOT_REQUALIFIED", gate
    return "GLOBAL_UNVERIFIED", None

def check_milestone(m, pins, rows, total_rows):
    n, side = pins["count"], pins["side"]
    need(m.get("schema")=="tmk.cad.prefix-ab.v1"
         and m.get("status") in ("BASELINE_PREFIX_ONLY","EXACT_PREFIX_MATCH_ONLY")
         and m.get("source_commit")==pins["source_commit"] and m.get("source_digest")==pins["source_digest"]
         and m.get("variant")==pins["variant"] and m.get("part")==side
         and type(m.get("keys")) is int and m["keys"]==n
         and m.get("step_sha256")==pins["files"][f"{side}/checkpoint-{n:02}.step"]
         and m.get("rows")==rows, "hosted milestone mismatch")
    ph=m.get("proof_sha256_at_checkpoint")
    need(isinstance(ph,str) and re.fullmatch(r"[0-9a-f]{64}",ph),"missing milestone proof hash")
    # If the current proof was frozen exactly at this milestone, require point-in-time proof identity.
    # A later pinned proof may have more rows; exact row prefix and trusted milestone still required.
    if total_rows==n:
        need(ph==pins["files"][f"{side}/proof.json"],"point-in-time proof mismatch")

def admit(source, root, pins):
    need(set(pins) == {"source_commit", "source_digest", "variant", "side", "count", "files"}, "unexpected pin fields")
    commit, digest, variant, side, n = (pins[k] for k in ("source_commit", "source_digest", "variant", "side", "count"))
    need(side in ("left", "right"), "joined side only")
    need(type(n) is int and n > 0 and n % 3 == 0 and n <= 27, "pre-rim checkpoint number")
    need(variant in ("narrow36", "wide36", "extended54"), "unsupported source lane preset")
    need(n <= (27 if variant == "extended54" else 18), "count exceeds preset")
    rels = ["prepare/manifest.json", f"{side}/proof.json", f"{side}/checkpoint-{n:02}.step"]
    milestone_rel = f"milestone-{n:02}.json"
    if milestone_rel in pins["files"]:
        rels.append(milestone_rel)
    need(set(pins["files"]) == set(rels), "pin only exact same-run manifest, proof, checkpoint, optional hosted milestone")
    path = [checked_file(root, rel, pins["files"][rel]) for rel in rels]
    m, p = read_json(path[0]), read_json(path[1])
    for q in (m, p):
        need(q.get("source_commit") == commit and q.get("source_digest") == digest
             and q.get("variant") == variant and q.get("source_only") is True, "source/run mismatch")
    need(m.get("status") == "prepared" and p.get("part") == side, "wrong preparation or part")
    rows = admit_rows(p, side, n)
    if len(path)==4:
        check_milestone(read_json(path[3]), pins, rows, len(p["rows"]))
    lane = verify_source(source, commit, digest)
    return lane, m, p, path[2], rows

def checked_leaf_mass(root, *, kind, children, is_valid, is_null, same, mass):
    """Pure traversal policy: only a genuinely empty root compound or unique positive solids."""
    need(not is_null(root) and is_valid(root), "invalid whole common")
    seen, volumes = [], []
    def walk(s, is_root=False):
        need(not is_null(s), "null common leaf")
        k = kind(s)
        if k in ("compound", "compsolid"):
            parts = list(children(s))
            if not parts:
                need(is_root and k == "compound", "nested/invalid empty common")
                return
            for part in parts:
                walk(part)
        else:
            need(k == "solid" and is_valid(s), "non-solid or invalid common leaf")
            need(not any(same(s, prior) for prior in seen), "duplicate common solid")
            v = mass(s)
            need(number(v) and v > 0, "nonfinite/nonpositive common solid mass")
            seen.append(s); volumes.append(v)
    walk(root, True)
    total = math.fsum(volumes)
    need(number(total) and (total > 0 if volumes else total == 0), "invalid common aggregate")
    return total, len(volumes)

def native_result_mass(root):
    """Additional independently timed native topology and positive per-leaf mass check."""
    import cadquery as cq
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopoDS import TopoDS_Iterator
    from OCP.TopAbs import TopAbs_COMPOUND, TopAbs_COMPSOLID, TopAbs_SOLID
    kinds = {TopAbs_COMPOUND:"compound", TopAbs_COMPSOLID:"compsolid", TopAbs_SOLID:"solid"}
    def children(s):
        it=TopoDS_Iterator(s)
        while it.More():
            yield it.Value()
            it.Next()
    return checked_leaf_mass(root,
        kind=lambda s:kinds.get(s.ShapeType(),"other"), children=children,
        is_valid=lambda s:BRepCheck_Analyzer(s,True).IsValid(),
        is_null=lambda s:s.IsNull(), same=lambda a,b:a.IsSame(b),
        mass=lambda s:cq.Shape.cast(s).Volume())

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--pins", type=Path, required=True, help="externally trusted same-run three-file SHA256 manifest")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--warm-repeats", type=int, default=3)
    arg = ap.parse_args()
    verify_invocation()
    runtime=runtime_snapshot();verify_runtime(runtime)
    need(1 <= arg.warm_repeats <= 5, "bounded repeat count")
    source, root, out = arg.source.resolve(), arg.root.resolve(), arg.out.absolute()
    need(not out.exists(), "fresh receipt required")
    pins = read_json(arg.pins)
    pin_digest = sha(arg.pins)
    lane, m, proof, checkpoint, rows = admit(source, root, pins)
    n, side = pins["count"], pins["side"]
    state, historic_gate = global_status(proof)
    r = {"scope": "read-only pre-rim own-marker diagnostic, no full-model equivalence or release",
         "pins_sha256": pin_digest, "source_commit": pins["source_commit"], "source_digest": pins["source_digest"],
         "variant": pins["variant"], "side": side, "count": n, "checkpoint_sha256": sha(checkpoint),
         "prior_marker_rows": rows, "global_state": state, "prior_global_exchange": historic_gate,
         "marker_threshold_mm3": MARKER_TOL, "runtime":runtime, "status": "HOLD", "rows": [], "controls": [],
         "limitations": ["First arm on same freshly parsed shape, not independent process-cold arms; subsequent warm order alternates.",
                          "Exact original serial Common arguments; binding lacks native report warning API; IsDone/validity checks are additional.",
                          "No proof of same-run provenance beyond externally trusted manifest/proof/checkpoint pins; never a production/release gate."]}
    # Exclusive creation; no clobber of a prior receipt.
    with out.open("x") as f: json.dump(r, f, indent=2, allow_nan=False)
    def save(): out.write_text(json.dumps(r, indent=2, allow_nan=False))
    try:
        t = time.perf_counter()
        # Load pinned CAD dependencies before adding trusted source lookup.
        # -I excludes working directory, script dir, PYTHONPATH and user site.
        import cadquery as cq
        import OCP
        import numpy, scipy, vtk
        need(all(getattr(sys.modules[name],"__file__",None) and not Path(sys.modules[name].__file__).resolve().is_relative_to(source)
                 for name in RESERVED_IMPORTS if name in sys.modules),"runtime imported from source tree")
        stems={p.stem for p in lane.rglob("*.py") if p.stem!="__init__"}
        need(not stems.intersection(sys.modules),"existing module shadows lane source")
        sys.path.insert(0, str(lane))
        import joined_full_ci as j
        need(Path(j.__file__).resolve()==lane/"joined_full_ci.py","wrong lane entry import")
        # Imported local named source modules must be exact files in this lane.
        for name in stems.intersection(sys.modules):
            module=sys.modules[name]
            need(getattr(module,"__file__",None) and Path(module.__file__).resolve().is_relative_to(lane),
                 "lane module shadowed after import")
        from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
        from OCP.TopTools import TopTools_ListOfShape
        r.update(startup_s=time.perf_counter()-t, cadquery=cq.__version__, ocp=getattr(OCP, "__version__", "unknown"))
        need(j.source_digest() == pins["source_digest"], "runtime source mismatch")
        family = j.PRESETS[pins["variant"]]
        need(json.loads(json.dumps(j.family_spec(family))) == m["layout"], "source/prepared layout mismatch")
        key = j.build_layout(family)[n-1]
        marker = j.marker(key, side)
        t = time.perf_counter()
        body = j.load(checkpoint)
        r["load_and_original_valid_s"] = time.perf_counter()-t
        need(j.valid(body) and j.valid(marker), "native input validity")
        expected = marker.Volume()
        need(classify(expected, rows[-1]["marker_expected_mm3"]), "source marker expected mismatch")
        r.update(source_key=key, expected_marker_mm3=expected)
        save()

        def common(a, b, row):
            aa, bb = TopTools_ListOfShape(), TopTools_ListOfShape()
            aa.Append(a.wrapped); bb.Append(b.wrapped)
            alg = BRepAlgoAPI_Common()
            alg.SetArguments(aa); alg.SetTools(bb); alg.SetRunParallel(False)
            t = time.perf_counter(); alg.Build(); row["common_s"] = time.perf_counter()-t
            need(alg.IsDone(), "common not done")
            raw = alg.Shape()
            need(not raw.IsNull(), "null common")
            q = cq.Shape.cast(raw)
            t = time.perf_counter(); v = j.vol(q); row["volume_s"] = time.perf_counter()-t
            t = time.perf_counter()
            leaf_mass, nsolids = native_result_mass(raw)
            need(number(v) and (v > 0 if nsolids else v == 0)
                 and abs(v-leaf_mass) < MARKER_TOL, "original aggregate disagrees with checked leaf mass")
            row.update(result_validation_s=time.perf_counter()-t, result_solids=nsolids,
                       checked_leaf_mass_mm3=leaf_mass)
            return v

        def arm(a, b, name, phase, want):
            row = {"arm": name, "phase": phase}
            r["rows"].append(row); save()
            if name == "legacy":
                t = time.perf_counter(); A = a.BoundingBox(); row["body_bbox_s"] = time.perf_counter()-t
                t = time.perf_counter(); B = b.BoundingBox(); row["marker_bbox_s"] = time.perf_counter()-t
                disjoint = (A.xmax < B.xmin or A.xmin > B.xmax or A.ymax < B.ymin or A.ymin > B.ymax or A.zmax < B.zmin or A.zmin > B.zmax)
                row["bbox_disjoint"] = disjoint
                v = 0. if disjoint else common(a, b, row)
            else:
                v = common(a, b, row)
            row.update(volume_mm3=v, required_positive_pass=classify(v, want),
                       equivalent_path_s=sum(row.get(k, 0.) for k in ("body_bbox_s", "marker_bbox_s", "common_s", "volume_s")))
            save()
            return v

        def pair(a, b, label, want, first):
            order = ("legacy", "direct") if first == "legacy" else ("direct", "legacy")
            v = {name: arm(a,b,name,label,want) for name in order}
            need(abs(v["legacy"]-v["direct"]) < MARKER_TOL and classify(v["legacy"],want)==classify(v["direct"],want), "A/B discrepancy")
            return classify(v["direct"],want)

        first = "legacy" if (n//3)%2 else "direct"
        need(pair(body, marker, "first", expected, first), "marker not present")
        for i in range(arg.warm_repeats):
            order = first if i%2 else ("direct" if first=="legacy" else "legacy")
            need(pair(body, marker, f"warm{i+1}", expected, order), "marker not present")
        # Exact original wrapper independently, not included in timed arms.
        t = time.perf_counter(); original = j.overlap(body, marker)
        r["original_wrapper_check"] = {"wall_s": time.perf_counter()-t, "volume_mm3": original}
        need(classify(original, expected) and all(abs(q["volume_mm3"]-original) < MARKER_TOL for q in r["rows"]), "original overlap parity")
        b = cq.Solid.makeBox(2,2,2)
        d = cq.Solid.makeCylinder(.025,.25,cq.Vector(5,5,.5))
        need(j.valid(b) and j.valid(d) and not pair(b,d,"synthetic_disjoint",d.Volume(),"legacy"), "disjoint required-positive accepted")
        r["controls"].append("disjoint refusal")
        need(not j.valid(cq.Compound.makeCompound([b,b.translate((5,0,0))])), "disconnected input accepted")
        r["controls"].append("disconnected input refused before Boolean")
        need(not any(classify(v,expected) for v in (0.,float("nan"),float("inf"),True)), "invalid scalar accepted")
        r["controls"].append("zero/nonfinite/bool refusal")
        r["median_warm_s"] = {name:{k:statistics.median(q.get(k,0.) for q in r["rows"] if q["arm"]==name and q["phase"].startswith("warm"))
            for k in ("body_bbox_s","marker_bbox_s","common_s","volume_s","equivalent_path_s","result_validation_s")} for name in ("legacy","direct")}
        need(sha(arg.pins)==pin_digest, "pin file changed")
        admit(source, root, pins)
        r["status"]="READ_ONLY_MARKER_AB_PASS"
    except BaseException as e:
        r["error"]=str(e); raise
    finally:
        save()

if __name__ == "__main__":
    main()
