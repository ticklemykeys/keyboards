"""Pure synthetic controls for the bounded harness; no CAD imports or operations."""
import copy, json, os, pathlib, subprocess, sys, tempfile, time, unittest
from unittest import mock
import prefix_ab as m

def step(p,data,header='baseline'):
    p.write_bytes(('ISO-10303-21;\nHEADER;\n'+header+'\nENDSEC;\nDATA;\n'+data+'\nENDSEC;\nEND-ISO-10303-21;\n').encode())
def rows(n):
    return [dict(stage='native key cut',hand='right',key=i,removed_mm3=10.+i,marker_before_mm3=.00049,marker_after_mm3=.00049,marker_expected_mm3=.00049,valid=True,solids=1) for i in range(1,n+1)]
class Fixture:
 def __init__(self,root,keys=6):
    self.root=root;self.keys=keys
    self.ctx=dict(out=str(root),keys=keys,sources={mode:dict(commit=m.PINS[mode][0],source_digest='digest-'+mode,entry_blob=m.PINS[mode][1]) for mode in m.PINS})
    for mode in m.PINS:
        run=root/mode;run.mkdir();(run/'right').mkdir();(run/'prepare').mkdir()
        self.prepare(mode)
 def prepare(self,mode,difference=None):
    run=self.root/mode;d=run/'prepare';s=self.ctx['sources'][mode];entries=[]
    for name in sorted(m.PREP_FILES):
        p=d/name;data=name+(' altered' if difference=='DATA' and name=='right-well.step' else '')
        step(p,data,mode);entries.append(dict(path=name,bytes=p.stat().st_size,sha256=m.sha(p)))
    (d/'manifest.json').write_text(json.dumps(dict(source_only=True,status='prepared',variant='extended54',source_commit=s['commit'],source_digest=s['source_digest'],layout={'example':1 if difference!='layout' else 2},generated_inputs=entries)))
 def proof(self,mode,n,rs=None):
    s=self.ctx['sources'][mode];r=dict(source_only=True,status='running',variant='extended54',part='right',source_commit=s['commit'],source_digest=s['source_digest'],rows=rows(n) if rs is None else rs)
    (self.root/mode/'right'/'proof.json').write_text(json.dumps(r))
 def wrapper(self,mode,changed_at=None):
    calls=[];counter=[0]
    def native_save(_s,p):
        calls.append(p.name);step(p,p.name+(' changed' if p.name==changed_at else ''),mode)
    def clock():counter[0]+=1;return float(counter[0])
    return m.checkpoint_wrapper(native_save,self.ctx,mode,clock),calls
 def complete_baseline(self):
    prep=m.paired_prep(self.ctx,'baseline')
    m.write(self.root/'baseline'/'prepare-result.json',dict(prepare=prep))
    wrapper,calls=self.wrapper('baseline')
    for n in m.milestones(self.keys):
        self.proof('baseline',n);p=self.root/'baseline'/'right'/f'checkpoint-{n:02}.step'
        if n==self.keys:
            try:wrapper(None,p)
            except m.PrefixStop:pass
            else:raise AssertionError('baseline did not stop')
        else:wrapper(None,p)
    m.write(self.root/'baseline'/'prefix-result.json',dict(status='BASELINE_PREFIX_ONLY',keys=self.keys,milestones=[m.read(self.root/'baseline'/f'milestone-{n:02}.json') for n in m.milestones(self.keys)],rows=rows(self.keys)))
    pin=self.root/'baseline-anchor.json';m.write(pin,m.baseline_anchor(self.ctx));return {'TMK_PREFIX_BASELINE_ANCHOR_SHA':m.sha(pin)}
