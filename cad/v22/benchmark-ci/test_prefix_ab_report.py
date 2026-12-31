"""Synthetic receipt fixtures only, no CAD or source execution."""
import hashlib,json,pathlib,tempfile,unittest
import prefix_ab_report as m

def digest(s,n=64):return (hashlib.sha256(s.encode()) if n==64 else hashlib.sha1(s.encode())).hexdigest()
def rows(n):
    return [dict(stage='native key cut',hand='right',key=i,removed_mm3=10.+i,marker_before_mm3=.00049,marker_after_mm3=.00049,marker_expected_mm3=.00049,valid=True,solids=1) for i in range(1,n+1)]
def dump(p,x):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x));return hashlib.sha256(p.read_bytes()).hexdigest()
def tagged(**x):return dict(schema=m.SCHEMA,scope=m.SCOPE,**x)
def fixture(root,n=12):
    src={}
    for mode,(commit,entry) in m.PINS.items():
        tree={m.ENTRY:entry,**{m.SOURCE_ROOT+k:v for k,v in m.STABLE_TREE.items()}}
        src[mode]=dict(commit=commit,entry_blob=entry,source_digest=m.SOURCE_DIGESTS[mode],source_tree=tree,requirements_blob=m.REQ_BLOB)
    rt=dict(python='3.12.16 (fixture)',platform='Linux-fixture',machine='x86_64',executable='/fixture/python',packages=m.PACKAGES)
    wall={'baseline-prepare':20.,'baseline-right':40.,'candidate-prepare':21.,'candidate-right':25.}
    stages=[dict(name=name,status='COMPLETE',returncode=0,timeout_s=t,wall_s=wall[name],log=mode+'/'+phase+'.log',cleanup='leader reaped; process group absent') for name,mode,phase,t in m.STAGES]
    receipt=tagged(status='EXACT_PREFIX_MATCH_ONLY',complete_geometry_qualification='NOT_EVALUATED',keys=n,sources=src,runtime=rt,stages=stages)
    dump(root/'context.json',tagged(keys=n,sources=src,runtime=rt,repos={'baseline':'/fixture/baseline','candidate':'/fixture/candidate'},out='/fixture/out'))
    data={k:digest(k) for k in sorted(m.PREP_FILES)}
    for mode in m.PINS:
        s=src[mode];d=root/mode;h={}
        manifest=dict(source_only=True,status='prepared',variant='extended54',source_commit=s['commit'],source_digest=s['source_digest'],layout={'fixture':1},generated_inputs=[dict(path=k,bytes=10,sha256=digest(k+mode)) for k in sorted(m.PREP_FILES)])
        h['prepare/manifest.json']=dump(d/'prepare/manifest.json',manifest)
        h['prepare-result.json']=dump(d/'prepare-result.json',tagged(status='BASELINE_PREPARE_ONLY' if mode=='baseline' else 'EXACT_PREPARE_DATA_MATCH',wall_s=19.,prepare=dict(source_commit=s['commit'],source_digest=s['source_digest'],manifest_sha256=h['prepare/manifest.json'],layout=manifest['layout'],data_sha256=data)))
        proof=dict(source_only=True,status='running',variant='extended54',part='right',source_commit=s['commit'],source_digest=s['source_digest'],rows=rows(n))
        h['right/proof.json']=dump(d/'right/proof.json',proof)
        ms=[];interval=8. if mode=='baseline' else 5.
        status='BASELINE_PREFIX_ONLY' if mode=='baseline' else 'EXACT_PREFIX_MATCH_ONLY'
        for k in range(3,n+1,3):
            step=digest(mode+str(k));v=tagged(status=status,source_commit=s['commit'],source_digest=s['source_digest'],variant='extended54',part='right',keys=k,proof_sha256_at_checkpoint=h['right/proof.json'] if k==n else digest('old'+mode+str(k)),step_sha256=step,step_data_sha256=digest('DATA'+str(k)),wall_from_component_start_s=k//3*interval,wall_since_prior_milestone_s=interval,checkpoint_comparison_wall_s=.1,source_checkpoint_export_wall_s=.4,rows=rows(k))
            h[f'milestone-{k:02}.json']=dump(d/f'milestone-{k:02}.json',v)
            h[f'right/checkpoint-{k:02}.step']=step
            ms.append(v)
        prefix=tagged(status=status,source_commit=s['commit'],entry_blob=s['entry_blob'],keys=n,wall_s=n//3*interval+1.,milestones=ms,rows=rows(n))
        h['prefix-result.json']=dump(d/'prefix-result.json',prefix);receipt[mode]=prefix
        if mode=='baseline':
            receipt['baseline_anchor_sha256']=dump(root/'baseline-anchor.json',tagged(source_commit=s['commit'],keys=n,files=h))
    dump(root/'receipt.json',receipt)
    return receipt
class Tests(unittest.TestCase):
 def expect_hold(self,root):
    s=m.render(root);self.assertIn('— HOLD',s);self.assertNotIn('× baseline/candidate',s);self.assertIn('not evaluated',s)
 def test_all_exact_prefix_sizes(self):
    for n in (3,6,12):
      with self.subTest(n=n),tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();fixture(root,n);s=m.render(root)
        self.assertIn(f'exact {n}-key prefix match',s);self.assertIn('1.60× baseline/candidate',s);self.assertIn(f'{n} rows + DATA match',s);self.assertIn('not evaluated',s)
        self.assertIn('receipt-consistency check',s)
 def test_missing_malformed_running_and_hold(self):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();self.expect_hold(root);(root/'receipt.json').write_text('{');self.expect_hold(root)
        r=fixture(root,3)
        for status in ('RUNNING','HOLD','UNKNOWN'):
            r['status']=status;dump(root/'receipt.json',r);self.expect_hold(root)
 def test_orphan_zero_exit_still_no_ratio(self):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();r=fixture(root,3)
        r['stages'][1].update(status='HOLD_DESCENDANT',returncode=0,cleanup='group SIGKILL requested (or absent); leader reaped')
        dump(root/'receipt.json',r);self.expect_hold(root);self.assertIn('HOLD_DESCENDANT',m.render(root))
 def test_source_or_runtime_mismatch(self):
    for kind in ('source','runtime','context','keys'):
      with self.subTest(kind=kind),tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();r=fixture(root,3)
        if kind=='source':r['sources']['candidate']['entry_blob']='0'*40
        if kind=='runtime':r['runtime']['packages']={**m.PACKAGES,'cadquery':'2.0'}
        if kind=='context':
            c=json.loads((root/'context.json').read_text());c['sources']['candidate']['source_digest']='0'*64;dump(root/'context.json',c)
        if kind=='keys':r['keys']=18
        dump(root/'receipt.json',r);self.expect_hold(root)
 def test_exact_source_closure_rejects_coordinated_fake_hashes_paths(self):
    for kind in ('hash','path','digest'):
      with self.subTest(kind=kind),tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();r=fixture(root,3)
        relative=next(iter(m.STABLE_TREE));name=m.SOURCE_ROOT+relative
        for mode in m.PINS:
            if kind=='hash':r['sources'][mode]['source_tree'][name]='0'*40
            if kind=='path':r['sources'][mode]['source_tree'][m.SOURCE_ROOT+'not-source.py']=r['sources'][mode]['source_tree'].pop(name)
            if kind=='digest':r['sources'][mode]['source_digest']='0'*64
        c=json.loads((root/'context.json').read_text());c['sources']=r['sources'];dump(root/'context.json',c)
        dump(root/'receipt.json',r);self.expect_hold(root)
 def test_huge_numeric_and_deep_json_always_safe_hold(self):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve()
        r={'status':'HOLD','stages':[{'name':'baseline-prepare','status':'HOLD','wall_s':10**400}]}
        dump(root/'receipt.json',r)
        self.assertIn('| baseline-prepare | HOLD | — |',m.render(root));self.expect_hold(root)
        self.assertFalse(m.number(10**400));self.assertFalse(m.number(10**300));self.assertFalse(m.number(float('inf')));self.assertFalse(m.number(True))
        r=fixture(root,3);r['stages'][1]['wall_s']=10**400;dump(root/'receipt.json',r);self.expect_hold(root)
        (root/'receipt.json').write_text('['*2000+'0'+']'*2000);self.expect_hold(root)
 def test_preparation_mismatch_with_valid_file_sets(self):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();fixture(root,3);p=root/'candidate/prepare-result.json'
        r=json.loads(p.read_text());r['prepare']['data_sha256']['right-well.step']='0'*64;dump(p,r);self.expect_hold(root)
 def test_step_data_mismatch_across_individually_consistent_candidate(self):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();r=fixture(root,6);c=r['candidate'];c['milestones'][-1]['step_data_sha256']='0'*64
        dump(root/'candidate/milestone-06.json',c['milestones'][-1]);dump(root/'candidate/prefix-result.json',c);dump(root/'receipt.json',r);self.expect_hold(root)
 def test_marker_row_mismatch_across_individually_consistent_candidate(self):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();r=fixture(root,6);c=r['candidate'];c['rows'][-1]['removed_mm3']+=1;c['milestones'][-1]['rows'][-1]['removed_mm3']=c['rows'][-1]['removed_mm3']
        p=root/'candidate/right/proof.json';q=json.loads(p.read_text());q['rows']=c['rows'];c['milestones'][-1]['proof_sha256_at_checkpoint']=dump(p,q)
        dump(root/'candidate/milestone-06.json',c['milestones'][-1]);dump(root/'candidate/prefix-result.json',c);dump(root/'receipt.json',r);self.expect_hold(root)
 def test_missing_artifact_invalid_anchor_or_timing(self):
    for kind in ('missing','anchor','timing','timeout','cleanup'):
      with self.subTest(kind=kind),tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();r=fixture(root,3)
        if kind=='missing':(root/'candidate/milestone-03.json').unlink()
        if kind=='anchor':r['baseline_anchor_sha256']='0'*64
        if kind=='timing':r['stages'][1]['wall_s']=0
        if kind=='timeout':r['stages'][1]['wall_s']=1200
        if kind=='cleanup':r['stages'][1]['cleanup']='HOLD_CLEANUP_ERROR'
        dump(root/'receipt.json',r);self.expect_hold(root)
 def test_duplicate_json_keys_nonfinite_and_no_injection(self):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve()
        for data in ('{"status":"HOLD","status":"EXACT_PREFIX_MATCH_ONLY"}','{"status":"HOLD","stages":[{"wall_s":NaN}]}'):
            (root/'receipt.json').write_text(data);self.expect_hold(root)
        dump(root/'receipt.json',{'status':'HOLD','error':'<script>malicious</script>','stages':[{'name':'baseline-prepare','status':'<script>malicious</script>'}]})
        s=m.render(root);self.assertNotIn('<script>',s);self.expect_hold(root)
if __name__=='__main__':unittest.main(verbosity=2)
