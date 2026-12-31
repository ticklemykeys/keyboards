"""Pure Markdown renderer for the pinned same-run prefix A/B receipt bundle.

No CAD imports, source execution, repo access, geometry reads, or release decisions.
Receipt consistency only; uploaded JSON/logs do not contain STEP models.
"""
import argparse, hashlib, json, math, re, sys
from pathlib import Path

SCHEMA='tmk.cad.prefix-ab.v1'
SCOPE='Extended54 right source-native prefix only; no rim cut, final STEP exchange, STL, complete case, or print/release qualification'
ENTRY='cad/v22/dec26-joined-family-full-source-ci/joined_full_ci.py'
PINS={
 'baseline':('13dc184721562b0ea7f195352a041e7435eea66d','da43d8bf5927a5b51d7256e7519ea61e6d7904e8'),
 'candidate':('749f920792b809ad32c7882d674deffbabcb25ee','93a8af5f614b8ed1098483e6109474493a7f6b7f'),
}
# Exact public native closure independently enumerated at both pinned commits.
SOURCE_ROOT='cad/v22/dec26-joined-family-full-source-ci/'
STABLE_TREE={
    'README.md':'79df31641a9a6a0b487a194a334e80a7a9831b8f',
    'audit_raw_stl.py':'336df54aa9029ce9736aea76ff7dfc27629074a5',
    'cap_well_round.py':'741df13f3b3e7cbc5923d1b447afe4fd1689000e',
    'case_outer.py':'8a7497916971fbcae16a5a0d852fef599fadf363',
    'family.py':'4e4e2783da942fafb6c828feaeef2f41244c21c0',
    'family_proof.py':'d16b295dcef627ef5dba3f082d9ba62e14f11c2e',
    'family_rim.py':'d9e18aa9f9e6ab1183294e8838ba054a15b64fdc',
    'layout_exact.py':'2c06c6daef03d4635fbb85d3e6b5a3937b15d140',
    'lower_v9/assemble_negative_v9.py':'9652781a81be7ae435d32bcf4072916f1b3fd830',
    'lower_v9/pin_tools.py':'35f1a713446e9b16a75bef5183c1a9dfb5e0b4f3',
    'lower_v9/rail_web_v9.py':'6b70a1cb4c3a0078c16f9f8c02a88d7fef389ab8',
    'lower_v9/seat_upper.py':'9905bb7ccf527f3a49b8f617766e242e0bacf38c',
    'lower_v9/serial_ops.py':'a5fccfb5b9729f5ddbb10a993c03f3c467d5a4c4',
    'lower_v9/socket_base.py':'2c27827077870da1dfb14637fd97d99327e2380b',
    'lower_v9/socket_junctions_v5.py':'c7f4058bc92138b6ce7b8c451b8040b2dde0fc05',
    'lower_v9/socket_profile.py':'a050a0fa792b3e3c3f5974fcb82badecb844bcc0',
    'lower_v9/wire_exit.py':'e93d50f856a1f813ea4af8b11fb8fc4b69c778bb',
    'print_geometry.py':'91057cad677da136810fbbf1710a3e3f2bd7b927',
    'seam_native.py':'008d50df1d1639666997015a70c99ce9c7b8f00a',
    'seat_upper.py':'f5acd92f67a51a7d7017a534e99c575b1a620b15',
    'split_stock.py':'81de8c87b876550002d61179937fbea7fe9f52ab',
    'thumb_cleanup.py':'0634572e035f0bcc7203684a6a111a65d9472f4e',
}
SOURCE_DIGESTS={
 'baseline':'99d96e63dc5e4321e215611e3927c593cbde8c95634fd0130f17ae81ce270455',
 'candidate':'81d0cd4fb32f2fff2e3deeeebc07bf9d26d4d2da07c1835b2e50e4c7349f75c6',
}
REQ_BLOB='25b191b5762085e402e9c9842cbe199b144e672e'
PACKAGES={'numpy':'2.3.5','scipy':'1.17.0','vtk':'9.3.1','cadquery':'2.7.0','cadquery-ocp':'7.8.1.1.post1'}
PREP_FILES={'center-stock.step','left-stock.step','left-well.step','lower-native-clipped.step','lower-native-full.step','right-stock.step','right-well.step','rim-tool.step','stock.step','well-tool.step'}
ROWS={'stage','hand','key','removed_mm3','marker_before_mm3','marker_after_mm3','marker_expected_mm3','valid','solids'}
STAGES=tuple((m+'-'+p,m,p,t) for m in PINS for p,t in (('prepare',300),('right',1200)))
STATUSES={'RUNNING','COMPLETE','HOLD','HOLD_EXIT','HOLD_TIMEOUT','HOLD_DESCENDANT','HOLD_CLEANUP_ERROR'}
class Invalid(ValueError):pass
def need(v,msg):
    if not v:raise Invalid(msg)
