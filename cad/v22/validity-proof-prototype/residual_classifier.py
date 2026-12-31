"""Conservative diagnostic result classifier, independent of the validity probe.

Does not certify STEP fidelity, Boolean correctness, volume error bounds, or
general material equivalence. Unknown input provenance/report remains HOLD;
caller must independently acquire correct result and actual native report.
"""
from math import isfinite
import cadquery as cq
from OCP.BRep import BRep_Tool
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.TopAbs import TopAbs_COMPOUND, TopAbs_SOLID, TopAbs_FORWARD, TopAbs_OUT
from OCP.TopoDS import TopoDS, TopoDS_Iterator

class Refusal(Exception):
    pass

def require(ok, reason):
    if not ok:
        raise Refusal(reason)

def _children(shape):
    it = TopoDS_Iterator(shape, True, True)
    while it.More():
        yield it.Value()
        it.Next()

def _leaves(root, limit):
    # Occurrence traversal, unlike deduplicating explorer APIs.
    seen = []
    leaves = []
    visits = 0
    # Explicit depth cap prevents deeply nested compounds defeating traversal.
    def walk(s, depth):
        nonlocal visits
        visits += 1
        require(visits <= limit and depth <= 64, "topology traversal budget")
        require(not s.IsNull(), "null nested result")
        require(not any(s.IsSame(other) for other in seen), "duplicate occurrence")
        seen.append(s)
        if s.ShapeType() == TopAbs_SOLID:
            leaves.append(TopoDS.Solid_s(s))
        elif s.ShapeType() == TopAbs_COMPOUND:
            require(s.Orientation() == TopAbs_FORWARD, "compound orientation")
            has_child = False
            for child in _children(s):
                has_child = True
                walk(child, depth+1)
            require(has_child or depth == 0, "nested empty compound")
        else:
            raise Refusal("non-solid or unsupported residual topology")
    walk(root, 0)
    return leaves

def _validate_solid(raw):
    require(raw.Orientation() == TopAbs_FORWARD, "solid orientation")
    solid = cq.Solid(raw)
    shells = solid.Shells()
    require(shells and all(BRep_Tool.IsClosed_s(x.wrapped) for x in shells),
            "open or missing shell")
    require(BRepCheck_Analyzer(raw, True, False, True).IsValid(),
            "exact-mode analyzer rejected solid")
    for kind in ("Vertices", "Edges", "Faces"):
        xs = getattr(solid, kind)()
        require(xs, "missing boundary topology")
        for x in xs:
            tol = BRep_Tool.Tolerance_s(x.wrapped)
            require(isfinite(tol) and tol >= 0, "nonfinite or negative tolerance")
    for v in solid.Vertices():
        point = BRep_Tool.Pnt_s(v.wrapped)
        require(all(isfinite(x) for x in point.Coord()), "nonfinite vertex")
    classifier = BRepClass3d_SolidClassifier(raw)
    classifier.PerformInfinitePoint(1e-7)
    require(classifier.State() == TopAbs_OUT, "infinite point not OUT")
    volume = solid.Volume()
    require(isfinite(volume) and volume > 0, "nonfinite/nonpositive signed volume")
    return volume

def classify_result(root, *, native_report=None, occurrence_limit=256):
    """Classify a real result, not inferred from a successful exit status.

    Presence of independently supplied report keys must be verified by caller;
    this API cannot establish provenance from a dictionary alone. Refuses
    multiple residual solids: overlapping distinct solids need separate proof.
    EMPTY and SINGLE_SOLID are observations only, not a release PASS.
    """
    try:
        require(type(occurrence_limit) is int and 1 <= occurrence_limit <= 4096,
                "invalid traversal budget")
        require(type(native_report) is dict and native_report.get("errors") is False
                and native_report.get("warnings") is False,
                "native warning/error report absent or nonclean")
        require(root is not None and not root.IsNull(), "null result")
        leaves = _leaves(root, occurrence_limit)
        if not leaves:
            require(root.ShapeType() == TopAbs_COMPOUND, "unexpected empty root")
            require(BRepCheck_Analyzer(root, True, False, True).IsValid(),
                    "invalid empty root")
            return dict(status="EMPTY", solid_count=0, signed_mm3=0.0)
        require(len(leaves) == 1, "multiple residual solids; disjointness unproven")
        require(BRepCheck_Analyzer(root, True, False, True).IsValid(),
                "exact-mode analyzer rejected root")
        volume = _validate_solid(leaves[0])
        return dict(status="SINGLE_SOLID", solid_count=1, signed_mm3=volume)
    except Refusal as exc:
        return dict(status="HOLD", reason=str(exc))
    except Exception as exc:
        return dict(status="HOLD", reason=type(exc).__name__ + ": " + str(exc))
