"""Single read-only review replay of frozen history plus typed current events.

The committed authority remains disabled. This module may verify a proposed
mixed-policy chain in memory; it does not activate any policy, choose a part
number, write a ledger, stage a Git tree, or mutate a ref.
"""
from pathlib import Path
import argparse,json,sys
import registry as R
import registry_authority as A
import catalog_cutover_plan as P
import authority_writer as W
import registry_dual as D
import current_catalog_writer as N

ROOT=Path(__file__).resolve().parent

def replay(resolver, historical_rows, lock, heritage, delta, event_bytes):
    """One validation entrypoint for both historic+v1 and historic+v1+v2.

    event_bytes must map the exact listed paths to canonical single-event
    bytes. Unknown, duplicate, stale and unlisted event bytes are refused.
    """
    R.need(sys.flags.optimize==0,'historical catalog validators require assertions enabled')
    R.need(isinstance(event_bytes,dict),'invalid event file map')
    listed=[r['path'] for r in lock['ordered_appends']]
    R.need(len(listed)==len(set(listed)) and set(listed)==set(event_bytes),
           'unlisted or missing current event file')
    rows=W.replay_current(lock,historical_rows,event_bytes.__getitem__)
    state,catalog=N.verify_rows(resolver,rows,lock['head_sha256'],heritage,delta)
    return rows,state,catalog

def load_disabled_checkout(upstream,current,expected_git,*,require_main=True):
    """Load exact committed, disabled authority only; no allocation permitted.

    require_main=False is expressly for source review of an isolated branch.
    It cannot certify that branch as an authority or enable a live composer.
    """
    upstream=Path(upstream).resolve();current=Path(current).resolve()
    R.need(ROOT==current/P.REG.rstrip('/'),'run from isolated current source checkout')
    head=P.git(current,'rev-parse','HEAD')
    R.need(R.hash40(expected_git) and head==expected_git,'stale/inexact reviewed Git head')
    if require_main:
        R.need(P.git(current,'rev-parse','refs/remotes/origin/main')==head,
               'checkout must match independently refreshed main')
        R.need(not P.git(current,'status','--porcelain'),'dirty authority checkout')
    # Reuse exact existing marker/frozen lineage verifier, not a looser marker
    # classifier. It rejects enabled allocation and nonempty delta.
    report,_=A.verify(upstream,current)
    lock=R.parse(W.read_committed(current,P.REG+'reservations/current-head.json'))
    delta=R.parse(W.read_committed(current,P.REG+'catalog-deltas.json'))
    R.need(lock==W.initial_head() and not delta['records'],
           'disabled canonical authority cannot contain current allocations')
    resolver=D.Resolver(upstream,upstream,current,current)
    stop=R.Source(upstream,upstream,P.OLD_STOP)
    legacy=P.replay_bytes(resolver.seed,[
        stop.immutable(P.REG+'reservations/'+name)[0] for name,_,_ in P.APPENDS])
    current_dir=current/P.REG/'reservations/current'
    paths={f'current/{p.name}' for p in current_dir.iterdir()} if current_dir.exists() else set()
    event_bytes={p:W.read_committed(current,P.REG+'reservations/'+p) for p in paths}
    heritage=R.parse(resolver.upstream.immutable(R.SUCCESSOR)[0])
    rows,state,catalog=replay(resolver,legacy,lock,heritage,delta,event_bytes)
    R.need(len(rows)==P.STOP_COUNT and lock['head_sha256']==P.STOP_HEAD
           and report['historical_head']==P.STOP_HEAD and report['catalog_rows']==len(catalog['parts'])
           and report['reserved_ids']==state['reserved_ids'],
           'unified replay differs from frozen historical verifier')
    return {'resolver':resolver,'historical_rows':legacy,'rows':rows,'state':state,
            'catalog':catalog,'heritage':heritage,'delta':delta,'lock':lock,'event_bytes':event_bytes,
            'head':head,'verified_main':require_main,'allocation_enabled':False}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--upstream-repo',type=Path,required=True)
    ap.add_argument('--current-repo',type=Path,required=True)
    ap.add_argument('--expected-git-head',required=True)
    ap.add_argument('--isolated-review-branch',action='store_true',help='verify source-review fixture only, not canonical authority')
    q=ap.parse_args()
    loaded=load_disabled_checkout(q.upstream_repo,q.current_repo,q.expected_git_head,
                                  require_main=not q.isolated_review_branch)
    print(json.dumps({'historical_events':len(loaded['rows']),'ledger_head':loaded['lock']['head_sha256'],
                      'ledger_bytes_sha256':loaded['lock']['full_ledger_sha256'],
                      'catalog_rows':len(loaded['catalog']['parts']),'git_head':loaded['head'],
                      'verified_main':loaded['verified_main'],'allocation':False,'release':False},indent=2))

if __name__=='__main__':main()
