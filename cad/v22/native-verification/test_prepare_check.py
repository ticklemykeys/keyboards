"""Byte-only CLI negative and positive fixtures; no generated CAD."""
import json,hashlib,sys,tempfile,subprocess,unittest
from pathlib import Path
import native_verify as nv
import prepare_check as pc
HERE=Path(__file__).resolve().parent
class Verify(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();p=Path(self.t.name)
  self.src=p/'source';self.src.mkdir();(self.src/'layout.py').write_text('# exact fixture')
  self.prep=p/'prepare';self.prep.mkdir();rows=[]
  for name in pc.ROLES:
   f=self.prep/name;f.write_bytes(name.encode());rows.append(dict(path=name,sha256=nv.digest(f),bytes=f.stat().st_size))
  self.m=dict(source_only=True,status='prepared',source_commit='a'*40,source_digest=pc.source_legacy_digest(self.src),preset='split36',key_count=36,generated_inputs=rows)
  self.mf=self.prep/'manifest.json';self.write();self.sd=nv.source_inventory(self.src)[1]
 def tearDown(self):self.t.cleanup()
 def write(self):self.mf.write_text(json.dumps(self.m))
 def run_cli(self,expected=0):
  r=subprocess.run([sys.executable,'-B',str(HERE/'prepare_check.py'),'--source-root',str(self.src),'--source-digest',self.sd,'--source-commit','a'*40,'--prepare',str(self.prep),'--prepare-sha256',nv.digest(self.mf),'--preset','split36'],capture_output=True,text=True)
  self.assertEqual(r.returncode,expected,(r.stdout,r.stderr));a=json.loads(r.stdout);self.assertFalse(a['release_authorized']);return a
 def test_exact(self):self.assertFalse(self.run_cli()['native_geometry_verified'])
 def test_omitted_role(self):self.m['generated_inputs'].pop();self.write();self.run_cli(2)
 def test_duplicate_role(self):self.m['generated_inputs'].append(self.m['generated_inputs'][0]);self.write();self.run_cli(2)
 def test_path_traversal(self):self.m['generated_inputs'][0]['path']='../outside.step';self.write();self.run_cli(2)
 def test_modified_data(self):(self.prep/pc.ROLES[0]).write_bytes(b'tamper');self.run_cli(2)
 def test_extra_file(self):(self.prep/'extra.step').write_bytes(b'tamper');self.run_cli(2)
 def test_source_changed(self):(self.src/'layout.py').write_text('# changed');self.run_cli(2)
if __name__=='__main__':unittest.main(verbosity=2)
