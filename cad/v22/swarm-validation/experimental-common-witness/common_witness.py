"""Opt-in local zero-solid Boolean consistency diagnostic. Never a PASS gate.
Existing kernel warnings/errors, native topology, signed material and guards remain authoritative.
"""
from dataclasses import dataclass
import math
import cadquery as cq
from OCP.BRep import BRep_Tool
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN, TopAbs_OUT, TopAbs_ON
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.TopoDS import TopoDS_Iterator
from OCP.TopAbs import TopAbs_SOLID, TopAbs_COMPOUND

CLASSIFY_TOL_MM=1e-7  # Existing archived point-classifier convention.
MIN_WITNESS_DISTANCE_MM=1e-4  # Diagnostic confidence only; not Boolean/gate tolerance.
MAX_WITNESSES=64

@dataclass(frozen=True)
class CommonObservation:
    solid_count:int
    face_count:int
    edge_count:int
    warnings:bool
    errors:bool

    @classmethod
    def from_shape(cls,result,*,warnings,errors):
        return cls(len(result.Solids()),len(result.Faces()),len(result.Edges()),warnings,errors)

def only_solid(shape):
    """Admit a single solid or a pure compound wrapper only; inspect all leaves.
    Do not silently discard a free face, edge, second solid, or empty branch.
    """
    if not isinstance(shape,cq.Shape):
        raise ValueError('operand must be a native shape')
    leaves=[]
    def visit(q,depth=0):
        if depth>8 or len(leaves)>1:raise ValueError('operand container exceeds local scope')
        ty=q.ShapeType()
        if ty==TopAbs_SOLID:leaves.append(cq.Shape.cast(q));return
        if ty!=TopAbs_COMPOUND:raise ValueError('operand has a non-solid leaf')
        it=TopoDS_Iterator(q);n=0
        while it.More():
            n+=1;visit(it.Value(),depth+1);it.Next()
        if not n:raise ValueError('operand has an empty compound branch')
    visit(shape.wrapped)
    if len(leaves)!=1:raise ValueError('operand must contain exactly one native solid')
    return leaves[0]

def check_zero_solid_common(a,b,observed,points):
    """Read-only consistency check; only local preselected valid solid operands.
    Never use this to certify disjointness, material equivalence, or recover a failed gate.
    Returns JSON-compatible diagnostic with explicit unverified outcomes.
    """
    out={'scope':'local zero-solid common consistency diagnostic only',
         'classification_tolerance_mm':CLASSIFY_TOL_MM,
         'minimum_interior_witness_margin_mm':MIN_WITNESS_DISTANCE_MM,
         'observed':None,'witnesses':[],'release_authorized':False,
         'disjointness_proven':False,'status':'UNKNOWN_HOLD'}
    try:
        if not isinstance(observed,CommonObservation):
            raise ValueError('expected explicit native operation observation')
        counts=(observed.solid_count,observed.face_count,observed.edge_count)
        if any(type(x) is not int or x<0 for x in counts) or type(observed.warnings)is not bool or type(observed.errors)is not bool:
            raise ValueError('malformed observation')
        out['observed']=dict(vars(observed))
        if observed.warnings or observed.errors:
            out['reason']='existing native warning/error; do not apply this diagnostic'
            return out
        if observed.solid_count:
            out['status']='NONEMPTY_NOT_EVALUATED'
            out['reason']='a volumetric result exists; use existing independent gates'
            return out
        if not isinstance(points,(tuple,list)) or len(points)>MAX_WITNESSES:
            raise ValueError('witness vector absent or exceeds bound')
        valid_points=[]
        for xyz in points:
            if not isinstance(xyz,(list,tuple)) or len(xyz)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>1e8 for v in xyz):
                raise ValueError('invalid finite xyz witness point')
            valid_points.append(tuple(float(v) for v in xyz))
        classifiers=[]; boundaries=[]
        for shape in (a,b):
            shape=only_solid(shape)
            shells=shape.Shells()
            if not shells or not all(BRep_Tool.IsClosed_s(s.wrapped) for s in shells) or not BRepCheck_Analyzer(shape.wrapped,True).IsValid():
                raise ValueError('operand is invalid or nonclosed')
            vol=shape.Volume()
            if not math.isfinite(vol) or vol<=0:
                raise ValueError('operand volume is not finite positive')
            classifier=BRepClass3d_SolidClassifier(shape.wrapped);classifier.PerformInfinitePoint(CLASSIFY_TOL_MM)
            if classifier.State()!=TopAbs_OUT:
                raise ValueError('operand infinite point is not OUT; orientation unverified')
            classifiers.append(classifier)
            # Boundary-only compound, NOT a solid (point inside solid would falsely give distance zero).
            faces=shape.Faces()
            if not faces:raise ValueError('operand has no boundary faces')
            boundaries.append(cq.Compound.makeCompound(faces))
        ambiguous=False
        for xyz in valid_points:
            p=gp_Pnt(*xyz);states=[]
            for cl in classifiers:
                cl.Perform(p,CLASSIFY_TOL_MM);states.append(cl.State())
            row={'xyz_mm':list(xyz),'states':[str(x)for x in states],'boundary_distances_mm':None}
            out['witnesses'].append(row)
            if any(s not in (TopAbs_IN,TopAbs_OUT) for s in states):
                ambiguous=True;row['confirmed_interior']=False;continue
            if states!=[TopAbs_IN,TopAbs_IN]:
                row['confirmed_interior']=False;continue
            vertex=BRepBuilderAPI_MakeVertex(p).Vertex()
            distances=[]
            for boundary in boundaries:
                d=BRepExtrema_DistShapeShape(vertex,boundary.wrapped)
                if not d.IsDone() or d.NbSolution()<1:
                    raise ValueError('independent point-to-boundary distance unavailable')
                distance=float(d.Value())
                if not math.isfinite(distance) or distance<0:
                    raise ValueError('invalid point-to-boundary distance')
                distances.append(distance)
            row['boundary_distances_mm']=distances
            row['confirmed_interior']=min(distances)>MIN_WITNESS_DISTANCE_MM
            if row['confirmed_interior']:
                out['status']='CONTRADICTION_HOLD'
                out['reason']='zero-solid result contradicts independent IN/IN witness with positive boundary margin'
                out['confirmed_witness_xyz_mm']=list(xyz)
                # Reject on first independently confirmed witness. No further kernel operations needed.
                return out
            ambiguous=True
        out['status']='UNKNOWN_HOLD' if ambiguous else 'NO_CONTRADICTION_FOUND_NOT_DISJOINT'
        out['reason']='ambiguous/near-boundary witness; cannot verify' if ambiguous else 'no confirmed IN/IN witness in supplied bounded list; not a disjointness proof'
        return out
    except Exception as e:
        out['reason']=str(e)
        return out

def check_native_common(a,b,result,points,*,warnings,errors):
    """Adapter for existing NON-DESTRUCTIVE operation already performed by caller."""
    try:
        if not isinstance(result, cq.Shape):
            raise ValueError('expected a native operation result shape')
        observed = CommonObservation.from_shape(result,warnings=warnings,errors=errors)
    except Exception as e:
        out = check_zero_solid_common(a,b,None,points)
        out['reason'] = 'native operation result inspection failed: ' + str(e)
        return out
    return check_zero_solid_common(a,b,observed,points)

