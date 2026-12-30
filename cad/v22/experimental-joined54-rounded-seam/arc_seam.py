"""Alternative dry Joined54 local seam: tangent arcs, lines, 0.20 mm core gap.
Not the prior cubic K profile. Planar concept only; no whole plate or manufacturing approval.
"""
import cadquery as cq, math, json, hashlib, io
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Common
from OCP.BRepTools import BRepTools
from OCP.TopTools import TopTools_FormatVersion
from OCP.BRep import BRep_Tool
from pathlib import Path

X=-35.005; RADIUS=2.0; AMPLITUDE=5.5; GAP=.2; LIMIT=1e-5
CENTERS=(22.5,37.5); MOUNTS=((X-10,30),(X+10,30)); MOUNT_R=7.45
PRIOR_FIVE=((-165,-93),(-162.891461131602,86),(165,-93),(162.891461131602,86),(0,-4))
V=lambda x,y:cq.Vector(X+x,y,0)
def line(a,b):return cq.Edge.makeLine(V(*a),V(*b))
def arc(cx,cy,r,a,b):
    def p(t):return V(cx+r*math.cos(t),cy+r*math.sin(t))
    return cq.Edge.makeThreePointArc(p(a),p((a+b)/2),p(b))
def taper(y,x0,x1):
    # Two equal tangent circular arcs; central reflection about midpoint.
    delta=x1-x0;sgn=1 if delta>0 else -1; d=abs(delta);h=3.
    rr=(d*d+h*h)/(4*d);theta=2*math.atan(d/h)
    def p(t):return (x0+sgn*rr*(1-math.cos(t)),y+rr*math.sin(t))
    a=(x0,y);m=((x0+x1)/2,y+1.5);b=(x1,y+3)
    c=p(theta/2);q=(x0+x1-c[0],2*y+3-c[1])
    return [cq.Edge.makeThreePointArc(V(*a),V(*c),V(*m)),cq.Edge.makeThreePointArc(V(*m),V(*q),V(*b))]
def side(s):
    o=s*GAP/2
    edges=[line((s*.005,10),(s*.005,15)),*taper(15,s*.005,o)]
    last=18.
    for y in CENTERS:
        # Right-normal signed offset. Two concave quarter circles and one convex semicircle.
        edges += [line((o,last),(o,y-4)),
                  arc(2,y-4,2-o,math.pi,math.pi/2),
                  line((2,y-2+o*-1),(AMPLITUDE-2,y-2+o*-1)),
                  arc(AMPLITUDE-2,y,2+o,-math.pi/2,math.pi/2),
                  line((AMPLITUDE-2,y+2+o),(2,y+2+o)),
                  arc(2,y+4,2-o,-math.pi/2,-math.pi),
                 ]
        last=y+4
    return edges+[line((o,last),(o,42)),*taper(42,o,s*.005),line((s*.005,45),(s*.005,50))]
def face_from(edges):
    w=cq.Wire.assembleEdges(edges)
    if not BRep_Tool.IsClosed_s(w.wrapped):raise ValueError('not closed')
    f=cq.Face.makeFromWires(w)
    if not f.isValid():raise ValueError('invalid native planar face')
    return f
def gap_face():
    return face_from(side(+1)+[line((.005,50),(-.005,50))]+side(-1)+[line((-.005,10),(.005,10))])
def rectangle():
    return face_from([line((-30,10),(30,10)),line((30,10),(30,50)),line((30,50),(-30,50)),line((-30,50),(-30,10))])
def disk(x,y,r):
    return cq.Face.makeFromWires(cq.Wire.makeCircle(r,cq.Vector(x,y,0),cq.Vector(0,0,1)))
def area(s):return math.fsum(f.Area() for f in s.Faces())
def fingerprint(s):
    b=io.BytesIO();BRepTools.Write_s(s.wrapped,b,False,False,TopTools_FormatVersion.TopTools_FormatVersion_VERSION_1)
    return [area(s),hashlib.sha256(b.getvalue()).hexdigest()]
def op(a,b,op_type,log,name):
    before=(fingerprint(a),fingerprint(b));op=op_type();op.SetNonDestructive(True)
    result=a._bool_op((a,),(b,),op,parallel=False)
    after=(fingerprint(a),fingerprint(b));log.append({'name':name,'before':before,'after':after,'done':op.IsDone(),'result':fingerprint(result)})
    if not op.IsDone() or before!=after:raise ValueError(name+': input changed or operation failed')
    return result
