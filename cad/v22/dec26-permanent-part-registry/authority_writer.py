"""Existing-ID one-event candidate writer. NO live writer, push, or ID selection.
Current authority activation separately verified. Creates fresh review payload only.
"""
from pathlib import Path
import argparse,json,subprocess
import registry as R
import registry_dual as D
import catalog_cutover_plan as P
import registry_authority as A
ROOT=Path(__file__).resolve().parent
REG=P.REG
SCHEMA='tmk.registry.current-head.v1'
TOKEN_SCOPE='tmk.registry.existing-revision-proposal-once.v1'
def need(v,m):
 if not v:raise ValueError(m)
def raw_rows(rows):return b''.join(R.canonical(e)+b'\n' for e in rows)
def initial_head():
 return {'schema':SCHEMA,'historical_event_count':P.STOP_COUNT,'historical_head_sha256':P.STOP_HEAD,
         'event_count':P.STOP_COUNT,'head_sha256':P.STOP_HEAD,'full_ledger_sha256':P.STOP_BYTES,'ordered_appends':[]}
def row_file(event):
 d=event['data'];R.idkey(d['part_number'],d['revision'])
 return f"current/{event['seq']:06d}-{d['part_number']}-{d['revision']}.json"
def append_lock(lock,rows,new):
 need(len(rows)==lock['event_count'] and rows[-1]['event_sha256']==lock['head_sha256'] and R.sha(raw_rows(rows))==lock['full_ledger_sha256'],'stale canonical ledger')
 need(new==R.event(rows[-1],new['kind'],new['data']) and new['kind']=='reserve_revision','candidate is not exact append')
 raw=R.canonical(new)+b'\n'
 path=row_file(new)
 need(path not in {r['path']for r in lock['ordered_appends']},'candidate filename collision')
 nextlock=lock|{'event_count':len(rows)+1,'head_sha256':new['event_sha256'],'full_ledger_sha256':R.sha(raw_rows(rows+[new])),
     'ordered_appends':lock['ordered_appends']+[{'path':path,'seq':new['seq'],'event_sha256':new['event_sha256'],'file_sha256':R.sha(raw)}]}
 return path,raw,nextlock
def verify_expected(head,lock,expected_git,expected_ledger):
 need(R.hash40(expected_git) and head==expected_git,'stale main Git ref; stop, re-read and re-review')
 need(R.hash64(expected_ledger) and lock['head_sha256']==expected_ledger,'stale canonical ledger head; stop, re-read and re-review')
def replay_current(lock,legacy,read_event):
 need(set(lock)==set(initial_head()) and all(lock[k]==initial_head()[k]for k in ('schema','historical_event_count','historical_head_sha256')),'invalid current head contract')
 need(type(lock['event_count']) is int and isinstance(lock['ordered_appends'],list),'invalid current append metadata')
 need(len(legacy)==P.STOP_COUNT and legacy[-1]['event_sha256']==P.STOP_HEAD and R.sha(raw_rows(legacy))==P.STOP_BYTES,'wrong historical bytes')
 rows=list(legacy);seen=set()
 for rec in lock['ordered_appends']:
  need(set(rec)=={'path','seq','event_sha256','file_sha256'} and rec['path']not in seen,'invalid/duplicate current append')
  seen.add(rec['path']);b=read_event(rec['path'])
  need(R.sha(b)==rec['file_sha256'] and b.endswith(b'\n') and len(b.splitlines())==1,'current event file mismatch')
  e=R.parse(b)
  need(b==R.canonical(e)+b'\n' and e==R.event(rows[-1],e['kind'],e['data']) and e['kind']=='reserve_revision' and e['seq']==rec['seq'] and e['event_sha256']==rec['event_sha256'] and rec['path']==row_file(e),'invalid current event chain')
  rows.append(e)
 need(len(rows)==lock['event_count'] and rows[-1]['event_sha256']==lock['head_sha256'] and R.sha(raw_rows(rows))==lock['full_ledger_sha256'],'current head lock mismatch')
 return rows
