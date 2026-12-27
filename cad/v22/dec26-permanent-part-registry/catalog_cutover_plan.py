"""Read-only catalog cutover preflight; no ID selection, allocation or writer."""
from pathlib import Path
import argparse,json,subprocess
import registry as R
ROOT=Path(__file__).resolve().parent
UPSTREAM='WaylonWalker/zmk-config-42block'
CURRENT='ticklemykeys/keyboards'
OLD_STOP='7d41bfa1a30cb1c0920a73f3ab609a0f640efb90'
ANCHOR='d30066475b90034cddf382000b87ff5a10328a88'
BASE='bf9752d5bef156a7949d22b23ef2f683c586fcc8'
GENESIS_COUNT=168
GENESIS_HEAD='e68b3c83d00d8bbc07dcdaa93b8f3ebfa07ff2d2052039d087a92107948c396d'
GENESIS_BYTES='fffec371f72e3975937f3977bf5a70289b2197cb17d8f02992c55ae99372e255'
STOP_COUNT=170
STOP_HEAD='6d48a865868da8cef0446af559f8513db5a980b059dab13ee0f21a8d0d939794'
STOP_BYTES='c025e86fef132194ddd949ec12800f69a6ad34626e2262a90ee9e17251c971db'
V='cad/v22/'
REG=V+'dec26-permanent-part-registry/'
PINS={R.CAT:'f93529939ee46368d425ffab2db993c6e3f121bc',R.SUCCESSOR:'e9533e32009dc13b1de5143e227b1dce7ad64554',R.TOOLS:'19474b414e58095634fdd51d6740de469fa905d4',R.FIT:'2cf99d2a2655b7c222935bfbe2cb3bd50254b2f4'}
APPENDS=[('000168-TMK-9010-R02.json','6a1b174bdf5bce2d5135ac2778260a35f084e6e1','5f4cd9eef8a5badae4d9c808ca36476b7b799c5c17cfa3d92ffb15cf5bae5144'),
         ('000169-TMK-9010-R03.json','07d57c84137f6d493bded4fe1298bef35ba88998','6d48a865868da8cef0446af559f8513db5a980b059dab13ee0f21a8d0d939794')]
SCHEMA='tmk.catalog.proposed-delta.v1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def git(repo,*args):
    return subprocess.check_output(['git','-C',str(repo),*args],text=True).strip()
def origin(repo,expected):
    need(git(repo,'remote','get-url','origin') in {f'https://github.com/{expected}',f'https://github.com/{expected}.git',f'git@github.com:{expected}.git',f'ssh://git@github.com/{expected}.git'},'unexpected explicit object store')
def replay_bytes(seed,append_bytes):
    # Byte-exact, no writes. R.verify below supplies historical policy validation.
    raw=b''.join(R.canonical(e)+b'\n' for e in seed)
    need(len(seed)==GENESIS_COUNT and seed[-1]['event_sha256']==GENESIS_HEAD and R.sha(raw)==GENESIS_BYTES,'genesis mismatch')
    rows=list(seed)
    need(len(append_bytes)==len(APPENDS),'incorrect append count')
    for b,(_,blob,head) in zip(append_bytes,APPENDS):
        need(R.blob(b)==blob and b.endswith(b'\n') and len(b.splitlines())==1,'append bytes mismatch')
        e=R.parse(b);need(e['seq']==len(rows) and e['event_sha256']==head and e['previous_sha256']==rows[-1]['event_sha256'],'append chain mismatch')
        raw+=b;rows.append(e)
    need(len(rows)==STOP_COUNT and R.sha(raw)==STOP_BYTES and rows[-1]['event_sha256']==STOP_HEAD,'freeze ledger mismatch')
    return rows
def historical(upstream):
    origin(upstream,UPSTREAM)
    source=R.Source(upstream,upstream,BASE)
    stop=R.Source(upstream,upstream,OLD_STOP)
    need(source.ref==BASE and stop.ref==OLD_STOP,'legacy exact commit unavailable')
    for path,blob in PINS.items():
        for store in (source,stop):
            b,p=store.immutable(path);need(p['object_sha']==blob and R.blob(b)==blob,'historical catalog pin mismatch')
    seed=R.bootstrap(source)
    raw=[]
    for name,blob,_ in APPENDS:
        b,p=stop.immutable(REG+'reservations/'+name)
        need(p['object_sha']==blob,'historic append object mismatch')
        raw.append(b)
        # The migrated new repo keeps exact existing two append files.
        local=ROOT/'reservations'/name;need(local.is_file() and local.read_bytes()==b,'migrated append mismatch')
    rows=replay_bytes(seed,raw)
    state=R.verify(rows,seed,source=source,expected_head=STOP_HEAD)
    return state
def validate_delta(doc,known_geometry,attest,fitcheck=R.fit_code):
    """Unnumbered authored intent only; no actual ledger append or candidate number."""
    need(set(doc)=={'schema','legacy_head','proposals'} and doc['schema']==SCHEMA and doc['legacy_head']==STOP_HEAD,'wrong proposal schema or stale legacy head')
    need(isinstance(doc['proposals'],list),'proposals must be list')
    seen=set()
    for row in doc['proposals']:
        need(set(row)=={'geometry_key','variant','category','name','fit','source','mark_policy'},'proposal requires exact unnumbered fields')
        for k in ('geometry_key','variant','category','name'):
            need(isinstance(row[k],str) and row[k].strip()==row[k] and bool(row[k]),'missing identity descriptor')
        key=row['geometry_key']
        need(key not in known_geometry and key not in seen,'existing/repeated geometry identity: use revision policy instead')
        seen.add(key)
        codes=fitcheck(row['fit'])
        mark=row['mark_policy']
        need(mark in ('full-native','compact-native','compact-common-two-line'),'unknown mark proposal')
        need(mark!='compact-common-two-line' or codes==('COMMON',),'COMMON compact exception requires explicit canonical COMMON')
        p=row['source'];need(isinstance(p,dict) and set(p)=={'commit','path','object_sha','sha256'},'exact source pin fields')
        need(R.hash40(p['commit']) and R.hash40(p['object_sha']) and R.hash64(p['sha256']),'invalid source pin hashes')
        attest(p)
    return {'proposal_count':len(seen),'geometry_keys':sorted(seen),'live_allocations':0,'release':False}
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--upstream-repo',type=Path,required=True);a.add_argument('--current-repo',type=Path,required=True)
    a.add_argument('--delta',type=Path);q=a.parse_args()
    need(q.upstream_repo.resolve()!=q.current_repo.resolve(),'distinct object stores required')
    origin(q.current_repo,CURRENT)
    state=historical(q.upstream_repo)
    geometry={v['geometry_key'] for v in state['revisions'].values() if v.get('geometry_key')}
    def attest(p):
        need(git(q.current_repo,'rev-parse',p['commit']+'^{commit}')==p['commit'],'source commit mismatch')
        need(subprocess.run(['git','-C',str(q.current_repo),'merge-base','--is-ancestor',ANCHOR,p['commit']],check=False).returncode==0,'wrong source lineage')
        R.Source(q.current_repo,q.current_repo,p['commit']).attest(p,feature=True)
    d=R.parse(q.delta.read_bytes()) if q.delta else {'schema':SCHEMA,'legacy_head':STOP_HEAD,'proposals':[]}
    result=validate_delta(d,geometry,attest)
    print(json.dumps(result|{'scope':'read-only cutover proposal; legacy authority frozen by future approved cutover, not by this script','historical_event_count':STOP_COUNT,'historical_head':STOP_HEAD},indent=2))
if __name__=='__main__':main()
