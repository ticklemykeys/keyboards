"""Reference-only native purchased fasteners. Never a cutter or thread gauge."""
from dataclasses import dataclass
from math import sqrt
@dataclass(frozen=True)
class M4x8:
    major: float=4.0
    length: float=8.0
    pitch: float=.7
    head_diameter: float=7.0
    head_height: float=4.0
    hex_af: float=3.0
    hex_depth: float=2.0
    # appearance assumptions, not vendor-certified dimensions:
    head_top_chamfer: float=.28
    head_lower_chamfer: float=.12
    hex_mouth_radius: float=1.92
    hex_mouth_depth: float=.25
    minor_diameter: float=3.20
    tip_chamfer: float=.25
    root_overlap: float=.06
    crest_width: float=.08
    root_width: float=.52
    start_center: float=-7.62
    end_center: float=-.42

def screw(p=M4x8(), detailed=True):
    """z=0 underside bearing datum; head +Z, thread -Z. One native BREP.
    Helical crest is an illustrative truncated 60-degree-ish profile, not gauged ISO.
    detailed=False yields same head and real recessed socket plus smooth major shaft.
    """
    import cadquery as cq
    V=cq.Vector
    R=p.head_diameter/2; r=p.major/2
    core=p.minor_diameter/2 if detailed else r
    # Continuous revolved solid, bearing plane kept exact.
    outline=[(0,-p.length),(core-p.tip_chamfer,-p.length),
             (core,-p.length+p.tip_chamfer),(core,0),
             (R-p.head_lower_chamfer,0),(R,p.head_lower_chamfer),
             (R,p.head_height-p.head_top_chamfer),
             (R-p.head_top_chamfer,p.head_height),(0,p.head_height)]
    base=cq.Workplane('XZ').polyline(outline).close().revolve(360,(0,0),(0,1)).val()
    if detailed:
        # Single continuous right-hand solid sweep, not visibility tricks/rings.
        h=cq.Wire.makeHelix(p.pitch,p.end_center-p.start_center,core,
                            center=V(0,0,p.start_center))
        z=p.start_center
        profile=cq.Wire.makePolygon([
            V(core-p.root_overlap,0,z-p.root_width/2),
            V(r,0,z-p.crest_width/2),V(r,0,z+p.crest_width/2),
            V(core-p.root_overlap,0,z+p.root_width/2),
            V(core-p.root_overlap,0,z-p.root_width/2)])
        ridge=cq.Solid.sweep(profile,[],h,makeSolid=True,isFrenet=True)
        base=base.fuse(ridge).clean()
    # Actual blind hex drive. CadQuery polygon diameter is circumscribed.
    socket=cq.Workplane('XY',origin=(0,0,p.head_height-p.hex_depth)).polygon(6,2*p.hex_af/sqrt(3)).extrude(p.hex_depth+.05).val()
    # Round entry relief opens onto six walls of the true blind hex. Bottom remains blind.
    entry=cq.Solid.makeCone(p.hex_mouth_radius, p.hex_mouth_radius-p.hex_mouth_depth,
                             p.hex_mouth_depth,V(0,0,p.head_height),V(0,0,-1))
    q=base.cut(socket,entry).clean()
    if not q.isValid() or len(q.Solids())!=1: raise ValueError("invalid screw reference")
    return q

def measured_insert_visual():
    """Actual owner-observed Ø6.01 × 6.00. Exact prior source visual unchanged."""
    from measured_insert import visual
    return visual()

def short_insert_visual():
    """Nominal Ø6.3 × 4 candidate silhouette ONLY; not owner-measured.
    Kept independent so it can never replace the measured long insert silently.
    """
    from measured_insert import visual, MeasuredInsert
    return visual(MeasuredInsert(length=4.0,max_od=6.3,other_band_od=6.0,
        lead_od=5.3,patterned_span=3.1,first_band=1.2,separator=.4,separator_od=5.3))
