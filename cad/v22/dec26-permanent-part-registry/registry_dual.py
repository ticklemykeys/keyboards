"""PROPOSED dual-repository registry resolver v1, source-only prospective CLI.
Preserves existing genesis/event validation. No actual allocation CLI; only
writes a new explicitly named local proposal ledger. Review policy before use.
"""
from pathlib import Path
import argparse,json,hashlib,subprocess,os,re
import registry as R
P=Path
CURRENT='ticklemykeys/keyboards';UPSTREAM='WaylonWalker/zmk-config-42block'
MIGRATION_ANCHOR='d30066475b90034cddf382000b87ff5a10328a88'
POLICY='tmk.registry.dual-provenance.v1'
PINS={R.CAT:'f93529939ee46368d425ffab2db993c6e3f121bc',R.SUCCESSOR:'e9533e32009dc13b1de5143e227b1dce7ad64554',R.TOOLS:'19474b414e58095634fdd51d6740de469fa905d4',R.FIT:'2cf99d2a2655b7c222935bfbe2cb3bd50254b2f4'}
BASE_KEYS={'catalog','row_sha256','catalog_revision','catalog_source'}
DUAL_KEYS=BASE_KEYS|{'provenance_policy'}
LEGACY_MIGRATED_EVENTS={168:'5f4cd9eef8a5badae4d9c808ca36476b7b799c5c17cfa3d92ffb15cf5bae5144',169:'6d48a865868da8cef0446af559f8513db5a980b059dab13ee0f21a8d0d939794'}
POLICY_RECORD={'version':POLICY,'feature_repository':CURRENT,'catalog_repository':UPSTREAM,'catalog_ref':R.BASE,'migration_anchor':MIGRATION_ANCHOR,'catalog_blob_pins':PINS}

def origin(repo,expected):
    s=subprocess.check_output(['git','-C',str(repo),'remote','get-url','origin'],text=True).strip()
    # No remote used here: local object store only. Origin is additional context,
    # not proof on its own; exact immutable commits/blobs below are decisive.
    allowed={'https://github.com/'+expected,'https://github.com/'+expected+'.git','git@github.com:'+expected+'.git','ssh://git@github.com/'+expected+'.git'}
    R.need(s in allowed,'unexpected repository origin for explicit object store')

