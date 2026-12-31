#!/usr/bin/env python3
"""Advisory required-solid coverage on explicit CAD sections and planned paths.

Not a G-code parser. Not a validator of material as printed. Input widths and
provenance are declared, not independently authenticated. No geometry changes.
"""
from __future__ import annotations
import argparse
import hashlib
import html
import json
import math
import re
import sys
from pathlib import Path

import shapely
from shapely.geometry import GeometryCollection, LineString, MultiLineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union

SCHEMA = "tmk-required-solid-sections/1"
REPORT_SCHEMA = "tmk-required-solid-report/1"
FRAME = "print-bed-mm"
MAX_INPUT_BYTES = 8_000_000
MAX_POLYGONS = 2000
MAX_POINTS = 40_000
MAX_PATHS = 12_000
MAX_SEGMENTS = 40_000
MAX_TRANSECTS = 256
MAX_COORD = 10_000.0
MAX_DEPTH = 10_000.0
QUADS = 16
# Polygon approximation of a circle: the nominal buffer is inscribed. A
# vertex radius inflated by 1/cos(pi/(4q)) circumscribes its ideal counterpart.
# GEOS uses floating point; this is an engineering numerical margin, not a
# certified exact arithmetic enclosure.
CAP_FACTOR = 1 / math.cos(math.pi / (4 * QUADS))
NUMERIC_MARGIN_MM = 1e-5
Z_TOL_MM = 1e-6
MAX_REPORT_COMPONENTS = 200
MIN_COMPONENT_AREA_MM2 = 1e-10
PINNED_SHAPELY = "2.1.2"
# Explicitly known permanent-part extrusion role labels. Scope still has to
# be independently asserted: a modelled sacrificial support may have these
# same wall/infill labels.
PART_ROLES = frozenset({
    "outer wall","inner wall","overhang wall","internal solid infill",
    "top surface","bottom surface","bridge","gap infill","gap fill",
    "internal bridge","external bridge","sparse infill","solid infill",
    "top solid infill","bottom solid infill","internal infill",
    "perimeter","external perimeter","overhang perimeter","bridge infill",
    "internal bridge infill","thin wall",
})

class Unknown(ValueError):
    pass

def demand(condition, message):
    if not condition:
        raise Unknown(message)

def obj(x, label):
    demand(isinstance(x, dict), f"{label}: expected object")
    return x

def keys(x, req, opt=(), label="object"):
    obj(x, label)
    unexpected = set(x) - set(req) - set(opt)
    missing = set(req) - set(x)
    demand(not missing, f"{label}: missing {', '.join(sorted(missing))}")
    demand(not unexpected, f"{label}: unsupported fields {', '.join(sorted(unexpected))}")

def array(x, label, cap, minimum=0):
    demand(isinstance(x,list) and minimum <= len(x) <= cap,
           f"{label}: expected list of {minimum}..{cap} items")
    return x

def number(x, label, lo, hi):
    demand(type(x) in (int, float), f"{label}: expected finite number")
    try:
        y = float(x)
    except (ValueError, OverflowError):
        raise Unknown(f"{label}: nonfinite or out of range")
    demand(math.isfinite(y) and lo <= y <= hi, f"{label}: nonfinite or out of range")
    return y

def identifier(x, label):
    demand(isinstance(x, str) and re.fullmatch(r"[A-Za-z0-9_.:/-]{1,128}", x) is not None,
           f"{label}: expected bounded identifier")
    return x

def digest(x, label):
    demand(isinstance(x, str) and re.fullmatch(r"[0-9a-f]{64}", x) is not None,
           f"{label}: expected lowercase SHA-256")
    return x

def point(x, label):
    array(x,label,2,2)
    return tuple(number(v,f"{label}[{i}]",-MAX_COORD,MAX_COORD) for i,v in enumerate(x))

def ring(x,label,budget):
    array(x,label,MAX_POINTS,3)
    budget[0]+=len(x)
    demand(budget[0]<=MAX_POINTS,"section/ROI vertex budget exceeded")
    points=[point(v,label) for v in x]
    if points[0]==points[-1]:
        points=points[:-1]
    demand(len(points)>=3 and len(set(points))==len(points),
           f"{label}: duplicate/insufficient ring vertices")
    return points

