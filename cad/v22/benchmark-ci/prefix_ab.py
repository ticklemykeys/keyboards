"""Manual, bounded source-native Extended54 right prefix A/B. Never a release gate."""
import argparse, ast, hashlib, importlib.metadata, importlib.util, json, math, os
from pathlib import Path
import platform, signal, subprocess, sys, time

SCHEMA='tmk.cad.prefix-ab.v1'
SCOPE='Extended54 right source-native prefix only; no rim cut, final STEP exchange, STL, complete case, or print/release qualification'
SUB='cad/v22/dec26-joined-family-full-source-ci'
ENTRY=SUB+'/joined_full_ci.py'
REQ='cad/v22/dec26-dfm-qa/requirements.txt'
PINS={
 'baseline':('13dc184721562b0ea7f195352a041e7435eea66d','da43d8bf5927a5b51d7256e7519ea61e6d7904e8'),
 'candidate':('749f920792b809ad32c7882d674deffbabcb25ee','93a8af5f614b8ed1098483e6109474493a7f6b7f'),
}
REQ_BLOB='25b191b5762085e402e9c9842cbe199b144e672e'
RUNTIME={'numpy':'2.3.5','scipy':'1.17.0','vtk':'9.3.1','cadquery':'2.7.0','cadquery-ocp':'7.8.1.1.post1'}
PREP_FILES={'center-stock.step','left-stock.step','left-well.step','lower-native-clipped.step','lower-native-full.step','right-stock.step','right-well.step','rim-tool.step','stock.step','well-tool.step'}
ROW_FIELDS={'stage','hand','key','removed_mm3','marker_before_mm3','marker_after_mm3','marker_expected_mm3','valid','solids'}
KEYS=(3,6,12)
class PrefixStop(BaseException):pass
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def blob(p):
    b=p.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def data_sha(p):
    b=p.read_bytes()
    need(b.startswith(b'ISO-10303-21;\nHEADER;\n') and b.count(b'\nDATA;\n')==1 and b.endswith(b'END-ISO-10303-21;\n'),'unexpected STEP syntax')
    return hashlib.sha256(b.split(b'\nDATA;\n',1)[1]).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,o):
    need(not os.path.lexists(p),'refusing to overwrite output: '+p.name)
    with p.open('x') as f:json.dump(o,f,indent=2,allow_nan=False);f.write('\n')
def update(p,o):
    # Only the controller writes its already-owned receipt; child milestones are exclusive.
    need(not p.is_symlink() and (not p.exists() or p.is_file()),'unsafe receipt path')
    tmp=p.with_suffix('.json.tmp')
    write(tmp,o);os.replace(tmp,p)
def git(repo,*a):return subprocess.check_output(['git','-C',str(repo),*a],text=True,timeout=30).strip()
def clean_path(p):
    p=Path(p).absolute();need(p.resolve()==p,'symlinked/noncanonical path');return p
def runtime():
    need(sys.flags.optimize==0,'optimized Python forbidden (native source uses asserts)')
    need(sys.version_info[:2]==(3,12),'Python 3.12 required')
    need(platform.system()=='Linux' and platform.machine() in ('x86_64','AMD64'),'reviewed runner is Linux x86_64')
    versions={k:importlib.metadata.version(k) for k in RUNTIME}
    need(versions==RUNTIME,'pinned CAD runtime mismatch')
    return dict(python=sys.version,executable=sys.executable,platform=platform.platform(),machine=platform.machine(),packages=versions)
