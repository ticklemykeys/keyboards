"""Flat8 R3.6 right-side local native feature source (engineering only).

The independent controller pocket and local wire bridge are actual authored
profiles, swept as native CadQuery solids; the USB bore uses true capsule
arcs. No imported case or hardware geometry is needed to generate these
negatives. The five mounting stations below are the actual accepted axes,
not a new plate/receiver generator or a left-side mirror.

Static native evidence from the corresponding R3.6 development bodies:
* Compact controller + single USB: 9 strict Boolean operations; 381 prior
  point states preserved; all 292 actual board/header/sled solid bounds
  conservatively covered, minimum margin 0.29999985 mm; own tool residual
  and finite roof-band missing volume each 0 mm³. Raw 823,612 facets.
* Matching 2 mm skin, five integral M4 roots and recesses: 8 strict
  operations; all five roots had positive native skin overlap; zero own
  recess residual and nominal screw/plate solid overlap. Raw 86,850 facets.
* Five body receivers: 7 strict operations, 401 prior states retained.
  All five socket cuts removed actual positive material. All ten ring/roof
  witness solids retained: 0 mm³ missing before/after. Zero residual,
  body/plate or body/nominal-screw overlap. Raw 840,748 facets.
* Local NW-to-controller bridge: 6 strict operations, 431 prior states
  retained; both finite endpoint boxes were already void, 47.25 mm³
  positive native common removed, zero own residual and roof-band missing
  volume. Raw 840,772 facets. Plate and screw clearance inherited by a
  material-subset cut; not independently remeasured after this bridge.
Each stated raw mesh was one component, no boundary/nonmanifold edges,
winding conflicts, duplicate, repeated-vertex or zero-area triangles,
checked independently and by the canonical audit. No mesh repair.

These are scope-limited design observations, not certified physical fit,
wiring capacity, insertion/plug reach, torque, print, or product release.
Earlier rail/roof warnings and wider service-routing holds remain open.
This standalone module recreates the two exact authored profiles only;
it does not bundle body solids or replay the full assembly checks.
Independent local native comparison against the two actual source tools
found 0 mm³ symmetric difference in each direction, for each tool.
Run the isolated tests with python -B -m unittest -v flat8_r36_local_features
from the hardware directory. CadQuery is required for native geometry.
"""
from dataclasses import dataclass
import math
import unittest

import cadquery as cq

# Source coordinates in mm, actual right-side assembly frame. Do not mirror.
M4_STATIONS = (
    ("inner-front", (39.25, -29.0)),
    ("rear-inner", (47.5, 40.5)),
    ("north", (110.25, -41.0)),
    ("front-outer", (173.5, -89.5)),
    ("rear-outer", (174.5, 48.25)),
)
PLATE_SKIN_MM = 2.0
M4_SEAT_Z = 3.188095238095238

CONTROLLER_ROOF = (
    (-10.32, 13.65), (-8.07, 15.9), (-7.17, 15.9),
    (-4.235, 12.965), (-.45, 16.75), (.45, 16.75),
    (4.235, 12.965), (7.17, 15.9), (8.07, 15.9), (10.32, 13.65),
)
BRIDGE_ROOF = ((-1.75, 3.0), (-.25, 4.5), (.25, 4.5), (1.75, 3.0))


@dataclass(frozen=True)
class FloorOpen:
    x0: float
    x1: float
    cy: float
    roof: tuple[tuple[float, float], ...]

    def __post_init__(self):
        vals = (self.x0, self.x1, self.cy, *(v for p in self.roof for v in p))
        if not all(math.isfinite(v) for v in vals) or self.x1 <= self.x0:
            raise ValueError("invalid finite axial span")
        if len(self.roof) < 2 or any(z <= 0 for _, z in self.roof):
            raise ValueError("invalid floor-open roof")
        for (y0, z0), (y1, z1) in zip(self.roof, self.roof[1:]):
            if y1 <= y0 or abs(z1-z0) > y1-y0+1e-9:
                raise ValueError("roof must be ordered and no steeper than 45 degrees")

    @property
    def area(self):
        return sum((y1-y0)*(z0+z1)/2
                   for (y0,z0),(y1,z1) in zip(self.roof,self.roof[1:]))

    def _prism(self, yz):
        wire = cq.Wire.makePolygon(
            [cq.Vector(self.x0, self.cy+y, z) for y,z in yz], close=True)
        return _one(cq.Solid.extrudeLinear(wire, [], cq.Vector(self.x1-self.x0,0,0)))

    def negative(self):
        return self._prism([(self.roof[0][0], 0), (self.roof[-1][0], 0)]
                           + list(reversed(self.roof)))

    def roof_witness(self, low=.05, high=1.2):
        """Finite material to protect above the roof; not a printable part."""
        if not (math.isfinite(low) and math.isfinite(high) and 0 < low < high):
            raise ValueError("invalid witness offsets")
        return self._prism([(y,z+low) for y,z in self.roof]
                           + [(y,z+high) for y,z in reversed(self.roof)])


