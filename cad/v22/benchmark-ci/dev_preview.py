"""Explicit, advisory, local joined-family development preview. Never release."""
import argparse, hashlib, importlib, importlib.metadata, importlib.util, json, math, os
from pathlib import Path
import subprocess, sys, time

SCHEMA='tmk.cad.dev-preview.v1'
SCOPE='DEVELOPMENT PREVIEW ONLY; partial joined side, not for print, not an engineering/release proof'
SUB='cad/v22/dec26-joined-family-full-source-ci'
ENTRY=SUB+'/joined_full_ci.py'
PRESETS=('narrow36','wide36','extended54')
KEYS=(0,1,3,6)
RUNTIME_PINS={'numpy':'2.3.5','scipy':'1.17.0','vtk':'9.3.1','cadquery':'2.7.0','cadquery-ocp':'7.8.1.1.post1'}
INPUTS={'center-stock.step','left-stock.step','left-well.step','lower-native-clipped.step','lower-native-full.step','right-stock.step','right-well.step','rim-tool.step','stock.step','well-tool.step'}
OMITTED={
 'marker_retention':'NOT_RUN',
 'signed_STEP_exchange':'NOT_RUN',
 'strict_raw_STL_audit':'NOT_RUN',
 'rim_cut':'NOT_RUN',
 'center_and_other_side':'NOT_RUN',
 'hardware_routes_and_assembly':'NOT_RUN',
 'print_fit_and_release':'NOT_RUN',
}
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def clean(p):
    p=Path(p).absolute();need(p.resolve()==p,'noncanonical/symlink path');return p
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    need(p.resolve()==p and p.is_file() and p.stat().st_size<8*1024*1024,'invalid preview input receipt')
    return json.loads(p.read_text())
def write(p,o):
    need(not os.path.lexists(p),'refusing to overwrite preview file')
    with p.open('x') as f:json.dump(o,f,indent=2,allow_nan=False);f.write('\n')
def update(p,o):
    need(p.is_file() and not p.is_symlink(),'unsafe preview receipt')
    tmp=p.with_suffix('.json.tmp');write(tmp,o);os.replace(tmp,p)
def git(repo,*a):
    return subprocess.check_output(['git','-C',str(repo),*a],timeout=30).decode('utf-8').rstrip('\n')
def source_state(repo):
    repo=clean(repo)
    need(repo.is_dir() and clean(git(repo,'rev-parse','--show-toplevel'))==repo,'expected explicit local Git checkout root')
    commit=git(repo,'rev-parse','HEAD')
    names=git(repo,'ls-files','-z','--',SUB).split('\0');names=[x for x in names if x]
    need(len(names)==len(set(names)) and ENTRY in names,'joined source not tracked or duplicate index entries')
    # Deliberately allow tracked working-tree edits. Do not execute untracked,
    # ignored bytecode or symlinked native sources. Record exact edited bytes.
    files={str(p.relative_to(repo)) for p in (repo/SUB).rglob('*') if p.is_file() or p.is_symlink()}
    need(files==set(names),'native source closure has missing or untracked/ignored files')
    hashes={};digest=hashlib.sha256()
    for name in sorted(names,key=Path):
        p=repo/name;need(p.resolve()==p and p.is_file(),'native source not regular/canonical')
        b=p.read_bytes();hashes[name]=hashlib.sha256(b).hexdigest()
        if p.suffix=='.py':
            digest.update(str(p.relative_to(repo/SUB)).encode()+b'\0'+b+b'\0')
    dirty=bool(git(repo,'status','--porcelain','--',SUB))
    return dict(source_commit=commit,source_digest=digest.hexdigest(),source_file_sha256=hashes,native_source_dirty=dirty)
def execution_check():
    need(sys.flags.optimize==0 and sys.flags.isolated==1 and sys.flags.dont_write_bytecode==1,'launch fresh isolated Python with -I -B, never -O')
def runtime():
    versions={x:importlib.metadata.version(x) for x in RUNTIME_PINS}
    need(versions==RUNTIME_PINS,'install the pinned source-native CAD requirements before preview')
    return dict(python=sys.version,packages=versions)