def polygon(x,label,budget):
    keys(x,("outer","holes"),label=label)
    shell=ring(x["outer"],label+".outer",budget)
    holes=[ring(h,label+".hole",budget) for h in array(x["holes"],label+".holes",MAX_POLYGONS)]
    p=Polygon(shell,holes)
    demand(p.is_valid and not p.is_empty and p.area>0,
           f"{label}: invalid/empty polygon; no repair performed")
    return p

def polygon_set(raw,label,budget):
    parts=[polygon(x,label,budget) for x in array(raw,label,MAX_POLYGONS,1)]
    p=unary_union(parts)
    demand(p.is_valid and not p.is_empty and p.area>0,
           f"{label}: invalid/empty union; no repair performed")
    return p

def metadata(m,label):
    demand(m["frame"] == FRAME, f"{label}: expected {FRAME} coordinate frame")
    return {"z_mm":number(m["z_mm"],label+".z_mm",0,MAX_DEPTH),
            "pose_sha256":digest(m["pose_sha256"],label+".pose_sha256"),
            "profile_sha256":digest(m["profile_sha256"],label+".profile_sha256")}

def components(poly):
    if poly.is_empty:
        return []
    if poly.geom_type == "Polygon":
        return [poly]
    if poly.geom_type in ("MultiPolygon","GeometryCollection"):
        return [p for g in poly.geoms for p in components(g)]
    return []  # lines/points have no area; never treat them as covered area

def find_component_details(poly):
    all_components = sorted((p for p in components(poly) if p.area>MIN_COMPONENT_AREA_MM2),
                            key=lambda p: (-p.area,p.bounds))
    rows=[]
    for p in all_components[:MAX_REPORT_COMPONENTS]:
        # Approximate visual metric, with stated search tolerance. Returned
        # radius is a candidate interior clearance, not a certified max bound.
        mic=shapely.maximum_inscribed_circle(p,tolerance=.001)
        coords=list(mic.coords)
        rows.append({"area_mm2":p.area,"bbox_xy_mm":list(p.bounds),
                     "inscribed_diameter_est_mm":2*mic.length,
                     "inscribed_center_xy_mm":list(coords[0]) if coords else None,
                     "inscribed_search_tolerance_mm":.001})
    return rows, len(all_components)

def actual_line_parts(g):
    if g.is_empty: return []
    if g.geom_type == "LineString": return [g] if g.length>0 else []
    if g.geom_type in ("MultiLineString","GeometryCollection"):
        return [p for q in g.geoms for p in actual_line_parts(q)]
    return []

def hit_points(g):
    if g.is_empty: return []
    if g.geom_type=="Point": return [g]
    if g.geom_type in ("MultiPoint","GeometryCollection"):
        return [p for q in g.geoms for p in hit_points(q)]
    return []

def transect_report(raw, required, core, lines, geom_tol, line_index=None):
    keys(raw,("id","a","b","min_crossings"),label="transect")
    name=identifier(raw["id"],"transect.id")
    a=point(raw["a"],"transect.a")
    b=point(raw["b"],"transect.b")
    n=raw["min_crossings"]
    demand(type(n) is int and 1<=n<=64, "transect.min_crossings: integer 1..64")
    demand(a!=b,"transect: zero length")
    full=LineString([a,b])
    target=actual_line_parts(full.intersection(required))
    inner=actual_line_parts(full.intersection(core))
    base={"id":name,"a_xy_mm":list(a),"b_xy_mm":list(b),"min_crossings":n}
    if len(target)!=1 or len(inner)!=1:
        return dict(base,status="UNKNOWN",reason="transect must intersect one continuous required ligament and its tolerance core")
    t,tc=target[0],inner[0]
    hits=[]
    # A transverse crossing count is diagnostic, not a bead-strength test.
    # Collinear overlap, crossing at uncertain section edge, or indistinct
    # close hits cannot reliably determine independent tracks.
    candidate_indices = sorted(int(i) for i in line_index.query(t)) if line_index is not None else range(len(lines))
    # STRtree bounding-box query is a conservative candidate filter. Retain
    # all exact intersections and diagnostic ambiguity checks below.
    for i in candidate_indices:
        line,w=lines[i]
        isect=t.intersection(line)
        if actual_line_parts(isect):
            return dict(base,status="UNKNOWN",reason="planned path collinear with transect")
        for p in hit_points(isect):
            if min(Point(line.coords[0]).distance(p),Point(line.coords[-1]).distance(p))<=NUMERIC_MARGIN_MM:
                return dict(base,status="UNKNOWN",reason="path endpoint touches transect; transverse continuity unconfirmed")
            if tc.distance(p)>NUMERIC_MARGIN_MM or required.boundary.distance(p)<=geom_tol:
                return dict(base,status="UNKNOWN",reason="crossing within uncertain required-region edge")
            # Detect nearly tangent intersections, which can appear as a
            # spurious single pass depending on numerical/pose uncertainty.
            x0,y0=line.coords[0];x1,y1=line.coords[-1]
            dx,dy=x1-x0,y1-y0;ux,uy=b[0]-a[0],b[1]-a[1]
            sine=abs(dx*uy-dy*ux)/(math.hypot(dx,dy)*math.hypot(ux,uy))
            if sine<.1:
                return dict(base,status="UNKNOWN",reason="nearly tangent path crossing")
            hits.append((full.project(p),p.x,p.y,w))
    hits.sort()
    groups=[]
    for h in hits:
        if not groups or h[0]-groups[-1][-1][0]>NUMERIC_MARGIN_MM:
            groups.append([h])
        else:
            groups[-1].append(h)
    distinct=[g[0] for g in groups]
    if any(y[0]-x[0] <= max(geom_tol,NUMERIC_MARGIN_MM)
           for x,y in zip(distinct,distinct[1:])):
        return dict(base,status="UNKNOWN",reason="crossings indistinct within geometric tolerance")
    count=len(distinct)
    return dict(base,status="ADVISORY_REVIEW" if count<n else "ADVISORY_COUNT_MET",
                required_span_mm=t.length, crossing_count=count,
                crossings_xy_mm=[[h[1],h[2]] for h in distinct],
                note="distinct centreline crossings, not a guarantee of bead fusion or ligament strength")

