#!/usr/bin/env python3
"""Generic diagnostic only. Three small synthetic equal-mass box pairs.
No CAD input files, STEP operations, mesh, production equivalence or repair.
Expected environment: CadQuery 2.7.0, OCP 7.8.1.1.
Run under an external timeout in its own process."""
import io
import json
import math
import sys

TOL = 1e-7
POINTS = [(1,1,1),(9,1,1),(11,1,1),(101,1,1)]
CASES = [
    dict(name="identical", dx=0, cuts=[0,0], common=320,
         b_states=["IN","IN","OUT","OUT"]),
    dict(name="partial_overlap", dx=2, cuts=[64,64], common=256,
         b_states=["OUT","IN","IN","OUT"]),
    dict(name="disjoint_equal_mass", dx=100, cuts=[320,320], common=0,
         b_states=["OUT","OUT","OUT","IN"]),
]
A_STATES = ["IN","IN","OUT","OUT"]
FLAGS = dict(run_parallel=False, non_destructive=True, fuzzy_mm=TOL,
             glue="off", use_obb=False, check_inverted=True, fill_history=True)

def require(condition, msg):
    if not condition:
        raise RuntimeError(msg)

def near(a,b):
    return math.isfinite(a) and math.isfinite(b) and abs(a-b)<=TOL

def check_vector(a,b):
    return len(a)==len(b) and all(near(x,y) for x,y in zip(a,b))

def enum_name(t):
    return str(t).split(".")[-1]

def determinant(m):
    return m[0][0]*(m[1][1]*m[2][2]-m[1][2]*m[2][1])-m[0][1]*(m[1][0]*m[2][2]-m[1][2]*m[2][0])+m[0][2]*(m[1][0]*m[2][1]-m[1][1]*m[2][0])

def diagnostic_report(obj):
    """Bound any collected kernel output; no external writes."""
    record=dict(errors=bool(obj.HasErrors()),warnings=bool(obj.HasWarnings()))
    if record["errors"] or record["warnings"]:
        for key in ("Errors","Warnings"):
            buf=io.BytesIO()
            getattr(obj,"Dump"+key)(buf)
            record[key.lower()+"_summary"]=buf.getvalue()[:4000].decode("utf-8","replace")
    return record

def valid_solid_leaves(shape):
    """Accept only nonnull valid whole result with unique solid terminal leaves.

    Recursive compounds are allowed, but a non-solid terminal (including an
    outlying face/edge/vertex) is HOLD even when another leaf is a valid solid.
    Only a directly empty compound is the empty-result representation.
    Count uniqueness by OCCT IsSame (TShape + world location, orientation
    ignored), so a duplicate instance with reversed orientation cannot evade
    the check. No topology modification.
    """
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.TopAbs import TopAbs_ShapeEnum
    from OCP.TopoDS import TopoDS_Iterator
    require(not shape.IsNull(),"null whole result")
    require(BRepCheck_Analyzer(shape,True,False,True).IsValid(),"whole result invalid")
    leaves=[]
    def visit(s,root=False):
        require(not s.IsNull(),"null leaf")
        kind=s.ShapeType()
        if kind==TopAbs_ShapeEnum.TopAbs_COMPOUND:
            it=TopoDS_Iterator(s,True,True)
            if not it.More():
                require(root,"nested empty compound")
                return
            while it.More():
                visit(it.Value())
                it.Next()
        elif kind==TopAbs_ShapeEnum.TopAbs_SOLID:
            require(BRepCheck_Analyzer(s,True,False,True).IsValid(),"invalid solid leaf")
            require(not any(s.IsSame(x) for x in leaves),"duplicate solid leaf")
            leaves.append(s)
        else:
            raise RuntimeError("non-solid leaf: "+enum_name(kind))
    visit(shape,True)
    return leaves

