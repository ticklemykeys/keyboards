"""Bounded independently acquired native contextual parity, no release integration.

Use a clean checkout containing the pinned public source files and prototype.
One child process per case, serial and stop-on-first-failure.
"""
import hashlib, json, os, statistics, subprocess, sys
from pathlib import Path
import cadquery as cq
from OCP.BRep import BRep_Tool
from validity_probe import original_valid, one_valid, timed_reference, timed_one
from test_probe import snapshot, thaw, compound, box

REPO=Path(__file__).resolve().parents[3]
JOINED=REPO/"cad/v22/dec26-joined-family-full-source-ci"
COMPACT=REPO/"cad/v22/dec26-compact-full-source-ci"
PINS={
    JOINED/"family_proof.py":"d16b295dcef627ef5dba3f082d9ba62e14f11c2e",
    COMPACT/"hardware/m4_roof_flat.py":"80dca94e68371b3f3f1f50dfc8775d5f917d4e68",
    JOINED/"lower_v9/seat_upper.py":"9905bb7ccf527f3a49b8f617766e242e0bacf38c",
    JOINED/"lower_v9/pin_tools.py":"35f1a713446e9b16a75bef5183c1a9dfb5e0b4f3",
    JOINED/"lower_v9/serial_ops.py":"a5fccfb5b9729f5ddbb10a993c03f3c467d5a4c4",
}
SERIAL_CASES=("located","different_occurrences","shared_split_face",
              "nested_shared_split","tangent","degenerate_sphere","open",
              "m4_roof","rounded_seat","lower_pin_annulus")

def require(ok,reason):
    if not ok:
        raise RuntimeError(reason)

def verify_pins():
    for path,expect in PINS.items():
        b=path.read_bytes()
        got=hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()
        require(got==expect,"source drift: "+str(path.relative_to(REPO)))

def fixture(name):
    a=box()
    if name=="located":
        b=a.moved(cq.Location((3,4,5),(0,0,1),17))
        require(not b.wrapped.Location().IsIdentity(),"missing actual placement")
        return b,1,True
    if name=="different_occurrences":
        b=a.moved(cq.Location((30,0,0)))
        require(a.wrapped.IsPartner(b.wrapped) and not a.wrapped.IsSame(b.wrapped),
                "lost shared TShape at distinct location")
        return compound(a,compound(b)),2,None
    if name in ("shared_split_face","nested_shared_split"):
        split=a.split(cq.Face.makePlane(30,30,(5,5,5),(1,0,0)))
        x,y=split.Solids()
        require(any(f.wrapped.IsSame(g.wrapped) for f in x.Faces() for g in y.Faces()),
                "no common actual face")
        return (split if name=="shared_split_face" else compound(compound(x),y)),2,None
    if name=="tangent":
        b=cq.Solid.makeCylinder(1,4,(11,5,0))
        return compound(a,b),2,None
    if name=="degenerate_sphere":
        # OCCT sphere has polar degenerate edges, potentially omitted by
        # CadQuery's convenience Edges accessor. Inspect raw topology.
        from OCP.TopExp import TopExp_Explorer
        from OCP.TopAbs import TopAbs_EDGE
        from OCP.TopoDS import TopoDS
        s=cq.Solid.makeSphere(5,angleDegrees1=-90,angleDegrees2=90)
        it=TopExp_Explorer(s.wrapped,TopAbs_EDGE)
        count=0
        while it.More():
            count+=bool(BRep_Tool.Degenerated_s(TopoDS.Edge_s(it.Current())))
            it.Next()
        require(count>0,"sphere did not contain native degenerate edges")
        return s,1,True
    if name=="open":
        return cq.Solid.makeSolid(cq.Shell.makeShell(a.Faces()[:-1])),1,False
    if name=="m4_roof":
        sys.path.insert(0,str(COMPACT/"hardware"))
        import m4_roof_flat
        require(Path(m4_roof_flat.__file__).resolve()==COMPACT/"hardware/m4_roof_flat.py","import drift")
        return m4_roof_flat.rear_tool(),1,True
    if name=="rounded_seat":
        sys.path.insert(0,str(JOINED/"lower_v9"))
        import seat_upper
        require(Path(seat_upper.__file__).resolve()==JOINED/"lower_v9/seat_upper.py","import drift")
        return seat_upper.build(),1,True
    if name=="lower_pin_annulus":
        sys.path.insert(0,str(JOINED/"lower_v9"))
        import pin_tools
        require(Path(pin_tools.__file__).resolve()==JOINED/"lower_v9/pin_tools.py","import drift")
        return pin_tools.build()["center_annulus"],1,True
    raise ValueError(name)

def execute(name):
    verify_pins()
    sys.path.insert(0,str(JOINED))
    import family_proof
    require(Path(family_proof.__file__).resolve()==JOINED/"family_proof.py","reference import drift")
    s,n,expected=fixture(name)
    blob=snapshot(s)
    a,b=thaw(blob),thaw(blob)
    require(not a.wrapped.IsPartner(b.wrapped),"root alias")
    before=snapshot(a)
    require(before==snapshot(b),"independently thawed representation mismatch")
    baseline=family_proof.valid(a,n)
    candidate=one_valid(b,n)
    require(baseline==candidate,"contextual validity mismatch")
    require(expected is None or baseline==expected,"fixture baseline unexpected")
    require(before==snapshot(a)==snapshot(b),"operand representation mutated")
    rows_a,rows_b=[],[]
    for i in range(7):
        for fn,rows in ((timed_reference,rows_a),(timed_one,rows_b))[::(1 if i%2==0 else -1)]:
            fresh=thaw(blob)
            before=snapshot(fresh)
            row=fn(fresh,n)
            require(row["valid"]==baseline,"timed arm mismatch")
            require(before==snapshot(fresh),"timed operand representation mutated")
            rows.append(row)
    def med(rows): return {k:statistics.median(x[k] for x in rows)
                           for k in rows[0] if k.endswith("_s")}
    print(json.dumps(dict(case=name,verdict=bool(baseline),faces=len(s.Faces()),
             requested_solids=n,source_ref="33750eab8f9f8cc8c12551d653d302fc6343481c",
             acquisition="independent native binary",pairs=7,
             reference=med(rows_a),candidate=med(rows_b)),allow_nan=False),flush=True)

def main():
    if len(sys.argv)==3 and sys.argv[1]=="--case":
        execute(sys.argv[2])
        return
    if len(sys.argv)!=1: raise SystemExit("usage: qualify_context.py [--case NAME]")
    for name in SERIAL_CASES:
        # Stay bounded per case. Any mismatch, timeout or crash stops the suite.
        try:
            result=subprocess.run([sys.executable,"-B",__file__,"--case",name],
              capture_output=True,text=True,timeout=25,env={**os.environ,
                "OMP_NUM_THREADS":"1","OPENBLAS_NUM_THREADS":"1","MKL_NUM_THREADS":"1"})
        except subprocess.TimeoutExpired:
            raise SystemExit("HOLD: case timed out: "+name)
        print(result.stdout,end="",flush=True)
        if result.returncode:
            print(result.stderr,file=sys.stderr,flush=True)
            raise SystemExit("HOLD: case failed: "+name)
    print("CONTEXT_DIAGNOSTICS_COMPLETE_ONLY",flush=True)
if __name__=="__main__":
    main()
