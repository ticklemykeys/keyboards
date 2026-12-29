"""Synthetic fixture-only event and ref CAS tests. No authoritative IDs or writes."""
import copy,unittest
import registry as R
import authority_writer as W
class FakeResolver:
 def __init__(self):self.next='R02';self.part='TMK-9999'
 def verify(self,rows,head):
  if rows[-1]['event_sha256']!=head:raise ValueError('head')
  return {'next_revision':{self.part:self.next}}
 def prospective(self,rows,head,spec,feature_ref):
  self.verify(rows,head)
  e=R.event(rows[-1],'reserve_revision',{'part_number':spec['part_number'],'revision':spec['revision'],'release':False,'fixture_only':True})
  return rows+[e],{}
class T(unittest.TestCase):
 def setUp(self):
  self.rows=[R.event(None,'genesis',{'fixture_only':True,'release':False})]
  self.lock=W.initial_head()|{'event_count':1,'head_sha256':self.rows[-1]['event_sha256'],'full_ledger_sha256':R.sha(W.raw_rows(self.rows))}
  self.git='1'*40;self.spec={'part_number':'TMK-9999','revision':'R02'};self.r=FakeResolver()
 def propose(self,**mods):
  args=dict(resolver=self.r,rows=self.rows,lock=self.lock,head=self.git,expected_git=self.git,expected_ledger=self.lock['head_sha256'],spec=self.spec,feature_ref='2'*40);args.update(mods)
  return W.propose_one(**args)
 def test_exact_one_append_only(self):
  prior=copy.deepcopy(self.rows);lock=copy.deepcopy(self.lock);p=self.propose()
  self.assertFalse(p['allocated']);self.assertFalse(p['release']);self.assertEqual(len(p['tree_updates']),2)
  self.assertEqual(self.rows,prior);self.assertEqual(self.lock,lock)
  self.assertEqual(p['base_git_sha'],self.git);self.assertNotEqual(p['new_ledger_sha'],self.lock['head_sha256'])
 def test_stale_git_and_event_head(self):
  for m in ({'head':'3'*40},{'expected_ledger':'4'*64}):
   with self.assertRaises(ValueError):self.propose(**m)
 def test_no_number_choice_or_revision_gap(self):
  for s in ({'part_number':'TMK-9998','revision':'R01'},{'part_number':'TMK-9999','revision':'R04'},{'part_number':'TMK-9999','revision':'R01'}):
   with self.assertRaises(ValueError):self.propose(spec=s)
 def test_stale_bytes(self):
  with self.assertRaises(ValueError):self.propose(lock=self.lock|{'full_ledger_sha256':'0'*64})
 def test_duplicate_name(self):
  e=self.r.prospective(self.rows,self.lock['head_sha256'],self.spec,'2'*40)[0][-1]
  with self.assertRaises(ValueError):W.append_lock(self.lock|{'ordered_appends':[{'path':W.row_file(e)}]},self.rows,e)
 def test_disallow_forged_event(self):
  e=self.r.prospective(self.rows,self.lock['head_sha256'],self.spec,'2'*40)[0][-1];e['data']['release']=True
  with self.assertRaises(ValueError):W.append_lock(self.lock,self.rows,e)
 def test_initial_head_and_bad_replay(self):
  h=W.initial_head();self.assertEqual(h['event_count'],170);self.assertEqual(h['ordered_appends'],[])
  with self.assertRaises(ValueError):W.replay_current(h,[],lambda p:b'')
if __name__=='__main__':unittest.main()
