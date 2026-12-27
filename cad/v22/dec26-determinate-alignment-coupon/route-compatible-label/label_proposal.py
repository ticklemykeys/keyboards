"""UNEXECUTED native integral text proposal on exact prior actual BRep.
Proposed 9005R03/9006R06 only; external reviewed live allocation required.
No raster-to-solid, font fallback, label overlay, or current keyboard cuts.
"""
import json,math,hashlib,zipfile,sys
from pathlib import Path
import cadquery as cq
from determinate import box,hardware
from reusable_joint import frozen_parameters,cyl_shell
from native_guard_ops_nd import Native,classify,mass
from part_label import projected_screen
from OCP.BRep import BRep_Tool
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'cad/v22/swarm-validation'));from raw_check import audit
V=cq.Vector
W,H,T,GAP,DEPTH=2.8,4.4,.86,.9,.5
SEG={'a':(0,H-T,W,H),'b':(W-T,H/2,W,H),'c':(W-T,0,W,H/2),'d':(0,0,W,T),'e':(0,0,T,H/2),'f':(0,H/2,T,H),'g':(0,H/2-T/2,W,H/2+T/2)}
NUM={'0':'abcdef','2':'abged','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgecd','9':'abfgcd'}
# Original compact historical native monoline strokes preserved; new 3 uses
# same editable seven-segment primitives and requires actual projection test.
FILES={'center-concept-evidence.brep':'54e972be98e978dc1a0620d4cbdc3826bc10c9fc50da30d28df7193a1ab257f6','side-concept-evidence.brep':'f8308d0c1fa3372486361214a8a1cfe908e1a42af160891e9eec3d3ba8711fd9'}
PROPOSED={'center':{'part_number':'TMK-9005','revision':'R03','lines':['9005','R03','N25'],'cx':-13.9,'cy':0.},'side':{'part_number':'TMK-9006','revision':'R06','lines':['9006','R06'],'cx':6.025,'cy':.25}}
def need(x,msg):
    if not x:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def closed(q):
    ss,cc=classify(q,single=True);need(len(ss)==1 and not cc and len(q.Shells())==1 and BRep_Tool.IsClosed_s(q.Shells()[0].wrapped),'not one valid closed BRep solid');return q

def diagonal(a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);px,py=-dy/L*T/2,dx/L*T/2
    corners=[(a[0]+px,a[1]+py),(b[0]+px,b[1]+py),(b[0]-px,b[1]-py),(a[0]-px,a[1]-py)]
    w=cq.Wire.makePolygon([V(x,y,-DEPTH)for x,y in corners]+[V(*corners[0],-DEPTH)]);return closed(cq.Solid.extrudeLinear(cq.Face.makeFromWires(w),V(0,0,DEPTH+.1)))
def glyph(N,c,label):
    def stroke(x0,y0,x1,y1):return closed(box(x0,x1,y0,y1,-DEPTH,.1))
    if c in NUM:ss=[stroke(*SEG[i])for i in NUM[c]]
    elif c=='R':ss=[stroke(*SEG[i])for i in 'abfge']+[diagonal((T/2,H/2),(W-T/2,T/2))]
    elif c=='N':ss=[stroke(0,0,T,H),stroke(W-T,0,W,H),diagonal((T/2,H-T/2),(W-T/2,T/2))]
    else:raise ValueError('unsupported native glyph '+c)
    q=ss[0]
    for i,t in enumerate(ss[1:],1):q=closed(N.fuse(q,t,label+f' {c} stroke {i}'))
    return q

def label_tool(N,owner,spec):
    cache={};allg=[];lines=spec['lines'];total=len(lines)*H+(len(lines)-1)*GAP
    for j,line in enumerate(lines):
        span=len(line)*W+(len(line)-1)*GAP
        for i,c in enumerate(line):
            if c not in cache:cache[c]=glyph(N,c,owner+' exact monoline')
            q=cache[c].translate((i*(W+GAP)-span/2,total/2-H-j*(H+GAP),0))
            allg.append(q.rotate((0,0,0),(0,0,1),90).translate((spec['cx'],spec['cy'],23.)))
    q=cq.Compound.makeCompound(allg);ss,cc=classify(q);need(len(ss)==sum(map(len,lines)) and not cc,'native glyph count/connectivity mismatch');return q,cache

