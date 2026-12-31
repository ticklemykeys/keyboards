"""Private diagnostics only. Linux, Python 3.12. No production gate."""
import os, sys, io, hashlib, json, platform, time, traceback, inspect
from pathlib import Path
from importlib.metadata import version
import cadquery as cq
import OCP
from OCP.BOPAlgo import BOPAlgo_BOP, BOPAlgo_CUT
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BinTools import BinTools
from OCP.BRep import BRep_Tool as T
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepTools import BRepTools
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.gp import gp_Pnt
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE

root=Path(__file__).resolve().parent
sha=lambda b:hashlib.sha256(b).hexdigest()
clock=time.perf_counter

def require(ok,why):
    if not ok: raise RuntimeError(why)

def snapshot(s):
    stream=io.BytesIO()
    BinTools.Write_s(s.wrapped,stream)
    return stream.getvalue()

def leaves(s):
    if s.ShapeType() in ('Compound','CompSolid'):
        for sub in s: yield from leaves(sub)
    else: yield s

def profile(s):
    ls=list(leaves(s))
    solids=[x for x in ls if x.ShapeType()=='Solid']
    kind=('empty' if not ls else 'solid' if len(solids)==len(ls)
          else 'mixed' if solids else 'lower')
    return dict(kind=kind,leaves=[x.ShapeType() for x in ls],
                valid=s.isValid() and all(x.isValid() for x in solids),
                signed=[x.Volume() for x in solids])

def location(s):
    tr=s.wrapped.Location().Transformation()
    return [tr.Value(i,j) for i in range(1,4) for j in range(1,5)]

def detail(s):
    d=profile(s)
    b=Bnd_Box()
    BRepBndLib.AddOptimal_s(s.wrapped,b,False,False)
    d.update(box=b.Get(),center=s.Center().toTuple(),location=location(s),
             exact=BRepCheck_Analyzer(s.wrapped,True,False,True).IsValid(),
             closed=[T.IsClosed_s(x.wrapped) for x in s.Shells()],
             tolerance={k:[T.Tolerance_s(x.wrapped) for x in getattr(s,k)()]
                        for k in ('Vertices','Edges','Faces')},faces=[],classes=[])
    for solid in s.Solids():
        c=BRepClass3d_SolidClassifier(solid.wrapped)
        c.PerformInfinitePoint(1e-7)
        inf=c.State().name
        probes=[]
        lo,hi=d['box'][:3],d['box'][3:]
        for f in (.1,.5,.9):
            p=[x+(y-x)*f for x,y in zip(lo,hi)]
            c.Perform(gp_Pnt(*p),1e-7)
            probes.append([p,c.State().name])
        d['classes'].append(dict(infinite=inf,probes=probes,orientation=solid.wrapped.Orientation().name))
    for face in s.Faces():
        f=face.wrapped
        edges=[]
        it=TopExp_Explorer(f,TopAbs_EDGE)
        while it.More():
            e=cq.Shape.cast(it.Current()).wrapped
            pc=T.CurveOnSurface_s(e,f,0.,0.)
            edges.append([e.Orientation().name,T.IsClosed_s(e,f),T.Degenerated_s(e),
                          T.SameRange_s(e),T.SameParameter_s(e),pc is not None])
            it.Next()
        d['faces'].append(dict(surface=face.geomType(),uv=BRepTools.UVBounds_s(f),
                               orientation=f.Orientation().name,location=location(face),
                               wires=len(face.Wires()),edges=edges))
    return d

def check_input(d):
    require(d['valid'] and d['exact'] and d['leaves']==['Solid'] and d['signed'][0]>0
            and d['closed'] and all(d['closed']) and d['classes'][0]['infinite']=='TopAbs_OUT',
            'invalid, inverted, open or impure operand')

def alerts(op):
    def dump(method):
        stream=io.BytesIO()
        method(stream)
        return stream.getvalue().decode(errors='replace')
    return dict(errors=op.HasErrors(),warnings=op.HasWarnings(),
                error_text=dump(op.DumpErrors),warning_text=dump(op.DumpWarnings))

