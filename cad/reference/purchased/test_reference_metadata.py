"""Pure metadata checks; no CAD imports or geometry execution."""
import ast
import pathlib
import sys
import unittest
from battery_reference import PackMeasured, Appearance, describe, validate
from fasteners import M4x8

class TestReferenceMetadata(unittest.TestCase):
    def test_pack_measurements_and_scope(self):
        p=PackMeasured()
        self.assertEqual((p.width,p.length,p.thickness),(29.92,43.50,6.46))
        self.assertEqual(p.photographed_reach_incl_plug,78.04)
        d=describe()
        self.assertFalse(d['installed_route'])
        self.assertFalse(d['physical_fit'])
        self.assertFalse(d['release'])
        self.assertIn('not measured developed wire length',d['lead_reach'])
        self.assertNotEqual(d['free_pose_centerline_length_mm'],p.photographed_reach_incl_plug)
        self.assertEqual(validate(p,Appearance())[0],p)

    def test_screw_nominal_dimensions(self):
        p=M4x8()
        self.assertEqual((p.major,p.length,p.pitch,p.head_diameter,p.head_height,p.hex_af,p.hex_depth),(4,8,.7,7,4,3,2))
        self.assertGreater(p.major,p.minor_diameter)
        self.assertGreater(p.pitch,p.root_width)

    def test_insert_distinction_and_sources_compile(self):
        where=pathlib.Path(__file__).resolve().parent
        for n in ('battery_reference.py','fasteners.py','measured_insert.py'):
            ast.parse((where/n).read_text())
        # The legacy measured module imports CadQuery at module load; inspect
        # literal model defaults instead of importing it in pure tests.
        tree=ast.parse((where/'measured_insert.py').read_text())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='MeasuredInsert')
        d={n.target.id:ast.literal_eval(n.value) for n in cls.body if isinstance(n,ast.AnnAssign)}
        self.assertEqual((d['max_od'],d['length']),(6.01,6.00))
        tree=ast.parse((where/'fasteners.py').read_text())
        short=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='short_insert_visual')
        call=next(n for n in ast.walk(short) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='MeasuredInsert')
        kw={n.arg:ast.literal_eval(n.value) for n in call.keywords}
        self.assertEqual((kw['max_od'],kw['length']),(6.3,4.0))
        self.assertNotIn('cadquery',sys.modules)
        self.assertNotIn('OCP',sys.modules)

if __name__=='__main__':unittest.main()
