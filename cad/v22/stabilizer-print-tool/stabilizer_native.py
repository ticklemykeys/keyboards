"""Native parameterized Cherry-style stabilizer plate feature and fit coupons.
Manufacturer legacy drawing: https://www.smcelectronics.com/DOWNLOADS/CHERRYMX.PDF#page=4
Modern 6.25u offset: https://github.com/swill/kad/blob/master/key.go
No imported commercial part or claim of purchased hardware fit. Preserve the
existing V9a native MX negative. Solid relief volumes are provisional engineering
envelopes for a physical coupon, not OEM stabilizer geometry.
Coordinates x along key, y positive away from front, mounting-plane top z.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
import argparse, json, math, sys
import cadquery as cq
V=cq.Vector
@dataclass(frozen=True)
class Stabilizer:
    units:float=2.0
    pitch:float=19.05
    plate:float=1.5
    clearance:float=0.0 # extra diameter/width total, NOT per side
    connected:bool=True
    housing_width:float=6.65
    housing_height:float=12.3
    y_back:float=5.53 # drawing plate height and modern orientation datum
    notch_outer:float=4.2
    side_notch_front:float=-.5
    side_notch_back:float=2.3
    bottom_notch_width:float=3.0
    bottom_notch_depth:float=1.2
    connector_width:float=4.6
    switch_width:float=14.0
    switch_radius:float=.3
    @property
    def offset(self):
        if self.units in (2,2.25,2.5,2.75):return 11.9
        if self.units==6.25:return 50.
        if self.units==7:return 57.15
        if self.units==3:return 19.05
        raise ValueError("Unsupported stabilizer distance; use documented spacing")
    @property
    def y_front(self):return self.y_back-self.housing_height
def valid_one(s,name):
    assert s.isValid() and len(s.Solids())==1,(name,s.isValid(),len(s.Solids()))
    return s
def box(x0,x1,y0,y1,z0,z1):
    assert x1>x0 and y1>y0 and z1>z0
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def rounded_box(cx,cy,w,d,r,z0,z1):
    w0=cq.Sketch().rect(w,d).vertices().fillet(r)._faces.Faces()[0].outerWire()
    return cq.Solid.extrudeLinear(w0,[],V(0,0,z1-z0)).translate((cx,cy,z0))
def housing_tool(p,sign,z0,z1):
    # Native union of main aperture, integral side notches and bottom notch.
    # The side notch nearest the switch is retained even for isolated profile.
    c=sign*p.offset;g=p.clearance/2;hw=p.housing_width/2+g
    b=box(c-hw,c+hw,p.y_front-g,p.y_back+g,z0,z1)
    b=b.fuse(box(c-p.notch_outer-g,c+p.notch_outer+g,p.side_notch_front-g,p.side_notch_back+g,z0,z1),
             box(c-p.bottom_notch_width/2-g,c+p.bottom_notch_width/2+g,p.y_front-p.bottom_notch_depth-g,p.y_front+g+.05,z0,z1)).clean()
    return valid_one(b,'stabilizer plate housing tool')
def switch_tool(p,z0,z1):
    return rounded_box(0,0,p.switch_width+p.clearance,p.switch_width+p.clearance,p.switch_radius,z0,z1)
def plate_cutters(p,z0,z1):
    a=housing_tool(p,-1,z0,z1);b=housing_tool(p,1,z0,z1)
    if p.connected:
        # Manufacturer connected design: channel across switch plane. End
        # housings meet by finite overlap, not tangency.
        g=p.clearance/2
        c=box(-p.offset,p.offset,-p.connector_width/2-g,p.connector_width/2+g,z0,z1)
        return [valid_one(a.fuse(b,c).clean(),'connected plate stabilizer cutter')]
    return [a,b]
def plate_coupon(p):
    w=p.units*p.pitch+12
    s=rounded_box(0,0,w,28,3,0,p.plate)
    return valid_one(s.cut(switch_tool(p,-.1,p.plate+.1),*plate_cutters(p,-.1,p.plate+.1)).clean(),'plate coupon')
def solid_relief(p,ledge_top=8.35,case_top=18.):
    # Deliberately conservative envelope; selected physical stabilizer must be
    # measured before claiming exact housing, wire, or retention fit.
    underside=ledge_top-p.plate
    all_tools=plate_cutters(p,underside-.05,case_top+.1)
    # Open, bottom-accessible housing envelope with 1 mm lateral bearing ledge.
    # 9x16 is a provisional fit envelope, not a manufacturer part dimension.
    for s in (-1,1):
        cx=s*p.offset
        all_tools.append(rounded_box(cx,-.5,9.2+p.clearance,16.5,.6,-.1,underside))
        all_tools.append(rounded_box(cx,-.5,9.2+p.clearance,16.5,.6,ledge_top,case_top+.1))
    # Native under-plate balancing-wire raceway, away from V9a marker y=+3.81.
    # Bounded horizontal roof span 4.6; source switch negative opens center
    # and each end opens into the actual lower stabilizer pocket.
    wire=box(-p.offset,p.offset,-8.95,-4.35,3.40,underside)
    all_tools.append(wire)
    # Cap travel well for wide caps, same upper datum as V9a at z=10.1.
    all_tools.append(rounded_box(0,0,p.units*p.pitch+.95,20,.5,10.1,case_top+.1))
    return all_tools
def raw_audit(path):
    import numpy as np
    with open(path,'rb') as f: h=f.read(80);n=int.from_bytes(f.read(4),'little')
    dt=np.dtype([('normal','<f4',(3,)),('v','<f4',(3,3)),('attr','<u2')])
    a=np.fromfile(path,dtype=dt,offset=84,count=n)['v']; a=a.astype('float64')
    assert len(a)==n and np.isfinite(a).all()
    v,ii=np.unique(a.reshape(-1,3),axis=0,return_inverse=True);faces=ii.reshape(-1,3)
    s=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]);deg=int(np.sum(np.linalg.norm(s,axis=1)==0))
    dup=len(faces)-len(np.unique(np.sort(faces,axis=1),axis=0))
    edges=np.concatenate([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]]);sign=np.where(edges[:,0]<edges[:,1],1,-1)
    e,inv,c=np.unique(np.sort(edges,axis=1),axis=0,return_inverse=True,return_counts=True)
    winding=int(np.count_nonzero(np.bincount(inv,weights=sign)[c==2]))
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    g=coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),shape=(len(v),len(v)))
    comp=int(connected_components(g,directed=False,return_labels=False))
    sig=float(np.sum(np.einsum('ij,ij->i',a[:,0],np.cross(a[:,1],a[:,2])))/6)
    report=dict(triangles=n,vertices=len(v),duplicate=dup,degenerate=deg,boundary=int(np.count_nonzero(c==1)),nonmanifold=int(np.count_nonzero(c>2)),winding=winding,components=comp,signed_volume_mm3=sig)
    report['pass']=not any(report[k] for k in ('duplicate','degenerate','boundary','nonmanifold','winding')) and comp==1 and sig>0
    return report
def solid_coupon(p,n):
    from serial_ops import cut,intersect
    s=rounded_box(0,0,p.units*p.pitch+12,30,3,0,18)
    # Precut the top well before the full negative, as actual native case
    # sequence. This removes coincident cap-well side planes beforehand.
    s=valid_one(cut(s,rounded_box(0,0,p.units*p.pitch+.95,22,.5,10.1,18.1)),'native top well')
    candidate=valid_one(cut(s,n),'native MX cut')
    marker=cq.Solid.makeCylinder(.025,.5,V(-.635,3.81,2.2))
    before=candidate.intersect(marker).Volume()
    relief=solid_relief(p)[:-1] # top cap well already removed by native first operation
    assert all(t.intersect(marker).Volume()<1e-8 for t in relief)
    # Genuine native serial cuts; don't delete detached material.
    for i,t in enumerate(relief):
        candidate=valid_one(cut(candidate,t),f'solid stabilizer relief {i}')
    after=candidate.intersect(marker).Volume()
    assert abs(before-after)<1e-8 and after>0
    return candidate,dict(marker_before=before,marker_after=after,marker_unchanged=True,plate_top_mm=8.35,body_height_mm=18.,native_relief_count=len(relief),provisional_hardware_fit=True)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);ap.add_argument('--native-negative-source',type=Path);ap.add_argument('--only-solid',action='store_true');a=ap.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
    records=[]
    def save(s,name,p,proof=None):
        step=o/(name+'.step');stl=o/(name+'.stl')
        cq.exporters.export(s,str(step));s.exportStl(str(stl),.025,.1)
        audit=raw_audit(stl);r=dict(name=name,params=asdict(p),stem_spacing_mm=p.offset*2,raw=audit,extra=proof)
        print(r,flush=True);records.append(r);assert audit['pass'],r
    if not a.only_solid:
        for units in (2.,6.25):
            for connected in (True,False):
                for th,c in [(1.5,0.),(1.5,.1),(1.4,.1),(1.6,.1)]:
                    p=Stabilizer(units=units,plate=th,clearance=c,connected=connected)
                    save(plate_coupon(p),f'plate-{units:g}u-{"connected" if connected else "isolated"}-{th:g}mm-clear-{c:g}',p)
    if a.native_negative_source:
        sys.path.insert(0,str(a.native_negative_source.resolve()))
        from assemble_negative_v9 import build
        n=build(marker_diameter=.05)
        for units in (2.,6.25):
            p=Stabilizer(units=units,plate=1.5,clearance=.1,connected=False)
            s,proof=solid_coupon(p,n);save(s,f'solid-{units:g}u-isolated-1.5mm-clear-.1',p,proof)
    (o/'audit.json').write_text(json.dumps(records,indent=2))
if __name__=='__main__':main()
