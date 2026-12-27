"""Metadata-only preflight or exact external scoped one-run coupon authorization.
No native import until all files, previous evidence, runtime, and token verified.
"""
import argparse,hashlib,json,os,sys,zipfile,re,importlib.metadata as md
from pathlib import Path
R=Path(__file__).resolve().parent
SCOPE='isolated-existing-coupon-native-integral-registry-label-proposal-only'
def need(x,msg):
 if not x:raise RuntimeError(msg)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def pin(p,h):need(Path(p).is_file() and not Path(p).is_symlink() and sha(p)==h,'incorrect exact pin '+str(p))
def main():
 a=argparse.ArgumentParser();a.add_argument('--manifest-sha256',required=True);a.add_argument('--actual-coupon',type=Path,required=True);a.add_argument('--prior-service',type=Path,required=True);a.add_argument('--output',type=Path,required=True);a.add_argument('--preflight-only',action='store_true');a.add_argument('--allocated-identity',type=Path);a.add_argument('--allocation-sha256');a.add_argument('--authorization-token',type=Path);a.add_argument('--token-sha256');q=a.parse_args()
 need(sys.flags.isolated==1 and sys.flags.dont_write_bytecode==1 and sys.flags.optimize==0,'require -I -B unoptimized')
 need(not any(os.environ.get(k)is not None for k in ('PYTHONPATH','PYTHONHOME','PYTHONOPTIMIZE','LD_PRELOAD','LD_LIBRARY_PATH')),'runtime injection')
 need(all(os.environ.get(k)=='1'for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')),'require single-thread runtime')
 pin(R/'source-manifest.json',q.manifest_sha256);m=json.loads((R/'source-manifest.json').read_text());need(m['scope']==SCOPE and m['status']=='source-only unexecuted','invalid source scope')
 files=set()
 for p in R.rglob('*'):
  need(not p.is_symlink()and '__pycache__' not in p.parts,'symlink/cache')
  if p.is_file():need(p.stat().st_nlink==1,'hard link');files.add(p.relative_to(R).as_posix())
 need(files==set(m['files_sha256'])|{'source-manifest.json'},'unlisted file');
 for n,h in m['files_sha256'].items():need(not Path(n).is_absolute() and '..' not in Path(n).parts,'invalid path');pin(R/n,h)
 pin(q.actual_coupon,'82ef49bc8204be0eb439be38839c2274896b97085300fb7851afa788907653cc')
 pin(q.prior_service,'9d55fc4635805d6b531d3b17c34b2e9ca989180db9cce306720337e977b8088b')
 with zipfile.ZipFile(q.actual_coupon)as z,zipfile.ZipFile(q.prior_service)as s:
  need(len(z.namelist())==len(set(z.namelist()))==5 and len(s.namelist())==len(set(s.namelist()))==5,'actual evidence duplicate/entry count')
  b=z.read('proof.json');need(hashlib.sha256(b).hexdigest()=='dbabe12e60c0f8fe4b1731fe77f8c5aec9ff272c4f79bdd1b9b3a079a7094c21','actual coupon proof pin');p=json.loads(b);need(p['passed']is False and len(p['native_ops'])==48,'prior coupon scope')
  b=s.read('proof.json');need(hashlib.sha256(b).hexdigest()=='2dd4cbe8460d7fabb7dd1e5048d615b5486004b06689e077bb1a09eec6053ccd','actual heater proof pin');p=json.loads(b);need(p['passed']is False and p['separate_side_service_model_clear']is True and p['assembled_heater_service_forbidden']is True and len(p['native_ops'])==2,'prior actual heater scope')
  for n,h in {'center-concept-evidence.brep':'54e972be98e978dc1a0620d4cbdc3826bc10c9fc50da30d28df7193a1ab257f6','side-concept-evidence.brep':'f8308d0c1fa3372486361214a8a1cfe908e1a42af160891e9eec3d3ba8711fd9'}.items():need(hashlib.sha256(z.read(n)).hexdigest()==h and z.read(n)==s.read('exact-input-brep/'+n),'actual existing BRep pin mismatch')
 lock=json.loads((R/'runtime-lock.json').read_text());need(sys.version==lock['python_version'] and sha(sys.executable)==lock['python_sha256'],'Python runtime mismatch')
 for n,v in lock['distribution_versions'].items():need(md.version(n)==v,'distribution version '+n)
 for n,ff in lock['distribution_files_sha256'].items():
  d=md.distribution(n)
  for f,h in ff.items():need(sha(d.locate_file(f))==h,'distribution file '+n)
 proposed={'center':{'part_number':'TMK-9005','revision':'R03'},'side':{'part_number':'TMK-9006','revision':'R06'}}
 # Until a live, independently reviewed real reservation exists, this source
 # can ONLY emit metadata-only proposal. Actual allocation binds exact source
 # bytes and both real catalog identities, not a provisional printed mark.
 need(md.version('Pillow')=='13.0.0' and md.version('fonttools')=='4.61.1','glyph runtime dependency version mismatch')
 expected={'scope':SCOPE,'manifest_sha256':q.manifest_sha256,'actual_coupon_RED_sha256':sha(q.actual_coupon),'actual_service_sha256':sha(q.prior_service),'proposed_NOT_ALLOCATED':proposed,'require_exact_real_registry_allocation':True,'no_geometry_rebuild':True,'no_case_cut':True,'label_only':True,'no_release':True,'no_retry':True}
 allocation=None
 if not q.preflight_only:
  need(q.allocated_identity is not None and q.allocation_sha256 is not None,'actual live registry allocation absent; label cut forbidden');pin(q.allocated_identity,q.allocation_sha256);allocation=json.loads(q.allocated_identity.read_text());
  need(allocation.get('state')=='verified-live-registry-allocated' and allocation.get('repository')=='ticklemykeys/keyboards' and allocation.get('records')==proposed and allocation.get('registry_head_before')=='6d48a865868da8cef0446af559f8513db5a980b059dab13ee0f21a8d0d939794','invalid/stale registry authorization')
  need(re.fullmatch('[0-9a-f]{64}',allocation.get('registry_head_after','')) and allocation['registry_head_after']!=allocation['registry_head_before'],'registry head after absent')
  need(re.fullmatch('[0-9a-f]{40}',allocation.get('source_commit','')) and re.fullmatch('[0-9a-f]{40}',allocation.get('source_blob_sha','')) and allocation.get('source_file_sha256')==m['files_sha256']['label_proposal.py'] and allocation.get('source_path','').startswith('cad/v22/') and allocation['source_path'].endswith('/label_proposal.py'),'allocated exact source provenance incompatible')
  events=allocation.get('reservation_event_sha256',[]);need(len(events)==2 and len(set(events))==2 and all(re.fullmatch('[0-9a-f]{64}',h)for h in events),'both exact reservation event hashes required');expected['actual_allocated_identity_sha256']=q.allocation_sha256

 out=q.output.resolve();need(not out.exists() and not out.is_relative_to(R)and not R.is_relative_to(out),'output collides source');need(all(not p.resolve().is_relative_to(out)and not out.is_relative_to(p.resolve())for p in(q.actual_coupon,q.prior_service)),'output overlaps RED input')
 receipt={'scope':SCOPE,'passed':False,'metadata_preflight':'pass; proposal only; not allocated' if q.preflight_only else 'pass; external verified allocation pinned','expected_token':expected,'runtime_lock_sha256':sha(R/'runtime-lock.json')}
 if q.preflight_only:out.mkdir();(out/'preflight.json').write_text(json.dumps(receipt,indent=2));return
 need(q.authorization_token is not None and q.token_sha256 is not None,'external token required');pin(q.authorization_token,q.token_sha256);need(json.loads(q.authorization_token.read_text())==expected,'wrong token scope');need(not q.authorization_token.resolve().is_relative_to(out) and not q.allocated_identity.resolve().is_relative_to(out),'output overlaps token/allocation')
 out.mkdir();receipt['token_sha256']=q.token_sha256;(out/'preflight.json').write_text(json.dumps(receipt,indent=2))
 try:
  import cadquery,OCP
  tk={line.split()[-1]for line in Path('/proc/self/maps').read_text().splitlines()if 'libTKernel'in line and line.split()[-1].startswith('/')};need(len(tk)==1,'mapped TKernel ambiguous');k=Path(next(iter(tk)));pin(k,m['native_kernel_sha256']);receipt['mapped_TKernel_sha256']=sha(k)
  sys.path.insert(0,str(R));import label_proposal
  expected_modules={'label_proposal':'label_proposal.py','determinate':'determinate.py','reusable_joint':'reusable_joint.py','part_label':'part_label.py','native_guard_ops_nd':'native_guard_ops_nd.py','report_checked':'report_checked.py','raw_check':'cad/v22/swarm-validation/raw_check.py','audit_stl':'cad/v22/overnight-mesh-qa/audit_stl.py'}
  for n,path in expected_modules.items():
   mod=sys.modules[n];f=Path(mod.__file__).resolve();need(f==R/path and sha(f)==m['files_sha256'][path],'unreviewed loaded module '+n)
  (out/'preflight.json').write_text(json.dumps(receipt,indent=2));label_proposal.run(out,receipt,q.actual_coupon,q.prior_service,allocation)
 except BaseException as e:(out/'failure.json').write_text(json.dumps({'status':'RED; no retry','failure':repr(e)}));raise
if __name__=='__main__':main()
