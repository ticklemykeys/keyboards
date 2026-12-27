"""Small native cross-section bridge witness source (unexecuted).
Actual source baseline 16 mm horizontal span; a deliberately proposed 12 mm
span with two additional 45 degree roof slopes and 2 mm roof skin.
No claim of unsupported-print feasibility before actual slicing/print.
"""
from dataclasses import dataclass,asdict
import json
@dataclass(frozen=True)
class Roof:
    name:str
    profile:tuple
    plateau_z:float
    plateau_width:float
    skin:float
    def describe(self):
        return asdict(self)
BASE=Roof("historical-16",((-44,0),(-22,0),(-22,11),(-25,14),(-41,14),(-44,11)),14.,16.,4.)
# Preserve every old bay point, only take extra central roof material above
# z14; do not narrow side/header clearances. Added slopes keep 45 degrees.
# Top surface z18, at least 2 mm nominal material over horizontal bridge.
SHORT=Roof("candidate-12",((-44,0),(-22,0),(-22,11),(-25,14),(-27,16),(-39,16),(-41,14),(-44,11)),16.,12.,2.)
def plan():
    return {"scope":"roof coupon source-only; no native, print or identity",
            "profiles":[x.describe()for x in (BASE,SHORT)],
            "coupon_external_mm":[26,20,18],
            "stock_x":[-46,-20],"stock_y":[-30,-10],
            "bridge_axis":"X; actual coupon slicer must confirm",
            "case_scope":"historical USB bay unchanged; candidate not yet case-integrated",
            "print_eligible":False,"physical_release":False}
def build(native,roof):
    """Native review-only shape; caller must first complete separate runtime review.
    Actual extrusion uses same source wire and source Z0 print datum.
    Local Y length20 > baseline span16. Deliberately through-cut at both ends.
    """
    if roof not in (BASE,SHORT):raise ValueError("unsupported roof profile")
    if roof==BASE:
        tool=native.bay_profile(-30.1,-9.9)
    else:
        wire=native.cq.Wire.makePolygon([native.V(x,-30.1,z)for x,z in roof.profile],close=True)
        tool=native.validated(native.cq.Solid.extrudeLinear(wire,[],native.V(0,20.2,0)))
        old=native.bay_profile(-30.1,-9.9)
        # Actual legacy cavity must be a subset of the redesigned cavity.
        native.empty(native.op("cut",old,tool,"roof-candidate-lost-old-clearance"),"roof-candidate-lost-old-clearance")
    stock=native.box(-46,-30,0,26,20,18)
    return native.op("cut",stock,tool,"roof-coupon-"+roof.name,True)
if __name__=="__main__":print(json.dumps(plan(),indent=2))
