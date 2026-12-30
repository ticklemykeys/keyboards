"""Synthetic native OCP cases only."""
import unittest
from unittest.mock import patch
import cadquery as cq
from OCP.BOPAlgo import BOPAlgo_BOP,BOPAlgo_Operation
from OCP.TopTools import TopTools_ListOfShape
from common_witness import CommonObservation,check_zero_solid_common,check_native_common
def box(x):return cq.Solid.makeBox(10,10,10,cq.Vector(x,0,0))
def common(a,b):
 aa,bb=TopTools_ListOfShape(),TopTools_ListOfShape();aa.Append(a.wrapped);bb.Append(b.wrapped)
 o=BOPAlgo_BOP();o.SetArguments(aa);o.SetTools(bb);o.SetOperation(BOPAlgo_Operation.BOPAlgo_COMMON);o.SetRunParallel(False);o.SetNonDestructive(True);o.Perform()
 return cq.Shape.cast(o.Shape()),o.HasWarnings(),o.HasErrors()

class Diagnostic(unittest.TestCase):
 def setUp(self):
  self.a=box(0);self.b=box(5);self.d=box(15)
  self.empty,self.w,self.e=common(self.a,self.d)
  self.assertFalse(self.w or self.e);self.assertEqual(len(self.empty.Solids()),0)
 def test_actual_overlap_unchanged(self):
  q,w,e=common(self.a,self.b);self.assertFalse(w or e);self.assertAlmostEqual(q.Volume(),500)
  r=check_native_common(self.a,self.b,q,[(7,5,5)],warnings=w,errors=e)
  self.assertEqual(r['status'],'NONEMPTY_NOT_EVALUATED')
  self.assertFalse(r['release_authorized'])
 def test_actual_disjoint(self):
  r=check_native_common(self.a,self.d,self.empty,[(5,5,5),(17,5,5),(12,5,5)],warnings=self.w,errors=self.e)
  self.assertEqual(r['status'],'NO_CONTRADICTION_FOUND_NOT_DISJOINT')
  self.assertFalse(r['disjointness_proven'])
 def test_injected_false_empty(self):
  # Deliberately substitute real empty result for known-overlap operands.
  r=check_native_common(self.a,self.b,self.empty,[(7,5,5)],warnings=False,errors=False)
  self.assertEqual(r['status'],'CONTRADICTION_HOLD',r)
  self.assertEqual(r['witnesses'][0]['boundary_distances_mm'],[3.,2.])
 def test_no_witness_does_not_certify_overlap_absence(self):
  r=check_native_common(self.a,self.b,self.empty,[(1,5,5)],warnings=False,errors=False)
  self.assertEqual(r['status'],'NO_CONTRADICTION_FOUND_NOT_DISJOINT')
  self.assertFalse(r['disjointness_proven'])
 def test_touching_boundary(self):
  b=box(10);q,w,e=common(self.a,b);self.assertFalse(w or e);self.assertEqual(len(q.Solids()),0)
  r=check_native_common(self.a,b,q,[(10,5,5)],warnings=w,errors=e)
  self.assertEqual(r['status'],'UNKNOWN_HOLD')
  self.assertFalse(r['disjointness_proven'])
 def test_near_boundary(self):
  r=check_native_common(self.a,self.b,self.empty,[(5.00001,5,5)],warnings=False,errors=False)
  self.assertEqual(r['status'],'UNKNOWN_HOLD',r)
  self.assertFalse(r['witnesses'][0]['confirmed_interior'])
 def test_invalid_ambiguous_and_warning(self):
  compound=cq.Compound.makeCompound([self.a,self.d])
  r=check_native_common(compound,self.b,self.empty,[(7,5,5)],warnings=False,errors=False)
  self.assertEqual(r['status'],'UNKNOWN_HOLD')
  r=check_native_common(self.a,self.b,self.empty,[(7,5,5)],warnings=True,errors=False)
  self.assertEqual(r['status'],'UNKNOWN_HOLD');self.assertEqual(r['witnesses'],[])
  r=check_zero_solid_common(self.a,self.b,CommonObservation(False,0,0,False,False),[(7,5,5)])
  self.assertEqual(r['status'],'UNKNOWN_HOLD')
 def test_pure_wrapper_and_free_face(self):
  wrapper=cq.Compound.makeCompound([self.a])
  r=check_native_common(wrapper,self.b,self.empty,[(7,5,5)],warnings=False,errors=False)
  self.assertEqual(r['status'],'CONTRADICTION_HOLD',r)
  mixed=cq.Compound.makeCompound([self.a,self.a.Faces()[0]])
  r=check_native_common(mixed,self.b,self.empty,[(7,5,5)],warnings=False,errors=False)
  self.assertEqual(r['status'],'UNKNOWN_HOLD',r)
 def test_limited_points(self):
  for points in [[(float('nan'),0,0)],[(7,5,5)]*65]:
   r=check_native_common(self.a,self.b,self.empty,points,warnings=False,errors=False)
   self.assertEqual(r['status'],'UNKNOWN_HOLD')

 def test_missing_malformed_result_and_inspection_failure_hold(self):
  for result in (None, object()):
   r=check_native_common(self.a,self.b,result,[(7,5,5)],warnings=False,errors=True)
   self.assertEqual(r['status'],'UNKNOWN_HOLD',r)
   self.assertFalse(r['release_authorized']);self.assertFalse(r['disjointness_proven'])
   self.assertEqual(r['witnesses'],[])
  with patch.object(CommonObservation,'from_shape',side_effect=RuntimeError('synthetic inspection failure')):
   r=check_native_common(self.a,self.b,self.empty,[(7,5,5)],warnings=False,errors=False)
  self.assertEqual(r['status'],'UNKNOWN_HOLD',r)
  self.assertFalse(r['release_authorized']);self.assertFalse(r['disjointness_proven'])
  self.assertIn('inspection failure',r['reason']);self.assertEqual(r['witnesses'],[])

if __name__=='__main__':unittest.main()