def analyze(inp):
    demand(shapely.__version__==PINNED_SHAPELY,"unexpected Shapely runtime; use pinned requirements")
    keys(inp,("schema","section","planned","geometry_tolerance_mm"),("transects",),"input")
    demand(inp["schema"]==SCHEMA,"unsupported input schema")
    tol=number(inp["geometry_tolerance_mm"],"geometry_tolerance_mm",0,2)
    s=obj(inp["section"],"section"); p=obj(inp["planned"],"planned")
    common=("frame","z_mm","pose_sha256","profile_sha256")
    keys(s,common+("model_sha256","solid","required_rois"),label="section")
    keys(p,common+("gcode_sha256","coverage_scope","complete_linear_paths","paths"),label="planned")
    sm=metadata(s,"section"); pm=metadata(p,"planned")
    demand(abs(sm["z_mm"]-pm["z_mm"])<=Z_TOL_MM,"section and planned layer Z mismatch")
    demand(sm["pose_sha256"]==pm["pose_sha256"],"section and planned pose mismatch")
    demand(sm["profile_sha256"]==pm["profile_sha256"],"section and planned profile mismatch")
    shash=digest(s["model_sha256"],"section.model_sha256")
    phash=digest(p["gcode_sha256"],"planned.gcode_sha256")
    demand(p["coverage_scope"]=="part-only","planned coverage requires independently assigned part-only extrusion scope")
    demand(p["complete_linear_paths"] is True,
           "planned path set is incomplete, unsupported, or not explicitly linear")
    budget=[0]
    solid=polygon_set(s["solid"],"section.solid",budget)
    roi=polygon_set(s["required_rois"],"section.required_rois",budget)
    target=solid.intersection(roi)
    demand(target.is_valid and target.area>0,"required ROI contains no CAD material; verify section and placement")
    # Erode by inflated tolerance to conservatively exclude uncertain CAD/ROI
    # boundaries. Polygon approximation and floating GEOS are advisory only.
    core=target.buffer(-(tol+NUMERIC_MARGIN_MM)*CAP_FACTOR,quad_segs=QUADS)
    demand(core.is_valid and core.area>0,"required ROI has no material surviving stated geometric tolerance")
    paths=array(p["paths"],"planned.paths",MAX_PATHS)
    nominal=[]; outer=[]; inner=[]; lines=[]; ids=set(); segments=0
    tx0,ty0,tx1,ty1=target.bounds
    for item in paths:
        keys(item,("id","role","points","width_mm"),label="planned.path")
        pid=identifier(item["id"],"planned.path.id")
        demand(pid not in ids,"duplicate planned path id")
        ids.add(pid)
        role=item["role"]
        demand(isinstance(role,str) and re.fullmatch(r"[A-Za-z0-9_.:/ -]{1,128}",role) is not None and role.strip(),
               "planned.path.role: expected explicit supported label")
        # Scope must already be assigned independently; never count explicitly
        # excluded categories toward permanent material even if caller errs.
        norm=" ".join(role.lower().replace("-"," ").replace("_"," ").split())
        demand(norm in PART_ROLES,"planned.path.role is unknown or excluded from part coverage")
        pts=[point(q,"planned.path.point") for q in array(item["points"],"planned.path.points",MAX_POINTS,2)]
        segments+=len(pts)-1
        demand(segments<=MAX_SEGMENTS,"planned segment budget exceeded")
        w=obj(item["width_mm"],"planned.path.width_mm")
        keys(w,("min","nominal","max"),label="planned.path.width_mm")
        low=number(w["min"],"width.min",.00001,10)
        mid=number(w["nominal"],"width.nominal",.00001,10)
        high=number(w["max"],"width.max",.00001,10)
        demand(low<=mid<=high,"width bounds inverted")
        for a,b in zip(pts,pts[1:]):
            demand(a!=b,"zero length planned path segment")
            line=LineString([a,b])
            # Include only paths near the intended ROI. Width + geometric
            # error margin determine radius; filtering uses same upper radius.
            rhi=(high/2+tol+NUMERIC_MARGIN_MM)*CAP_FACTOR
            demand(math.isfinite(rhi),"invalid footprint radius")
            lx0,ly0,lx1,ly1=line.bounds
            if lx1+rhi<tx0 or lx0-rhi>tx1 or ly1+rhi<ty0 or ly0-rhi>ty1:
                continue
            if target.distance(line)>rhi:
                continue
            rn=mid/2
            rlo=max(0,low/2-tol-NUMERIC_MARGIN_MM)
            outer.append(line.buffer(rhi,quad_segs=QUADS,cap_style="round"))
            nominal.append(line.buffer(rn,quad_segs=QUADS,cap_style="round"))
            if rlo>0:
                inner.append(line.buffer(rlo,quad_segs=QUADS,cap_style="round"))
            lines.append((line,mid))
    cn=unary_union(nominal); co=unary_union(outer); ci=unary_union(inner)
    robust=core.difference(co)
    nominal_gap=target.difference(cn)
    possible=target.difference(ci)
    demand(all(g.is_valid for g in (cn,co,ci,robust,nominal_gap,possible)),"invalid planar overlay; no geometry repair")
    rows,n= find_component_details(robust)
    trs=[]; tr_ids=set()
    planned_transects=array(inp.get("transects",[]),"transects",MAX_TRANSECTS)
    line_index=shapely.STRtree([line for line,_ in lines]) if planned_transects and lines else None
    for item in planned_transects:
        tr=transect_report(item,target,core,lines,tol,line_index)
        demand(tr["id"] not in tr_ids,"duplicate transect id")
        tr_ids.add(tr["id"]); trs.append(tr)
    # Tiny residuals are counted in numerical metrics, not silently removed;
    # components <= 1e-10 mm² don't trigger standalone review.
    review = robust.area>MIN_COMPONENT_AREA_MM2 or any(t["status"]=="ADVISORY_REVIEW" for t in trs)
    unknown = any(t["status"]=="UNKNOWN" for t in trs)
    uncertainty=possible.area>MIN_COMPONENT_AREA_MM2 or nominal_gap.area>MIN_COMPONENT_AREA_MM2
    status="ADVISORY_REVIEW" if review else "ADVISORY_UNKNOWN_DETAIL" if unknown else "ADVISORY_UNCERTAIN" if uncertainty else "ADVISORY_NO_DETECTED_OMISSION"
    report={"schema":REPORT_SCHEMA,
            "status":status,"manufacturing_release":False,
            "meaning":"planned 2D extrusion coverage only; not actual deposits, adhesion, fusion, strength or print qualification",
            "provenance_is_declared_not_authenticated":True,
            "frame":FRAME,**sm,"model_sha256":shash,"gcode_sha256":phash,
            "profile_width_basis":"declared planned widths; not measured deposited polymer",
            "geometry_tolerance_mm":tol,"z_match_tolerance_mm":Z_TOL_MM,
            "floating_geometry_margin_mm":NUMERIC_MARGIN_MM,
            "capsule_quad_segs":QUADS,"capsule_outer_radius_factor":CAP_FACTOR,
            "shapely_version":shapely.__version__,"geos_version":shapely.geos_version_string,
            "path_count":len(paths),"segment_count":segments,"near_required_segments":len(lines),
            "required_area_mm2":target.area,"required_core_area_mm2":core.area,
            "nominal_uncovered_mm2":nominal_gap.area,
            "robust_uncovered_mm2":robust.area,"possible_uncovered_mm2":possible.area,
            "robust_component_count":n,"components_reported":len(rows),
            "area_interpretation":"robust: tolerance-eroded target minus expanded footprints; nominal: nominal target minus nominal polygonal footprints; possible: nominal target minus contracted footprints",
            "numeric_component_reporting_floor_mm2":MIN_COMPONENT_AREA_MM2,
            "component_report_truncated":n>len(rows),"robust_components":rows,"transects":trs}
    return report, (target, robust, possible.difference(robust))