class Resolver:
    def __init__(self,upstream_repo,upstream_root,current_repo,current_root):
        self.upstream_repo=P(upstream_repo).resolve();self.upstream_root=P(upstream_root).resolve();self.current_repo=P(current_repo).resolve();self.current_root=P(current_root).resolve()
        R.need(self.upstream_repo!=self.current_repo,'dual provenance requires two explicitly distinct local object stores')
        origin(self.upstream_repo,UPSTREAM);origin(self.current_repo,CURRENT)
        self.upstream=R.Source(self.upstream_repo,self.upstream_root,R.BASE)
        for path,h in PINS.items():
            b,pin=self.upstream.immutable(path);R.need(pin['commit']==R.BASE and pin['object_sha']==h and R.blob(b)==h,'canonical upstream catalog/validator pin changed')
        # Same exact historical SOURCE module/objects and genesis as old registry.
        self.seed=R.bootstrap(self.upstream)
    def current(self,ref):
        R.need(R.hash40(ref),'current source ref must be exact commit SHA')
        q=R.Source(self.current_repo,self.current_root,ref);R.need(q.ref==ref,'current source ref resolved differently')
        R.need(subprocess.run(['git','-C',str(self.current_repo),'merge-base','--is-ancestor',MIGRATION_ANCHOR,ref],check=False).returncode==0,'new source does not descend reviewed migration anchor; fetch exact history')
        return q
    def catalog(self,d):
        # Canonical historical signed fit only; v1 cannot create IDs or fit
        # identities absent from pinned upstream catalog. No current catalog JSON.
        cp=R.catalog_attestation(self.upstream,d)
        R.need(cp['catalog']['commit']==R.BASE and cp['catalog']['object_sha']==PINS[R.SUCCESSOR],'unexpected canonical successor catalog pin')
        return cp|{'provenance_policy':POLICY_RECORD}
    def verify_future(self,d,_legacy_source):
        cp=d.get('catalog_attestation',{})
        if set(cp)==BASE_KEYS:
            # Exact legacy R02/R03 events keep single-upstream provenance; no
            # rewrite, no automatic fallback or relaxation for new dual event.
            return R.verify_future(d,self.upstream)
        R.need(set(cp)==DUAL_KEYS and cp['provenance_policy']==POLICY_RECORD,'unknown or forged dual provenance policy')
        R.need(set(d)=={'part_number','revision','geometry_key','variant','category','parameters','fit','source','parameters_sha256','catalog_attestation','historical_import','release'},'future revision schema')
        R.need(d['historical_import']is False and d['release']is False,'cannot fabricate historical/released entry')
        R.need(all(isinstance(d[k],str)and d[k].strip()for k in ('geometry_key','variant','category')),'empty design metadata')
        R.need(isinstance(d['parameters'],dict)and d['parameters']and R.hash64(d['parameters_sha256'])and d['parameters_sha256']==R.digest(d['parameters']),'immutable parameters mismatch')
        R.need(any(e['kind']=='reserve_revision' and e['data']['part_number']==d['part_number']for e in self.seed),'dual v1 existing identity only')
        R.fit_code(d['fit'])
        current=self.current(d['source']['commit']);current.attest(d['source'],feature=True)
        # Verify pinned upstream signed catalog and validators; do not ask new
        # feature commit to contain generated historical catalogs and don't let
        # feature source choose another catalog repository or unpinned ref.
        self.upstream.attest(cp['catalog']);R.need(self.catalog(d)==cp,'stale/forged upstream catalog attestation')
        if 'body_native_source' in d['parameters']:
            bp=d['parameters']['body_native_source'];R.need(bp['commit']==d['source']['commit'],'body and feature source commit differ');current.attest(bp,feature=True)
    def verify(self,rows,expected_head):
        # The only legacy-style post-genesis events accepted through this new
        # resolver are the two exact committed migration records. Future events
        # cannot silently use the old upstream-only allocation route.
        R.need(len(rows)>=170,'dual policy requires exact migrated registry prefix')
        for i,h in LEGACY_MIGRATED_EVENTS.items():R.need(rows[i]['seq']==i and rows[i]['event_sha256']==h,'migrated legacy reservation differs')
        for e in rows[170:]:R.need(e['kind']=='reserve_revision' and set(e['data'].get('catalog_attestation',{}))==DUAL_KEYS,'post-migration prospective event requires explicit dual policy')
        return R.verify(rows,self.seed,source=self.upstream,expected_head=expected_head,verify_future_fn=self.verify_future)
    def prospective(self,rows,expected_head,spec,feature_ref):
        R.need(set(spec)=={'part_number','revision','geometry_key','variant','category','source_path','parameters','fit'},'allocation spec fields')
        R.need(isinstance(spec['parameters'],dict)and bool(spec['parameters'])and isinstance(spec['fit'],dict),'explicit parameters and fit required')
        before=self.verify(rows,expected_head);R.need(spec['part_number'] in before['next_revision'] and before['next_revision'][spec['part_number']]==spec['revision'],'stale high-water or new identity')
        cur=self.current(feature_ref);b,src=cur.immutable(spec['source_path']);R.feature_source(P(spec['source_path']),b)
        d={k:spec[k]for k in ('part_number','revision','geometry_key','variant','category','parameters','fit')};d.update(source=src,parameters_sha256=R.digest(spec['parameters']),historical_import=False,release=False)
        d['catalog_attestation']=self.catalog(d)
        proposal=list(rows);R.append(proposal,'reserve_revision',d);after=self.verify(proposal,proposal[-1]['event_sha256']);return proposal,after

def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('--upstream-repo',required=True,type=P);a.add_argument('--upstream-root',required=True,type=P);a.add_argument('--current-repo',required=True,type=P);a.add_argument('--current-root',required=True,type=P);a.add_argument('--input-ledger',required=True,type=P);a.add_argument('--expected-head',required=True);a.add_argument('--feature-ref');a.add_argument('--spec',action='append',type=P,default=[]);a.add_argument('--proposal-output',type=P);q=a.parse_args()
    resolver=Resolver(q.upstream_repo,q.upstream_root,q.current_repo,q.current_root);raw=q.input_ledger.read_bytes();rows=[R.parse(line)for line in raw.splitlines()if line];v=resolver.verify(rows,q.expected_head);head=q.expected_head
    if q.spec:
        R.need(q.feature_ref and q.proposal_output and not q.proposal_output.exists() and q.proposal_output.resolve()!=q.input_ledger.resolve(),'new proposal output only; source ref required')
        for path in q.spec:rows,v=resolver.prospective(rows,head,R.parse(path.read_bytes()),q.feature_ref);head=rows[-1]['event_sha256']
        data=b''.join(R.canonical(e)+b'\n'for e in rows);R.need(data.startswith(raw),'input ledger bytes changed; canonical proposal only');R.need(q.input_ledger.read_bytes()==raw,'input ledger changed during proposal; re-read live head')
        with q.proposal_output.open('xb')as f:f.write(data);f.flush();os.fsync(f.fileno())
    else:R.need(q.proposal_output is None and q.feature_ref is None,'verification only has no output/source proposal')
    print(json.dumps({'state':'PROSPECTIVE LOCAL ONLY, NOT ALLOCATED','events':len(rows),'head_sha256':head,'known_next':{k:v['next_revision'][k]for k in ('TMK-9005','TMK-9006')},'input_ledger_sha256':R.sha(raw),'release':False,'native_admission':False},indent=2))
if __name__=='__main__':main()

