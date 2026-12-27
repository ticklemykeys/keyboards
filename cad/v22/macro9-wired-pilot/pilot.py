"""Cold source-only Macro9 assembly geometry candidate (not release).
Import/metadata is pure. Native callables require an explicitly reviewed
future launch, no import-time CAD or binary donor inputs, no export.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
from types import SimpleNamespace
import argparse,hashlib,importlib.util,json,math,sys
ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
V9 = "cad/v22/dec25-swarm/case-full-42/lower-v9a/"
MAT = "cad/v22/dec26-material-conservation-v2/source/material_v2.py"
ND = "cad/v22/dec26-9010-r03-tagless/nd_ops.py"
HW = "cad/v22/dec26-macro15-latest-cold-source/"
BOARD = "cad/v22/dec26-nrf-reference13/nrf_reference_13_position.py"
BLOCKED = ("actual compact detachable sled and keeper, fixed header/tail clearance",
           "actual purchased reset holder/actuator/retention and approach",
           "measured USB plug insertion, strain relief and board withdrawal",
           "complete wired matrix and real switch/socket/diode fit",
           "support/bridge layer and Bambu slicer proof",
           "native part labels, identity reservation and independent raw/STEP closure",
           "physical assembly")
def need(ok, msg):
    if not ok: raise ValueError(msg)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def git_blob(p):
    b=p.read_bytes();return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
@dataclass(frozen=True)
class Pilot:
    width: float=92.
    length: float=84.
    radius: float=5.
    height: float=18.
    cover: float=2.
    key_pitch: float=19.
    key_origin_x: float=9.
    key_origin_y: float=0.
    well_size: float=60.
    well_radius: float=3.
    well_floor: float=10.1
    marker_diameter: float=.05
    port_position: str="front-left"
    mounts: tuple=((-38,34),(35,36),(-10,-36),(35,-36))
    @property
    def keys(self):
        return tuple((self.key_origin_x+(i-1)*self.key_pitch,self.key_origin_y+(j-1)*self.key_pitch)for j in range(3)for i in range(3))
    def validate(self):
        # Initial native proof is the actual historical nominal, not an
        # arbitrary param range. Extend by tested named presets, no silent scaling.
        need(self==Pilot(),"only exact compact wired nominal validated for prospective replay")
        return self
@dataclass(frozen=True)
class Mount:
    # Exact operative values from upstream door_m4.Hardware used by USB proof.
    # No battery-local origin or hardware dependency.
    shaft_radius: float=2.
    screw_length: float=8.
    head_radius: float=3.5
    head_height: float=4.
    pass_radius: float=2.25
    insert_outer_radius: float=3.15
    insert_length: float=4.
    pilot_radius: float=2.8
    insert_start: float=6.45
    pilot_depth: float=4.5
    cover_bottom: float=-2.
    seat_z: float=2.45
    boss_top: float=3.5
    boss_radius: float=5.25
    boss_clearance: float=.25
    roof_tip_radius: float=.1
def verify_sources(repo):
    repo=Path(repo).resolve();manifest=json.loads((HERE/"source-pins.json").read_text())
    need(manifest["upstream_commit"]=="7d41bfa1a30cb1c0920a73f3ab609a0f640efb90","unexpected source origin")
    pins=manifest["source_pins"];need(len(pins)==16,"exact dependency inventory")
    for path,rec in pins.items():
        q=repo/path
        need(q.is_file()and q.resolve()==q and q.is_relative_to(repo),"untrusted dependency "+path)
        need(sha(q)==rec["sha256"]and git_blob(q)==rec["git_blob"],"source bytes changed "+path)
    return pins
def metadata(repo=ROOT,p=Pilot()):
    p.validate();pins=verify_sources(repo)
    return {"status":"source_metadata_only","config":asdict(p),"keys_xy_mm":p.keys,
            "assembled_envelope_mm":[p.width,p.length,p.height+p.cover],
            "port":{"position":"front-left","edge_y":-42.,"opening_x":[-39.5,-26.5],"opening_z":[0.,8.],
                    "other_positions":"unsupported until real placement proof"},
            "bay":{"x":[-44.,-22.],"y":[-40.,-3.],"top_z":14.,"flat_roof_mm":16.},
            "mount":asdict(Mount()),"dependencies":pins,
            "native_executed":False,"print_eligible":False,"physical_release":False,"identity_reserved":False,
            "complete_assembly_blockers":BLOCKED}
def load_file(path,name):
    need(name not in sys.modules,"preloaded module "+name)
    spec=importlib.util.spec_from_file_location(name,path)
    need(spec is not None and spec.loader is not None,"source import missing")
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    need(Path(module.__file__).resolve()==path,"wrong source module")
    return module
class Native:
    def __init__(self, repo):
        self.repo=Path(repo).resolve();self.pins=verify_sources(self.repo)
        # Runtime must be externally reviewed before this callable is invoked.
        # Keep source import identities explicit, no shadowing of same-name files.
        need("cadquery"not in sys.modules and "OCP"not in sys.modules,"native library preloaded; use isolated process")
        import cadquery as cq
        self.cq=cq;self.V=cq.Vector
        self.M=load_file(self.repo/MAT,"tmk_pilot_material")
        nd=load_file(self.repo/ND,"tmk_pilot_nd")
        self.E=nd.NDNative(self.M)
        self.plate=load_file(self.repo/(HW+"plate_m4_recess.py"),"tmk_pilot_plate")
        self.roof=load_file(self.repo/(HW+"pilot_roof_native.py"),"tmk_pilot_roof")
        self.shcs=load_file(self.repo/(HW+"m4_shcs.py"),"tmk_pilot_shcs")
        self.board=load_file(self.repo/BOARD,"tmk_pilot_ref13")
        v9path=self.repo/V9
        names=[Path(k).stem for k in self.pins if k.startswith(V9)]
        need(not any(n in sys.modules for n in names),"preloaded cutter source")
        sys.path.insert(0,str(v9path))
        import assemble_negative_v9
        for n in names:
            if n in sys.modules:need(Path(sys.modules[n].__file__).resolve()==v9path/(n+".py"),"unexpected cutter module "+n)
        self.mx=assemble_negative_v9
        self.report={"scope":"native historical compact wired case geometry review only",
                     "source_pins":self.pins,"ops":self.E.reports,"witnesses":[],
                     "complete_assembly_blockers":BLOCKED,"print_eligible":False,"physical_release":False}
    def validated(self,q):
        self.M.classify(q,single=True);return q
    def op(self,k,a,b,name,single=False):
        q=self.E.op(k,a,b,name)
        if single:self.validated(q)
        return q
    def empty(self,q,name):
        s,c=self.M.classify(q,allow_contact=True)
        self.report["witnesses"].append({"name":name,"solids":len(s),"contacts":c})
        need(not s,"unexpected solid material: "+name)
    def box(self,x,y,z,w,d,h):return self.cq.Solid.makeBox(w,d,h,self.V(x,y,z))
    def rounded(self,w,d,r,z,h,x=0.,y=0.):
        # Same source primitive as historical macro15.py::rounded, not a mesh.
        q=self.cq.Sketch().rect(w,d).vertices().fillet(r)._faces.Faces()[0].outerWire().translate((x,y,z))
        return self.validated(self.cq.Solid.extrudeLinear(q,[],self.V(0,0,h)))
    def bay_profile(self,y0,y1):
        p=((-44,0),(-22,0),(-22,11),(-25,14),(-41,14),(-44,11))
        wire=self.cq.Wire.makePolygon([self.V(x,y0,z)for x,z in p],close=True)
        return self.validated(self.cq.Solid.extrudeLinear(wire,[],self.V(0,y1-y0,0)))
    def tools(self,p):
        p.validate()
        n=self.validated(self.mx.build(marker_diameter=p.marker_diameter))
        return [n.translate((x,y,0))for x,y in p.keys]
    def pcb_groups(self):
        # Exact original source holder transform and documented Macro15→Macro9
        # rigid shifts. Positive reference geometry only, no purchased fit claim.
        c=self.cq;parts={}
        for label,s,color in self.board.build():
            moved=self.board.holder_pose(s).translate((-180,60,0)).rotate((0,0,0),(0,0,1),-90).translate((-36,-91,0)).translate((3,49,0))
            parts.setdefault(color,[]).append(moved)
        need(set(parts)=={"pcb","gold","metal","chip","cream"},"reference grouping mismatch")
        return {k:c.Compound.makeCompound(v)for k,v in parts.items()}
    def preflight(self,p=Pilot()):
        """Native guard-only stage, no stock cuts (except exact source tool build)."""
        p.validate();stock=self.rounded(p.width,p.length,p.radius,0,p.height)
        well=self.rounded(p.well_size,p.well_size,p.well_radius,p.well_floor,p.height-p.well_floor+1,p.key_origin_x,p.key_origin_y)
        keys=self.tools(p)
        bay=self.bay_profile(-40,-3)
        usb=self.op("common",self.bay_profile(-42.2,-39.7),self.box(-39.5,-42.2,-.1,13,3,8),"historical port shoulder clip",True)
        # Required measured hardware and route changes remain blocked; only
        # exact known cutter/bay/port clearance is screened here.
        for i,key in enumerate(keys):
            for name,tool in (("bay",bay),("usb",usb)):
                self.empty(self.op("common",key,tool,f"key-{i}-{name}"),f"key-{i}-{name}")
        self.empty(self.op("common",well,bay,"well-bay"),"well-bay")
        self.empty(self.op("common",well,usb,"well-usb"),"well-usb")
        self.report["preflight"]="actual native stock/tool guards only"
        return stock,well,keys,bay,usb
    def build_review(self,p=Pilot()):
        """Actual cold native baseline body and cover, unexported.
        Does not fabricate or claim unverified sled/reset/route geometry.
        """
        stock,well,keys,bay,usb=self.preflight(p)
        q=self.op("cut",stock,well,"recessed keywell",True)
        for i,key in enumerate(keys):
            q=self.op("cut",q,key,f"key-{i}",True)
        for name,tool in (("bay",bay),("usb",usb)):
            q=self.op("cut",q,tool,name,True)
        h=Mount();c=self.cq
        # Historical guard checked against actual body AFTER key/bay cuts.
        for i,(x,y) in enumerate(p.mounts):
            guard=c.Solid.makeCylinder(6,12,self.V(x,y,0))
            self.empty(self.op("cut",guard,q,f"mount-{i}-missing-stock"),f"mount-{i}-missing-stock")
        plate=self.rounded(p.width,p.length,p.radius,-p.cover,p.cover)
        for i,(x,y) in enumerate(p.mounts):
            cut_tool=self.roof.roof_tip_tool(SimpleNamespace(screw_y=0),h,h.roof_tip_radius).translate((x,y,0))
            q=self.op("cut",q,cut_tool,f"mount-{i}-pilot",True)
            boss=c.Solid.makeCylinder(h.boss_radius,h.boss_top,self.V(x,y,0))
            plate=self.op("fuse",plate,boss,f"plate-{i}-boss",True)
            recess=self.plate.plate_m4_recess(self.plate.PlateRecess(h.cover_bottom,h.seat_z,h.boss_top),(x,y))
            plate=self.op("cut",plate,recess,f"plate-{i}-recess",True)
        self.empty(self.op("common",q,plate,"case-cover"),"case-cover")
        # Verify nominal full-major conservative head/shaft envelope separately,
        # not the smaller chamfered visualization positive.
        screws=[]
        for i,(x,y)in enumerate(p.mounts):
            head=c.Solid.makeCylinder(h.head_radius,h.head_height,self.V(x,y,h.seat_z-h.head_height))
            shaft=c.Solid.makeCylinder(h.shaft_radius,h.screw_length,self.V(x,y,h.seat_z))
            env=self.op("fuse",head,shaft,f"conservative-shcs-{i}",True)
            for name,part in (("case",q),("cover",plate)):
                self.empty(self.op("common",part,env,f"{name}-shcs-{i}"),f"{name}-shcs-{i}")
            screws.append(self.shcs.pose(self.shcs.positive(),(x,y,h.seat_z),(0,0,1)))
        for i,(x,y) in enumerate(p.keys):
            marker=c.Solid.makeCylinder(.025,.5,self.V(x-.635,y+3.81,2.2))
            overlap=self.op("common",q,marker,f"marker-{i}")
            got=self.M.measure(overlap,self.M.EPS[-1])["mass_mm3"]
            expected=math.pi*.025**2*.5;need(abs(got-expected)<1e-10,"source marker changed")
            self.report["witnesses"].append({"name":f"marker-{i}","actual_volume_mm3":got,"expected":expected})
        for name,shape in self.pcb_groups().items():
            for part_name,part in (("case",q),("cover",plate)):
                self.empty(self.op("common",part,shape,f"reference13-{part_name}-{name}"),f"reference13-{part_name}-{name}")
        need(verify_sources(self.repo)==self.pins,"source changed")
        self.report["status"]="unexported baseline native review; complete assembly still blocked"
        return {"body":q,"cover":plate,"screws":screws,"report":self.report}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--repo",type=Path,default=ROOT)
    a.add_argument("--metadata-only",action="store_true",required=True)
    args=a.parse_args()
    # No native executable route until independent actual launch authorization.
    print(json.dumps(metadata(args.repo),indent=2,sort_keys=True))
if __name__=="__main__":main()
