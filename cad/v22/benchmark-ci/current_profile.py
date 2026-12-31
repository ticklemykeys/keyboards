"""Observer wrapper around the unmodified current joined/compact source. No geometry/gate replacement."""
import importlib.util, functools, inspect, json, sys,time
from pathlib import Path
source=Path(sys.argv[1]).resolve()
sys.argv=[str(source),*sys.argv[2:]]
sys.path.insert(0,str(source.parent))
spec=importlib.util.spec_from_file_location("bench_current",source)
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
def wrap(name,f):
    @functools.wraps(f)
    def timed(*a,**kw):
        caller=inspect.currentframe().f_back
        context={k:caller.f_locals[k] for k in ("h","i","n","name","hand","row","sign") if isinstance(caller.f_locals.get(k),(str,int))}
        # Called source function and source callsite, never a guessed route classification.
        rec=dict(event="stage_call",function=name,caller=caller.f_code.co_name,line=caller.f_lineno,context=context)
        print(json.dumps({**rec,"state":"START"}),file=sys.stderr,flush=True)
        t=time.perf_counter();ok=False
        try:
            value=f(*a,**kw);ok=True;return value
        finally:
            print(json.dumps({**rec,"state":"RETURN" if ok else "HOLD","wall_s":time.perf_counter()-t}),file=sys.stderr,flush=True)
    return timed
for n in ("build_stock","build_seam","build_rounded_well","build_rim","network","source_trunk","wire_witness","cut","common","overlap","valid","placed","marker","save_shape","load","exchange_report","export_delivered_mesh","run","verify_prep"):
    if callable(getattr(m,n,None)):setattr(m,n,wrap(n,getattr(m,n)))
m.main()