class Tests(unittest.TestCase):
 def test_data_hash_and_prefix_bounds(self):
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td)/'step';step(p,'x','a');a=m.data_sha(p);step(p,'x','b');self.assertEqual(a,m.data_sha(p))
        step(p,'y','b');self.assertNotEqual(a,m.data_sha(p));p.write_bytes(b'bad')
        with self.assertRaises(RuntimeError):m.data_sha(p)
    self.assertEqual(m.milestones(12),(3,6,9,12))
    with self.assertRaises(RuntimeError):m.milestones(18)
    with self.assertRaises(Exception):m.bounded(300)('301')
 def test_exact_synthetic_12_and_no_more(self):
    with tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve(),12);env=f.complete_baseline()
        with mock.patch.dict(os.environ,env):
            a=m.paired_prep(f.ctx,'candidate');self.assertEqual(len(a['data_sha256']),10)
            save,calls=f.wrapper('candidate')
            for n in (3,6,9):
                f.proof('candidate',n);save(None,f.root/'candidate'/'right'/f'checkpoint-{n:02}.step')
            f.proof('candidate',12)
            with self.assertRaises(m.PrefixStop):save(None,f.root/'candidate'/'right'/'checkpoint-12.step')
            self.assertEqual(len(calls),4)
            with self.assertRaises(RuntimeError):save(None,f.root/'candidate'/'right'/'checkpoint-15.step')
            ms=[m.read(f.root/'candidate'/f'milestone-{n:02}.json') for n in (3,6,9,12)]
            self.assertTrue(all(x['status']=='EXACT_PREFIX_MATCH_ONLY' and x['wall_since_prior_milestone_s']==1. for x in ms))
            self.assertEqual(ms[-1]['rows'],rows(12));self.assertEqual(ms[-1]['proof_sha256_at_checkpoint'],m.sha(f.root/'candidate'/'right'/'proof.json'))
 def test_candidate_mismatch_stops_at6(self):
    for scenario in ('rows','DATA'):
      with self.subTest(scenario=scenario),tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve());env=f.complete_baseline()
        with mock.patch.dict(os.environ,env):
            save,calls=f.wrapper('candidate','checkpoint-06.step' if scenario=='DATA' else None)
            f.proof('candidate',3);save(None,f.root/'candidate'/'right'/'checkpoint-03.step')
            bad=rows(6)
            if scenario=='rows':bad[-1]['removed_mm3']+=1
            f.proof('candidate',6,bad)
            with self.assertRaisesRegex(RuntimeError,'mismatch at 6'):save(None,f.root/'candidate'/'right'/'checkpoint-06.step')
            self.assertFalse((f.root/'candidate'/'milestone-06.json').exists())
            self.assertEqual(calls,['checkpoint-03.step','checkpoint-06.step'] if scenario=='DATA' else ['checkpoint-03.step'])
 def test_fresh_prep_data_and_layout_holds(self):
    for scenario in ('DATA','layout'):
      with self.subTest(scenario=scenario),tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve());env=f.complete_baseline();f.prepare('candidate',difference=scenario)
        with mock.patch.dict(os.environ,env),self.assertRaisesRegex(RuntimeError,'layout or STEP DATA differs'):m.paired_prep(f.ctx,'candidate')
 def test_baseline_anchor_detects_tamper(self):
    with tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve());env=f.complete_baseline()
        p=f.root/'baseline'/'right'/'checkpoint-03.step';step(p,'changed')
        with mock.patch.dict(os.environ,env),self.assertRaisesRegex(RuntimeError,'baseline outputs changed'):m.paired_prep(f.ctx,'candidate')
 def test_positive_original_guard_fails(self):
    for key,bad in [('marker_after_mm3',0),('removed_mm3',0),('marker_before_mm3',float('nan')),('valid',False)]:
        r=rows(1);r[0][key]=bad
        with self.subTest(key=key),self.assertRaises(RuntimeError):m.rows_check(r,1)
 def test_process_timeout_and_exit(self):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td);env=dict(os.environ)
        a=m.process([sys.executable,'-c','import time;time.sleep(60)'],env,root/'timeout.log',.1)
        self.assertEqual(a['status'],'HOLD_TIMEOUT')
        b=m.process([sys.executable,'-c','raise SystemExit(3)'],env,root/'exit.log',5)
        self.assertEqual(b['status'],'HOLD_EXIT');self.assertEqual(b['returncode'],3)
        c=m.process([sys.executable,'-c','pass'],env,root/'zero.log',5)
        self.assertEqual(c['status'],'COMPLETE');self.assertEqual(c['returncode'],0);self.assertIn('process group absent',c['cleanup'])
 def test_zero_leader_with_descendant_holds_and_no_delayed_write(self):
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td);flag=root/'late-write'
        grandchild='import time,pathlib,sys;time.sleep(.6);pathlib.Path(sys.argv[1]).write_text("late")'
        leader='import subprocess,sys;subprocess.Popen([sys.executable,"-c",sys.argv[1],sys.argv[2]])'
        r=m.process([sys.executable,'-c',leader,grandchild,str(flag)],dict(os.environ),root/'orphan.log',5)
        self.assertEqual(r['status'],'HOLD_DESCENDANT')
        self.assertEqual(r['leader_returncode_before_cleanup'],0)
        self.assertIn('leader reaped',r['cleanup'])
        time.sleep(.75)
        self.assertFalse(flag.exists())
 def test_late_zero_exit_is_timeout_before_descendant_check(self):
    with tempfile.TemporaryDirectory() as td:
        p=mock.Mock(pid=123,returncode=0);p.wait.return_value=0
        with mock.patch.object(m.subprocess,'Popen',return_value=p),mock.patch.object(m.time,'perf_counter',side_effect=[100.,100.01,101.1,101.2]),mock.patch.object(m,'kill_group') as kill,mock.patch.object(m,'group_exists') as group:
            r=m.process(['fixture'],{},pathlib.Path(td)/'late.log',1.)
        self.assertEqual(r['status'],'HOLD_TIMEOUT');self.assertEqual(r['leader_returncode_before_cleanup'],0);kill.assert_called_once_with(p);group.assert_not_called()
 def test_permission_error_is_not_absence_and_cleanup_fails_closed(self):
    p=mock.Mock(pid=123,returncode=0)
    with mock.patch.object(m.os,'killpg',side_effect=PermissionError('fixture')):
        self.assertTrue(m.group_exists(p))
        r=m.process_hold(p,'HOLD_DESCENDANT',m.time.perf_counter(),1.)
    self.assertEqual(r['status'],'HOLD_DESCENDANT');self.assertEqual(r['cleanup'],'HOLD_CLEANUP_ERROR');self.assertIn('PermissionError',r['cleanup_error'])
 def test_source_checkout_pin_and_ignored_file(self):
    # A synthetic local Git closure exercises the strict source identity code without CAD.
    with tempfile.TemporaryDirectory() as td:
        repo=pathlib.Path(td).resolve();d=repo/m.SUB;d.mkdir(parents=True);p=repo/m.ENTRY
        p.write_text("def component(out,h):\n if h!='center':\n  for i,k in enumerate(KEYS):\n   if (i+1)%3==0:\n    save_shape(s,d/f'checkpoint-{i+1:02}.step')\n")
        for i in range(22):(d/f'fixture{i}.py').write_text('x=1\n')
        req=repo/m.REQ;req.parent.mkdir(parents=True);req.write_text('fixture\n')
        (repo/'.gitignore').write_text('*.pyc\n')
        subprocess.run(['git','init','-q',str(repo)],check=True)
        subprocess.run(['git','-C',str(repo),'add','.'],check=True)
        subprocess.run(['git','-C',str(repo),'-c','user.name=fixture','-c','user.email=fixture@invalid','commit','-qm','fixture'],check=True)
        commit=m.git(repo,'rev-parse','HEAD')
        with mock.patch.object(m,'PINS',{'baseline':(commit,m.blob(p))}),mock.patch.object(m,'REQ_BLOB',m.blob(req)):
            self.assertEqual(len(m.source_check(repo,'baseline',commit)['source_tree']),23)
            with self.assertRaises(RuntimeError):m.source_check(repo,'baseline','0'*40)
            (d/'ignored.pyc').write_bytes(b'not source')
            with self.assertRaisesRegex(RuntimeError,'ignored extras'):m.source_check(repo,'baseline',commit)
 def test_controller_stops_before_candidate_after_baseline_failure(self):
    import argparse
    for status,rc in [('HOLD_EXIT',1),('HOLD_DESCENDANT',0),('HOLD_TIMEOUT',0)]:
      with self.subTest(status=status),tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td).resolve();(root/'b').mkdir();(root/'c').mkdir()
        args=argparse.Namespace(out=root/'out',baseline=root/'b',candidate=root/'c',baseline_commit=m.PINS['baseline'][0],candidate_commit=m.PINS['candidate'][0],keys=3,prepare_timeout=300,prefix_timeout=1200)
        calls=[]
        def src(repo,mode,commit):return dict(commit=commit,source_tree={'entry':mode})
        def proc(cmd,env,log,t):
            calls.append((cmd[-2],cmd[-1]));return dict(status='COMPLETE' if cmd[-1]=='prepare' else status,wall_s=1.,returncode=0 if cmd[-1]=='prepare' else rc,timeout_s=t)
        with mock.patch.object(m,'source_check',side_effect=src),mock.patch.object(m,'verify_pair'),mock.patch.object(m,'runtime',return_value={}),mock.patch.object(m,'process',side_effect=proc):
            self.assertEqual(m.control(args),1)
        self.assertEqual(calls,[('baseline','prepare'),('baseline','right')])
        self.assertEqual(m.read(args.out/'receipt.json')['status'],'HOLD')
        self.assertFalse((args.out/'candidate').exists())
if __name__=='__main__':unittest.main(verbosity=2)
