"""Pure mocked call-contract tests. No CAD geometry generation."""
import unittest
from unittest.mock import patch
import common6_plate_profiles as p

class ProfileTest(unittest.TestCase):
    def test_explicit_profiles(self):
        for name, radius, engagement in [('front-center', 4.25, 5.0), ('rear', 4.4, 4.25)]:
            profile = p.common6_plate_profile(name)
            self.assertEqual((profile.plate_thickness,profile.seat_z,profile.boss_height,
                              profile.boss_top_r,profile.screw_length,profile.insert_length,
                              profile.insert_od,profile.nominal_engagement),
                             (2.0,2.35,3.75,radius,8.0,6.0,6.01,engagement))

    def test_actual_primitive_call_parameters(self):
        for name, radius in [('front-center',4.25),('rear',4.4)]:
            with patch.object(p,'positive',return_value='boss') as boss, patch.object(p,'plate_m4_recess',return_value='recess') as recess:
                self.assertEqual(p.make_common6_plate_tools(name),('boss','recess'))
                boss.assert_called_once_with(p.Boss(height=3.75,top_r=radius,base_thickness=2.0))
                recess.assert_called_once_with(p.PlateRecess(seat_z=2.35,boss_top=3.75))
                self.assertEqual(recess.call_args.args[0].head_bore_d,7.5)
                self.assertEqual(recess.call_args.args[0].shaft_bore_d,4.5)
                self.assertEqual(recess.call_args.args[0].entry_chamfer,.4)

    def test_reject_unspecified_and_unknown(self):
        with patch.object(p,'positive') as boss,patch.object(p,'plate_m4_recess') as recess:
            for bad in ('','legacy','left','center',None):
                with self.assertRaises(ValueError):p.make_common6_plate_tools(bad)
            boss.assert_not_called()
            recess.assert_not_called()

if __name__=='__main__':
    unittest.main()
