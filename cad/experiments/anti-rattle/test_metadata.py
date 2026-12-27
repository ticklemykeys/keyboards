import unittest
from coupon import Params,COMPRESSION,pocket_depth,compression,describe,validate
class Test(unittest.TestCase):
    def test_preloads(self):
        p=Params()
        for c,d in zip(COMPRESSION,(.78,.70,.62)):
            self.assertAlmostEqual(pocket_depth(p,c),d)
            self.assertAlmostEqual(compression(p,d),c)
            self.assertAlmostEqual(validate(p,c),d)
    def test_psa(self):
        p=Params(A=.1);self.assertAlmostEqual(pocket_depth(p,.25),.8)
    def test_reject_impossible(self):
        with self.assertRaises(ValueError):validate(Params(G=2),.25)
        with self.assertRaises(ValueError):validate(Params(floor_z=1.5),.25)
    def test_scope(self):
        d=describe()
        self.assertFalse(d['native_executed']);self.assertFalse(d['print_eligible'])
        self.assertFalse(d['part_identity_reserved']);self.assertFalse(d['release'])
if __name__=='__main__':unittest.main()
