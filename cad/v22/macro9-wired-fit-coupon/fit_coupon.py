"""Compact wired controller fit-coupon source only, no import-time CAD.
First qualify the existing four-position end-down rail and actual strips;
then cold native local bay/carrier/keeper guard review. No product edits.
"""
from dataclasses import dataclass,asdict
from pathlib import Path
import hashlib,importlib.util,json,math,sys
ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
HEADER="cad/v22/dec26-nrf-four-strip-sled/round_header_native_v2.py"
RESET_POS="cad/v22/dec26-macro9-lower-service-replay/source/reset_positive.py"
RESET_NEG="cad/v22/dec26-macro9-lower-service-replay/source/center_tools.py"
def need(ok,msg):
 if not ok:raise ValueError(msg)
def read_pins():return json.loads((HERE/'source-pins.json').read_text())
def verify(repo):
 r=Path(repo).resolve();pins=read_pins()['actual_dependencies']
 for path,rec in pins.items():
  q=r/path;need(q.is_file()and q.resolve()==q and q.is_relative_to(r),'untrusted source path')
  b=q.read_bytes();need(hashlib.sha256(b).hexdigest()==rec['sha256']and hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==rec['git_blob'],'source bytes changed '+path)
 return pins
def load_native(repo,path,name):
 p=Path(repo).resolve()/path;need(name not in sys.modules,'preloaded native dependency')
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m)
 need(Path(m.__file__).resolve()==p,'source import changed');return m
@dataclass(frozen=True)
class Fit:
 center_x:float=-33.
 first_y:float=-38.14
 pitch:float=2.54
 positions:int=13
 row_spacing:float=15.24
 strip_width:float=2.60
 male_h:float=2.50
 female_h:float=3.
 pin_d:float=.56
 mating_gap:float=.75
 female_tail:float=2.8
 board_top:float=4.2
 pad_standoff:float=.08
 rail_width:float=4.8
 xy_clear:float=.12
 z_clear:float=.10
 lip:float=.60
 slot:float=1.80
 front_stop:float=.40
 rear_gap:float=.15
 bay_front:float=-40.0 # historical; explicit candidate -40.2 only (coupon, not product)
 bay_end:float=-3.0
 roof:float=14.0
 port_profile:str="historical-13"
 @property
 def xs(self):return (self.center_x-self.row_spacing/2,self.center_x+self.row_spacing/2)
 @property
 def ys(self):return tuple(self.first_y+i*self.pitch for i in range(self.positions))
 @property
 def male_face(self):return self.board_top+self.pad_standoff+self.male_h
 @property
 def female_base(self):return self.male_face+self.mating_gap
 @property
 def female_top(self):return self.female_base+self.female_h
 @property
 def tail_tip(self):return self.female_top+self.female_tail
 @property
 def front(self):return self.ys[0]-self.pitch/2-self.xy_clear-self.front_stop
 @property
 def end(self):return self.ys[-1]+self.pitch/2+.4
 @property
 def stop_y(self):return self.ys[-1]+self.pitch/2+self.rear_gap
 @property
 def core_lo(self):return self.female_base-self.z_clear-self.lip
 @property
 def core_hi(self):return self.female_top+self.z_clear+self.lip
 def validate(self):
  need(self in (Fit(),Fit(bay_front=-40.2,port_profile="candidate-13.6-peaked")),'only historical and deliberate local mouth-clearance coupon supported')
  return self