CONTROLLER = FloorOpen(145.5, 181.3, -40., CONTROLLER_ROOF)
BRIDGE = FloorOpen(141.6, 145.8, -40., BRIDGE_ROOF)
BRIDGE_ROOF_RESERVE = FloorOpen(142.2, 145.3, -40., BRIDGE_ROOF)


def _one(shape):
    if not shape.isValid() or len(shape.Solids()) != 1:
        raise ValueError("expected one valid native solid")
    return shape


def usb_capsule(x0=181.1, x1=184., cy=-40., zc=3.25, width=9., height=3.5):
    """Single native USB throat; keep the source capsule cross section.

    Axial reach is explicitly adjustable independently of the controller.
    No cable overmold relief is introduced here; measure the plug first.
    """
    if (not all(math.isfinite(v) for v in (x0,x1,cy,zc,width,height))
            or x1 <= x0 or not width > height > 0):
        raise ValueError("invalid capsule")
    r, a = height/2, (width-height)/2
    def p(y,z):
        return cq.Vector(x0, cy+y, z)
    wire = cq.Wire.assembleEdges([
        cq.Edge.makeLine(p(-a,zc-r),p(a,zc-r)),
        cq.Edge.makeThreePointArc(p(a,zc-r),p(a+r,zc),p(a,zc+r)),
        cq.Edge.makeLine(p(a,zc+r),p(-a,zc+r)),
        cq.Edge.makeThreePointArc(p(-a,zc+r),p(-a-r,zc),p(-a,zc-r)),
    ])
    return _one(cq.Solid.extrudeLinear(wire,[],cq.Vector(x1-x0,0,0)))


def controller_negative(pocket=CONTROLLER, throat=None):
    """Construct the editable combined local cutter, not a complete case."""
    if throat is None:
        throat = usb_capsule()
    return _one(pocket.negative().fuse(throat))


class LocalFeatureTests(unittest.TestCase):
    def bounds(self, solid, expected):
        b = solid.BoundingBox()
        for got,want in zip((b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax),expected):
            self.assertAlmostEqual(got,want,places=6)

    def test_compact_controller_native(self):
        solid=controller_negative()
        self.bounds(solid,(145.5,-50.32,0.,184.,-29.68,16.75))
        self.assertAlmostEqual(CONTROLLER.roof_witness().Volume(),849.7488,places=5)
        self.assertGreater(solid.Volume(), CONTROLLER.negative().Volume())
        self.assertEqual(len([e for e in usb_capsule().Edges() if e.geomType()=="CIRCLE"]),4)

    def test_bridge_native(self):
        solid=BRIDGE.negative()
        self.bounds(solid,(141.6,-41.75,0.,145.8,-38.25,4.5))
        self.assertAlmostEqual(solid.Volume(),(145.8-141.6)*BRIDGE.area,places=6)
        self.assertAlmostEqual(BRIDGE_ROOF_RESERVE.roof_witness().Volume(),
                               (145.3-142.2)*3.5*1.15,places=6)
        self.assertAlmostEqual(solid.intersect(CONTROLLER.negative()).Volume(),
                               (145.8-145.5)*BRIDGE.area,places=6)

    def test_station_and_invalid_edits(self):
        self.assertEqual(len({xy for _,xy in M4_STATIONS}),5)
        self.assertAlmostEqual(PLATE_SKIN_MM,2.)
        with self.assertRaises(ValueError):
            FloorOpen(0,1,0,((0,2),(1,4)))
        with self.assertRaises(ValueError):
            FloorOpen(1,0,0,BRIDGE_ROOF)
        with self.assertRaises(ValueError):
            usb_capsule(width=3,height=4)
