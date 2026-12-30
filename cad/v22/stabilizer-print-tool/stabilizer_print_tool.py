"""Reusable source-native stabilizer negative + removable support outputs.

Functional negative primitives are unchanged from exact prior native source
stabilizer_native.py. Never merge support with host solid, its MX core, or
with each other; the bed-facing lower neck cannot preserve clearance and
printable width. User must select exact matching hardware. 6.25U not enabled.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib, sys, types, uuid
EXPECTED='f6d2beb7a94e91e4c1c1a983e0d120d0cbe4550c4bee41c01b5965388e00a021'
@dataclass(frozen=True)
class PrintTool:
    units:float=2.0
    plate:float=1.5
    housing_clearance_total:float=.1
    ledge_top:float=8.35
    support_gap:float=.2
    lower_depth:float=16.5
    lower_radius:float=.6
    bed_z:float=0.0
def _verified_source():
    # Open once, verify before execution, and load these exact bytes. Do not
    # import an ambient module or allow a preloaded module to substitute code.
    source=Path(__file__).with_name('stabilizer_native.py')
    data=source.read_bytes()
    if hashlib.sha256(data).hexdigest()!=EXPECTED:raise ValueError('exact source fingerprint changed')
    name='_tmk_stabilizer_native_'+uuid.uuid4().hex
    module=types.ModuleType(name);module.__file__=str(source)
    sys.modules[name]=module  # dataclass declaration consults its module
    try:
        exec(compile(data,str(source),'exec'),module.__dict__)
    finally:
        sys.modules.pop(name,None)
    return module

def make_tool(p=PrintTool(),with_supports=True):
    if p.units != 2.0:raise ValueError('only 2U source family matched by isolated coupon; 6.25U not verified, others require matching registration')
    if (p.plate,p.housing_clearance_total,p.ledge_top,p.support_gap,p.lower_depth,p.lower_radius,p.bed_z)!=(1.5,.1,8.35,.2,16.5,.6,0.0):
        raise ValueError('new parameter set needs separate fit/removal review')
    native=_verified_source()
    src=native.Stabilizer(units=p.units,plate=p.plate,clearance=p.housing_clearance_total,connected=False)
    negatives=native.solid_relief(src,p.ledge_top,18.)[:-1]
    assert len(negatives)==7
    # cap well is a distinct upstream operation in authored-native source.
    # Generic lower relief constructs 9.3 x 16.5; clearance adds width,
    # not depth. Retain the exact reviewed 8.9 x 16.1 plug. The actual
    # coupon pocket was 16.5 deep; host clearance cannot be inferred here.
    w=9.2+p.housing_clearance_total-2*p.support_gap
    d=p.lower_depth-2*p.support_gap;radius=p.lower_radius-p.support_gap
    top=p.ledge_top-p.plate-p.support_gap
    supports=[native.rounded_box(x*src.offset,-.5,w,d,radius,p.bed_z,top) for x in (-1,1)] if with_supports else []
    return {'negative_tools':negatives,'support_positives':supports,'negative_scope':'exact seven bed/ledge/raceway tools, authored MX and cap-well source applied separately','support_scope':'distinct co-print native shapes, no shared core or raceway support; exact isolated coupon only; host-dependent clearance and extraction required'}
if __name__=='__main__':
    q=make_tool();assert len(q['negative_tools'])==7 and len(q['support_positives'])==2
    assert all(x.isValid()and len(x.Solids())==1 for x in q['support_positives'])
    assert all(abs(x.Volume()-951.9651545834197)<1e-6 for x in q['support_positives'])
    assert len(make_tool(with_supports=False)['support_positives'])==0
    try:make_tool(PrintTool(units=6.25))
    except ValueError:pass
    else:raise AssertionError('unverified 6.25U not blocked')
    print('Reusable exact-source 2U tool smoke test PASS; no host fit or new manufacturing qualification.')