# Exact old source upper profile; lower carrier deliberately modified to
# mount on 2 mm cover, not fuse lower capture into monolithic body.
USB_PEAK=((-39.8,-.1),(-26.2,-.1),(-26.2,6.75),(-30.3,10.85),(-35.7,10.85),(-39.8,6.75))
UP=((-44.15,11),(-43.25,11),(-43.25,11.25),(-42.5,12),(-41,14),(-44.15,14.2))
SIDE=(( -44.15,6.83),(-43.25,6.83),(-43.25,11),(-44.15,11))
LOW=((-43.8,0),(-42.6,0),(-42.6,4.77),(-42.42,6.50),(-42.42,6.63),(-43.8,6.63))
REAR=((-43.8,0),(-42.6,0),(-42.6,4.77),(-42.42,6.50),(-42.42,9),(-43.8,9))
def mirrored(poly):return tuple((-66-x,z)for x,z in poly)
def metadata(repo=ROOT,f=Fit()):
 f.validate();pins=verify(repo);return {'status':'source_only_fit_coupon','scope':'actual historical no-ear core and header source plus proposed cover-backed local cartridge; not product',
 'fit':asdict(f),'source_dependencies':pins,'header_axes_x':f.xs,'header_axes_y':f.ys,
 'stack_z':{'male_face':f.male_face,'female_base':f.female_base,'female_top':f.female_top,'tail_tip':f.tail_tip,'roof_clearance_nominal':f.roof-f.tail_tip},
 'core':{'width_mm':f.row_spacing+f.rail_width,'span_mm':f.end-f.front,'front_y':f.front,'end_y':f.end,'z_min':f.core_lo,'z_max':f.core_hi,'keeper_stop_y':f.stop_y,'front_bay_gap_mm':f.front-f.bay_front,'keeper_rear_gap_mm':f.bay_end-(f.stop_y+1.35)},
 'capture':{'upper':UP,'side':SIDE,'cover_lower':LOW,'cover_rear':REAR,'upper_guide_side_gap_nominal':round((-43.02)-(-43.25),2),'cover_rail_support_gap_nominal':round(f.core_lo-6.63,2),'design':'candidate only; fixed body upper guides, removable cover lower support, core/keeper placed before insertion'},
 'port':{'historical_front_left':[-39.5,-26.5,-42.2,-39.7,-.1,7.9],'previous_nominal_plug_guard':[-39.6,-26.4,-59.7,-39.71,.2,6.6],'candidate_peaked_profile':USB_PEAK,'historical_nominal_plug_side_gap_mm':-.1,'candidate_nominal_plug_side_gap_mm':.2,'selected_profile':f.port_profile,'actual_plug_measured':False},
 'reset':{'local_source_pair':'original native holder/tool, R6 blend omitted','historic_rear_candidate_xyz':[-24,40,6.35],'ear_yaw_deg':-90,'placement':'not accepted; no case reset cut','purchased_actuator_measured':False},
 'tail_witness':{'nominal_guard_d':1.25,'z':[11.33,12.63],'rear_two_local_approaches':{'x':f.xs,'y':[f.ys[-1],-3.2],'z':11.98,'guard_d':.8},'scope':'no completed exit, wire service loop or strain relief geometry; actual OD and bend radius required'},
 'print_eligible':False,'physical_release':False,'native_executed':False,'part_identity_reserved':False}
def rr(cq,w,l,r,z0,z1,x,y):
 return cq.Workplane('XY').box(w,l,z1-z0).edges('|Z').fillet(r).val().translate((x,y,(z0+z1)/2))
def box(cq,x0,x1,y0,y1,z0,z1):
 need(x0<x1 and y0<y1 and z0<z1,'invalid source box')
 return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))
def core_no_ears(cq,header,S,f):
 """Exact with_mounts=False operative source branch; legacy imported mount
 stock/link branch intentionally eliminated. Same feature chronology."""
 f.validate();h=header.Header(mating_face_gap=.75,center_x=-33,first_y=-38.14)
 lo=h.female_base-f.z_clear-f.lip;hi=h.female_top+f.z_clear+f.lip
 need(lo>=h.male_face+.049,'carrier male lip clearance')
 front=h.ys[0]-h.pitch/2-f.xy_clear-f.front_stop;end=h.ys[-1]+h.pitch/2+.4;span=end-front;rrw=f.rail_width
 rails=[rr(cq,rrw,span,.16,lo,hi,x,(front+end)/2)for x in h.xs]
 bar=box(cq,h.xs[0]+rrw/2-.18,h.xs[1]-rrw/2+.18,-38.2-.7,-38.2+.7,hi-.65,hi)
 main=S(rails[0].fuse(rails[1],bar).clean())
 pocket=[];slot=[];service=[];px=h.width/2+f.xy_clear
 for x in h.xs:
  pocket.append(box(cq,x-px,x+px,front+f.front_stop,max(-39,end+40),h.female_base-f.z_clear,h.female_top+f.z_clear))
  slot.append(box(cq,x-f.slot/2,x+f.slot/2,front+f.front_stop,max(-39,end+40),h.male_face+.02,hi+.1))
  service.append(box(cq,x-h.width/2-.2,x+h.width/2+.2,front-.3,end+.1,-.2,h.male_face+.03))
 main=S(main.cut(*pocket,*slot,*service).clean())
 sy=h.ys[-1]+h.pitch/2+f.rear_gap
 stops=[box(cq,x-rrw/2,x+rrw/2,sy,sy+.8,h.female_base-.1,8.)for x in h.xs]
 bridge=box(cq,h.xs[0]-rrw/2,h.xs[1]+rrw/2,sy+.55,sy+1.35,7.2,8.)
 keeper=S(stops[0].fuse(stops[1],bridge).clean())
 keeper=S(keeper.intersect(box(cq,h.center_x-20,h.center_x+20,sy-.02,.1+10,lo-2,hi+2)).clean())
 keeper=S(keeper.cut(main).clean());return main,keeper