def run(out,receipt,actual,service,allocated):
    out=Path(out);report={'scope':'exact actual existing isolated coupon bodies plus approved shallow native integral identification only; no full case, no release, physical/sliced fit pending','admission':receipt,'passed':False,'status':'running','native_ops':[],'parts':{}}
    def save():(out/'proof.json').write_text(json.dumps(report,indent=2)+'\n')
    save();N=Native(report['native_ops'],save)
    try:
        # Explicitly prohibit cut if proposed identity has not become exact reviewed reservation.
        need(allocated['state']=='verified-live-registry-allocated' and allocated['records']=={k:{'part_number':v['part_number'],'revision':v['revision']}for k,v in PROPOSED.items()},'proposed marks not allocated / changed')
        inp=out/'exact-input-brep';inp.mkdir();bodies={}
        with zipfile.ZipFile(actual)as z,zipfile.ZipFile(service)as s:
            p0=json.loads(z.read('proof.json'))['variants']['R03-R05-asymmetric-rib-concept'];need(json.loads(s.read('proof.json'))['separate_side_service_model_clear']is True,'service evidence scope')
            for n,h in FILES.items():
                b=z.read(n);need(sha(b)==h and s.read('exact-input-brep/'+n)==b,'actual frozen BRep mismatch');path=inp/n;path.write_bytes(b);q=closed(cq.Shape.importBrep(str(path)));owner=n.split('-')[0];need(abs(mass(q)-p0['postcut_bodies'][owner+'_mm3'])<1e-5,'actual BRep mass mismatch');bodies[owner]=q
        frozen=frozen_parameters();access,shaft,pilot,g,bg,screw,drv,heater=hardware(frozen);roof=cyl_shell(frozen,frozen.s+frozen.n*(frozen.grip+frozen.insert_len+frozen.tip_extra))
        # Exact actual contact witness bounds expanded 0.8mm; original mate is
        # actual other body. Full source wire/route not claimed: isolated coupon
        # has no wire/seat/marker features; preserve broad lower route envelope
        # and original upper source fit/mate/hardware via label-only material gate.
        datum={}
        for i,d in enumerate(p0['contact']['rows']):
            x,X,y,Y,z,Z=d['bounds'];datum['actual_datum_'+d['axis']+str(i)]=box(x-.8,X+.8,y-.8,Y+.8,z-.8,Z+.8)
        guards={'head_access':access,'shaft':shaft,'pilot':pilot,'insert_backing':g,'bearing_backing':bg,'screw':screw,'driver':drv,'heater':heater,'overlength_roof':roof,**datum}
        report['wire_guard_policy']={'isolated_coupon_has_no_wire_or_switch_seat':True,'canonical_thumb_stack_nominal_top_mm':2.9,'preferred_wall_top_mm':3.7,'label_cut_lower_z_mm':22.5,'lower_region_material_preserved_by_exact_label_delta':True,'full_original_keyboard_routing_not_proved':True};save()
        labels={}
        for owner,spec in PROPOSED.items():
            part=bodies[owner];mate=bodies['side' if owner=='center'else'center'];v={'identity':{k:spec[k]for k in ('part_number','revision','lines')},'print_transform':'identity, bed-Z0','glyph_mm':[W,H,T],'gap_mm':GAP,'depth_mm':DEPTH,'actual_original_input_sha256':FILES[owner+'-concept-evidence.brep']};report['parts'][owner]=v;save()
            tool,glyphs=label_tool(N,owner,spec)
            # Projection must be done in native local XY, not raster extruded;
            # independently test all actual engraved glyph components including new 3.
            screen=projected_screen(tool,[.4,.8]);need(screen['passed'],'actual monoline projection screen failed');v['native_glyph_projection']=screen;save()
            b=tool.BoundingBox();need(abs(b.zmin-22.5)<1e-6 and abs(b.zmax-23.1)<1e-6,'unexpected label depth');v['tool_bounds']=[b.xmin,b.xmax,b.ymin,b.ymax,b.zmin,b.zmax]
            # Actual conservative solid land inclusive of surrounding 1mm and
            # entire full half-mm label depth; independently prove it is existing
            # material. No assumed top face from historical coupon.
            land=box(b.xmin-1.,b.xmax+1.,b.ymin-1.,b.ymax+1.,22.49,23.)
            need(mass(N.cut(land,part,owner+' full actual flat land missing'))<1e-7,'actual 1mm surrounding land not solid')
            planar=[f for f in part.Faces()if f.geomType()=='PLANE' and f.normalAt().z>.99 and abs(f.Center().z-23.)<1e-6];need(bool(planar),'no actual top plane')
            safe=box(b.xmin-.02,b.xmax+.02,b.ymin-.02,b.ymax+.02,22.49,23.11);need(mass(N.cut(tool,safe,owner+' exact label tool outside small safe volume'))<1e-7,'tool exceeds labeled safe slab')
            # Exact whole cutter versus actual mate, actual hard contact windows
            # and frozen hardware envelopes. No label on functional geometry.
            v['guard_overlap_mm3']={}
            for n,q in {'actual_mate':mate,**guards}.items():
                v['guard_overlap_mm3'][n]=mass(N.common(tool,q,owner+' glyph vs '+n),allow_contact=True);save();need(v['guard_overlap_mm3'][n]<1e-7,'functional guard overlap '+n)
            expected=N.common(tool,part,owner+' exact expected engraving material');ev=mass(expected,allow_contact=True);ideal=mass(tool)*DEPTH/(DEPTH+.1);need(abs(ev-ideal)<1e-5,'actual label depth not full material')
            new=closed(N.cut(part,tool,owner+' native integral shallow engraving'));removed=N.cut(part,new,owner+' exact removed material');added=N.cut(new,part,owner+' exact added material')
            rd=mass(removed);ad=mass(added);outside=mass(N.cut(removed,safe,owner+' removed outside safe slab'));de=[mass(N.cut(removed,expected,owner+' removed minus expected glyph material')),mass(N.cut(expected,removed,owner+' expected glyph minus removed'))]
            need(ad<1e-7 and outside<1e-7 and max(de)<1e-7 and abs(rd-ev)<1e-5,'label-only material delta not proved');v['material_delta']={'removed_mm3':rd,'added_mm3':ad,'removed_outside_safe_mm3':outside,'directional_difference_mm3':de,'expected_mm3':ev,'ideal_mm3':ideal};save()
            labels[owner]=new
        # Both native labeled bodies proven, actual source geometry outside each
        # label safe slab unchanged. Export working evidence with exact allocated
        # identities, raw QA only; physical slicer/print approval separate.
        evidence=out/'LABELED-ENGINEERING-QA-NOT-RELEASE';evidence.mkdir()
        for owner,q in labels.items():
            spec=PROPOSED[owner];stem=spec['part_number']+'-'+spec['revision']+('-N25'if owner=='center'else'');bp=evidence/(stem+'.brep');stl=evidence/(stem+'.stl')
            need(q.exportBrep(str(bp))and q.exportStl(str(stl),.015,.08,relative=False),'native evidence export');a=audit(stl,1);need(a['passed'] and a['sha256']==sha(stl.read_bytes()),'raw label mesh failed');report['parts'][owner]['files_sha256']={bp.name:sha(bp.read_bytes()),stl.name:sha(stl.read_bytes())};report['parts'][owner]['raw']=a;save()
        report.update(status='native actual integral label-only evidence complete; physical slicing, heat-set, fit and full routing pending; no release',native_label_evidence_complete=True,passed=False)
    except BaseException as e:report.update(status='RED: label diagnostic stopped, no retry',failure=repr(e));raise
    finally:save()