def hexstr(v,n):return type(v) is str and bool(re.fullmatch('[0-9a-f]{'+str(n)+'}',v))
def number(v,positive=False):
    if type(v) not in (int,float):return False
    try:x=float(v)
    except (OverflowError,ValueError,TypeError):return False
    # Neither stage seconds nor local mm^3 mass can reasonably approach this
    # cap. Bound malformed integers before formatting/comparison on HOLD.
    return math.isfinite(x) and (0<x<=1e12 if positive else 0<=x<=1e12)
def read(root,name):
    p=root/name
    need(p.resolve()==p and p.is_file() and p.stat().st_size<=2*1024*1024,'required receipt absent/unsafe')
    def pairs(items):
        result={}
        for k,v in items:
            need(k not in result,'duplicate JSON key');result[k]=v
        return result
    def bad_constant(_):raise Invalid('nonfinite JSON constant')
    b=p.read_bytes()
    return json.loads(b,object_pairs_hook=pairs,parse_constant=bad_constant),hashlib.sha256(b).hexdigest()
def tags(o):
    need(o.get('schema')==SCHEMA and o.get('scope')==SCOPE,'unexpected receipt schema/scope')
def stage_info(r):
    stages=r.get('stages',[])
    if not isinstance(stages,list):return []
    records=[]
    for i,s in enumerate(stages):
        if i>=len(STAGES) or not isinstance(s,dict):break
        name,mode,phase,_=STAGES[i]
        if s.get('name')!=name:break
        status=s.get('status');status=status if isinstance(status,str) and status in STATUSES else 'UNKNOWN'
        wall=s.get('wall_s')
        records.append((name,status,wall if number(wall) else None))
    return records
def rows_check(rs,n):
    need(type(rs) is list and len(rs)==n,'key row count mismatch')
    for i,r in enumerate(rs,1):
        need(set(r)==ROWS and r['stage']=='native key cut' and r['hand']=='right' and type(r['key']) is int and r['key']==i and r['valid'] is True and type(r['solids']) is int and r['solids']==1,'invalid native key row')
        fields=('removed_mm3','marker_before_mm3','marker_after_mm3','marker_expected_mm3')
        need(all(number(r[x],positive=True) for x in fields),'invalid native loss or marker')
        b,a,w=r['marker_before_mm3'],r['marker_after_mm3'],r['marker_expected_mm3']
        need(r['removed_mm3']>1e-6 and abs(b-a)<1e-7 and abs(a-w)<1e-7,'original positive loss/marker predicate mismatch')
def source_check(sources):
    need(set(sources)==set(PINS),'unexpected source modes')
    for m,(commit,entry) in PINS.items():
        s=sources[m];tree=s['source_tree']
        need(s['commit']==commit and s['entry_blob']==entry and s['requirements_blob']==REQ_BLOB and s['source_digest']==SOURCE_DIGESTS[m],'unreviewed source identity')
        expected={SOURCE_ROOT+p:h for p,h in STABLE_TREE.items()};expected[ENTRY]=entry
        need(type(tree) is dict and tree==expected,'native source closure is not the pinned Git path/blob map')
    a,b=[sources[m]['source_tree'] for m in PINS]
    need(a.keys()==b.keys() and {p for p in a if a[p]!=b[p]}=={ENTRY},'native source closure mismatch')
def runtime_check(rt):
    need(rt['packages']==PACKAGES and rt['machine'] in ('x86_64','AMD64') and str(rt['platform']).startswith('Linux-') and bool(re.match(r'^3\.12(?:\.|\s)',str(rt['python']))) and type(rt['executable']) is str and bool(rt['executable']),'runtime pins mismatch')
def stages_check(r):
    s=r['stages'];need(type(s) is list and len(s)==4,'incomplete stage set')
    for row,(name,mode,p,t) in zip(s,STAGES):
        need(row['name']==name and row['status']=='COMPLETE' and type(row['returncode']) is int and row['returncode']==0 and row['log']==mode+'/'+p+'.log' and row['cleanup']=='leader reaped; process group absent' and 'cleanup_error' not in row,'stage did not complete cleanly')
        need(type(row['timeout_s']) is int and 1<=row['timeout_s']<=t and number(row['wall_s'],positive=True) and row['wall_s']<row['timeout_s'],'invalid stage deadline or timing')
    return {x['name']:x['wall_s'] for x in s}