def four_contact_coupons(native,repo=ROOT):
 """Exact source 4-pin rail and three open slip-on gap gauges. End-down
 orientation comes from actual historical independent support check. No export.
 """
 verify(repo);header=load_native(repo,HEADER,"macro9_header_coupon_source");cq=native.cq
 h=header.Header(positions=4,center_x=0,first_y=0,mating_face_gap=.75);f=Fit()
 lo=h.female_base-f.z_clear-f.lip;hi=h.female_top+f.z_clear+f.lip
 front=h.ys[0]-h.pitch/2-f.xy_clear-f.front_stop;end=h.ys[-1]+h.pitch/2+.4
 q=rr(cq,f.rail_width,end-front,.16,lo,hi,0,(front+end)/2);px=h.width/2+f.xy_clear
 q=native.validated(q.cut(box(cq,-px,px,front+f.front_stop,end+1,h.female_base-f.z_clear,h.female_top+f.z_clear),box(cq,-f.slot/2,f.slot/2,front+f.front_stop,end+1,h.male_face+.02,hi+.1)).clean())
 q=q.rotate((0,0,0),(1,0,0),90);q=q.translate((0,0,-q.BoundingBox().zmin))
 parts={"4pin-rail-end-down":native.validated(q)}
 for gap in (.5,.75,1.):
  g=native.validated(box(cq,-1.3,1.3,-1.27,8.89,0,gap).cut(box(cq,-.7,.7,-1.5,8.25,-.1,gap+.1)).clean())
  parts[f"gap-{gap:.2f}"]=g
 return parts # review geometry only; every printed role needs separate registry/mark
