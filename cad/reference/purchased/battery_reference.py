"""EEMB LP653042 photo-based purchased reference; native geometry only on build().
Measured pack envelope remains the independent operative historical model.
No manufacturing, mating, electrical or installed-fit claim.
"""
from dataclasses import dataclass,asdict
from math import pi

@dataclass(frozen=True)
class PackMeasured:
    width:float=29.92
    length:float=43.50
    thickness:float=6.46
    floor_z:float=.35
    photographed_reach_incl_plug:float=78.04

@dataclass(frozen=True)
class Appearance:
    # Photo-based visual approximations, NOT measured/manufacturer dimensions.
    tape_band:float=5.
    seam_inset:float=.65
    seam_thickness:float=.45
    foil_corner_r:float=1.2
    foil_edge_r:float=.35
    taped_end_height:float=3.0
    wire_exit_x:float=12.
    lead_diameter:float=1.15
    lead_pair_width:float=1.8
    bend_radius:float=14.6
    outgoing_straight:float=18.2
    returning_straight:float=6.8
    tape_exit_fold_length:float=1.6
    tape_exit_fold_width:float=3.8
    tape_exit_fold_height:float=2.2
    plug_width:float=6.2
    plug_length:float=7.2
    plug_height:float=4.2
    flange_width:float=6.6
    cavity_width:float=1.35
    cavity_height:float=2.2
    illustrative_pitch:float=1.8

def validate(p,a):
    if min(p.width,p.length,p.thickness,p.photographed_reach_incl_plug)<=0:
        raise ValueError("invalid measured dimensions")
    if not 0<a.tape_band<p.length or not 0<a.seam_inset<p.width/3:
        raise ValueError("invalid pouch details")
    if not (0<a.taped_end_height<p.thickness and 0<a.seam_thickness<p.thickness):
        raise ValueError("invalid material height")
    if not (0<a.lead_diameter<a.lead_pair_width and a.bend_radius>a.lead_pair_width):
        raise ValueError("invalid paired wire appearance")
    if abs(a.illustrative_pitch-a.lead_pair_width)>1e-9:
        raise ValueError("illustrative pin and wire pair pitch differ")
    if not (a.wire_exit_x+(a.tape_exit_fold_width/2)<p.width/2):
        raise ValueError("tape exit fold outside pack width")
    if not (a.flange_width>=a.plug_width and 0<a.cavity_width<a.illustrative_pitch):
        raise ValueError("invalid plug appearance")
    return p,a

def describe(p=PackMeasured(),a=Appearance()):
    validate(p,a)
    centerline=a.outgoing_straight+pi*a.bend_radius+a.returning_straight
    return {
        "scope":"photo-based detailed native visual reference only, not actual supplier geometry or fit",
        "marking_observed":"EEMB LP653042 / 3.7 V / 820 mAh / 3 Wh",
        "measured":asdict(p),
        "photo_estimated_visual_only":asdict(a),
        "observed":"silver gently bulged foil pouch with folded perimeter, amber tape over terminal short end, adjacent red and black insulated wires emerging near one corner, natural white keyed two-position plug with metal retention windows",
        "datum":"same existing pack local axes: X width, Y length, bottom Z=.35 mm; taped end at -Y, leads near +X",
        "lead_reach":"78.04 mm photographed caliper span including plug with lead extended; not measured developed wire length, individual wire length, installed reach or safe bend radius",
        "free_pose_centerline_length_mm":centerline,
        "free_pose_outer_arc_lengths_mm":[centerline-pi*a.lead_pair_width/2,centerline+pi*a.lead_pair_width/2],
        "free_pose":"one illustrative loose return loop; intentionally not the stretched caliper pose or a routed keyboard assembly",
        "terminal_guard_reading_ambiguous_mm":8.58,
        "plug_guard_readings_ambiguous_mm":[11.73,9.52,9.01],
        "connector_identity":"unknown two-position keyed plug, nominal visual pitch only; no JST series/part number, polarization implementation, pin numbering or mating interoperability certified",
        "strain_relief":"observed tape-wrapped exit; small modeled amber nonconductive fold is interpretation, not a bought boot or demonstrated load relief; separate non-clamping wire support and actual pull/bend tests required",
        "clearances":"existing measured_eemb.py pack, noncompression clearance, terminal_guard and plug_guard_service remain unchanged; never replace them with these aesthetic positives",
        "unmeasured":["terminal end wrapped shape and thickness","plug dimensions in seated axes, pin pitch and keying","wire insulation OD and bend/strain relief","actual electrical polarity and mating path"],
        "native_executed":False,"installed_route":False,"physical_fit":False,"print_eligible":False,"release":False
    }

