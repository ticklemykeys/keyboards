"""Measured-parameter, flat two-slot wire-tie restraint fit coupon only.
No nominal purchased tie/wire dimensions guessed, no case attachment claimed.
"""
from dataclasses import dataclass,asdict
from math import isfinite
@dataclass(frozen=True)
class Measured:
 bundle_width:float
 bundle_height:float
 tie_width:float
 tie_thickness:float
 wire_min_bend_radius:float
 service_slack:float
 # Design clearances and minimum structural land, not measured hardware.
 slot_clearance:float=.4
 edge_land:float=2.
 plate_thickness:float=2.
 bundle_side_clearance:float=.5
 def validate(self):
  actual=(self.bundle_width,self.bundle_height,self.tie_width,self.tie_thickness,self.wire_min_bend_radius,self.service_slack)
  if not all(type(x) in (int,float)and isfinite(x)and x>0 for x in actual):raise ValueError("actual positive measured wire/tie/slack dimensions required")
  if (self.slot_clearance,self.edge_land,self.plate_thickness,self.bundle_side_clearance)!=(.4,2.,2.,.5):raise ValueError("unedited coupon design parameters required")
  if self.tie_thickness+self.slot_clearance<.8:raise ValueError("slot less than two nominal .4 nozzle widths")
  if self.service_slack<2*self.wire_min_bend_radius:raise ValueError("insufficient measured slack for even one bend diameter")
  return self
def plan(p):
 p.validate();slot_w=p.tie_thickness+p.slot_clearance;slot_l=p.tie_width+p.slot_clearance
 center=p.bundle_width/2+p.bundle_side_clearance+slot_w/2
 width=2*(center+slot_w/2+p.edge_land);length=slot_l+2*p.edge_land
 if max(width,length)>40:raise ValueError("not a compact local restraint fit test")
 return {'status':'measured-config-only, no actual native or physical fit','parameters':asdict(p),
         'base_mm':[width,length,p.plate_thickness],'slot_xy':[[-center,0.],[center,0.]],'slot_wh':[slot_w,slot_l],
         'nominal_base_width_within_22mm_bay':width<=22.,'case_installation_proven':False,
         'scope':'wire tie loop around insulated real bundle on standalone test plate; eventual cover underside/strain/slack/withdrawal clearance separate','print_eligible':False,'part_identity_reserved':False}
def build(native,p):
 q=plan(p);w,l,t=q['base_mm'];sw,sl=q['slot_wh']
 base=native.rounded(w,l,min(1.,min(w,l)/3),0,t)
 for i,(x,y)in enumerate(q['slot_xy']):
  cut=native.rounded(sw,sl,min(sw,sl)*.4,-.1,t+.2,x,y)
  base=native.op('cut',base,cut,f'wire-tie test slot {i}',True)
 return base # local physical fit coupon only; no export or actual case location