def local_fixture(native,f=Fit(bay_front=-40.2,port_profile="candidate-13.6-peaked"),repo=ROOT):
 """Deliberate local coupon; actual original body never altered.
 New guide/carrier positive shapes unexecuted, no source donor geometry.
 """
 f.validate();verify(repo);cq=native.cq;S=native.validated
 hmod=load_native(repo,HEADER,"macro9_compact_header_source")
 h=hmod.Header(mating_face_gap=.75,center_x=-33,first_y=-38.14)
 core,keeper=core_no_ears(cq,hmod,S,f)
 # Actual full stock exterior cropped to controller bay fixture only, not
 # the adjacent functional key stock. No full keyboard geometry claimed.
 stock=native.rounded(92,84,5,0,18)
 crop=box(cq,-46,-20,-42.1,-2.8,0,18)
 body=native.op("common",stock,crop,"fixture stock crop",True)
 bay=native.bay_profile(f.bay_front,-3)
 if f.port_profile=="historical-13":
  usb=native.op("common",native.bay_profile(-42.2,-39.7),native.box(-39.5,-42.2,-.1,13,3,8),"fixture port clip",True)
 else:
  # Literal recovered source peaked 13.6 mm USB profile from prior wireless
  # front closure. Only this wired local candidate fixture uses it.
  wire=cq.Wire.makePolygon([native.V(x,-43.,z)for x,z in USB_PEAK],close=True)
  usb=S(cq.Solid.extrudeLinear(wire,[],native.V(0,3.3,0)))
 for name,t in (("bay",bay),("usb",usb)):body=native.op("cut",body,t,"fixture "+name,True)
 pl=native.op("common",native.rounded(92,84,5,-2,2),box(cq,-46,-20,-42.1,-2.8,-2,0),"fixture cover crop",True)
 def prism(poly,a,b):
  wire=cq.Wire.makePolygon([native.V(x,a,z)for x,z in poly],close=True);return S(cq.Solid.extrudeLinear(wire,[],native.V(0,b-a,0)))
 for name,poly in (("upper shoulder",UP),("side guide",SIDE)):
  for side,p in enumerate((poly,mirrored(poly))):body=native.op("fuse",body,prism(p,-39.95,-4.65),f"fixture {name} {side}",True)
 for name,poly,a,b in (("lower carrier lip",LOW,-39.95,-4.65),("rear stop",REAR,-4.65,-3.2)):
  for side,p in enumerate((poly,mirrored(poly))):pl=native.op("fuse",pl,prism(p,a,b),f"fixture {name} {side}",True)
 # Actual native representative board and header groups, never use envelope
 # as a certified purchased PCB. Check every static group, no fabricated lock.
 parts={"core":core,"keeper":keeper,**{k:cq.Compound.makeCompound(v)for k,v in hmod.build(h).items()},**{"board-"+k:v for k,v in native.pcb_groups().items()}}
 for name,part in parts.items():
  for side,fixture in (("body",body),("carrier",pl)):native.empty(native.op("common",part,fixture,f"fixture {side}/{name}"),f"fixture {side}/{name}")
 native.empty(native.op("common",body,pl,"fixture body/carrier"),"fixture body/carrier")
 # Constant-width conservative nominal plug box translated 15 mm outward
 # continuously. This tests only the historical illustrative dimensions;
 # actual owner overmold/cable bend and shell insertion separate.
 plug_sweep=box(cq,-39.6,-26.4,-74.7,-39.71,.2,6.6)
 for name,q in (("body",body),("carrier",pl)):
  native.empty(native.op("common",q,plug_sweep,"nominal plug swept/"+name),"nominal plug swept/"+name)
 # Local tail witness source from prior Macro15, rigidly reposed to exact
 # compact axes. No complete wire path; guard must clear body, core, keeper.
 for x in f.xs:
  for y in f.ys:
   bead=cq.Solid.makeCylinder(.625,1.3,native.V(x,y,11.33))
   for k,s in (("body",body),("core",core),("keeper",keeper)):
    native.empty(native.op("common",bead,s,f"tail {x},{y}/{k}"),f"tail {x},{y}/{k}")
 # Two representative axial insulated wire approaches only, stopping .2 mm
 # before blind bay wall. No electrical map/solder connection implied.
 for x in f.xs:
  y=f.ys[-1];wire=cq.Solid.makeCylinder(.4,-3.2-y,native.V(x,y,11.98),native.V(0,1,0))
  for k,s in (("body",body),("core",core),("keeper",keeper)):
   native.empty(native.op("common",wire,s,f"rear tail approach {x}/{k}"),f"rear tail approach {x}/{k}")
 # Sample downward service motion, not a continuous-sweep certification.
 for dz in (-2.,-6.,-12.):
  for label,part in {"carrier":pl,**parts}.items():
   native.empty(native.op("common",part.translate((0,0,dz)),body,f"sample {dz}/{label}"),f"sample {dz}/{label}")
 return {"body_coupon":body,"cover_carrier_coupon":pl,"core":core,"keeper":keeper,
         "scope":"local reviewed shapes only; source guards, actual parts, full service, strain relief, reset and print qualification still pending"}
def reset_local_witness(native,repo=ROOT):
 """Actual native source local reset tool/pair. No rear case placement/cut."""
 verify(repo);p=load_native(repo,RESET_POS,"macro9_reset_positive");g=load_native(repo,RESET_NEG,"macro9_reset_negative")
 tool=native.validated(g.reset_tool(positioned=False,blend=False))
 holder=native.validated(p.holder(p.ResetPositive()).rotate((0,0,0),(0,0,1),180))
 native.empty(native.op("cut",holder,tool,"local reset holder outside tool"),"local reset holder outside tool")
 body,stem=p.switch_envelopes(p.ResetPositive());body=body.rotate((0,0,0),(0,0,1),180);stem=stem.rotate((0,0,0),(0,0,1),180)
 for name,q in (("body envelope",body),("stem envelope",stem)):native.empty(native.op("common",holder,q,"local reset "+name),"local reset "+name)
 return {"tool":tool,"holder":holder,"switch_envelopes":[body,stem],"scope":"unconfirmed tactile switch model; original R6 missing; no case placement or actuator travel claim"}
if __name__=="__main__":
 import argparse
 a=argparse.ArgumentParser(description=__doc__);a.add_argument("--candidate",action="store_true");u=a.parse_args()
 print(json.dumps(metadata(f=Fit(bay_front=-40.2,port_profile="candidate-13.6-peaked")if u.candidate else Fit()),indent=2,allow_nan=False))