def build(p=PackMeasured(),a=Appearance()):
    validate(p,a)
    import cadquery as cq
    V=cq.Vector
    def valid(s):
        if not s.isValid() or len(s.Solids())!=1:
            raise ValueError("invalid reference solid")
        return s
    def box(x,y,z,w,l,h):
        return cq.Solid.makeBox(w,l,h,V(x,y,z))
    def roundbox(w,l,h,r,z,cx=0.,cy=0.,edge=0.):
        wire=cq.Sketch().rect(w,l).vertices().fillet(r)._faces.Faces()[0].outerWire().translate((cx,cy,z))
        s=cq.Solid.extrudeLinear(wire,[],V(0,0,h))
        if edge:
            es=[e for e in s.Edges() if abs(e.BoundingBox().zlen)<1e-7]
            s=s.fillet(edge,es)
        return valid(s)
    end=-p.length/2.; seam_y=end+a.tape_band; foil_len=p.length-a.tape_band
    mid=p.floor_z+p.thickness/2
    fy=(seam_y+p.length/2)/2
    # Silver bulged pouch + thin perimeter lip. No actual chemistry/foil stack.
    foil=roundbox(p.width-2*a.seam_inset,foil_len-2*a.seam_inset,p.thickness,
                   a.foil_corner_r,p.floor_z,cy=fy,edge=a.foil_edge_r)
    lip=roundbox(p.width,foil_len,a.seam_thickness,a.foil_corner_r,
                  mid-a.seam_thickness/2,cy=fy)
    foil=valid(foil.fuse(lip))
    # Amber terminal wrap, visually thin; actual protected envelope kept separately.
    tape=roundbox(p.width,a.tape_band,a.taped_end_height,.65,
                   mid-a.taped_end_height/2,cy=end+a.tape_band/2,edge=.15)
    # Explicit insulating taped exit fold around two through channels. It is an
    # interpretation of the observed wrap, not a measured sleeve or working clamp.
    fold=roundbox(a.tape_exit_fold_width,a.tape_exit_fold_length+.25,
                  a.tape_exit_fold_height,.28,mid-a.tape_exit_fold_height/2,
                  cx=a.wire_exit_x,cy=end-a.tape_exit_fold_length/2+.125)
    tape=valid(tape.fuse(fold))
    for i in range(2):
        x=a.wire_exit_x+(-.5+i)*a.lead_pair_width
        relief=cq.Solid.makeCylinder(a.lead_diameter/2+.10,
            a.tape_exit_fold_length+.40,V(x,end+.30,mid),V(0,-1,0))
        tape=valid(tape.cut(relief))
    results={"foil-pouch":(foil,"silver"),"amber-terminal-wrap-and-exit-fold":(tape,"amber")}
    # Native circular swept insulation along tangent line/half-circle/line.
    # Two radii create side-by-side leads in the free pose. No physical route implied.
    bend_y=end-a.outgoing_straight; bend_x=a.wire_exit_x-a.bend_radius
    yrear=bend_y+a.returning_straight
    for idx,color in enumerate(("red","black")):
        radius=a.bend_radius+(-.5+idx)*a.lead_pair_width
        start=V(bend_x+radius,end+.12,mid)
        a1=V(bend_x+radius,bend_y,mid)
        am=V(bend_x,bend_y-radius,mid)
        a2=V(bend_x-radius,bend_y,mid)
        finish=V(bend_x-radius,yrear+.5,mid)
        path=cq.Wire.assembleEdges([
            cq.Edge.makeLine(start,a1),
            cq.Edge.makeThreePointArc(a1,am,a2),
            cq.Edge.makeLine(a2,finish)])
        section=cq.Workplane(cq.Plane(origin=start,normal=V(0,-1,0))).circle(a.lead_diameter/2)
        swept=valid(section.sweep(path,isFrenet=True).val())
        results["insulated-"+color+"-lead"]=(swept,color)
    # Two-position natural-polymer plug. All exact details remain unmeasured.
    pcx=bend_x-a.bend_radius; py=yrear; pz=mid-a.plug_height/2
    shell_h=a.plug_height-.45
    housing=roundbox(a.plug_width,a.plug_length,shell_h,.25,pz,cx=pcx,cy=py+a.plug_length/2)
    flange=box(pcx-a.flange_width/2,py,pz,a.flange_width,1.0,shell_h)
    housing=valid(housing.fuse(flange))
    # Native molded raised key/ramp; .08 mm deliberate overlap into shell.
    ramp=cq.Workplane("YZ",origin=(pcx-.9,0,0)).polyline([
        (py+1.2,pz+shell_h-.08),(py+2.5,pz+a.plug_height),
        (py+4.0,pz+a.plug_height),(py+4.4,pz+shell_h-.08)
    ]).close().extrude(1.8).val()
    housing=valid(housing.fuse(ramp))
    for idx in range(2):
        x=pcx+(-.5+idx)*a.illustrative_pitch
        opening=box(x-a.cavity_width/2,py-.05,mid-a.cavity_height/2,
                    a.cavity_width,a.plug_length+.10,a.cavity_height)
        window=box(x-.42,py+4.5,mid+.6,.84,1.55,pz+a.plug_height-mid+.25)
        housing=valid(housing.cut(opening).cut(window))
        # Visible metal tongue, not actual terminal spring or electrical pinout.
        contact=box(x-.38,py+2.2,mid-.4,.76,a.plug_length-2.6,.38)
        results[f"illustrative-terminal-{idx+1}"]=(valid(contact),"metal")
    results["two-position-housing"]=(housing,"natural-polymer")
    return results

