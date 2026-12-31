#!/usr/bin/env python3
"""Read-only A/B2 diagnostic comparator; requires isolated slice output dirs."""
from pathlib import Path
import argparse,json,math,xml.etree.ElementTree as ET,zipfile,sys,hashlib
from collections import defaultdict
import sliced_path_qa as q

def require(ok,msg):
    if not ok:raise ValueError(msg)
def read_d(d,yaw):
    arc=d/'coupon.gcode.3mf';setting=(d/'effective-settings.json').read_bytes();cfg=json.loads(setting);r=q.evidence_3mf(arc,'Metadata/plate_1.gcode',cfg)
    # XML read from exact known 3MF identity transform, no guessed model placement.
    with zipfile.ZipFile(arc) as f:
        entry=f.getinfo('3D/3dmodel.model');require(entry.file_size<10_000_000,'build XML limit');raw=f.read(entry);require(b'<!DOCTYPE' not in raw.upper() and b'<!ENTITY' not in raw.upper(),'external XML unsupported');root=ET.fromstring(raw);ts=[list(map(float,v.attrib['transform'].split())) for v in root.iter() if v.tag.endswith('}item')]
        ge=f.getinfo('Metadata/plate_1.gcode');require(ge.file_size<q.MAX_BYTES,'G-code limit');g=f.read(ge)
    require(len(ts)==1 and ts[0][:9]==[1,0,0,0,1,0,0,0,1] and abs(ts[0][11])<1e-6,'identity plus XY pose required');tx,ty,tz=ts[0][9:];a=math.radians(-yaw)
    paths,_=q.parse(g.decode('utf-8'),orca_255_metadata=True);review=q.ordered_ring_review(paths,True);require(review['status']=='DIAGNOSTIC','wall-ring review incomplete');risks={tuple(v['line_range']):v for v in review['risk_candidates']};layers=defaultdict(list)
    for v in paths:layers[v.z].append(v)
    def local(pt):x,y=pt[0]-tx,pt[1]-ty;return (math.cos(a)*x-math.sin(a)*y,math.sin(a)*x+math.cos(a)*y)
    selected=[]
    for z in sorted(layers):
        if not 2.4<=z<=3.6:continue
        runs=[]
        for v in layers[z]:
            if runs and v.role==runs[-1][-1].role and math.dist(v.a,runs[-1][-1].b)<=q.EPS:runs[-1].append(v)
            else:runs.append([v])
        for run in runs:
            if not ('wall' in (run[0].role or '').casefold() or 'perimeter' in (run[0].role or '').casefold()):continue
            if len(run)<3 or math.dist(run[0].a,run[-1].b)>=(run[0].width+run[-1].width)/2-q.EPS:continue
            pts=[local(pt) for v in run for pt in (v.a,v.b)];x0,y0=min(p[0] for p in pts),min(p[1] for p in pts);x1,y1=max(p[0] for p in pts),max(p[1] for p in pts)
            if math.dist(((x0+x1)/2,(y0+y1)/2),(2.54,5.08))>.25 or max(x1-x0,y1-y0)>6.5 or min(x1-x0,y1-y0)<2.5:continue
            selected.append({'z_mm':z,'role':run[0].role,'bbox_local':[x0,y0,x1,y1],'length_mm':sum(math.dist(v.a,v.b) for v in run),'risk':risks.get((run[0].line,run[-1].line))})
    return {'pose':ts[0],'profile_sha256':hashlib.sha256(setting).hexdigest(),'input_gcode_sha256':hashlib.sha256(g).hexdigest(),'slicer_evidence':r,'path_count':len(paths),'ordered_wall_review':review,'contact_target_closed_runs':selected,'external_cli_result':json.loads((d/'result.json').read_bytes())}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--A',required=True,type=Path);ap.add_argument('--B2',required=True,type=Path);ap.add_argument('--output',required=True,type=Path);ap.add_argument('--original-yaw-deg',required=True,type=float);a=ap.parse_args();res={'status':'HOLD','release_authority':False,'note':'Advisory only. A must reproduce original unsupported loop; absence of closed loop does not certify material support, fit or physical print.'}
    try:
        A,B=read_d(a.A,a.original_yaw_deg),read_d(a.B2,a.original_yaw_deg);require(A['pose']==B['pose'] and A['profile_sha256']==B['profile_sha256'],'pose or profile mismatch');res.update({'A':A,'B2':B,'A_reproduces_contact_loop':any(v['z_mm']==2.8 and v['risk'] and v['risk']['whole_loop_without_prior_or_earlier_overlap'] for v in A['contact_target_closed_runs']),'B2_target_risk_count':sum(bool(v['risk']) for v in B['contact_target_closed_runs'])})
    except Exception as e:res['reason']=str(e)
    with a.output.open('x') as f:json.dump(res,f,indent=2)
    print(json.dumps({k:res[k] for k in ('status','release_authority','A_reproduces_contact_loop','B2_target_risk_count','reason') if k in res}));return 2
if __name__=='__main__':raise SystemExit(main())
