"""Scalar-only historical vs cached post-cut default mass sequence on caller's exact guarded pre/post BREP."""
import argparse,hashlib,json,math,statistics,time
if not __debug__:
    raise SystemExit("Benchmark requires non-optimized Python")
from pathlib import Path
import cadquery as cq
from OCP.BRep import BRep_Tool
def native(path,digest):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==digest
    s=cq.Shape.importBrep(str(path))
    assert s.isValid() and len(s.Solids())==1 and len(s.Shells())==1 and BRep_Tool.IsClosed_s(s.Shells()[0].wrapped)
    return s
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--before',type=Path,required=True);p.add_argument('--before-sha256',required=True)
    p.add_argument('--after',type=Path,required=True);p.add_argument('--after-sha256',required=True)
    p.add_argument('--marker-x',type=float,required=True);p.add_argument('--marker-y',type=float,required=True);p.add_argument('--marker-yaw',type=float,required=True)
    p.add_argument('--marker-before-mm3',type=float,required=True);p.add_argument('--marker-after-mm3',type=float,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args();assert not a.output.exists()
    before=native(a.before,a.before_sha256);after=native(a.after,a.after_sha256)
    # Historical source marker, same placement formula; prior actual guard remains required.
    w=cq.Solid.makeCylinder(.025,.25,cq.Vector(-.635,3.81,2.35)).rotate((0,0,0),(0,0,1),a.marker_yaw).translate((a.marker_x,a.marker_y,0))
    assert all(math.isfinite(x)for x in (a.marker_before_mm3,a.marker_after_mm3))
    rows=[]
    def run(mode):
        start=time.perf_counter();calls=[]
        def volume(label,s):
            t=time.perf_counter();v=s.Volume();assert math.isfinite(v)
            calls.append({'call':label,'elapsed_s':time.perf_counter()-t,'value_mm3':v});return v
        b,e=a.marker_before_mm3,a.marker_after_mm3;bv=volume('before native volume',before)
        if mode=='historical':
            assert abs(b-e)<1e-7 and abs(e-volume('marker expected for assert',w))<1e-7 and bv-volume('post native volume for assert',after)>1e-6
            row={'removed_mm3':bv-volume('post native volume for log',after),'marker_expected_mm3':volume('marker expected for log',w)}
        else:
            assert abs(b-e)<1e-7
            expected=volume('marker expected once',w);assert abs(e-expected)<1e-7
            removed=bv-volume('post native volume once',after);assert removed>1e-6
            row={'removed_mm3':removed,'marker_expected_mm3':expected}
        return {'mode':mode,'elapsed_s':time.perf_counter()-start,'calls':calls,'row':row}
    for mode in ('historical','cached','cached','historical'):rows.append(run(mode))
    assert all(r['row']==rows[0]['row']for r in rows)
    means={m:statistics.mean(r['elapsed_s']for r in rows if r['mode']==m)for m in ('historical','cached')}
    out={'scope':'Scalar-only benchmark; no cutting, exchange, or geometry acceptance','cadquery_version':cq.__version__,'before_sha256':a.before_sha256,'after_sha256':a.after_sha256,'runs':rows,'average_s':means,'saved_s':means['historical']-means['cached'],'scalar_only_speedup':means['historical']/means['cached']}
    with a.output.open('x')as f:json.dump(out,f,indent=2)
    print(json.dumps(out,indent=2))
if __name__=='__main__':main()
