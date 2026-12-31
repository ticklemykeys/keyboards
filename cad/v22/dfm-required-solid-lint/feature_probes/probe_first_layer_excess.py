"""Generic first-layer excess demonstration, not a G-code parser or design output."""
import math
from shapely.geometry import box, LineString
from shapely import maximum_inscribed_circle
q=16; e=.05; numerical=1e-5; k=1/math.cos(math.pi/(4*q))
def compare(actual_section, a,b,width=.42):
 line=LineString([a,b]); nominal=line.buffer(width/2,quad_segs=q)
 lower=line.buffer(max(0,width/2-e-numerical),quad_segs=q)
 expected_outer=actual_section.buffer((e+numerical)*k,quad_segs=q)
 # Compare to full intended CAD before any local ROI clip. No 'outside ROI'
 # false issue; expected holes remain deliberately absent from CAD.
 nom=nominal.difference(actual_section)
 robust=lower.difference(expected_outer)
 row={"nominal_excess_mm2":nom.area,"robust_excess_mm2":robust.area,
      "robust_bbox_xy_mm":list(robust.bounds) if robust.area>1e-10 else None}
 if robust.area>1e-10:
   row["inscribed_diameter_est_mm"]=2*maximum_inscribed_circle(robust,tolerance=.001).length
 return row
b=box(0,0,10,2)
cases=[("nominal perimeter",b,(1,.21),(9,.21)),
       ("shifted outward perimeter",b,(1,.07),(9,.07)),
       ("relieved first-layer section, correct path",box(.2,.2,9.8,1.8),(1,.41),(9,.41)),
       ("intended hole, correctly placed lower rim path",b.difference(box(4,.7,6,1.3)),(4.2,.49),(5.8,.49)),
       ("path intrudes into intended hole",b.difference(box(4,.7,6,1.3)),(4.2,.62),(5.8,.62))]
if __name__=="__main__":
 for i,(name,section,a,b) in enumerate(cases):
  result=compare(section,a,b)
  assert (result["robust_excess_mm2"]>0)==(i in (1,4)), result
  print(name,result)