def prepare(root,mode,source,outer):
    p,psha=read(root,mode+'/prepare-result.json');tags(p)
    expected='BASELINE_PREPARE_ONLY' if mode=='baseline' else 'EXACT_PREPARE_DATA_MATCH'
    need(p['status']==expected and number(p['wall_s'],positive=True) and p['wall_s']<=outer,'prepare receipt invalid')
    x=p['prepare'];m,msha=read(root,mode+'/prepare/manifest.json')
    need(x['source_commit']==source['commit'] and x['source_digest']==source['source_digest'] and x['manifest_sha256']==msha and m['source_only'] is True and m['status']=='prepared' and m['variant']=='extended54' and m['source_commit']==source['commit'] and m['source_digest']==source['source_digest'] and x['layout']==m['layout'],'prepare provenance mismatch')
    d=x['data_sha256'];need(set(d)==PREP_FILES and all(hexstr(v,64) for v in d.values()),'invalid prepare data receipt')
    files=m['generated_inputs'];need(type(files) is list and len(files)==10 and {z['path'] for z in files}==PREP_FILES and all(hexstr(z['sha256'],64) and type(z['bytes']) is int and z['bytes']>0 for z in files),'invalid prepare manifest inputs')
    return x,{'prepare-result.json':psha,'prepare/manifest.json':msha}
def proof_and_milestones(root,mode,source,n,result,outer):
    path=mode+'/prefix-result.json';x,xsha=read(root,path);tags(x)
    expected='BASELINE_PREFIX_ONLY' if mode=='baseline' else 'EXACT_PREFIX_MATCH_ONLY'
    need(x==result and x['status']==expected and x['source_commit']==source['commit'] and x['entry_blob']==source['entry_blob'] and type(x['keys']) is int and x['keys']==n and number(x['wall_s'],positive=True) and x['wall_s']<=outer,'prefix result mismatch or incomplete')
    rows_check(x['rows'],n)
    proof,proofsha=read(root,mode+'/right/proof.json')
    need(proof['source_only'] is True and proof['source_digest']==source['source_digest'] and proof['source_commit']==source['commit'] and proof['variant']=='extended54' and proof['part']=='right' and proof['status']=='running' and proof['rows']==x['rows'],'source proof receipt mismatch')
    nums=list(range(3,n+1,3));ms=x['milestones'];need(type(ms) is list and len(ms)==len(nums),'missing prefix milestone')
    hashes={'prefix-result.json':xsha,'right/proof.json':proofsha};last=0.
    for k,record in zip(nums,ms):
        p=f'milestone-{k:02}.json';m,msha=read(root,mode+'/'+p);tags(m)
        need(m==record and m['status']==expected and m['source_commit']==source['commit'] and m['source_digest']==source['source_digest'] and m['variant']=='extended54' and m['part']=='right' and type(m['keys']) is int and m['keys']==k,'milestone receipt mismatch')
        need(m['rows']==x['rows'][:k],'milestone row mismatch')
        for f in ('step_sha256','step_data_sha256','proof_sha256_at_checkpoint'):need(hexstr(m[f],64),'invalid milestone hash')
        cum,inc,compare,save=[m[f] for f in ('wall_from_component_start_s','wall_since_prior_milestone_s','checkpoint_comparison_wall_s','source_checkpoint_export_wall_s')]
        need(number(cum,True) and number(inc,True) and number(compare) and number(save) and cum>last and math.isclose(inc,cum-last,rel_tol=1e-9,abs_tol=1e-9) and compare+save<=inc+1e-9 and cum<=x['wall_s'],'inconsistent milestone timing')
        if k==n:need(m['proof_sha256_at_checkpoint']==proofsha,'final partial proof SHA mismatch')
        hashes[p]=msha;hashes[f'right/checkpoint-{k:02}.step']=m['step_sha256'];last=cum
    return ms,hashes