def evaluate(a,b,mode,save,event):
    before=[sha(snapshot(x)) for x in (a,b)]
    require(mode in ('serial','nd','nd_obb','wrapper'),'unknown operation')
    legacy=mode=='wrapper'
    op=BRepAlgoAPI_Cut() if legacy else BOPAlgo_BOP()
    if not legacy:
        op.AddArgument(a.wrapped)
        op.AddTool(b.wrapped)
        op.SetOperation(BOPAlgo_CUT)
        op.SetNonDestructive(mode in ('nd','nd_obb'))
        op.SetUseOBB(mode=='nd_obb')
        op.SetRunParallel(False)
    event('start_cut',obb=mode=='nd_obb',before=before,nd=op.NonDestructive(),fuzzy=op.FuzzyValue(),
          glue=op.Glue().name,inversion=op.CheckInverted(),api=type(op).__name__)
    t=clock()
    try:
        if legacy: result=a._bool_op((a,),(b,),op,parallel=False)
        else: op.Perform()
    finally:
        wall=clock()-t
        report=dict(done=op.IsDone(),alerts='unbound') if legacy else alerts(op)
        event('end_cut',seconds=wall,report=report,parallel=op.RunParallel())
        after=[save('post'+str(i)+'.bin',snapshot(x)) for i,x in enumerate((a,b))]
        event('mutation',after=after,changed=[x!=y for x,y in zip(before,after)])
    if legacy: require(op.IsDone(),'wrapper failed')
    else:
        require(not report['errors'] and not op.Shape().IsNull(),'failed/null cut')
        result=cq.Shape.cast(op.Shape())
    t=clock()
    digest=save('result.bin',snapshot(result))
    r=profile(result)
    event('result',sha256=digest,seconds=clock()-t,**r)
    if not legacy:
        require(not report['warnings'],'native warning')
        require(not op.NonDestructive() or before==after,'non-destructive fingerprint changed')
    if r['kind']=='solid':
        for x in leaves(result):
            d=detail(x)
            event('result_solid',**d)
            check_input(d)
    return r

def factory(case):
    if case=='feature': return feature()
    require(case in ('same','partial','disjoint','pocket'),'unknown fixture')
    if case=='pocket':
        return pocket()
    return cq.Solid.makeBox(10,10,10)

def pocket():
    box=cq.Solid.makeBox(10,10,10)
    op=BOPAlgo_BOP()
    op.AddArgument(box.wrapped)
    op.AddTool(cq.Solid.makeCylinder(2,8,cq.Vector(5,5,4)).wrapped)
    op.SetOperation(BOPAlgo_CUT)
    op.SetRunParallel(False)
    op.Perform()
    report=alerts(op)
    require(not report['errors'] and not report['warnings'],str(report))
    return cq.Shape.cast(op.Shape())

def freeze(case,out):
    out.mkdir(mode=0o700)
    a=factory(case)
    native=snapshot(a)
    (out/'native.bin').write_bytes(native)
    dx={'partial':4,'disjoint':15}.get(case,0)
    target=a.translate((dx,0,0)) if dx else a
    (out/'target.bin').write_bytes(snapshot(target))
    path=out/'delivery.step'
    cq.exporters.export(target,str(path))
    (out/'after_export.bin').write_bytes(snapshot(target))
    data=path.read_bytes()
    require(b'DATA;' in data and data.rstrip().endswith(b'END-ISO-10303-21;'),'incomplete STEP')
    ids={f.name:sha(f.read_bytes()) for f in out.iterdir()}
    ids.update(dx=dx,data=sha(data.split(b'DATA;',1)[1]))
    (out/'freeze.json').write_text(json.dumps(ids,indent=2))
    return path,ids

