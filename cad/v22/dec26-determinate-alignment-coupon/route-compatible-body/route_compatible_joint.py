"""UNEXECUTED parametric prototype: routed M4 joint concept R03/R05.
Actual source wire route unchanged. New coupon must be qualified, do not assume
old tested coupon strength or fitted case. Native-only build, no donor geometry.
"""
from dataclasses import dataclass,replace
import math
import cadquery as cq
from determinate import P,box,ex_xz,ex_xy,valid,hardware,cyl,tongue as original_tongue
from reusable_joint import cyl_shell
V=cq.Vector
@dataclass(frozen=True)
class RoutedP(P):
    insert_len:float=6.
    insert_od:float=6.01
    route_top_nominal:float=2.9
    route_preferred_wall:float=.8
    toe_floor:float=4.0
    tongue_deep_end:float=15.0
    shoulder_reach:float=7.95
    rib_min_y:float=-3.0
    root_fillet_r:float=.5
    corner_fillet_r:float=1.0
    edge_chamfer:float=.3
    guide_vertical_end:float=8.5
    y_land_low:float=6.2
    y_land_high:float=8.0
    z_low:float=5.2
    z_high:float=9.5

def ensure(p):
    assert p.angle==45 and p.yaw==20 and p.clearance==.25 and p.insert_len==6 and p.insert_od==6.01
    assert p.toe_floor-p.clearance>=p.route_top_nominal+p.route_preferred_wall
    assert abs(p.toe_floor+p.shoulder_reach+p.seam_gap/2-12.)<1e-10 and p.tongue_deep_end==15. and p.rib_min_y==-3.
    assert p.y_land_low >= p.toe_floor + 2.0 + p.seam_gap/2
    assert p.z_low-1.15 >= p.toe_floor

def tongue(p,clear=False):
    ensure(p);c=p.clearance if clear else 0.;r=p.shoulder_reach+c;g=p.seam_gap/2
    floor=p.toe_floor-c;start=g-c;deep=floor+start+r
    # 45-degree side-owned cantilever starts at the seam-supported root;
    # no arbitrary horizontal cap under the wire or cut-by-reference guard.
    pts=[(start,floor),(-r,deep),(-r,p.tongue_deep_end+c),(-r+8,23.2+c),(1.2,23.2+c),(1.2,floor)]
    core=ex_xz(pts,-8-c,8+c)
    plan=ex_xy([(-r,-5.15-c),(1.2,-7.55-c),(1.2,7.55+c),(-r,5.15+c)],floor-.1,23.3+c)
    shoulder=core.intersect(plan).clean();valid(shoulder)
    # The central/+Y reinforcement is the original tested native tongue section,
    # clipped by a fixed planar design boundary, not subtracted source route.
    # Receiver gets the original clearance and additional .25 Y margin.
    rib=original_tongue(p,clear).intersect(box(-p.reach-c-.1,1.3,p.rib_min_y-c,9.1,0,23.6)).clean();valid(rib)
    q=shoulder.fuse(rib).clean();valid(q);return q

def guide(p,clear=False):
    ensure(p);c=p.clearance if clear else 0.;r=p.y_relief if clear else 0.
    x0=-3.2-c;x1=-2.5-c;x2=.6;root=.05-c;floor=p.toe_floor-c
    # 45-degree lower lead, original upper taper. Same hard negative-Y plane;
    # no assertion of full load until new coupon and actual native contact test.
    deep=floor+root-x0
    xz=[(root,floor),(x0,deep),(x0,p.guide_vertical_end+c),(root,12+c),(x2,12+c),(x2,floor)]
    xy=[(x0,-7.10-c),(x1,-7.45-c),(x2,-7.45-c),(x2,-6.35+r),(x1,-6.35+r),(x0,-6.70+r)]
    q=ex_xz(xz,-7.8,-5.8).intersect(ex_xy(xy,floor-.1,13)).clean();valid(q);return q

def datum_defs(p):
    # Preserve one original +Y low Z land; move negative low land onto new
    # shoulder. Move high land to +Y3.5 on full-depth reinforcement, away
    # from insert/pilot. Actual contact extraction—not nominal coordinates—is gate.
    zvals=[(p.z_low,-6.15,-4.35,p.toe_floor),(4.6,4.35,6.15,2.),(p.z_high,3.0,4.0,2.)]
    zs=[]
    for z,y0,y1,floor in zvals:
        xD=p.seam_gap/2+floor-z;zs.append((z,y0,y1,xD-p.zpad_width,xD))
    return zs,[(-8.85,-7.95),(7.95,8.85)]