def main():
    rec={'status':'HOLD','release_authorized':False,'prior_cubic_status':'HOLD','scope':'alternative planar 60x40 local crop; no actual full plate cut or new mount qualification','core_gap_mm':GAP,'peak_x_mm':AMPLITUDE,'prior_peak_x_mm':7.0,'centers_y_mm':CENTERS,'optional_mount_centers_xy_mm':MOUNTS,'retention_guard_radius_mm':MOUNT_R,'legacy_five_unchanged_axes':PRIOR_FIVE,'same_thickness_mm':2,'unchanged_equivalent_volume_limit_mm3':LIMIT,'operations':[]}
    try:
        gap=gap_face();stock=rectangle();before=(fingerprint(stock),fingerprint(gap));rec['initial']=before
        # core length: eight straight y millimetres plus two lobes, each four quarter arcs and two 1.5 mm horizontal lines.
        expected=.1+.63+GAP*(8+2*(2*math.pi*RADIUS+2*(AMPLITUDE-2*RADIUS)))
        # Half-lobe integral R² - pi*R²/4 + R*(amplitude-R) + pi*R²/4 = R*amplitude.
        # Two halves, two lobes, and L-R twice the transferred area.
        expected_transfer_area=8*RADIUS*AMPLITUDE
        rec['expected_gap_area_mm2']=expected
        rec['expected_left_minus_right_area_mm2']=expected_transfer_area
        rec['gap_area_error_equivalent_mm3']=2*abs(before[1][0]-expected)
        if rec['gap_area_error_equivalent_mm3']>=LIMIT:raise ValueError('analytic gap area fails')
        rec['gap_edge_types']={t:sum(e.geomType()==t for e in gap.Edges()) for t in ('CIRCLE','LINE')}
        if sum(rec['gap_edge_types'].values())!=len(gap.Edges()):raise ValueError('unexpected curve representation')
        # Keep a single direct separation check per optional mount; conservative full projected R7.45 disk.
        rec['mount_guard_clearance_mm']=[gap.distance(disk(x,y,MOUNT_R)) for x,y in MOUNTS]
        if min(rec['mount_guard_clearance_mm'])<=0:raise ValueError('intersects optional mount guard')
        rec['legacy_axis_crop_distance_mm']=[math.hypot(max(abs(x-X)-30,0),max(10-y,y-50,0)) for x,y in PRIOR_FIVE]
        if min(rec['legacy_axis_crop_distance_mm'])<=MOUNT_R:raise ValueError('legacy mount enters local crop')
        result=op(stock,gap,BRepAlgoAPI_Cut,rec['operations'],'stock minus gap')
        if not result.isValid() or len(result.Faces())!=2:raise ValueError('partition not two valid faces')
        L,R=sorted(result.Faces(),key=lambda f:f.Center().x)
        common=op(stock,gap,BRepAlgoAPI_Common,rec['operations'],'stock common gap')
        snap0=tuple(fingerprint(x) for x in (stock,L,R,common))
        rec['initial_partition_snapshot']=snap0
        balance=2*abs(math.fsum((snap0[0][0],-snap0[1][0],-snap0[2][0],-snap0[3][0])))
        transfer=2*(snap0[1][0]-snap0[2][0]);error=abs(transfer-2*expected_transfer_area)
        rec.update(balance_equivalent_mm3=balance,left_minus_right_equivalent_mm3=transfer,transfer_error_equivalent_mm3=error)
        overlap=2*area(op(L,R,BRepAlgoAPI_Common,rec['operations'],'left common right'))
        outside=2*max(area(op(L,stock,BRepAlgoAPI_Cut,rec['operations'],'left outside stock')),area(op(R,stock,BRepAlgoAPI_Cut,rec['operations'],'right outside stock')))
        snap1=tuple(fingerprint(x)for x in (stock,L,R,common));rec.update(final_partition_snapshot=snap1,overlap_equivalent_mm3=overlap,outside_equivalent_mm3=outside)
        if snap0!=snap1 or before!=(fingerprint(stock),fingerprint(gap)):raise ValueError('immutable snapshot changes')
        if max(balance,error,overlap,outside)>=LIMIT:raise ValueError('unchanged material/transfer gate fails')
        rec['status']='LOCAL_ALTERNATIVE_PLANAR_PASS_ONLY'
    except Exception as e:rec['error']=str(e)or type(e).__name__
    print(json.dumps(rec,indent=2,allow_nan=False))
    return int(rec['status']=='HOLD')
if __name__=='__main__':raise SystemExit(main())
