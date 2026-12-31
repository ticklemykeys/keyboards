"""Exact archived native section + synthetic deposition advisory; never release.

Usage: archive_probe.py ARCHIVE.zip PINNED_SOURCE_CHECKOUT NEW_OUTPUT.json
The provided archive and source are read-only; STEP extracted to temporary folder.
"""
import argparse, hashlib, json, math, subprocess, sys, tempfile, zipfile
from pathlib import Path
import cadquery as cq
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
from shapely.affinity import translate
import required_solid_lint as lint

def digest(data): return hashlib.sha256(data).hexdigest()
def hash_json(obj): return digest(json.dumps(obj,sort_keys=True).encode())
def polygons(g):
    return [{"outer":[list(p) for p in a.exterior.coords[:-1]],
             "holes":[[list(p) for p in ring.coords[:-1]] for ring in a.interiors]}
            for a in ([g] if g.geom_type=="Polygon" else g.geoms)]

def polygonize(section, deflection=.003):
    # Sample curves, independently compare area against native planar faces.
    # This is approximate, not a full BRep material-equivalence certificate.
    def wire(w): return [(v.x,v.y) for v in w.sample(deflection)[0]]
    polys=[]
    for f in section.Faces():
        g=Polygon(wire(f.outerWire()),[wire(w) for w in f.innerWires()])
        if not g.is_valid or abs(g.area-f.Area())>max(.05,f.Area()*.005):
            raise ValueError("unsupported native section polygon, no repair")
        polys.append(g)
    g=unary_union(polys)
    if not g.is_valid or g.is_empty: raise ValueError("empty/invalid native section")
    return g

def bore_radius(p,z):
    z=z-p.world_datum_z
    r0=p.boss_radius+p.boss_clearance; roof=p.boss_top+.3
    end=p.insert_start+p.pilot_depth; top=end+p.pilot_radius-p.terminal_radius
    if z<roof:return r0
    if z<roof+r0-p.pilot_radius:return r0-(z-roof)
    if z<end:return p.pilot_radius
    if z<top:return p.pilot_radius-(z-end)
    return 0.

def verify_source(repo,archive,part):
    commit=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
    src=repo/"cad/v22/dec26-compact-full-source-ci"
    proof=json.loads(archive.read(f"{part}-native-proof.json"))
    h=hashlib.sha256()
    for p in sorted(src.rglob("*.py")):
        if "__pycache__" not in p.parts:h.update(str(p.relative_to(src)).encode()+b"\0"+p.read_bytes()+b"\0")
    if commit!=proof["source_commit"] or h.hexdigest()!=proof["source_digest"]:
        raise ValueError("source checkout commit or generator digest mismatch")
    return commit,src

def actual_shape(archive,part,source_commit,tmp):
    proof=json.loads(archive.read(f"{part}-native-proof.json"))
    if proof["source_commit"]!=source_commit: raise ValueError("source commit mismatch")
    data=archive.read(f"{part}-full-lower.step")
    model_sha=digest(data)
    if model_sha!=proof["step_sha256"]: raise ValueError("STEP hash mismatch")
    f=tmp/f"{part}.step"; f.write_bytes(data)
    shape=cq.importers.importStep(str(f)).solids().val()
    if not shape.isValid(): raise ValueError("invalid native solid")
    return shape,model_sha,proof

def ring_points(cx,cy,r,n=128):
    return [[cx+r*math.cos(math.tau*i/n),cy+r*math.sin(math.tau*i/n)] for i in range(n)]

def case_path(name,pts,closed=True):
    return dict(id=name,role="Outer wall",points=pts+[pts[0]] if closed else pts,
                width_mm=dict(min=.42,nominal=.42,max=.42))

