"""Macro15 2 mm hatchless service plate, UNMARKED-NOT-PRINT.

Source-only engineering bridge. It reproduces the accepted plate recipe
without an imported case, old door, reference model, or generated mesh.
The case itself and its five existing receiver axes are not modified here.
The original immutable full-assembly execution wrapper and its actual proof
remain the authority. This extracted bridge has not been independently
native-replayed against that candidate; formula parity is analytical, not
BRep equality. The formula arithmetic was independently evaluated, matching
all three historical native masses within 1e-8 mm³. The supplied Python
unit tests and native standalone replay are pending executor availability.
Pass the caller's strict, non-destructive native Boolean adapter (fuse,
cut, common methods accepting two solids and a label). No heal, fallback,
fuzzy adjustment, or hidden clearance is performed in this module.

Historical scoped static evidence (not a production release): native plate
34274.19467105847 mm³ skin, 35789.52225256341 mm³ after integral bosses,
34455.93057008088 mm³ finished. Nine strict operations on the local
assembly candidate were clear; exact recess residual, original-body,
nominal screw, battery/terminal, power-holder/grip material overlap were
all zero. 125 finite material witnesses retained. Both raw orientations
had 10502 triangles, one component, zero boundary/nonmanifold/duplicate/
degenerate/winding-conflict counts. The print-normal screen still found
159.07186709347937 mm² downward over 45°, including 141.3130973372572 mm²
near-horizontal roof. No torque, stiffness, service withdrawal, tilt fit,
anti-rattle, support-free print, or physical qualification is inferred.
The front-left support gap remains; future anti-rattle or additional
mounts need their own body/plate fit proof. No part ID has been allocated;
do not print or distribute as a qualified part.

Run formula-only checks with python -B -m unittest -v macro15_hatchless_plate.
The native bridge requires CadQuery 2.7 / OCP 7.8.1, and the strict adapter.
"""
from dataclasses import dataclass
import math
import unittest

# Assembly frame millimetres. Four cover receivers plus the old door station.
MOUNTS = ((-38.0, 49.5), (38.0, 49.5), (10.0, -83.5),
          (49.0, -83.5), (44.5, -53.5))
RESET = (-5.0, -80.5)


@dataclass(frozen=True)
class Profile:
    width: float = 116.0
    length: float = 148.0
    center_x: float = -1.0
    center_y: float = -17.0
    corner_radius: float = 6.0
    bottom_z: float = -2.0
    skin_top: float = 0.0
    boss_radius: float = 5.25
    boss_top: float = 3.5
    root_overlap: float = 0.15
    seat_z: float = 2.45
    head_bore_d: float = 7.5
    entry_chamfer: float = 0.4
    shaft_bore_d: float = 4.5
    reset_radius: float = 6.4
    overcut: float = 0.1

    def __post_init__(self):
        if not all(math.isfinite(v) for v in vars(self).values()):
            raise ValueError("nonfinite plate parameter")
        if not (0 < 2*self.corner_radius < min(self.width, self.length)):
            raise ValueError("invalid rounded stock")
        if not (self.bottom_z < self.skin_top < self.seat_z < self.boss_top):
            raise ValueError("invalid bearing datum")
        if not 0 < self.root_overlap < self.skin_top-self.bottom_z:
            raise ValueError("boss must overlap positive skin material")
        if not (self.bottom_z+self.entry_chamfer < self.seat_z
                and 0 < self.entry_chamfer
                and 0 < self.shaft_bore_d < self.head_bore_d
                and self.mouth_d/2 < self.boss_radius):
            raise ValueError("invalid M4 counterbore profile")
        if not (self.reset_radius > 0 and self.overcut > 0):
            raise ValueError("invalid reset/recess relief")

    @property
    def mouth_d(self):
        return self.head_bore_d+2*self.entry_chamfer

    @property
    def skin_volume(self):
        return (self.width*self.length-(4-math.pi)*self.corner_radius**2)*(self.skin_top-self.bottom_z)

    @property
    def boss_volume(self):
        return len(MOUNTS)*math.pi*self.boss_radius**2*(self.boss_top-self.skin_top)

    @property
    def recess_volume(self):
        r = self.head_bore_d/2
        s = self.shaft_bore_d/2
        rc = self.mouth_d/2
        # The 45 degree entry cone, head bore, and shaft through the seat.
        single = (math.pi*self.entry_chamfer*(rc**2+rc*r+r**2)/3
                  + math.pi*r**2*(self.seat_z-self.bottom_z-self.entry_chamfer)
                  + math.pi*s**2*(self.boss_top-self.seat_z))
        return len(MOUNTS)*single+math.pi*self.reset_radius**2*(self.skin_top-self.bottom_z)

    @property
    def finished_volume(self):
        return self.skin_volume+self.boss_volume-self.recess_volume


