"""Optional bounded actual historical lower tool on synthetic stock, NOT a board proof.
Run with timeout 75 python tests/split42_lower_fixture_diagnostic.py.
Returns nonzero on exchange HOLD; does not write retained geometry.
"""
import json,pathlib,sys,tempfile,time,itertools,collections
ROOT=pathlib.Path(__file__).resolve().parent.parent/"cad/v22/dec26-split-full-source-ci"
sys.path.insert(0,str(ROOT))
import split_full_ci as s
from family_proof import make_lower
import cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
def inspect_shape(shape):
 tr=shape.wrapped.Location().Transformation()
 center=shape.Center()
 return {"counts":{"faces":len(shape.Faces()),"edges":len(shape.Edges()),"vertices":len(shape.Vertices()),"solids":len(shape.Solids())},
   "bbox_mm":s.bounds(shape),"center_mm":[center.x,center.y,center.z],
   "orientation":str(shape.wrapped.Orientation()),
   "transform_3x4":[[tr.Value(i,j) for j in range(1,5)] for i in range(1,4)],
   "face_types":dict(collections.Counter(f.geomType() for f in shape.Faces())),
   "face_orientations":dict(collections.Counter(str(f.wrapped.Orientation()) for f in shape.Faces())),
   "edge_orientations":dict(collections.Counter(str(e.wrapped.Orientation()) for e in shape.Edges()))}
def compare_sample(a,b):
 lo=s.bounds(a)[:3];hi=s.bounds(a)[3:]
 ca=BRepClass3d_SolidClassifier(a.wrapped);cb=BRepClass3d_SolidClassifier(b.wrapped)
 pairs=collections.Counter()
 for ijk in itertools.product(range(7),repeat=3):
  p=gp_Pnt(*[lo[i]+(hi[i]-lo[i])*(ijk[i]+.5)/7 for i in range(3)])
  ca.Perform(p,1e-7);cb.Perform(p,1e-7);pairs[(str(ca.State()),str(cb.State()))]+=1
 return {"grid":"7x7x7 bbox cell centers, classifier tol 1e-7 mm; diagnostic only, no material certificate",
         "state_pairs":{a+" / "+b:n for (a,b),n in sorted(pairs.items())},
         "mismatched":sum(n for (a,b),n in pairs.items() if a!=b),"total":sum(pairs.values())}
def main():
 t=time.monotonic();k=s.build_split_layout("original42")[0];h="right";lower=make_lower();lt=time.monotonic()-t
 base=s.placed(cq.Solid.makeBox(24,24,13,cq.Vector(-12,-12,-8)),k,h);tool=s.placed(lower,k,h);w=s.marker(k,h);cut=s.cut(base,tool)
 before=s.overlap(base,w);after=s.overlap(cut,w);expected=w.Volume();removed=base.Volume()-cut.Volume()
 evidence={"scope":"actual native V9a lower tool on synthetic local stock","lower_build_seconds":lt,"valid_source":s.valid(cut),"marker_before":before,"marker_after":after,"marker_expected":expected,"removed_mm3":removed,"geometry_release":False}
 if not s.valid(cut) or abs(before-after)>=1e-7 or abs(after-expected)>=1e-7 or removed<=1e-6:
  print(json.dumps({**evidence,"status":"HOLD","reason":"native cut/marker gate"}),flush=True);return 2
 with tempfile.TemporaryDirectory(prefix="tmk-split-lower-proof-") as td:
  d=pathlib.Path(td);step=d/"fixture.step";mesh=d/"fixture.stl";proof=d/"proof.json";r={}
  try:s.export_delivered_mesh(cut,step,mesh,r,proof)
  except ValueError as exc:
   comparison={}
   try:
    parsed=s.load(step);comparison={"source":inspect_shape(cut),"parsed":inspect_shape(parsed),"inclusion_sample":compare_sample(cut,parsed)}
   except Exception as diag:comparison={"diagnostic_error":str(diag)}
   print(json.dumps({**evidence,"status":"HOLD","total_seconds":time.monotonic()-t,"reason":str(exc),"exchange":r.get("delivered_STEP_material_equivalence"),"mesh_exists":mesh.exists(),"noncertifying_comparison":comparison}),flush=True);return 2
  try:raw=s.audit_delivered_mesh(mesh,r,proof)
  except ValueError as exc:
   print(json.dumps({**evidence,"status":"HOLD","reason":str(exc),"exchange":r.get("delivered_STEP_material_equivalence")}),flush=True);return 2
  print(json.dumps({**evidence,"status":"synthetic-fixture-pass","total_seconds":time.monotonic()-t,"exchange":r["delivered_STEP_material_equivalence"],"raw":raw}),flush=True);return 0
if __name__=="__main__":raise SystemExit(main())
