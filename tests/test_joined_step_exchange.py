"""Fast native STEP regression fixtures: not a full keyboard exchange proof.
Run from repo root: python tests/test_joined_step_exchange.py
Only exchange functions are loaded from the two current source entries; this
avoids unrelated stock/route/cutter initialization in a unit-scale test.
"""
import ast
import hashlib
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import cadquery as cq
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut

ROOT=Path(__file__).resolve().parents[1]
SOURCES=[
 ROOT/'cad/v22/dec26-joined-family-full-source-ci/joined_full_ci.py',
 ROOT/'cad/v22/dec26-compact-full-source-ci/compact_full_ci.py',
]
NAMES={'load','exchange_report','require_fresh_pair','export_delivered_mesh','sha','write','vol','log'}

def valid(s,n=1):
 return s.isValid() and len(s.Solids())==n and all(x.isValid() for x in s.Solids())

def cut(a,*b):
 return a._bool_op((a,),b,BRepAlgoAPI_Cut(),parallel=False)

def functions(path):
 tree=ast.parse(path.read_text(),filename=str(path))
 ns=dict(cq=cq,cut=cut,valid=valid,math=math,Path=Path,hashlib=hashlib,json=json)
 code=ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in NAMES],type_ignores=[])
 exec(compile(code,str(path),'exec'),ns)
 return ns,tree

class StepExchange(unittest.TestCase):
 def test_fixtures(self):
  for source in SOURCES:
   with self.subTest(source=source.name),tempfile.TemporaryDirectory() as d:
    ns,tree=functions(source);d=Path(d)
    box=cq.Solid.makeBox(2,3,4)
    p=d/'delivered.step';mesh=d/'delivered.stl';report_path=d/'proof.json'
    # One valid solid: actual native export, re-import and tessellation.
    cq.exporters.export(box,str(p))
    report={}
    original=ns['exchange_report']
    with patch.dict(ns,{'exchange_report':unittest.mock.Mock(wraps=original)}) as tracked:
     ns['export_delivered_mesh'](box,p,mesh,report,report_path,tolerance=.035,angular_tolerance=.12)
     tracked['exchange_report'].assert_called_once_with(box,p)
    e=json.loads(report_path.read_text())['delivered_STEP_material_equivalence']
    self.assertTrue(e['passed']);self.assertEqual(e['parsed_STEP_solid_count'],1)
    self.assertEqual(e['whole_exact_missing_mm3'],0);self.assertEqual(e['whole_exact_added_mm3'],0)
    self.assertEqual(e['delivered_STEP_sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
    self.assertTrue(mesh.is_file());self.assertGreater(mesh.stat().st_size,84)
    self.assertEqual(report['raw_mesh_source']['linear_tolerance_mm'],.035)
    # A rerun must never replace a previous proof file with stale evidence.
    previous=mesh.read_bytes()
    with self.assertRaisesRegex(AssertionError,'refusing to overwrite prior STL'):
     ns['export_delivered_mesh'](box,p,mesh,report,report_path,tolerance=.035,angular_tolerance=.12)
    self.assertEqual(mesh.read_bytes(),previous)
    previous_step=p.read_bytes()
    with self.assertRaisesRegex(AssertionError,'refusing to overwrite prior STEP/STL'):
     ns['require_fresh_pair'](p,mesh)
    self.assertEqual(p.read_bytes(),previous_step);self.assertEqual(mesh.read_bytes(),previous)
    # Verify both sides and center call the same exact-delivery function.
    component=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='component')
    calls=[n for n in ast.walk(component) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='export_delivered_mesh']
    self.assertEqual(len(calls),1)
    fresh=next(n for n in ast.walk(component) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='require_fresh_pair')
    delivery=next(n for n in ast.walk(component) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='save_shape' and n.lineno>fresh.lineno)
    self.assertLess(fresh.lineno,delivery.lineno);self.assertLessEqual(delivery.lineno,calls[0].lineno)
    self.assertFalse(any(isinstance(n,ast.Attribute) and n.attr=='exportStl' for n in ast.walk(component)))
    # Equal volume does not mean same material: translation must fail signed gate.
    displaced=box.translate((1,0,0));cq.exporters.export(displaced,str(p))
    mesh.unlink()
    with self.assertRaisesRegex(AssertionError,'changed material'):
     ns['export_delivered_mesh'](box,p,mesh,report,report_path,tolerance=.035,angular_tolerance=.12)
    self.assertFalse(mesh.exists())
    e=json.loads(report_path.read_text())['delivered_STEP_material_equivalence']
    self.assertFalse(e['passed']);self.assertAlmostEqual(e['absolute_volume_difference_mm3'],0)
    self.assertGreater(e['whole_exact_missing_mm3'],0);self.assertGreater(e['whole_exact_added_mm3'],0)
    # Two separately valid solids must not be silently reduced to the first.
    cq.exporters.export(cq.Compound.makeCompound([box,box.translate((10,0,0))]),str(p))
    with self.assertRaisesRegex(AssertionError,'found 2'):
     ns['export_delivered_mesh'](box,p,mesh,report,report_path,tolerance=.035,angular_tolerance=.12)
    self.assertFalse(mesh.exists())
    e=json.loads(report_path.read_text())['delivered_STEP_material_equivalence']
    self.assertFalse(e['passed']);self.assertIn('found 2',e['error'])

if __name__=='__main__':
 unittest.main()