def parts(p=None):
    p=p or RoutedP();ensure(p);gap=p.seam_gap/2;stock=box(-p.half_x,p.right_x,-p.half_y,p.half_y,0,p.h)
    C=box(-p.half_x,-gap,-p.half_y,p.half_y,0,p.h);S=box(gap,p.right_x,-p.half_y,p.half_y,0,p.h)
    b=S.fuse(tongue(p),guide(p)).intersect(stock).clean()
    rec=tongue(p,True).fuse(guide(p,True)).clean();a=C.cut(rec).clean()
    zs,xp=datum_defs(p)
    for z,y0,y1,x0,x1 in zs:
        # Left edge of pad starts at the existing ramp plus same .8 discrete pad
        # width; supported root overlap .35 retained, no thin disconnected island.
        b=b.fuse(box(x0,x1+.35,y0,y1,z,z+p.zpad_width+.95)).clean()
        pocket=box(x0-p.clearance,x1+.35+p.clearance,y0-p.clearance,y1+p.clearance,z,z+p.zpad_width+1.3+p.clearance)
        a=a.cut(pocket).clean().fuse(box(x0,x1-.10,y0,y1,z-1.15,z+p.z_tune)).clean()
    # Same Y plane & nominal contact area; shift Z+.4 to reach new guide ramp.
    a=a.fuse(box(-2.0,-.65,-7.45-p.clearance-.10,-7.45,p.y_land_low,p.y_land_high)).clean()
    # Exact original X hard locator planes remain.
    for y0,y1 in xp:a=a.fuse(box(-gap,gap+p.x_tune,y0,y1,p.xstop_z-1.55,p.xstop_z+1.55)).clean()
    valid(a);valid(b);return a,b

def root_blend(b,p):
    # Native concave root at seam face where each lower ramp meets stock.
    # Only select actual straight edges along Y at intended X/Z, never guess edge IDs.
    selected=[];counts={2.:0,p.toe_floor:0}
    for e in b.Edges():
        B=e.BoundingBox()
        if e.geomType()!='LINE' or abs(B.xmin-p.seam_gap/2)>1e-6 or abs(B.xmax-p.seam_gap/2)>1e-6 or B.ylen<.5:continue
        for z in counts:
            if abs(B.zmin-z)<1e-6 and abs(B.zmax-z)<1e-6:selected.append(e);counts[z]+=1
    assert all(counts.values()),('missing root-edge selections',counts)
    q=b.fillet(p.root_fillet_r,selected);valid(q);return q,{'radius_mm':p.root_fillet_r,'native_root_edge_counts':counts,'root_volume_delta_mm3':q.Volume()-b.Volume()}

def external_finish(q,p,owner):
    # External handling corners x extrema/y ends; no seam/datum edge selection.
    x=-p.half_x if owner=='center' else p.right_x
    edges=[]
    for e in q.Edges():
        B=e.BoundingBox()
        if e.geomType()=='LINE' and abs(B.xmin-x)<1e-6 and abs(B.xmax-x)<1e-6 and B.zlen>15 and (abs(B.ymin+p.half_y)<1e-6 or abs(B.ymax-p.half_y)<1e-6):edges.append(e)
    assert len(edges)==2,('outer corner selection',owner,len(edges))
    q0=q;q=q.fillet(p.corner_fillet_r,edges);valid(q)
    # Bottom exposed end edge only; root / bed seam untouched.
    edges=[]
    for e in q.Edges():
        B=e.BoundingBox()
        if e.geomType()=='LINE' and abs(B.xmin-x)<1e-6 and abs(B.xmax-x)<1e-6 and abs(B.zmin)<1e-6 and abs(B.zmax)<1e-6 and B.ylen>5:edges.append(e)
    assert len(edges)==1,('external end chamfer edge selection',owner,len(edges))
    q=q.chamfer(p.edge_chamfer,None,edges);valid(q)
    return q,{'corner_fillet_r_mm':p.corner_fillet_r,'bottom_end_chamfer_mm':p.edge_chamfer,'external_finish_volume_delta_mm3':q.Volume()-q0.Volume()}

def native_feature_tools(p=None):
    p=p or RoutedP();ensure(p);a,b=parts(p);b,blend=root_blend(b,p)
    C=box(-p.half_x,-p.seam_gap/2,-p.half_y,p.half_y,0,p.h);S=box(p.seam_gap/2,p.right_x,-p.half_y,p.half_y,0,p.h)
    access,shaft,pilot,insert_guard,bearing_guard,screw,driver,heater=hardware(p)
    end=p.s+p.n*(p.grip+p.insert_len+p.tip_extra);roof=cyl_shell(p,end)
    return {'p':p,'center_positive':a.cut(C).clean(),'side_positive':b.cut(S).clean(),'center_receiver_cut':C.cut(a).clean(),'side_receiver_cut':S.cut(b).clean(),'access_cut':access,'shaft_cut':shaft,'insert_pilot_cut':pilot,'insert_positive_guard':insert_guard,'bearing_positive_guard':bearing_guard,'roof_guard':roof,'screw_positive':screw,'driver_access':driver,'insert_tool_access':heater,'guide-full':guide(p),'root_blend_receipt':blend}

def make_coupon(p=None):
    p=p or RoutedP();a,b=parts(p);b,_=root_blend(b,p);a,_=external_finish(a,p,'center');b,_=external_finish(b,p,'side');access,shaft,pilot,*_=hardware(p)
    aa=a.cut(access,shaft).clean();bb=b.cut(pilot).clean()
    valid(aa);valid(bb)
    # Source candidate only; no release/export CLI. Needs checked kernel ops,
    # actual bearing/insert support, contact/ramp/slicer/physical qualification.
    return aa,bb