def configure_native_child_env(commit):
    # Original source prepare launches a synchronous Python helper via
    # sys.executable without parent interpreter flags. Do not let inherited
    # PYTHONOPTIMIZE/PYTHONPATH disable assertions or shadow dependencies,
    # and prevent its source-local bytecode from polluting the fingerprint.
    for name in tuple(os.environ):
        if name.startswith('PYTHON'):os.environ.pop(name)
    os.environ.update(GITHUB_SHA=commit,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1')
def import_native(repo,preset):
    p=repo/ENTRY
    # Resolve installed dependencies before introducing the edited local lane.
    # The developer owns/trusts their tracked source; this is not an arbitrary
    # repository execution or package-shadowing mechanism.
    for name in ('cadquery','OCP','numpy','scipy','vtk'):
        module=importlib.import_module(name)
        location=Path(module.__file__).resolve()
        need(repo not in location.parents,'CAD runtime resolved inside edited repository')
    sys.dont_write_bytecode=True;sys.path.insert(0,str(p.parent))
    spec=importlib.util.spec_from_file_location('tmk_joined_dev_preview_native',p)
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    m.PRESET=preset;m.FAMILY=m.PRESETS[preset];m.KEYS=m.build_layout(m.FAMILY)
    need(len(m.KEYS)==(27 if preset=='extended54' else 18),'unexpected native layout key count')
    return m
def prepared_state(root,state,preset):
    root=clean(root);d=root/'prepare';p=d/'manifest.json';m=read(p)
    need(m['source_only'] is True and m['status']=='prepared' and m['variant']==preset and m['source_commit']==state['source_commit'] and m['source_digest']==state['source_digest'],'preparation does not match current exact native source/preset')
    entries=m['generated_inputs'];items={x['path']:x for x in entries}
    need(set(items)==INPUTS and len(entries)==len(items),'unexpected native preparation files')
    need({x.name for x in d.glob('*.step')}==INPUTS,'unexpected preparation STEP directory')
    for name,r in items.items():
        f=d/name;need(f.resolve()==f and f.is_file() and f.stat().st_size==r['bytes'] and sha(f)==r['sha256'],'preparation bytes mismatch: '+name)
    return dict(manifest_sha256=sha(p),generated_inputs=items,layout=m['layout'])
def prep_identity(state,rt,preset,validation):
    return dict(schema=SCHEMA,scope=SCOPE,status='PREVIEW_PREPARATION_ONLY',source=state,runtime=rt,preset=preset,preparation=validation,release_qualification='NOT_EVALUATED')
def prepare(m,out,repo,state,rt,preset,prior):
    start=time.perf_counter()
    if prior is None:
        root=out/'preview-preparation';root.mkdir()
        # Exact native source intermediate prepare only; never component/main.
        m.prepare(root)
        need(source_state(repo)==state,'native source changed during prepare')
        v=prepared_state(root,state,preset);p,_=m.verify_prep(root)
        need(p==root/'prepare','native verifier returned unexpected path')
        identity=prep_identity(state,rt,preset,v)
        write(root/'preview-prep-receipt.json',identity)
        reused=False
    else:
        root=clean(prior)
        need(root.is_dir() and root!=out and root not in out.parents and out not in root.parents and repo!=root and repo not in root.parents,'preview preparation must be separate, outside repo/output')
        v=prepared_state(root,state,preset);identity=prep_identity(state,rt,preset,v)
        need(read(root/'preview-prep-receipt.json')==identity,'preview preparation receipt/source/runtime mismatch; fresh prepare required')
        p,_=m.verify_prep(root);need(p==root/'prepare','native verifier returned unexpected path')
        reused=True
    return root,identity,reused,time.perf_counter()-start
def volume(s):
    v=s.Volume();need(type(v) in (int,float) and math.isfinite(v) and v>0,'nonpositive or nonfinite preview native mass');return float(v)
def loop(m,p,hand,count,record):
    # Identical source stock path and exact current native V9a lower clip Z10.1.
    body=m.load(p/f'{hand}-well.step');need(m.valid(body),'invalid preview initial native stock')
    rows=[]
    if count:
        t=m.common(m.load(p/'lower-native-full.step'),m.cq.Solid.makeBox(60,60,30.1,m.V(-30,-30,-20)))
        need(m.valid(t),'invalid clipped native preview tool')
        for i,k in enumerate(m.KEYS[:count]):
            start=time.perf_counter();a=m.placed(t,k,hand)
            bv=volume(body);z=m.cut(body,a);need(m.valid(z),'invalid preview key '+str(i+1))
            zv=volume(z);removed=bv-zv;need(math.isfinite(removed) and removed>1e-6,'nonpositive preview material loss at key '+str(i+1))
            row=dict(key=i+1,hand=hand,removed_mm3=removed,native_valid_single_solid=True,marker_retention='NOT_RUN',wall_s=time.perf_counter()-start)
            rows.append(row);record(row);body=z
    return body
def run(args):
    execution_check()
    need(args.ack_preview,'explicit --ack-preview required')
    repo=clean(args.repo);out=clean(args.out)
    need(out.name.startswith('dev-preview-') and not os.path.lexists(out) and out.parent.is_dir() and out!=repo and repo not in out.parents and out not in repo.parents,'fresh dev-preview-* output directory outside repo required')
    need(args.preset in PRESETS and args.hand in ('left','right') and args.keys in KEYS,'unsupported preview lane/count')
    out.mkdir()
    r=dict(schema=SCHEMA,scope=SCOPE,status='PREVIEW_RUNNING',release_qualification='NOT_EVALUATED',preset=args.preset,hand=args.hand,requested_key_prefix=args.keys,rows=[],validation={**OMITTED,'native_input':'PENDING','native_validity':'PENDING','positive_native_loss':'PENDING' if args.keys else 'NOT_RUN'},timings={})
    q=out/'preview-receipt.json';write(q,r)
    final=None;pending=None
    try:
        state=source_state(repo);rt=runtime();r.update(source=state,runtime=rt)
        configure_native_child_env(state['source_commit'])
        m=import_native(repo,args.preset)
        need(source_state(repo)==state and m.source_digest()==state['source_digest'],'native source changed/import digest mismatch')
        root,identity,reused,t=prepare(m,out,repo,state,rt,args.preset,args.prepared)
        r.update(preparation=identity,preparation_reused=reused);r['timings']['prepare_or_verify_s']=t
        r['validation']['native_input']='SOURCE_PREP_HASH_CHECKED';update(q,r)
        def record(row):r['rows'].append(row);update(q,r)
        start=time.perf_counter();body=loop(m,root/'prepare',args.hand,args.keys,record);r['timings']['native_preview_s']=time.perf_counter()-start
        need(len(r['rows'])==args.keys and m.valid(body),'incomplete/invalid preview native result')
        r['validation']['native_validity']='LOCAL_NATIVE_VALID_ONLY'
        if args.keys:r['validation']['positive_native_loss']='LOCAL_POSITIVE_LOSS_ONLY'
        # Preview geometry is intentionally coarse and not audited. No final
        # native BREP/STEP, raw strict audit, or original delivered mesh path.
        final=out/f'DEV-PREVIEW-NOT-FOR-PRINT-{args.preset}-{args.hand}-keys{args.keys:02}.stl'
        pending=out/'UNVERIFIED-PREVIEW-PENDING.stl';need(not os.path.lexists(final) and not os.path.lexists(pending),'preview export already exists')
        start=time.perf_counter();body.exportStl(str(pending),.15,.25,relative=False);r['timings']['coarse_preview_export_s']=time.perf_counter()-start
        need(pending.resolve()==pending and pending.is_file() and pending.stat().st_size>0,'preview exporter produced no file')
        need(source_state(repo)==state and prepared_state(root,state,args.preset)==identity['preparation'],'source or preparation changed during preview')
        artifact=dict(name=final.name,sha256=sha(pending),bytes=pending.stat().st_size,role='COARSE_UNAUDITED_DEVELOPMENT_PREVIEW_NOT_FOR_PRINT',linear_tolerance_mm=.15,angular_tolerance_rad=.25,relative=False)
        os.replace(pending,final)
        r.update(status='PREVIEW_ONLY',artifact=artifact)
        update(q,r);return 0
    except BaseException as e:
        # This is a fresh owned output directory. If receipt publication itself
        # failed after export, demote the generated preview back to pending.
        if final is not None and pending is not None and final.is_file() and not os.path.lexists(pending):os.replace(final,pending)
        r.pop('artifact',None);r.update(status='PREVIEW_HOLD',error=type(e).__name__+': '+str(e));update(q,r);return 1
def main():
    execution_check()
    # Explicit read-only leaf identity inspector, not a preview/cache consumer.
    if len(sys.argv) > 1 and sys.argv[1] == "leaf-inspect":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import leaf_identity
        return leaf_identity.main(sys.argv[2:])
    p=argparse.ArgumentParser(description=SCOPE, epilog="Read-only leaf identity inspection: leaf-inspect --help")
    p.add_argument('--repo',type=Path,required=True)
    p.add_argument('--preset',choices=PRESETS,required=True)
    p.add_argument('--hand',choices=('left','right'),required=True)
    p.add_argument('--keys',type=int,choices=KEYS,default=3)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--prepared',type=Path,help='previous source/runtime-bound preview-preparation root only')
    p.add_argument('--ack-preview',action='store_true',required=True)
    return run(p.parse_args())
if __name__=='__main__':sys.exit(main())