SOURCE = Profile()


def _one(q):
    from OCP.BRep import BRep_Tool
    ss = q.Solids()
    if not q.isValid() or len(ss) != 1:
        raise ValueError("expected one valid native solid")
    shells = ss[0].Shells()
    if len(shells) != 1 or not BRep_Tool.IsClosed_s(shells[0].wrapped):
        raise ValueError("expected one closed shell")
    return ss[0]


def _box(q):
    b=q.BoundingBox()
    return (b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax)


def _group(solids):
    import cadquery as cq
    boxes=list(map(_box,solids))
    for i,a in enumerate(boxes):
        for b in boxes[i+1:]:
            if max(max(a[k]-b[k+3],b[k]-a[k+3]) for k in range(3)) <= 0:
                raise ValueError("independent compound bounds overlap")
    return cq.Compound.makeCompound(solids)


def make_skin(p=SOURCE):
    """Native rounded skin only. No battery hatch/tab or underside plate chamfer."""
    import cadquery as cq
    wire=(cq.Sketch().rect(p.width,p.length).vertices().fillet(p.corner_radius)
          ._faces.Faces()[0].outerWire().translate((p.center_x,p.center_y,p.bottom_z)))
    return _one(cq.Solid.extrudeLinear(wire,[],cq.Vector(0,0,p.skin_top-p.bottom_z)))


def m4_recess(p=SOURCE,xy=(0.0,0.0)):
    """Revolved cylindrical cap-screw recess, 45° entry, flat bearing seat."""
    import cadquery as cq
    r=p.head_bore_d/2; rc=p.mouth_d/2; s=p.shaft_bore_d/2
    z=p.bottom_z; b=p.seat_z; t=p.boss_top; e=p.overcut
    profile=[(0,z-e),(rc,z-e),(rc,z),(r,z+p.entry_chamfer),
             (r,b),(s,b),(s,t+e),(0,t+e)]
    return _one(cq.Workplane("XZ").polyline(profile).close().revolve(
        360,(0,0),(0,1)).val().translate((xy[0],xy[1],0)))


def make_tools(p=SOURCE):
    """Return disjoint positive boss and subtractive recess/reset compounds."""
    import cadquery as cq
    bosses=[_one(cq.Solid.makeCylinder(
        p.boss_radius,p.boss_top-p.skin_top+p.root_overlap,
        cq.Vector(x,y,p.skin_top-p.root_overlap))) for x,y in MOUNTS]
    cuts=[m4_recess(p,xy) for xy in MOUNTS]
    cuts.append(_one(cq.Solid.makeCylinder(
        p.reset_radius,p.skin_top-p.bottom_z+2*p.overcut,
        cq.Vector(*RESET,p.bottom_z-p.overcut))))
    return _group(bosses),_group(cuts)


def build_native_plate(native,p=SOURCE):
    """Use the caller's strict adapter; only a plate, no case cuts or export."""
    skin=make_skin(p)
    bosses,cuts=make_tools(p)
    fused=_one(native.fuse(skin,bosses,"five integral M4 bosses over positive skin"))
    plate=_one(native.cut(fused,cuts,"five source M4 cap recesses and reset access"))
    residue=native.common(plate,cuts,"plate own native recess residual")
    if residue.Solids():
        raise ValueError("nonzero recess residual material")
    for actual,expected in ((skin.Volume(),p.skin_volume),
                            (fused.Volume(),p.skin_volume+p.boss_volume),
                            (plate.Volume(),p.finished_volume)):
        if not math.isclose(actual,expected,rel_tol=0,abs_tol=1e-5):
            raise ValueError("native volume differs from independent plate formula")
    return plate


class PlateFormulaTests(unittest.TestCase):
    def test_source_dimensions_and_mass_balance(self):
        self.assertEqual((SOURCE.width,SOURCE.length,SOURCE.bottom_z),(116,148,-2))
        self.assertEqual(len(set(MOUNTS)),5)
        self.assertAlmostEqual(SOURCE.mouth_d,8.3)
        self.assertAlmostEqual(SOURCE.boss_top-SOURCE.seat_z,1.05)
        self.assertAlmostEqual(SOURCE.boss_radius-SOURCE.head_bore_d/2,1.5)
        self.assertAlmostEqual(SOURCE.skin_volume,34274.19467105847,places=6)
        self.assertAlmostEqual(SOURCE.skin_volume+SOURCE.boss_volume,35789.52225256341,places=6)
        self.assertAlmostEqual(SOURCE.finished_volume,34455.93057008088,places=6)

    def test_refuse_invalid_root_or_recess(self):
        for kwargs in ({"root_overlap":0},{"head_bore_d":12},{"seat_z":3.5},
                       {"corner_radius":60}):
            with self.assertRaises(ValueError):
                Profile(**kwargs)