def safe_analyze(inp):
    try:
        return analyze(inp)
    except (Unknown, shapely.errors.GEOSException, ValueError, TypeError, OverflowError, MemoryError, RecursionError) as e:
        return {"schema":REPORT_SCHEMA,"status":"UNKNOWN","manufacturing_release":False,
                "reason":str(e),"meaning":"no conclusion; missing, invalid, unsupported or ambiguous input"}, None

def poly_path(geom):
    def one(coords):
        return "M"+" L".join(f"{x:.6f},{y:.6f}" for x,y,*_ in coords)+" Z"
    return " ".join(one(p.exterior.coords)+" "+" ".join(one(r.coords) for r in p.interiors)
                    for p in components(geom))

def svg(geometries,report):
    target,robust,uncertain=geometries
    x0,y0,x1,y1=target.bounds
    w=x1-x0; h=y1-y0; pad=max(w,h)*.06+.2
    # Y inversion keeps conventional print-bed coordinates while displaying
    # first-quadrant XY. Colors remain diagnostics; never green-pass.
    view=f"{x0-pad:.6f} {-y1-pad:.6f} {w+2*pad:.6f} {h+2*pad:.6f}"
    tag=lambda geom,fill:f'<path d="{poly_path(geom)}" fill="{fill}" fill-rule="evenodd"/>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{view}" role="img">'
            f'<title>TMK planned required-solid coverage, z={report["z_mm"]:.4f} mm, {html.escape(report["status"])}</title>'
            '<g transform="scale(1,-1)">'+tag(target,"#64748b")+tag(uncertain,"#f59e0b")+tag(robust,"#dc2626")+"</g></svg>\n")

