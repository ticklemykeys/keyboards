"""Pure report checks; no production or additional exchange invocation."""
import unittest
from OCP.Interface import Interface_Check, Interface_CheckIterator
from step_schedule import checks,clean

class NativeCheckPolicy(unittest.TestCase):
    def test_empty_actual_check_iterator(self):
        self.assertTrue(clean(checks(Interface_CheckIterator())))
    def test_absent_report_refused(self):
        self.assertFalse(clean(None))
    def test_warning_and_failure_refused(self):
        for k in ("warnings","fails"):
            report=[dict(entity=1,warnings=0,fails=0,info=0)]
            report[0][k]=1
            self.assertFalse(clean(report))
    def test_informational_row_allowed(self):
        self.assertTrue(clean([dict(entity=1,warnings=0,fails=0,info=1)]))

if __name__=="__main__":
    unittest.main()