def run(out,case,mode,reverse,reference):
    out.mkdir(mode=0o700)
    t0=clock()
    record=dict(status='HOLD',case=case,mode=mode,reverse=reverse,events=[])
    def save(name,data):
        (out/name).write_bytes(data)
        return sha(data)
    def event(stage,**values):
        record['events'].append(dict(stage=stage,elapsed=clock()-t0,**values))
        tmp=out/'temp'
        tmp.write_text(json.dumps(record,allow_nan=False))
        tmp.replace(out/'receipt.json')
    event('start')
    try:
        a=factory(case)
        native=save('native.bin',snapshot(a))
        path,ids=reference
        event('pre_export_replica',native=native,ids=ids)
        require(native==ids['native.bin'] and sha(path.read_bytes())==ids['delivery.step'],
                'native rebuild or frozen delivery drift')
        imported=cq.importers.importStep(str(path))
        roots=imported.vals()
        event('readback',roots=[profile(x) for x in roots])
        require(len(roots)==1 and list(leaves(roots[0])) and
                profile(roots[0])['leaves']==['Solid'],'extra STEP content')
        b,=imported.solids().vals()
        event('parsed',digest=save('parsed.bin',snapshot(b)))
        for tag,s in [('source',a),('parsed',b)]:
            d=detail(s)
            event(tag,**d)
            check_input(d)
        delta=abs(a.Volume()-b.Volume())
        relative=delta/max(abs(a.Volume()),1.)
        event('mass',absolute=delta,relative=relative)
        require(delta<1e-4 and relative<1e-9,'mass gate')
        require(sha(path.read_bytes())==ids['delivery.step'],'delivery changed while reading')
        ready=[sha(snapshot(x)) for x in (a,b)]
        event('ready',digests=ready)
        if 'ready' in ids: require(ready==ids['ready'],'pre-cut fingerprint drift')
        else: ids['ready']=ready
        if mode=='acquisition':
            record['status']='ACQUISITION_ONLY'
            event('complete')
            return
        r=evaluate(b if reverse else a,a if reverse else b,mode,save,event)
        expected={'partial':400,'disjoint':1000}.get(case,0)
        require(r['valid'] and all(v>0 for v in r['signed']),'invalid result')
        if expected:
            require(r['leaves']==['Solid'] and abs(sum(r['signed'])-expected)<1e-5,
                    'control volume/topology')
        else:
            require(r['kind'] in ('solid','empty') and sum(r['signed'])<1e-5,'material gate')
            if case!='feature': require(r['kind']=='empty','expected true empty')
        record['status']='OBSERVATION_ONLY' if mode=='wrapper' else 'DIRECTION_MATCH'
        event('complete',expected=expected)

    except BaseException:
        event('exception',trace=traceback.format_exc())
        raise

def main():
    out=Path(sys.argv[1]).resolve()
    out.mkdir(mode=0o700)
    (out/"status").write_text("HOLD")
    pins=dict(l.split('==') for l in (root/'requirements.txt').read_text().splitlines() if '==' in l)
    actual={k:version(k) for k in pins}
    info=dict(python=sys.version,exe=sys.executable,platform=platform.platform(),
              packages=actual,ocp=OCP.__version__,args=sys.argv,script=sha(Path(__file__).read_bytes()),
              wrapper=sha(inspect.getsource(cq.Shape._bool_op).encode()),
              extension=sha(Path(OCP.OCP.__file__).read_bytes()),
              source=sha((root/'requirements.txt').read_bytes()),
              env={k:os.getenv(k) for k in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS')})
    info.update(files={f.name:sha(f.read_bytes()) for f in root.glob('*.py')},
                process=os.getpid(),python_binary=sha(Path(sys.executable).read_bytes()))
    (out/'runtime.json').write_text(json.dumps(info,indent=2))
    require(actual==pins and sys.version_info[:2]==(3,12) and __debug__,'pins/assertions')
    require(len(sys.argv) in (2,3),'usage: run.sh NEW_OUTPUT [TRUSTED_SOURCE_DIR]')
    for case in ['same','partial','disjoint','pocket','feature']:
        if case=='feature':
            if len(sys.argv)==2: break
            global feature
            import runpy
            adapter=root/'adapter.py'
            feature=runpy.run_path(str(adapter))['bind'](Path(sys.argv[2]).resolve(),out)
        ref=freeze(case,out/(case+'-frozen'))
        for mode in ['serial','nd','nd_obb','wrapper']:
            for rev in [False,True]:
                name=f'{case}-{mode}-{int(rev)}'
                print(name,flush=True)
                run(out/name,case,mode,rev,ref)
    (out/'status').write_text('DIAGNOSTICS_COMPLETE_ONLY')
    print('diagnostic sequence complete',flush=True)

if __name__=='__main__': main()
