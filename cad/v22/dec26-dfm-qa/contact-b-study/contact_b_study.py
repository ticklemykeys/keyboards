#!/usr/bin/env python3
"""Private diagnostic producer: archived V9a right-key crop vs Y-only relief flare.
Requires an authorized existing exact archive. Does not print, upload, or grant release.
"""
from pathlib import Path
from zipfile import ZipFile
import argparse,hashlib,json,subprocess,sys
import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut
V=cq.Vector
SOURCE='495f77f626d4ac7e5c917e2de34312b7db6b0be7'

def require(ok,msg):
    if not ok: raise ValueError(msg)
def cut(a,b):return a._bool_op((a,),(b,),BRepAlgoAPI_Cut(),parallel=False)
def common(a,b):return a._bool_op((a,),(b,),BRepAlgoAPI_Common(),parallel=False)
def valid(a):return a.isValid() and len(a.Solids())==1
def load(f):
    a=cq.importers.importStep(str(f)).solids().val();require(valid(a),'invalid or multi-solid STEP');return a
def volume(a):return a.Volume()
def emit(a,path):
    require(valid(a),'invalid candidate');cq.exporters.export(a,str(path.with_suffix('.step')));a.exportStl(str(path.with_suffix('.stl')),.025,.1,relative=False)
def document(p,receipt):p.write_text(json.dumps(receipt,indent=2,sort_keys=True))
def sha(b):return hashlib.sha256(b).hexdigest()
def raw_audit(audit,p):
    r=subprocess.run([sys.executable,'-B',str(audit),str(p)],capture_output=True,text=True,timeout=60);require(r.returncode==0,'raw audit failed');return json.loads(r.stdout)
def step_check(a,path):
    try:
        b=load(path);d=[volume(cut(a,b)),volume(cut(b,a))];return {'pass':all(0<=v<1e-5 for v in d),'directional_differences_mm3':d}
    except Exception as e:return {'pass':False,'reason':str(e)}
def read_member(z,name,limit):
    entry=z.getinfo(name);require(0<entry.file_size<=limit,'archive member size unsupported');return z.read(entry)

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--archive',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--raw-audit',type=Path,required=True);args=ap.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False);receipt={'source_commit':SOURCE,'diagnostic_only':True,'release_authority':False,'status':'HOLD'}
    path=out/'receipt.json';document(path,receipt)
    try:
        with ZipFile(args.archive) as z:
            prep=json.loads(read_member(z,'preparation-proof.json',2_000_000));native=json.loads(read_member(z,'right-native-proof.json',2_000_000));raw=json.loads(read_member(z,'right-raw.json',2_000_000));b=read_member(z,'right-full-lower.step',100_000_000)
        require(prep['source_commit']==native['source_commit']==SOURCE,'archived source mismatch');require(prep['source_digest']==native['source_digest'],'source digest mismatch');require(sha(b)==native['step_sha256'],'archived native source hash mismatch');require(raw.get('topology_pass') is True and raw.get('components')==1,'original raw proof not accepted');(out/'source-right.step').write_bytes(b)
        k=next(v for v in prep['layout']['keys'] if v['hand']=='right' and v['source_id']=='r2c1');receipt['key']={v:k[v] for v in ['source_id','hand','x','y','rotation']};obj=load(out/'source-right.step').translate((-k['x'],-k['y'],0)).rotate((0,0,0),(0,0,1),-k['rotation']);box=cq.Solid.makeBox(18.4,18.4,23.4,V(-9.2,-9.2,-.2));A=common(obj,box).clean();require(valid(A) and volume(A)>100,'archived crop failed');emit(A,out/'A');A_native_crop=A;A=load(out/'A.step')
        # Native cut only. Do not flare toward separate wire exit. Original electrical bore and seat retained.
        x,y=2.54,5.08;z0,z1=2.50,3.35;rx=1.5;ry0=2.8
        u=cq.Workplane('XY',origin=(x,y,z0)).ellipse(rx,ry0).wire().val();v=cq.Wire.makeCircle(rx,V(x,y,z1),V(0,0,1));tool=cq.Solid.makeLoft([u,v],ruled=True).clean();bb=tool.BoundingBox();require(valid(tool) and abs(bb.xmin-(x-rx))<1e-5 and abs(bb.xmax-(x+rx))<1e-5,'taper violates invariant X radius');B=cut(A,tool).clean();require(valid(B),'B topology invalid')
        removed=volume(A)-volume(B);inside=volume(common(A,tool));added=volume(cut(B,A));loss=volume(cut(A,B));outside=volume(cut(cut(A,B).clean(),tool));require(removed>1e-4 and abs(removed-inside)<1e-5 and 0<=added<1e-6 and abs(loss-removed)<1e-5 and 0<=outside<1e-6,'material-difference guard failed')
        guards=[]
        for n,g in [('marker',cq.Solid.makeCylinder(.025,.25,V(-.635,3.81,2.35))),('above_seat',cq.Solid.makeBox(30,30,25,V(-15,-15,3.35))),('contact_bore',cq.Solid.makeCylinder(1.5,.8,V(x,y,2.55))),('wire_side',cq.Solid.makeBox(3.04,12,.8,V(-2,0,2.55)))]:
            av,bv=volume(common(A,g)),volume(common(B,g));require(abs(av-bv)<1e-6 and (n!='contact_bore' or max(av,bv)<1e-6),f'{n} guard failed');guards.append({'name':n,'A':av,'B':bv})
        emit(B,out/'B2');receipt.update({'source_step_sha256':sha(b),'A_volume':volume(A),'B2_volume':volume(B),'removed':removed,'intersection':inside,'added':added,'outside_edit_tool':outside,'guards':guards,'pose_note':'local crop; restore archived key yaw for actual print comparison'});document(path,receipt)
        receipt['raw']={n:raw_audit(args.raw_audit,out/(n+'.stl')) for n in ('A','B2')};receipt['step']={n:step_check(s,out/(n+'.step')) for n,s in [('A',A_native_crop),('B2',B)]};receipt['status']='DIAGNOSTIC_HOLD' if not all(x['pass'] for x in receipt['step'].values()) else 'DIAGNOSTIC_ONLY_NOT_RELEASED';document(path,receipt);print(json.dumps({'status':receipt['status'],'release_authority':False,'receipt':str(path)}));return 0 if receipt['status']=='DIAGNOSTIC_ONLY_NOT_RELEASED' else 2
    except Exception as e:receipt['reason']=str(e);document(path,receipt);print(json.dumps({'status':'HOLD','reason':str(e)}),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
