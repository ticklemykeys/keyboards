"""Opt-in Joined54 common6 plate tool source, no body or build authorization.

SPDX-License-Identifier: CERN-OHL-S-2.0
Original TickleMyKeys native plate boss/recess source by Waylon Walker,
as preserved in the original mechanical source archives. The reusable
primitive definitions below are exact selected source fragments, not new
geometry. Public historical author source/license scope is preserved;
external CadQuery, OCP and NumPy retain their own licenses.

This module provides only unqualified station positive-boss and negative-recess
native tools. It performs no application to a plate or case, no export, and
no release/part allocation. The full experimental build evidence is separate.
"""
from dataclasses import dataclass
from math import atan2, tan, sin, cos
import numpy as np
import cadquery as cq
V = cq.Vector

def valid(s):
 assert s.isValid() and len(s.Solids())==1
 return s

def norm(v):return float(np.linalg.norm(v))

def unit(v):return v/norm(v)

def vec(v):return V(float(v[0]),0,float(v[1]))

def revolve(points,radii):
 pts=[np.array(q,dtype=float) for q in points];a=[];b=[];arcs=[]
 for i,q in enumerate(pts):
  r=radii.get(i,0.)
  if not r:a.append(q);b.append(q);arcs.append(None);continue
  u=unit(q-pts[i-1]);v=unit(pts[(i+1)%len(pts)]-q);theta=atan2(u[0]*v[1]-u[1]*v[0],u@v);t=r*tan(abs(theta)/2);h=q-u*t;e=q+v*t;sign=1 if theta>0 else -1
  c=h+np.array([-u[1],u[0]])*r*sign;m=c+np.array([cos(theta/2)*(h-c)[0]-sin(theta/2)*(h-c)[1],sin(theta/2)*(h-c)[0]+cos(theta/2)*(h-c)[1]])
  assert abs(norm(e-c)-r)<1e-8
  a.append(h);b.append(e);arcs.append(cq.Edge.makeThreePointArc(vec(h),vec(m),vec(e)))
 es=[]
 for i in range(len(pts)):
  if norm(a[i]-b[i-1])>1e-8:
   assert (a[i]-b[i-1])@unit(pts[i]-pts[i-1])>-1e-8
   es.append(cq.Edge.makeLine(vec(b[i-1]),vec(a[i])))
  if arcs[i]:es.append(arcs[i])
 w=cq.Wire.assembleEdges(es);assert w.isValid() and w.IsClosed()
 return valid(cq.Solid.revolve(w,[],360,V(0,0,0),V(0,0,1)))

@dataclass(frozen=True)
class Boss:
 outside_r:float=5.5
 height:float=5.5
 top_r:float=3.8
 base_bevel:float=.25
 fillet:float=.2
 lower_bore_r:float=3.75
 bore_shoulder_z:float=1.6
 bore_taper_a:float=.6
 bore_taper_b:float=1.875
 bore_taper_b_reference_z:float=2.
 bore_top_r:float=2.25
 bore_top_angle_deg:float=6.
 base_thickness:float=3.
 bottom_chamfer:float=.5

@dataclass(frozen=True)
class PlateRecess:
    plate_bottom:float=-2.0
    seat_z:float=2.45
    boss_top:float=3.5
    head_bore_d:float=7.5
    entry_chamfer:float=.4
    shaft_bore_d:float=4.5
    overcut:float=.1
    @property
    def mouth_d(self):return self.head_bore_d+2*self.entry_chamfer

def plate_m4_recess(p=PlateRecess(),xy=(0.,0.)):
    r=p.head_bore_d/2;rc=r+p.entry_chamfer;s=p.shaft_bore_d/2;z=p.plate_bottom;b=p.seat_z;t=p.boss_top;e=p.overcut
    assert s<r and p.entry_chamfer>0 and z+p.entry_chamfer<b<t and e>0
    profile=[(0,z-e),(rc,z-e),(rc,z),(r,z+p.entry_chamfer),(r,b),(s,b),(s,t+e),(0,t+e)]
    q=cq.Workplane('XZ').polyline(profile).close().revolve(360,(0,0),(0,1)).val().translate((xy[0],xy[1],0))
    assert q.isValid() and len(q.Solids())==1
    return q

def positive(p=Boss()):
 r=p.outside_r;h=p.height;rr=p.top_r;z=h-r+rr
 # Local disk is fully contained in global plate after union; root R.2 joins actual top.
 pts=[(0,-.3),(r+1.5,-.3),(r+1.5,0),(r+p.base_bevel,0),(r,p.base_bevel),(r,z),(rr,h),(0,h)]
 return revolve(pts,{i:p.fillet for i in [3,4,5,6]})


@dataclass(frozen=True)
class Common6PlateProfile:
    """Explicit experimental profile, no imported/donor geometry."""
    plate_thickness: float
    seat_z: float
    boss_height: float
    boss_top_r: float
    screw_length: float
    insert_length: float
    insert_od: float
    nominal_engagement: float

def common6_plate_profile(location):
    """Select the admitted nominal *plate* tool dimensions, not fit certification."""
    if location == "front-center":
        return Common6PlateProfile(2.0, 2.35, 3.75, 4.25, 8.0, 6.0, 6.01, 5.0)
    if location == "rear":
        return Common6PlateProfile(2.0, 2.35, 3.75, 4.40, 8.0, 6.0, 6.01, 4.25)
    raise ValueError("explicit front-center or rear profile required")

def make_common6_plate_tools(location):
    """Return unqualified native positive/negative tools at the local XY origin.

    Caller owns source-specific stock admission, translations, boolean,
    local signed/global, exchange/raw, host and physical checks. No cutting
    or release is implied. Do not infer a receiver/insert bore from this tool.
    """
    if not __debug__:
        raise RuntimeError("optimized Python refused; source primitive assertions required")
    p = common6_plate_profile(location)
    boss = positive(Boss(height=p.boss_height, top_r=p.boss_top_r,
                         base_thickness=p.plate_thickness))
    recess = plate_m4_recess(PlateRecess(seat_z=p.seat_z, boss_top=p.boss_height))
    return boss, recess