def source_check(repo,mode,commit):
    repo=clean_path(repo)
    need(repo.is_dir() and mode in PINS and commit==PINS[mode][0],'unreviewed source pin')
    need(git(repo,'rev-parse','HEAD')==commit,'checkout HEAD mismatch')
    need(not git(repo,'status','--porcelain','--untracked-files=all','--',SUB,REQ),'dirty native source')
    records={}
    for row in git(repo,'ls-tree','-r',commit,SUB).splitlines():
        meta,name=row.split('\t',1);per,kind,want=meta.split();p=repo/name
        need(per in ('100644','100755') and kind=='blob' and p.is_file() and p.resolve()==p and blob(p)==want,'native source closure differs: '+name)
        records[name]=want
    present={str(p.relative_to(repo)) for p in (repo/SUB).rglob('*') if p.is_file() or p.is_symlink()}
    need(present==records.keys() and len(records)==23,'native source closure contains missing or ignored extras')
    need(records.get(ENTRY)==PINS[mode][1],'unexpected entry blob')
    need((repo/REQ).resolve()==repo/REQ and blob(repo/REQ)==REQ_BLOB and git(repo,'rev-parse',commit+':'+REQ)==REQ_BLOB,'requirements not pinned')
    source=repo/ENTRY
    comp=next(n for n in ast.parse(source.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='component')
    side=next(n for n in comp.body if isinstance(n,ast.If) and ast.unparse(n.test)=="h != 'center'")
    loop=next(n for n in side.body if isinstance(n,ast.For) and ast.unparse(n.iter)=='enumerate(KEYS)')
    checkpoint=loop.body[-1]
    need(isinstance(checkpoint,ast.If) and ast.unparse(checkpoint.test)=='(i + 1) % 3 == 0','unexpected checkpoint selection')
    calls=[x for x in ast.walk(checkpoint) if isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='save_shape']
    need(len(calls)==1 and ast.unparse(calls[0].args[0])=='s' and ast.unparse(calls[0].args[1])=="d / f'checkpoint-{i + 1:02}.step'",'unexpected checkpoint source')
    digest=hashlib.sha256()
    for p in sorted(source.parent.rglob('*.py')):
        digest.update(str(p.relative_to(source.parent)).encode()+b'\0'+p.read_bytes()+b'\0')
    return dict(commit=commit,entry_blob=records[ENTRY],source_digest=digest.hexdigest(),source_tree=records,requirements_blob=REQ_BLOB)
def verify_pair(sources):
    a,b=[sources[m]['source_tree'] for m in PINS]
    need(a.keys()==b.keys() and {p for p in a if a[p]!=b[p]}=={ENTRY},'candidate native closure differs beyond target entry')
def mode_info(ctx,mode):
    need(mode in PINS,'unknown lane')
    return clean_path(ctx['repos'][mode]),ctx['sources'][mode]
def milestones(keys):
    need(keys in KEYS,'unreviewed prefix size')
    return tuple(range(3,keys+1,3))
def own_prep(run,source):
    d=run/'prepare';p=d/'manifest.json'
    need(d.resolve()==d and p.resolve()==p and p.is_file(),'unsafe prepare manifest')
    m=read(p)
    need(m['source_only'] is True and m['status']=='prepared' and m['variant']=='extended54' and m['source_commit']==source['commit'] and m['source_digest']==source['source_digest'],'fresh native prepare provenance mismatch')
    rows=m['generated_inputs'];items={r['path']:r for r in rows}
    need(set(items)==PREP_FILES and len(rows)==len(items),'unexpected prepare inputs')
    need({p.name for p in d.glob('*.step')}==PREP_FILES,'unexpected preparation STEP files')
    hashes={}
    for n,r in sorted(items.items()):
        f=d/n;need(f.resolve()==f and f.is_file() and f.stat().st_size==r['bytes'] and sha(f)==r['sha256'],'prepared STEP hash mismatch: '+n)
        hashes[n]=data_sha(f)
    return dict(source_commit=source['commit'],source_digest=source['source_digest'],manifest_sha256=sha(p),layout=m['layout'],data_sha256=hashes)
def baseline_anchor(ctx):
    out=clean_path(ctx['out']);root=out/'baseline';files=['prepare-result.json','prepare/manifest.json','prefix-result.json','right/proof.json']
    for n in milestones(ctx['keys']):files.extend((f'milestone-{n:02}.json',f'right/checkpoint-{n:02}.step'))
    result=read(root/'prefix-result.json');need(result['status']=='BASELINE_PREFIX_ONLY' and result['keys']==ctx['keys'],'baseline completion missing')
    hashes={}
    for name in files:
        p=root/name;need(p.resolve()==p and p.is_file(),'baseline anchor input missing');hashes[name]=sha(p)
    return dict(schema=SCHEMA,scope=SCOPE,source_commit=ctx['sources']['baseline']['commit'],keys=ctx['keys'],files=hashes)
def verify_baseline_anchor(ctx):
    p=clean_path(ctx['out'])/'baseline-anchor.json'
    need(p.resolve()==p and p.is_file() and sha(p)==os.environ.get('TMK_PREFIX_BASELINE_ANCHOR_SHA'),'same-run baseline anchor missing or changed')
    need(read(p)==baseline_anchor(ctx),'same-run baseline outputs changed')
def paired_prep(ctx,mode):
    run=clean_path(ctx['out'])/mode
    own=own_prep(run,ctx['sources'][mode])
    if mode=='candidate':
        verify_baseline_anchor(ctx)
        base=own_prep(clean_path(ctx['out'])/'baseline',ctx['sources']['baseline'])
        need(read(clean_path(ctx['out'])/'baseline'/'prepare-result.json')['prepare']==base,'baseline prepare result changed')
        need(own['layout']==base['layout'] and own['data_sha256']==base['data_sha256'],'fresh candidate layout or STEP DATA differs from same-run baseline')
    return own
def rows_check(rows,n):
    need(len(rows)==n,'unexpected key count')
    for i,r in enumerate(rows,1):
        need(set(r)==ROW_FIELDS and r['stage']=='native key cut' and r['hand']=='right' and type(r['key']) is int and r['key']==i and r['valid'] is True and type(r['solids']) is int and r['solids']==1,'invalid per-key proof row')
        for k in ('removed_mm3','marker_before_mm3','marker_after_mm3','marker_expected_mm3'):
            need(type(r[k]) in (float,int) and math.isfinite(r[k]),'nonfinite proof scalar')
        b,a,w=r['marker_before_mm3'],r['marker_after_mm3'],r['marker_expected_mm3']
        need(r['removed_mm3']>1e-6 and b>0 and a>0 and w>0 and abs(b-a)<1e-7 and abs(a-w)<1e-7,'native positive loss/marker predicate not observed')
def proof_rows(run,source,n,exact=True):
    p=run/'right'/'proof.json';need(p.resolve()==p and p.is_file(),'invalid component proof path')
    r=read(p)
    need(r['source_only'] is True and r['source_digest']==source['source_digest'] and r['source_commit']==source['commit'] and r['variant']=='extended54' and r['part']=='right' and r['status']=='running','prefix component provenance/status mismatch')
    rows=r['rows'];need(len(rows)==n if exact else len(rows)>=n,'unexpected prefix proof length')
    rows=rows[:n];rows_check(rows,n);return rows
def reference_milestone(ctx,n):
    run=clean_path(ctx['out'])/'baseline';source=ctx['sources']['baseline'];p=run/f'milestone-{n:02}.json';step=run/'right'/f'checkpoint-{n:02}.step'
    need(p.resolve()==p and step.resolve()==step and p.is_file() and step.is_file(),'same-run baseline milestone missing')
    verify_baseline_anchor(ctx)
    r=read(p);need(r['status']=='BASELINE_PREFIX_ONLY' and r['keys']==n and r['source_commit']==source['commit'] and r['source_digest']==source['source_digest'] and r['variant']=='extended54' and r['part']=='right','baseline milestone identity mismatch')
    rows=proof_rows(run,source,n,exact=False)
    need(rows==r['rows'] and sha(step)==r['step_sha256'] and data_sha(step)==r['step_data_sha256'],'same-run baseline milestone changed')
    return r
def checkpoint_wrapper(original,ctx,mode,clock):
    run=clean_path(ctx['out'])/mode;source=ctx['sources'][mode];remaining=list(milestones(ctx['keys']));previous=0.
    def save(s,p):
        nonlocal previous
        validation_start=time.perf_counter()
        need(bool(remaining),'unexpected extra checkpoint')
        n=remaining[0];p=Path(p);expected=run/'right'/f'checkpoint-{n:02}.step'
        need(p==expected and not os.path.lexists(p),'unexpected/occupied checkpoint')
        rows=proof_rows(run,source,n)
        base=reference_milestone(ctx,n) if mode=='candidate' else None
        if base:need(rows==base['rows'],'candidate row mismatch at '+str(n)+'; stop before export/next key')
        before_validation_s=time.perf_counter()-validation_start
        export_start=time.perf_counter()
        original(s,p)  # original validity + native STEP save; no repair
        source_checkpoint_export_s=time.perf_counter()-export_start
        after_start=time.perf_counter()
        need(p.resolve()==p and p.is_file() and p.stat().st_size>0,'native checkpoint missing')
        full,data=sha(p),data_sha(p)
        if base:need(data==base['step_data_sha256'],'candidate STEP DATA mismatch at '+str(n)+'; stop before next key')
        checkpoint_comparison_wall_s=before_validation_s+(time.perf_counter()-after_start)
        elapsed=clock()
        write(run/f'milestone-{n:02}.json',dict(schema=SCHEMA,scope=SCOPE,status='EXACT_PREFIX_MATCH_ONLY' if base else 'BASELINE_PREFIX_ONLY',source_commit=source['commit'],source_digest=source['source_digest'],variant='extended54',part='right',keys=n,proof_sha256_at_checkpoint=sha(run/'right'/'proof.json'),step_sha256=full,step_data_sha256=data,wall_from_component_start_s=elapsed,wall_since_prior_milestone_s=elapsed-previous,checkpoint_comparison_wall_s=checkpoint_comparison_wall_s,source_checkpoint_export_wall_s=source_checkpoint_export_s,rows=rows))
        previous=elapsed;remaining.pop(0)
        if not remaining:raise PrefixStop
        return p
    return save
def child(context_path,digest,mode,command):
    need(sys.flags.optimize==0,'optimized execution forbidden')
    context_path=clean_path(context_path);need(sha(context_path)==digest,'controller context digest changed')
    ctx=read(context_path);need(ctx['schema']==SCHEMA and ctx['scope']==SCOPE and context_path==clean_path(ctx['out'])/'context.json','unexpected controller context')
    repo,source=mode_info(ctx,mode);run=clean_path(ctx['out'])/mode
    need(run.is_dir() and run.resolve()==run,'unsafe run root')
    need(source_check(repo,mode,source['commit'])==source and runtime()==ctx['runtime'] and os.environ.get('GITHUB_SHA')==source['commit'],'child source/runtime differs')
    milestones(ctx['keys'])
    if command=='prepare':
        need(not os.path.lexists(run/'prepare') and not os.path.lexists(run/'right'),'prepare not fresh')
    else:
        need(command=='right' and not os.path.lexists(run/'right'),'component not fresh')
        need(read(run/'prepare-result.json')['prepare']==paired_prep(ctx,mode),'prepare result changed')
    sourcefile=repo/ENTRY;sys.dont_write_bytecode=True;sys.path.insert(0,str(sourcefile.parent))
    spec=importlib.util.spec_from_file_location('tmk_prefix_ab_native',sourcefile)
    m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
    start=time.perf_counter()
    if command=='right':
        m.save_shape=checkpoint_wrapper(m.save_shape,ctx,mode,lambda:time.perf_counter()-start)
        def forbidden(*a,**kw):raise RuntimeError('complete native export forbidden by prefix-only experiment')
        m.export_delivered_mesh=forbidden
        real_load=m.load
        def load(p):
            need(Path(p).parent==run/'prepare','checkpoint reload forbidden by prefix-only experiment')
            return real_load(p)
        m.load=load
    sys.argv=[str(sourcefile),command,'extended54','--output',str(run)]
    try:m.main()
    except PrefixStop:
        need(command=='right','unexpected stop during prepare')
        rows=proof_rows(run,source,ctx['keys'])
        results=[read(run/f'milestone-{n:02}.json') for n in milestones(ctx['keys'])]
        need(all(x['rows']==rows[:x['keys']] for x in results),'prefix milestone rows changed')
        allowed={'proof.json',*(f'checkpoint-{n:02}.step' for n in milestones(ctx['keys']))}
        need({p.name for p in (run/'right').iterdir()}==allowed,'unexpected component output')
        write(run/'prefix-result.json',dict(schema=SCHEMA,scope=SCOPE,status='BASELINE_PREFIX_ONLY' if mode=='baseline' else 'EXACT_PREFIX_MATCH_ONLY',source_commit=source['commit'],entry_blob=source['entry_blob'],keys=ctx['keys'],wall_s=time.perf_counter()-start,milestones=results,rows=rows))
        return
    need(command=='prepare','component returned without bounded stop')
    write(run/'prepare-result.json',dict(schema=SCHEMA,scope=SCOPE,status='BASELINE_PREPARE_ONLY' if mode=='baseline' else 'EXACT_PREPARE_DATA_MATCH',wall_s=time.perf_counter()-start,prepare=paired_prep(ctx,mode)))
def kill_group(p):
    # All children were started in a new session. Immediate group kill prevents
    # a descendant writing while HOLD artifacts are being frozen.
    try:os.killpg(p.pid,signal.SIGKILL)
    except ProcessLookupError:pass
    return p.wait()
def group_exists(p):
    try:os.killpg(p.pid,0)
    except ProcessLookupError:return False
    except PermissionError:return True  # inability to inspect is not absence
    return True
def process_hold(p,status,start,timeout):
    result=dict(status=status,timeout_s=timeout,leader_returncode_before_cleanup=p.returncode)
    try:
        kill_group(p)
        result['cleanup']='group SIGKILL requested (or absent); leader reaped'
    except (OSError,subprocess.SubprocessError) as e:
        result['cleanup']='HOLD_CLEANUP_ERROR'
        result['cleanup_error']=repr(e)
    result.update(returncode=p.returncode,wall_s=time.perf_counter()-start)
    return result
def process(cmd,env,log,timeout):
    need(isinstance(timeout,(int,float)) and math.isfinite(timeout) and timeout>0,'invalid stage timeout')
    start=time.perf_counter();deadline=start+timeout
    with log.open('x') as f:
        p=subprocess.Popen(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
        try:
            remaining=deadline-time.perf_counter()
            if remaining<=0:return process_hold(p,'HOLD_TIMEOUT',start,timeout)
            code=p.wait(timeout=remaining)
            # Deadline first, even if a zero exit was observed after the deadline.
            if time.perf_counter()>=deadline:return process_hold(p,'HOLD_TIMEOUT',start,timeout)
            # A reaped leader is not sufficient; any surviving same-session
            # group could still mutate files. Source scripts use sync children,
            # but this lifecycle gate is independent of source assumptions.
            if group_exists(p):return process_hold(p,'HOLD_DESCENDANT',start,timeout)
            return dict(status='COMPLETE' if code==0 else 'HOLD_EXIT',returncode=code,wall_s=time.perf_counter()-start,timeout_s=timeout,cleanup='leader reaped; process group absent')
        except subprocess.TimeoutExpired:
            return process_hold(p,'HOLD_TIMEOUT',start,timeout)
        except BaseException:
            kill_group(p);raise
def control(args):
    need(sys.flags.optimize==0,'optimized execution forbidden')
    out=clean_path(args.out);need(not os.path.lexists(out) and out.parent.is_dir(),'output must be fresh')
    repos={m:clean_path(getattr(args,m)) for m in PINS}
    need(repos['baseline']!=repos['candidate'] and all(out!=p and out not in p.parents and p not in out.parents for p in repos.values()),'separate checkout and output directories required')
    out.mkdir()
    r=dict(schema=SCHEMA,scope=SCOPE,status='RUNNING',complete_geometry_qualification='NOT_EVALUATED',keys=args.keys,stages=[])
    path=out/'receipt.json';write(path,r)
    try:
        milestones(args.keys)
        sources={m:source_check(repo,m,getattr(args,m+'_commit')) for m,repo in repos.items()}
        verify_pair(sources);rt=runtime();r.update(sources=sources,runtime=rt)
        ctx=dict(schema=SCHEMA,scope=SCOPE,out=str(out),repos={m:str(p) for m,p in repos.items()},sources=sources,runtime=rt,keys=args.keys)
        context=out/'context.json';write(context,ctx);dig=sha(context)
        for mode in PINS:
            run=out/mode;run.mkdir()
            env={**os.environ,'GITHUB_SHA':sources[mode]['commit'],'TMK_NATIVE_TIMING':'1','PYTHONDONTWRITEBYTECODE':'1','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}
            if mode=='candidate':
                anchor=out/'baseline-anchor.json';write(anchor,baseline_anchor(ctx));env['TMK_PREFIX_BASELINE_ANCHOR_SHA']=sha(anchor)
                r['baseline_anchor_sha256']=sha(anchor);update(path,r)
            for command,t in (('prepare',args.prepare_timeout),('right',args.prefix_timeout)):
                name=mode+'-'+command;log=run/(command+'.log')
                stage=dict(name=name,status='RUNNING',log=str(log.relative_to(out)),timeout_s=t);r['stages'].append(stage);update(path,r)
                done=process([sys.executable,'-I','-B',str(Path(__file__).resolve()),'child',str(context),dig,mode,command],env,log,t)
                stage.update(done);update(path,r);need(done['status']=='COMPLETE',name+' '+done['status']+'; stop, no retry')
        a,b=[read(out/m/'prefix-result.json') for m in PINS]
        need(a['status']=='BASELINE_PREFIX_ONLY' and b['status']=='EXACT_PREFIX_MATCH_ONLY' and a['rows']==b['rows'],'candidate prefix rows mismatch')
        need([x['step_data_sha256'] for x in a['milestones']]==[x['step_data_sha256'] for x in b['milestones']],'candidate prefix DATA mismatch')
        r.update(status='EXACT_PREFIX_MATCH_ONLY',baseline=a,candidate=b);update(path,r)
        return 0
    except BaseException as e:
        r.update(status='HOLD',error=type(e).__name__+': '+str(e));update(path,r)
        return 1
def bounded(maximum):
    def parse(s):
        v=int(s)
        if not 1<=v<=maximum:raise argparse.ArgumentTypeError('timeout outside bounded range')
        return v
    return parse
def main():
    need(sys.flags.optimize==0,'optimized execution forbidden')
    p=argparse.ArgumentParser();ss=p.add_subparsers(dest='cmd',required=True)
    a=ss.add_parser('run');a.add_argument('--baseline',type=Path,required=True);a.add_argument('--baseline-commit',required=True);a.add_argument('--candidate',type=Path,required=True);a.add_argument('--candidate-commit',required=True);a.add_argument('--keys',type=int,choices=KEYS,required=True);a.add_argument('--out',type=Path,required=True);a.add_argument('--prepare-timeout',type=bounded(300),default=300);a.add_argument('--prefix-timeout',type=bounded(1200),default=1200)
    b=ss.add_parser('child');b.add_argument('context',type=Path);b.add_argument('digest');b.add_argument('mode',choices=PINS);b.add_argument('command',choices=('prepare','right'))
    args=p.parse_args()
    if args.cmd=='run':return control(args)
    child(args.context,args.digest,args.mode,args.command);return 0
if __name__=='__main__':sys.exit(main())
