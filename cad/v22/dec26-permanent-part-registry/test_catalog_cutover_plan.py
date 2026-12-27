"""Pure synthetic rejection tests, no live allocation or fake proof of old replay."""
import copy,unittest
import catalog_cutover_plan as P
from registry import FIT_FIELDS
NULL_FIT={k:None for k in FIT_FIELDS}
def fake_row():
    return {'geometry_key':'synthetic-test:body','variant':'synthetic','category':'coupon','name':'Synthetic test only',
            'fit':NULL_FIT.copy(),'source':{'commit':'1'*40,'path':'cad/v22/synthetic.py','object_sha':'2'*40,'sha256':'3'*64},'mark_policy':'full-native'}
def doc(*rows):return {'schema':P.SCHEMA,'legacy_head':P.STOP_HEAD,'proposals':list(rows)}
class ProposalTests(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(P.validate_delta(doc(),set(),lambda p:None)['live_allocations'],0)
    def test_pure_candidate_unnumbered(self):
        calls=[];r=P.validate_delta(doc(fake_row()),set(),calls.append)
        self.assertEqual(r['proposal_count'],1);self.assertEqual(len(calls),1)
    def test_selected_number_or_revision_is_forbidden(self):
        for key,value in [('part_number','TMK-9999'),('revision','R01')]:
            x=fake_row();x[key]=value
            with self.assertRaises(ValueError):P.validate_delta(doc(x),set(),lambda p:None)
    def test_known_and_duplicate_geometry_rejected(self):
        x=fake_row()
        for d,k in [(doc(x),{x['geometry_key']}),(doc(x,x),set())]:
            with self.assertRaises(ValueError):P.validate_delta(d,k,lambda p:None)
    def test_stale_legacy_head_rejected(self):
        d=doc();d['legacy_head']='0'*64
        with self.assertRaises(ValueError):P.validate_delta(d,set(),lambda p:None)
    def test_noncommon_cannot_request_common_exception(self):
        x=fake_row();x['mark_policy']='compact-common-two-line'
        with self.assertRaises(ValueError):P.validate_delta(doc(x),set(),lambda p:None)
    def test_exact_pin_and_fit(self):
        for k,v in [('source',{'commit':'no'}),('fit',{})]:
            x=fake_row();x[k]=v
            with self.assertRaises(ValueError):P.validate_delta(doc(x),set(),lambda p:None)
    def test_bad_replay_prefix_fails_closed(self):
        with self.assertRaises(ValueError):P.replay_bytes([],[])
if __name__=='__main__':unittest.main()