def propose_one(resolver,rows,lock,head,expected_git,expected_ledger,spec,feature_ref):
 """Pure proposal: validated resolver drives canonical data; no guessed identity."""
 verify_expected(head,lock,expected_git,expected_ledger)
 before=resolver.verify(rows,expected_ledger)
 part=spec.get('part_number');rev=spec.get('revision')
 need(part in before['next_revision'] and before['next_revision'][part]==rev,'unknown/reserved identity or revision not next high-water')
 proposed,_=resolver.prospective(rows,expected_ledger,spec,feature_ref)
 need(proposed[:-1]==rows and len(proposed)==len(rows)+1,'writer must append exactly one event')
 e=proposed[-1];need(e['data']['part_number']==part and e['data']['revision']==rev and e['data']['release'] is False,'candidate identity/release mismatch')
 path,raw,nextlock=append_lock(lock,rows,e)
 return {'scope':'PROPOSAL_ONLY_NOT_ALLOCATED','base_git_sha':expected_git,'base_ledger_sha':expected_ledger,
         'candidate_event_sha':e['event_sha256'],'new_ledger_sha':nextlock['head_sha256'],'allocated':False,'release':False,
         'tree_updates':{REG+'reservations/'+path:raw.decode(),REG+'reservations/current-head.json':R.canonical(nextlock).decode()+'\n'}}
def read_committed(repo,rel):
 p=repo/rel
 need(p.is_file() and not p.is_symlink(),'missing immutable authority source '+rel)
 b=p.read_bytes();need(R.blob(b)==P.git(repo,'rev-parse','HEAD:'+rel),'uncommitted authority data '+rel)
 return b
def prepare(upstream,current,expected_git,expected_ledger,spec_pin,feature_ref,token):
 """Pure current authority/source check. No remote/network or filesystem writes."""
 A.verify(upstream,current)
 head=P.git(current,'rev-parse','HEAD')
 need(P.git(current,'rev-parse','refs/remotes/origin/main')==head,'current checkout must match independently refreshed origin/main')
 need(not P.git(current,'status','--porcelain'),'dirty current checkout')
 lock=R.parse(read_committed(current,REG+'reservations/current-head.json'))
 verify_expected(head,lock,expected_git,expected_ledger)
 expected={'scope':TOKEN_SCOPE,'expected_git_head':expected_git,'expected_ledger_head':expected_ledger,'approved_spec_pin':spec_pin,
           'feature_ref':feature_ref,'max_events':1,'proposal_only':True,'release':False}
 need(token==expected,'exact review token scope mismatch')
 # Source pins attest a previously committed reviewed spec; feature source may
 # be in same or different immutable current commit, both descend migration.
 resolver=D.Resolver(upstream,upstream,current,current)
 spec=R.parse(resolver.current(spec_pin['commit']).attest(spec_pin))
 resolver.current(feature_ref)
 legacy=P.replay_bytes(resolver.seed,[R.Source(upstream,upstream,P.OLD_STOP).immutable(REG+'reservations/'+name)[0] for name,_,_ in P.APPENDS])
 def read_event(path):
  need(path.startswith('current/') and '/' not in path[len('current/'):],'unsafe current event path')
  return read_committed(current,REG+'reservations/'+path)
 rows=replay_current(lock,legacy,read_event)
 expected_paths={r['path']for r in lock['ordered_appends']}
 current_dir=ROOT/'reservations/current'
 observed={f'current/{p.name}'for p in current_dir.iterdir()}if current_dir.exists()else set()
 need(observed==expected_paths,'unlisted current event file')
 return propose_one(resolver,rows,lock,head,expected_git,expected_ledger,spec,feature_ref)
def main():
 q=argparse.ArgumentParser(description=__doc__)
 q.add_argument('--upstream',type=Path,required=True);q.add_argument('--current',type=Path,required=True)
 q.add_argument('--expected-git-head',required=True);q.add_argument('--expected-ledger-head',required=True)
 q.add_argument('--spec-pin',type=Path,required=True);q.add_argument('--feature-ref',required=True)
 q.add_argument('--review-token',type=Path,required=True);q.add_argument('--review-token-sha256',required=True)
 q.add_argument('--proposal-output',type=Path,required=True);a=q.parse_args()
 need(a.proposal_output.is_absolute() and not a.proposal_output.exists() and not a.proposal_output.resolve().is_relative_to(a.current.resolve()) and not a.proposal_output.resolve().is_relative_to(a.upstream.resolve()),'external fresh proposal output only')
 need(R.sha(a.review_token.read_bytes())==a.review_token_sha256,'review token bytes changed')
 result=prepare(a.upstream.resolve(),a.current.resolve(),a.expected_git_head,a.expected_ledger_head,R.parse(a.spec_pin.read_bytes()),a.feature_ref,R.parse(a.review_token.read_bytes()))
 with a.proposal_output.open('x')as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps({k:v for k,v in result.items()if k!='tree_updates'},indent=2))
if __name__=='__main__':main()