def bore_test(s,p,sha):
    cx=p.local_screw_y; cy=p.world_datum_y
    assert p.world_datum_z==1 # tested source datum; reject unknown revisions.
    rows=[]; g=None
    for z in [4.6,6.1,8.2,12.4,14.5]:
        native=s.intersect(cq.Face.makePlane(16,16,basePnt=(cx,cy,z)))
        material=polygonize(native)
        if z==8.2:g=material
        br=bore_radius(p,z)
        ring=Point(cx,cy).buffer(br+.84,quad_segs=96).difference(Point(cx,cy).buffer(br,quad_segs=96))
        probes=[]
        for i in range(8):
            a=math.tau*i/8
            inside=lambda r:s.isInside(cq.Vector(cx+r*math.cos(a),cy+r*math.sin(a),z))
            probes.append(dict(angle_deg=i*45,void_in=not inside(br-.08),material_out=inside(br+.5)))
        assert all(q["void_in"] and q["material_out"] for q in probes)
        rows.append(dict(z_cad_mm=z,bore_radius_mm=br,candidate_wall_mm=.84,
                         candidate_ring_area_mm2=ring.area,native_ring_material_mm2=material.intersection(ring).area,
                         intended_void_excluded=not material.covers(Point(cx,cy)),native_probes=probes))
    z=8.2; br=bore_radius(p,z)
    # Former center arrangement reused only as a synthetic control frame.
    tx,ty=128.,113.5
    x,y=cx+tx,cy+ty; material=translate(g,tx,ty)
    roi=Point(x,y).buffer(br+.84,quad_segs=96).difference(Point(x,y).buffer(br,quad_segs=96))
    pose=dict(rotation="identity",translate_mm=[tx,ty,0],synthetic=True)
    profile=dict(planned_bead_width_mm=.42,synthetic=True)
    meta=dict(frame="print-bed-mm",z_mm=z,pose_sha256=hash_json(pose),profile_sha256=hash_json(profile))
    rings=[ring_points(x,y,br+w) for w in [.21,.63]]
    cases=dict(two_loops=[case_path("inner",rings[0]),case_path("outer",rings[1])],
               missing_inner=[case_path("outer",rings[1])],
               outer_interruption=[case_path("inner",rings[0]),case_path("outer_fragment",rings[1][16:],False)])
    controls={}
    for name,paths in cases.items():
        synthetic_trace="; Synthetic XY trace, not printer input\n"+''.join('; '+q['id']+'\n'+''.join(f'G1 X{a:.9f} Y{b:.9f}\n' for a,b in q['points']) for q in paths)
        report,_=lint.analyze(dict(schema="tmk-required-solid-sections/1",geometry_tolerance_mm=.05,
            section=dict(**meta,model_sha256=sha,solid=polygons(material),required_rois=polygons(roi)),
            planned=dict(**meta,gcode_sha256=digest(synthetic_trace.encode()),coverage_scope="part-only",complete_linear_paths=True,paths=paths)))
        assert (report["robust_uncovered_mm2"]>.001)==(name!="two_loops")
        controls[name]=report
    return dict(feature_id="center/rear-m4-roof",source_owner="hardware/m4_roof_flat.py:Roof",
                intent="candidate two-bead wall, not an approved solid-fill mandate",design_void_exempt=True,
                all_other_interior_infill_exempt=True,actual_orca_path_status="UNKNOWN: original G-code unavailable",
                native_sections=rows,synthetic_pose=pose,synthetic_profile=profile,synthetic_controls=controls,
                bottom_bore_scope_status="UNKNOWN: source cylinder not isolated in native bed slice")

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("archive",type=Path);ap.add_argument("source",type=Path);ap.add_argument("report",type=Path)
    a=ap.parse_args(); assert not a.report.exists()
    repo=a.source.resolve()
    commit=subprocess.check_output(["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
    src=repo/"cad/v22/dec26-compact-full-source-ci"
    with zipfile.ZipFile(a.archive) as archive,tempfile.TemporaryDirectory() as t:
        commit,src=verify_source(repo,archive,"center")
        sys.path.insert(0,str(src/"hardware"))
        from m4_roof_flat import Roof
        shape,sha,proof=actual_shape(archive,"center",commit,Path(t))
        result=dict(schema="tmk-archived-native-region-advisory/1",manufacturing_release=False,
            actual_orca_evidence=False,source_commit=commit,source_digest=proof["source_digest"],source_step_sha256=sha,
            source_stl_sha256=proof["mesh_sha256"],bore=bore_test(shape,Roof(),sha))
        with a.report.open("x") as f:json.dump(result,f,indent=2);f.write("\n")
    print("Synthetic controls matched; actual G-code UNKNOWN; no release verdict")
if __name__=="__main__":main()