def validate(root,r):
    tags(r);need(r['status']=='EXACT_PREFIX_MATCH_ONLY' and r['complete_geometry_qualification']=='NOT_EVALUATED' and type(r['keys']) is int and r['keys'] in (3,6,12),'prefix run incomplete or unqualified')
    n=r['keys'];sources=r['sources'];source_check(sources);runtime_check(r['runtime'])
    context,_=read(root,'context.json');tags(context)
    need(context['keys']==n and context['sources']==sources and context['runtime']==r['runtime'] and set(context['repos'])==set(PINS) and context['repos']['baseline']!=context['repos']['candidate'],'controller context/source mismatch')
    walls=stages_check(r);prep={};mil={};h={}
    for m in PINS:
        prep[m],a=prepare(root,m,sources[m],walls[m+'-prepare'])
        mil[m],b=proof_and_milestones(root,m,sources[m],n,r[m],walls[m+'-right'])
        h[m]={**a,**b}
    need(prep['baseline']['layout']==prep['candidate']['layout'] and prep['baseline']['data_sha256']==prep['candidate']['data_sha256'],'fresh preparations did not match')
    anchor,asha=read(root,'baseline-anchor.json');tags(anchor)
    need(asha==r['baseline_anchor_sha256'] and anchor['source_commit']==PINS['baseline'][0] and anchor['keys']==n and anchor['files']==h['baseline'],'same-run baseline anchor mismatch')
    for a,b in zip(mil['baseline'],mil['candidate']):
        need(a['rows']==b['rows'] and a['step_data_sha256']==b['step_data_sha256'],'candidate checkpoint exact parity mismatch')
    return walls,mil
def sec(x):return f'{x:.3f}'
def hold(r,reason):
    lines=['## CAD prefix A/B — HOLD','','No comparable complete same-run prefix result. No speed ratio reported.','',f'Reason: {reason}.','','Complete geometry qualification: **not evaluated**. This report cannot qualify or release a case.']
    stages=stage_info(r) if isinstance(r,dict) else []
    if stages:
        lines.extend(['','| Stage | Status | Observed wall (s) |','|---|---|---:|'])
        for name,status,wall in stages:lines.append(f'| {name} | {status} | {sec(wall) if wall is not None else "—"} |')
    return '\n'.join(lines)+'\n'
def render(root):
    root=Path(root).absolute()
    r={}
    try:
        need(root.resolve()==root and root.is_dir(),'receipt directory missing/unsafe')
        r,_=read(root,'receipt.json')
        need(type(r) is dict,'invalid top-level receipt')
        if r.get('status')!='EXACT_PREFIX_MATCH_ONLY':
            return hold(r,'top-level receipt not complete')
        walls,mil=validate(root,r)
    except Invalid as e:return hold(r,str(e))
    except (OSError,ValueError,KeyError,TypeError,AttributeError,OverflowError,RecursionError):return hold(r,'receipt absent, malformed, or inconsistent')
    lines=[f'## CAD prefix A/B — exact {r["keys"]}-key prefix match','','Extended54 right; source-native prefix only. Complete geometry qualification: **not evaluated**.','',
           f'Baseline `{PINS["baseline"][0][:12]}` · combined candidate `{PINS["candidate"][0][:12]}`','',
           '| Stage wall (seconds) | Baseline | Candidate |','|---|---:|---:|',
           f'| Fresh independent preparation | {sec(walls["baseline-prepare"])} | {sec(walls["candidate-prepare"])} |',
           f'| Bounded native prefix | {sec(walls["baseline-right"])} | {sec(walls["candidate-right"])} |','',
           '| Checkpoint | Baseline cumulative / interval (s) | Candidate cumulative / interval (s) | Exact native receipt / STEP DATA |','|---|---:|---:|---|']
    for a,b in zip(mil['baseline'],mil['candidate']):
        def timing(x):return sec(x['wall_from_component_start_s'])+' / '+sec(x['wall_since_prior_milestone_s'])
        lines.append(f'| {a["keys"]:02} | {timing(a)} | {timing(b)} | {a["keys"]} rows + DATA match |')
    a,b=walls['baseline-right'],walls['candidate-right'];ratio=a/b
    # Extreme ratios are not credible/representable and must not become inf.
    if not math.isfinite(ratio):return hold(r,'nonfinite timing comparison')
    lines.extend(['',f'Observed bounded prefix wall ratio: **{ratio:.2f}× baseline/candidate** (single sequential pair; not whole-model speedup).',
                  '', 'All 10 fresh preparation DATA payload receipts and layout match. Candidate exact per-key marker/removal receipts and checkpoint STEP DATA digests match the anchored baseline.','',
                  'The table is a receipt-consistency check, not a new STEP/geometry verification; uploaded JSON/logs contain no native STEP files. Candidate wall includes comparison overhead. No final exchange, STL, full case, print or physical claim.'])
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt_dir',type=Path);args=p.parse_args()
    print(render(args.receipt_dir),end='')
