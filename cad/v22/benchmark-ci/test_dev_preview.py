"""Source-only/mock development preview tests; tiny synthetic CQ optional smoke."""
import argparse, hashlib,json,os,pathlib,subprocess,sys,tempfile,unittest
from unittest import mock
import dev_preview as m
class Shape:
 def __init__(self,v,valid=True):self.v=v;self.valid=valid
 def Volume(self):return self.v
 def exportStl(self,p,*a,**kw):pathlib.Path(p).write_bytes(b'synthetic mock preview')
class Native:
 def __init__(self,state,preset='extended54',bad=None):
    self.state=state;self.PRESET=preset;self.KEYS=list(range(27 if preset=='extended54' else 18));self.bad=bad;self.cuts=0;self.commons=0;self.prepares=0
    self.V=lambda *a:a
    class Solid:
        @staticmethod
        def makeBox(*a):return Shape(100)
    class CQ:pass
    self.cq=CQ();self.cq.Solid=Solid
 def source_digest(self):return self.state['source_digest']
 def prepare(self,root):
    self.prepares+=1;p=root/'prepare';p.mkdir();rows=[]
    for name in sorted(m.INPUTS):
        f=p/name;f.write_bytes(name.encode());rows.append(dict(path=name,bytes=f.stat().st_size,sha256=m.sha(f)))
    m.write(p/'manifest.json',dict(source_only=True,status='prepared',variant=self.PRESET,source_commit=self.state['source_commit'],source_digest=self.state['source_digest'],generated_inputs=rows,layout={'fixture':1}))
 def verify_prep(self,root):return root/'prepare',{}
 def load(self,p):return Shape(20 if p.name=='lower-native-full.step' else 100)
 def common(self,a,b):self.commons+=1;return a
 def valid(self,s):return s.valid
 def placed(self,t,k,h):return t
 def cut(self,s,t):
    self.cuts+=1
    if self.bad=='invalid':return Shape(s.v-2,False)
    if self.bad=='no-loss':return Shape(s.v)
    return Shape(s.v-2)
 def marker(self,*a):raise AssertionError('marker may not run in preview')
 def component(self,*a):raise AssertionError('release component may not run')
 def main(self,*a):raise AssertionError('release main may not run')
 def export_delivered_mesh(self,*a):raise AssertionError('release export may not run')
class Fixture:
 def __init__(self,root):
    self.root=root;self.repo=root/'repo';self.repo.mkdir()
    d=self.repo/m.SUB;d.mkdir(parents=True);(self.repo/m.ENTRY).write_text('fixture=1\n')
    self.helper=d/'helper.py';self.helper.write_text('x=1\n')
    subprocess.run(['git','init','-q',str(self.repo)],check=True)
    subprocess.run(['git','-C',str(self.repo),'add','.'],check=True)
    subprocess.run(['git','-C',str(self.repo),'-c','user.name=fixture','-c','user.email=fixture@invalid','commit','-qm','fixture'],check=True)
    self.rt={'python':'fixture','packages':{}}
 def run(self,name='dev-preview-first',prior=None,keys=3,bad=None,rt=None):
    out=self.root/name;state=m.source_state(self.repo);native=Native(state,bad=bad)
    args=argparse.Namespace(repo=self.repo,out=out,preset='extended54',hand='right',keys=keys,prepared=prior,ack_preview=True)
    with mock.patch.object(m,'execution_check'),mock.patch.object(m,'runtime',return_value=rt or self.rt),mock.patch.object(m,'import_native',return_value=native):
        code=m.run(args)
    return code,out,m.read(out/'preview-receipt.json'),native
