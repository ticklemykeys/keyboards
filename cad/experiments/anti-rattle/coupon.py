"""Unmarked anti-rattle local coupon, parametric source only; not print release."""
from dataclasses import dataclass, asdict
import math
@dataclass(frozen=True)
class Params:
    G:float=.5       # seated rigid land-to-cover gap; example ONLY
    T:float=1.6      # measured free foam thickness, excludes PSA
    A:float=0.       # actual PSA thickness under foam
    cover:float=2.   # nominal existing thin cover
    pad_d:float=6.
    diam_clear:float=.4
    body_w:float=30.
    body_l:float=20.
    floor_z:float=8.
    mount_pitch:float=18.
    boss_d:float=9.
    screw_clear_d:float=4.4
    insert_pilot_d:float=5.6 # provisional existing measured6 pilot; confirm actual hardware/process
    insert_bore_depth:float=7.2
    lead_chamfer:float=.35
    floor_min:float=1.
    edge_r:float=1.0
    tpu_wall:float=.8
    tpu_base:float=.4
    tpu_slot_w:float=.8
    tpu_taper:float=.85

COMPRESSION=(.20,.25,.30)
def pocket_depth(p,c):
    """At rigid stops: installed foam height G+D-A = T(1-c)."""
    return p.T*(1-c)-p.G+p.A
def compression(p,d):
    return (p.T-(p.G+d-p.A))/p.T
def validate(p,c):
    d=pocket_depth(p,c)
    if not (0<c<1 and 0<=p.A and 0<p.G and d>=0 and p.T>0):
        raise ValueError("nonnegative recess and physical preload required")
    if p.floor_z-d<p.floor_min or p.floor_z+p.G-p.insert_bore_depth<p.floor_min:
        raise ValueError("insufficient stock under recess or insert bore")
    if p.mount_pitch/2-p.boss_d/2 <= (p.pad_d+p.diam_clear)/2:
        raise ValueError("boss intersects pad pocket")
    if p.body_w/2-p.mount_pitch/2-p.boss_d/2<1.0:
        raise ValueError("insufficient outer stock")
    if p.boss_d<=p.insert_pilot_d+2*p.lead_chamfer or p.cover!=2:
        raise ValueError("mount/cover contract")
    return d
def describe(p=Params()):
    return {"scope":"three independent unmarked anti-rattle diagnostic bases sharing one cover design; no CAD execution, print or allocation",
            "parameters":asdict(p),
            "mount":"two M4 clearance holes and rigid backing bosses; no screw/insert change; provisional pilot requires actual hardware check",
            "positions":[{"compression_fraction":c,"recess_depth_mm":validate(p,c),"installed_foam_height_mm":p.G+validate(p,c)-p.A} for c in COMPRESSION],
            "assembly":"same cover, material and M4 screw pair transferred between cells; no compression mixed on one cover. PCB/battery/wires absent.",
            "replaceability":"foam pocket on case side; optional nonconductive PSA on pocket floor only, never plate; no undercuts",
            "tpu":"optional hollow slotted tapered annulus, unqualified force/creep, compare in same pocket with A=0 and actual measured free height",
            "native_executed":False,"part_identity_reserved":False,"print_eligible":False,"release":False}

def _rounded_box(cq,w,l,h,r,z):
    wire=cq.Sketch().rect(w,l).vertices().fillet(r)._faces.Faces()[0].outerWire()
    return cq.Solid.extrudeLinear(wire,[],cq.Vector(0,0,h)).translate((0,0,z))

def _valid(q):
    if not q.isValid() or len(q.Solids())!=1:
        raise ValueError("invalid native coupon solid")
    return q

def build_base(p=Params(),c=.25):
    """One base. +Z upward from print bed. All recesses enter from top.
    Existing M4 insert depth/lead is illustrative; no production negative.
    """
    d=validate(p,c)
    import cadquery as cq
    V=cq.Vector
    q=_rounded_box(cq,p.body_w,p.body_l,p.floor_z,p.edge_r,0)
    # Two coaxial raised hard seating bosses: plate Z datum independent of foam.
    for x in (-p.mount_pitch/2,p.mount_pitch/2):
        boss=cq.Solid.makeCylinder(p.boss_d/2,p.G+.1,V(x,0,p.floor_z-.1))
        q=q.fuse(boss)
    seat=p.floor_z+p.G
    # Insert blind pilot and entry bevel; verify purchased insert and actual screw
    # length after cover thickness; 6mm reach for M4x8 is only nominal.
    for x in (-p.mount_pitch/2,p.mount_pitch/2):
        low=seat-p.insert_bore_depth
        pilot=cq.Solid.makeCylinder(p.insert_pilot_d/2,p.insert_bore_depth+.02,V(x,0,low))
        bevel=cq.Solid.makeCone(p.insert_pilot_d/2,p.insert_pilot_d/2+p.lead_chamfer,
                                 p.lead_chamfer,V(x,0,seat-p.lead_chamfer))
        q=q.cut(pilot,bevel)
    # Recess open to top, ~0.4 mm diametral pad clearance. Shallow pry notch
    # joins the pocket on +Y, clear of the mount axes. No captive undercut.
    if d>0:
        r=(p.pad_d+p.diam_clear)/2
        pocket=cq.Solid.makeCylinder(r,d+.02,V(0,0,p.floor_z-d))
        notch=cq.Solid.makeBox(2.,1.6,d+.02,V(-1.,r-.4,p.floor_z-d))
        chamfer=min(.15,d/2)
        entry=cq.Solid.makeCone(r,r+chamfer,chamfer+.02,V(0,0,p.floor_z-chamfer))
        q=q.cut(pocket,notch,entry)
    return _valid(q.clean())

def build_cover(p=Params()):
    """Shared 2 mm coupon cover. Flat underside on hard seats; simple through
    holes for same M4 socket head, no new full product screw-recess design.
    """
    import cadquery as cq
    q=_rounded_box(cq,p.body_w,p.body_l,p.cover,p.edge_r,0)
    for x in (-p.mount_pitch/2,p.mount_pitch/2):
        q=q.cut(cq.Solid.makeCylinder(p.screw_clear_d/2,p.cover+.02,cq.Vector(x,0,-.01)))
    return _valid(q.clean())

def build_tpu(p=Params()):
    """Removable OPEN-CENTER 95A TPU flexure. No claim of foam-equivalent load.
    Print flat base, taper inward <45°, four open-top slots. No cap/roof.
    """
    import cadquery as cq
    if not (p.T>p.tpu_base and p.tpu_taper<=p.T-p.tpu_base and
            p.pad_d/2-p.tpu_taper-p.tpu_wall>0):
        raise ValueError("invalid flexure taper or wall")
    r=p.pad_d/2;ri=r-p.tpu_wall;rt=r-p.tpu_taper;rit=rt-p.tpu_wall
    q=cq.Workplane("XZ").polyline([(ri,0),(r,0),(r,p.tpu_base),
          (rt,p.T),(rit,p.T),(ri,p.tpu_base)]).close().revolve(360,(0,0),(0,1)).val()
    for angle in (0,90,180,270):
        tool=cq.Solid.makeBox(r+.2,p.tpu_slot_w,p.T-p.tpu_base+.06,
                            cq.Vector(0,-p.tpu_slot_w/2,p.tpu_base+.02)).rotate((0,0,0),(0,0,1),angle)
        q=q.cut(tool)
    return _valid(q.clean())