def run_controls(report):
    # Pool must be initialized first; no other CAD computations in process.
    import cadquery as cq
    import OCP
    from OCP.OSD import OSD_ThreadPool,OSD_Parallel
    from OCP.BOPAlgo import BOPAlgo_ArgumentAnalyzer,BOPAlgo_BOP,BOPAlgo_Operation,BOPAlgo_GlueEnum
    from OCP.BRepCheck import BRepCheck_Analyzer
    from OCP.BRepClass3d import BRepClass3d_SolidClassifier
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    from OCP.BRepBndLib import BRepBndLib
    from OCP.Bnd import Bnd_Box
    from OCP.gp import gp_Pnt
    report["versions"]={"cadquery":cq.__version__,"OCP":OCP.__version__}
    require(report["versions"]=={"cadquery":"2.7.0","OCP":"7.8.1.1"},"unqualified version")
    require(OSD_Parallel.ToUseOcctThreads_s(),"expected OCCT thread backend")
    pool=OSD_ThreadPool.DefaultPool_s(1)
    require(pool.NbThreads()==1,"unexpected thread pool")
    pool.SetNbDefaultThreadsToLaunch(1)
    require(pool.NbDefaultThreadsToLaunch()==1,"unexpected thread launch cap")
    report["threads"]=pool.NbThreads()

    def location(s):
        v=s.wrapped.Location().Transformation()
        matrix=[[v.Value(i,j)for j in range(1,5)]for i in range(1,4)]
        require(all(math.isfinite(x)for row in matrix for x in row),"nonfinite location")
        return dict(matrix=matrix, determinant=determinant(matrix),
                    orientation=enum_name(s.wrapped.Orientation()))

    def props(s):
        g=GProp_GProps()
        BRepGProp.VolumeProperties_s(s.wrapped,g,True,False,False)
        c=BRepClass3d_SolidClassifier(s.wrapped)
        c.PerformInfinitePoint(TOL)
        inf=enum_name(c.State())
        b=Bnd_Box();BRepBndLib.AddOptimal_s(s.wrapped,b,False,False)
        com=g.CentreOfMass()
        points=[]
        for point in POINTS:
            c.Perform(gp_Pnt(*point),TOL)
            points.append(enum_name(c.State()))
        return dict(valid_exact=bool(BRepCheck_Analyzer(s.wrapped,True,False,True).IsValid()),
                    solid_count=len(s.Solids()),shell_count=len(s.Shells()),
                    signed_volume_mm3=g.Mass(),bbox_mm=list(b.Get()),
                    center_of_mass_mm=[com.X(),com.Y(),com.Z()],
                    infinite_state=inf,point_states=points,
                    solid_location=location(s),shell_locations=[location(x) for x in s.Shells()])

    def pair(dx):
        # Intentionally use a topological placement for B rather than
        # rewriting its analytic surface coordinates in world space.
        a=cq.Solid.makeBox(10,8,4)
        b=cq.Solid.makeBox(10,8,4).moved(cq.Location(cq.Vector(dx,0,0)))
        return a,b

    def verify_signature(s,dx,states):
        require(s["valid_exact"] and s["solid_count"]==1 and s["shell_count"]==1,"invalid shape")
        require(near(s["signed_volume_mm3"],320),"wrong signed volume")
        require(check_vector(s["bbox_mm"],[dx,0,0,dx+10,8,4]),"wrong world bbox")
        require(check_vector(s["center_of_mass_mm"],[dx+5,4,2]),"wrong COM")
        require(s["infinite_state"]=="TopAbs_OUT","unexpected infinite classifier")
        require(s["point_states"]==["TopAbs_"+x for x in states],"point classifier mismatch")
        require(s["solid_location"]["orientation"]=="TopAbs_FORWARD","unexpected solid orientation")
        require(near(s["solid_location"]["determinant"],1),"location determinant mismatch")
        require(check_vector([r[3]for r in s["solid_location"]["matrix"]],[dx,0,0]),"placement mismatch")
        require(all(near(x["determinant"],1)for x in s["shell_locations"]),"shell transform mismatch")

    def op(c,typ,reverse=False):
        a,b=pair(c["dx"])  # Fresh independent arguments for every direction.
        if reverse:a,b=b,a
        bo=BOPAlgo_BOP()
        bo.SetOperation(typ)
        bo.SetNonDestructive(True)
        bo.SetRunParallel(False)
        bo.SetFuzzyValue(TOL)
        bo.SetUseOBB(False)
        bo.SetGlue(BOPAlgo_GlueEnum.BOPAlgo_GlueOff)
        bo.SetCheckInverted(True)
        bo.SetToFillHistory(True)
        require(bo.NonDestructive() and not bo.RunParallel() and not bo.UseOBB() and
                bo.CheckInverted() and bo.FuzzyValue()==TOL and bo.Glue()==BOPAlgo_GlueEnum.BOPAlgo_GlueOff,
                "requested Boolean flags not installed")
        bo.AddArgument(a.wrapped);bo.AddTool(b.wrapped);bo.Perform()
        d=diagnostic_report(bo)
        if d["errors"] or d["warnings"]:
            return dict(**d,volume_mm3=None,solids=None)
        # Validate the entire compound and recursively inspect terminal
        # topology BEFORE calculating any mass. No filtering away stray leaves.
        solids=valid_solid_leaves(bo.Shape());vol=[]
        for x in solids:
            g=GProp_GProps();BRepGProp.VolumeProperties_s(x,g,True,False,False)
            vol.append(g.Mass())
        require(all(math.isfinite(x) and x>0 for x in vol),"invalid signed result volume")
        return dict(**d,volume_mm3=sum(vol),solids=len(solids),whole_topology_pass=True)

    for c in CASES:
        a,b=pair(c["dx"])
        row=dict(name=c["name"],status="HOLD",expected={"cut_ab":c["cuts"][0],"cut_ba":c["cuts"][1],"common":c["common"]})
        report["cases"].append(row)
        row["A"]=props(a);row["B"]=props(b)
        verify_signature(row["A"],0,A_STATES)
        verify_signature(row["B"],c["dx"],c["b_states"])
        # Binding exposes mode properties but OperationType is read-only and
        # defaults UNKNOWN; explicitly do not claim CUT-specific analysis.
        an=BOPAlgo_ArgumentAnalyzer();an.SetShape1(a.wrapped);an.SetShape2(b.wrapped)
        an.SelfInterMode=True;an.SmallEdgeMode=True;an.RebuildFaceMode=True;an.CurveOnSurfaceMode=True
        an.SetRunParallel(False);an.Perform()
        row["argument_analyzer"]=dict(**diagnostic_report(an),operation=enum_name(an.OperationType()),
                                      modes=["SelfInterMode","SmallEdgeMode","RebuildFaceMode","CurveOnSurfaceMode"],
                                      has_faulty=bool(an.HasFaulty()),fault_count=an.GetCheckResult().Extent())
        d=row["argument_analyzer"]
        require(not(d["errors"] or d["warnings"] or d["has_faulty"]),"argument analyzer HOLD")
        row["operations"]={}
        for label,typ,reverse in (("cut_ab",BOPAlgo_Operation.BOPAlgo_CUT,False),("cut_ba",BOPAlgo_Operation.BOPAlgo_CUT,True),("common",BOPAlgo_Operation.BOPAlgo_COMMON,False)):
            val=op(c,typ,reverse);row["operations"][label]=val
            require(not(val["errors"] or val["warnings"]),label+" kernel HOLD")
            require(near(val["volume_mm3"],row["expected"][label]),label+" directed volume HOLD")
            require(val["whole_topology_pass"] and val["solids"]==(0 if row["expected"][label]==0 else 1),label+" result topology HOLD")
        row["status"]="PASS"

    # Adversarial topology checks: a valid whole mixed compound with one
    # valid cube must not be admitted by its positive solid's exact mass.
    # These are tiny synthetic native shapes, not user geometry.
    report["mixed_topology_controls"]=[]
    for name,f in (("outlying_face",lambda:cq.Face.makePlane(1,1,(100,100,100))),
                   ("outlying_edge",lambda:cq.Edge.makeLine((100,100,100),(101,100,100))),
                   ("outlying_vertex",lambda:cq.Vertex.makeVertex(100,100,100))):
        cube=cq.Solid.makeBox(1,1,1);extra=f()
        # Also exercise recursive traversal: positive cube and a nested
        # compound wrapping the non-solid shape.
        for nested in (False,True):
            shape=cq.Compound.makeCompound([cube,cq.Compound.makeCompound([extra]) if nested else extra])
            entry=dict(name=name,nested=nested,status="HOLD",whole_valid=bool(BRepCheck_Analyzer(shape.wrapped,True,False,True).IsValid()),solids=len(shape.Solids()))
            report["mixed_topology_controls"].append(entry)
            require(entry["whole_valid"] and entry["solids"]==1,"invalid mixed test construction")
            try:valid_solid_leaves(shape.wrapped)
            except RuntimeError as exc:
                entry["rejection"]=str(exc)
                require(entry["rejection"].startswith("non-solid leaf:"),"wrong mixed rejection reason")
                entry["status"]="PASS"
            else:raise RuntimeError("mixed topology admitted")
    # Positive recursion and a duplicate-world-location instance, without
    # Boolean or mass computation: prove compound traversal is not vacuous.
    cube=cq.Solid.makeBox(1,1,1)
    valid=cq.Compound.makeCompound([cq.Compound.makeCompound([cube])])
    require(len(valid_solid_leaves(valid.wrapped))==1,"nested solid rejected")
    duplicate=cq.Compound.makeCompound([cube,cq.Compound.makeCompound([cube])])
    try:valid_solid_leaves(duplicate.wrapped)
    except RuntimeError as exc:
        require(str(exc)=="duplicate solid leaf","wrong duplicate rejection")
        report["recursive_controls"]=dict(nested_solid="PASS",duplicate_solid="PASS",duplicate_reason=str(exc))
    else:raise RuntimeError("duplicate solid admitted")

def main():
    report=dict(status="HOLD",scope="synthetic native Boolean controls only; never an equivalence or release admission",flags=FLAGS,points_mm=POINTS,cases=[])
    try:
        run_controls(report)
        report["status"]="PASS"
    except Exception as exc:
        report["error"]=f"{type(exc).__name__}: {exc}"[:1000]
    print(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":
    sys.exit(main())