def strict_pairs(pairs):
    d={}
    for k,v in pairs:
        demand(k not in d,f"duplicate JSON key {k}")
        d[k]=v
    return d

def read_input(path):
    with path.open("rb") as f: data=f.read(MAX_INPUT_BYTES+1)
    demand(len(data)<=MAX_INPUT_BYTES,"input byte budget exceeded")
    return json.loads(data,object_pairs_hook=strict_pairs,
                      parse_constant=lambda x: (_ for _ in ()).throw(Unknown(f"nonfinite JSON {x}"))), hashlib.sha256(data).hexdigest()

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input",type=Path)
    ap.add_argument("--output",type=Path)
    ap.add_argument("--svg",type=Path)
    args=ap.parse_args(argv)
    try:
        for dest in filter(None,(args.output,args.svg)):
            demand(dest.resolve()!=args.input.resolve(),"output must not overwrite input")
            demand(not dest.exists(),"output path must be new (no stale report overwrite)")
        if args.output and args.svg:
            demand(args.output.resolve()!=args.svg.resolve(),"JSON and SVG outputs must be distinct")
        inp,h=read_input(args.input)
        report,geometries=safe_analyze(inp); report["input_sha256"]=h
        # Optional JSON output independent of optional overlay. Refuse
        # destructive replacement using mode x, even after earlier checks.
        payload=json.dumps(report,indent=2,allow_nan=False)+"\n"
        if args.output:
            with args.output.open("x",encoding="utf-8") as f: f.write(payload)
        else: print(payload,end="")
        if args.svg and geometries is not None:
            with args.svg.open("x",encoding="utf-8") as f: f.write(svg(geometries,report))
        return 2 if report["status"]=="UNKNOWN" else 0
    except (Unknown, OSError, UnicodeError, json.JSONDecodeError, ValueError, RecursionError, MemoryError) as e:
        # Do not write over anything on an unknown execution result.
        print(json.dumps({"schema":REPORT_SCHEMA,"status":"UNKNOWN","manufacturing_release":False,"reason":str(e)}))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