class Tests(unittest.TestCase):
 def test_fresh_and_reuse_preview_only(self):
    with tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve())
        rc,out,r,n=f.run();self.assertEqual(rc,0);self.assertEqual(r['status'],'PREVIEW_ONLY');self.assertEqual(r['release_qualification'],'NOT_EVALUATED')
        self.assertEqual(r['rows'],r['rows'][:3]);self.assertEqual(len(r['rows']),3);self.assertEqual(n.cuts,3);self.assertEqual(n.commons,1);self.assertEqual(n.prepares,1)
        self.assertTrue(all(r['validation'][k]=='NOT_RUN' for k in m.OMITTED))
        self.assertTrue(r['artifact']['name'].startswith('DEV-PREVIEW-NOT-FOR-PRINT-'))
        self.assertFalse((out/'right.step').exists());self.assertFalse((out/'right.stl').exists());self.assertFalse((out/'right').exists())
        root=out/'preview-preparation'
        rc,o2,r2,n2=f.run('dev-preview-second',prior=root,keys=1)
        self.assertEqual(rc,0);self.assertTrue(r2['preparation_reused']);self.assertEqual(n2.prepares,0);self.assertEqual(n2.cuts,1)
        self.assertEqual(r2['preparation'],r['preparation'])
 def test_edit_invalidates_cache_and_records_dirty_source(self):
    with tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve());rc,out,r,n=f.run()
        f.helper.write_text('x=2\n');state=m.source_state(f.repo);self.assertTrue(state['native_source_dirty']);self.assertNotEqual(state['source_digest'],r['source']['source_digest'])
        rc,o2,r2,n2=f.run('dev-preview-stale',prior=out/'preview-preparation')
        self.assertEqual(rc,1);self.assertEqual(r2['status'],'PREVIEW_HOLD');self.assertEqual(n2.cuts,0);self.assertFalse(any(o2.glob('*.stl')))
        rc,o3,r3,n3=f.run('dev-preview-edited',keys=1);self.assertEqual(rc,0);self.assertTrue(r3['source']['native_source_dirty'])
 def test_tampered_prepare_and_runtime_mismatch(self):
    for case in ('tamper','runtime'):
      with self.subTest(case=case),tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve());rc,out,r,n=f.run();prior=out/'preview-preparation'
        rt=None
        if case=='tamper':(prior/'prepare/right-well.step').write_bytes(b'changed')
        else:rt={'python':'another fixture','packages':{}}
        rc,o2,r2,n2=f.run('dev-preview-invalid',prior=prior,rt=rt)
        self.assertEqual(rc,1);self.assertEqual(r2['status'],'PREVIEW_HOLD');self.assertEqual(n2.cuts,0)
 def test_local_gate_failures_no_preview_artifact(self):
    for bad in ('invalid','no-loss'):
      with self.subTest(bad=bad),tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve());rc,out,r,n=f.run(bad=bad)
        self.assertEqual(rc,1);self.assertEqual(r['status'],'PREVIEW_HOLD');self.assertEqual(len(r['rows']),0);self.assertFalse(any(out.glob('*.stl')))
 def test_key_zero_is_stock_only(self):
    with tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve());rc,out,r,n=f.run(keys=0)
        self.assertEqual(rc,0);self.assertEqual(n.cuts,0);self.assertEqual(n.commons,0);self.assertEqual(r['validation']['positive_native_loss'],'NOT_RUN')
 def test_source_untracked_and_output_boundary(self):
    with tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve());p=f.repo/m.SUB/'extra.pyc';p.write_bytes(b'not tracked')
        with self.assertRaises(RuntimeError):m.source_state(f.repo)
        p.unlink();args=argparse.Namespace(repo=f.repo,out=f.repo/'dev-preview-x',preset='extended54',hand='right',keys=3,prepared=None,ack_preview=True)
        with mock.patch.object(m,'execution_check'),self.assertRaises(RuntimeError):m.run(args)
        args.out=f.root/'dev-preview-x';args.ack_preview=False
        with mock.patch.object(m,'execution_check'),self.assertRaises(RuntimeError):m.run(args)
        self.assertFalse(args.out.exists())
 def test_no_release_preparation_cache_admission_without_preview_receipt(self):
    with tempfile.TemporaryDirectory() as td:
        f=Fixture(pathlib.Path(td).resolve());state=m.source_state(f.repo);n=Native(state);root=f.root/'release-like';root.mkdir();n.prepare(root)
        rc,o,r,k=f.run(prior=root);self.assertEqual(rc,1);self.assertEqual(k.cuts,0);self.assertEqual(r['status'],'PREVIEW_HOLD')
 def test_fresh_isolated_nonoptimized_cli_required(self):
    script=str(pathlib.Path(m.__file__).resolve())
    for flags in (('-B',),('-I',),('-O','-I','-B')):
        r=subprocess.run([sys.executable,*flags,script,'--help'],capture_output=True,text=True)
        self.assertNotEqual(r.returncode,0);self.assertIn('launch fresh isolated Python',r.stderr)
    r=subprocess.run([sys.executable,'-I','-B',script,'--help'],capture_output=True,text=True)
    self.assertEqual(r.returncode,0);self.assertIn('DEVELOPMENT PREVIEW ONLY',r.stdout)
 def test_native_prepare_child_environment_sanitized(self):
    with mock.patch.dict(os.environ,{'PYTHONPATH':'untrusted','PYTHONOPTIMIZE':'2','PYTHONPYCACHEPREFIX':'untrusted','PYTHONHOME':'wrong'}):
        m.configure_native_child_env('fixture-commit')
        for key in ('PYTHONPATH','PYTHONOPTIMIZE','PYTHONPYCACHEPREFIX','PYTHONHOME'):self.assertNotIn(key,os.environ)
        self.assertEqual(os.environ['PYTHONDONTWRITEBYTECODE'],'1');self.assertEqual(os.environ['PYTHONNOUSERSITE'],'1');self.assertEqual(os.environ['GITHUB_SHA'],'fixture-commit')
 def test_tiny_actual_synthetic_native_loop(self):
    try:import cadquery as cq
    except ImportError:self.skipTest('CAD runtime absent')
    class Tiny:
        KEYS=[0];V=cq.Vector
        @staticmethod
        def load(p):
            return cq.Solid.makeBox(3,3,8,cq.Vector(4,4,-1)) if p.name=='lower-native-full.step' else cq.Solid.makeBox(20,20,6)
        @staticmethod
        def common(a,b):return a.intersect(b)
        @staticmethod
        def valid(s):return s.isValid() and len(s.Solids())==1 and all(x.isValid() for x in s.Solids())
        @staticmethod
        def placed(t,k,h):return t
        @staticmethod
        def cut(a,b):return a.cut(b)
    Tiny.cq=cq;rs=[]
    s=m.loop(Tiny(),pathlib.Path('synthetic'),'right',1,rs.append)
    self.assertTrue(Tiny.valid(s));self.assertAlmostEqual(rs[0]['removed_mm3'],54.,places=6);self.assertAlmostEqual(s.Volume(),2346.,places=6)
    with tempfile.TemporaryDirectory() as td:
        p=pathlib.Path(td)/'DEV-PREVIEW-NOT-FOR-PRINT-synthetic.stl'
        s.exportStl(str(p),.15,.25,relative=False);self.assertGreater(p.stat().st_size,84)
if __name__=='__main__':unittest.main(verbosity=2)
