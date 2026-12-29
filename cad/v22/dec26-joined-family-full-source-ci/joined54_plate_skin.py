"""Joined54 2 mm no-hatch lower plate skin, native exact stock footprint.

This builds only a removable two-piece sheet using the current source family
stock's actual bottom face. It deliberately does not create boss, screw,
battery door, routing, USB, plate identity, or manufacturing-release claims.
The existing original-family two-plate split convention is a candidate only.
"""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,os,math
import cadquery as cq
from family import build_stock,stock_parameters
V=cq.Vector
THICKNESS=2.0
BED_RELIEF=.30
SPLIT_X=-35.005
SPLIT_GAP=.01
ROOT=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def valid(q):assert q.isValid() and len(q.Solids())==1;return q
def planar_at(q,z):
 return [f for f in q.Faces() if f.geomType()=='PLANE' and abs(f.BoundingBox().zmin-z)<1e-6 and abs(f.BoundingBox().zmax-z)<1e-6]
def top_area(q,z=0):
 return math.fsum(f.Area() for f in planar_at(q,z))
def volume(q):return q.Volume() if q.Solids() else 0.
def bounds(q):
 b=q.BoundingBox();return dict(x=[b.xmin,b.xmax],y=[b.ymin,b.ymax],z=[b.zmin,b.zmax])
def build():
 # Source-only outer blank; not a full native lower key/cavity rebuild.
 stock,stages=build_stock('extended54');valid(stock)
 faces=planar_at(stock,0);assert len(faces)==1,'exact one native stock bottom face'
 face=faces[0];assert face.normalAt().z<-.9999 and len(face.innerWires())==0
 area=face.Area()
 # Use exact generated BRep face wire, not a reconstructed polyline or donor.
 skin=valid(cq.Solid.extrudeLinear(face.outerWire(),[],V(0,0,-THICKNESS)))
 assert abs(top_area(skin)-area)<1e-5 and abs(skin.Volume()-area*THICKNESS)<1e-4
 # Bottom bed-edge relief only. Preserve flush z=0 upper face/perimeter.
 edges=[e for e in skin.Edges() if abs(e.BoundingBox().zmin+THICKNESS)<1e-7 and abs(e.BoundingBox().zmax+THICKNESS)<1e-7]
 assert edges
 sheet=valid(skin.chamfer(BED_RELIEF,None,edges))
 assert abs(top_area(sheet)-area)<1e-5 and abs(sheet.BoundingBox().zmin+THICKNESS)<1e-6
 assert volume(sheet.intersect(stock))<1e-6,'sheet must not overlap stock'
 # Legacy original two-plate convention (wide36 had its own x offset).
 # Keep the established candidate rather than inventing hardware locations.
 a=SPLIT_X-SPLIT_GAP/2;b=SPLIT_X+SPLIT_GAP/2
 left_box=cq.Solid.makeBox(a+300,400,20,V(-300,-200,-10));right_box=cq.Solid.makeBox(300-b,400,20,V(b,-200,-10));strip_box=cq.Solid.makeBox(b-a,400,20,V(a,-200,-10))
 left=valid(sheet.intersect(left_box));right=valid(sheet.intersect(right_box));strip=valid(sheet.intersect(strip_box))
 assert volume(left.intersect(right))<1e-8
 loss=sheet.Volume()-left.Volume()-right.Volume()
 assert abs(loss-strip.Volume())<1e-5
 healed_area=top_area(left)+top_area(right)+top_area(strip)
 assert abs(healed_area-area)<1e-5
 # Use actual exact bottom-face wire proximity only. These inherited legacy
 # axis locations are geometric candidates, not validated mount axes. No cutters.
 station=[];back=19.0
 for name,x,y in [('left-front',-165.,-93.),('right-front',165.,-93.),('left-rear',-162.891461131602,67.+back),('right-rear',162.891461131602,67.+back),('central',0.,-4.)]:
  v=cq.Vertex.makeVertex(x,y,0);inside=stock.isInside(V(x,y,.1),1e-6)
  distance=face.outerWire().distance(v)
  station.append(dict(name=name,world_xy_mm=[x,y],source_convention='legacy front/center unchanged; legacy rear + one 19 mm row',inside_native_stock=inside,bottom_face_outer_distance_mm=distance,broad_M4_6p45_mouth_edge_margin_mm=distance-6.45,scope='projected edge only; actual key cavities, seams, hardware, socket supports and routes not checked; candidate HOLD'))
 return stock,sheet,dict(left=left,right=right),dict(source_only=True,variant='extended54',scope='2mm no-hatch plate skin exact current native outer stock footprint; original two-piece plate split candidate only; no M4 openings or bosses, no routing/hardware, no print/release identity',source_stock_features=stages,stock_bounds_mm=bounds(stock),body_bottom_face_area_mm2=area,plate_before_relief_volume_mm3=skin.Volume(),bed_relief_removed_mm3=skin.Volume()-sheet.Volume(),plate_top_area_mm2=top_area(sheet),sheet_stock_overlap_mm3=volume(sheet.intersect(stock)),split_x_mm=SPLIT_X,split_gap_mm=SPLIT_GAP,split_strip_volume_mm3=strip.Volume(),partition_material_error_mm3=abs(loss-strip.Volume()),partition_top_area_error_mm2=abs(healed_area-area),plate_thickness_mm=THICKNESS,bed_edge_relief_mm=BED_RELIEF,station_projected_only=station)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=Path);a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=False)
 stock,sheet,parts,r=build();r['source_commit']=os.environ.get('GITHUB_SHA');r['source_hashes']={f.name:sha(f) for f in [ROOT/'family.py',ROOT/'case_outer.py',Path(__file__)]};r['parts']={}
 # Native raw mesh from each BRep (not repaired or remeshed).
 for name,q in parts.items():
  s=o/f'joined54-{name}-skin.step';m=o/f'joined54-{name}-skin.stl';cq.exporters.export(q,str(s));q.translate((0,0,THICKNESS)).exportStl(str(m),.025,.1,relative=False)
  result=subprocess.run([sys.executable,str(ROOT/'audit_raw_stl.py'),str(m)],capture_output=True,text=True);(o/f'{name}-raw.json').write_text(result.stdout+result.stderr);assert result.returncode==0,'untouched raw skin topology rejected'
  a=json.loads(result.stdout);r['parts'][name]=dict(native_valid=True,solids=1,world_bounds_mm=bounds(q),native_volume_mm3=q.Volume(),top_area_mm2=top_area(q),step_sha256=sha(s),stl_sha256=sha(m),mesh_translation_z_mm=THICKNESS,raw=a)
 r.update(status='native skin preview actual source geometry; no assembly or manufacturing release',physical_print_qualified=False,release_blocked=True)
 (o/'proof.json').write_text(json.dumps(r,indent=2));print(json.dumps(r),flush=True)
if __name__=='__main__':main()

