"""Pure scheduler-negative controls; no production geometry."""
import copy, json, subprocess, unittest
from unittest.mock import patch
from directional_schedule import launch, schedule, check_pair

def fixtures():
    requests=[dict(direction=d,hashes={"a":"a","b":"b"}) for d in ("ab","ba")]
    rows=[dict(status="DIRECTION_OBSERVED",pid=i+1,direction=r["direction"],
              hashes=r["hashes"],pre=r["hashes"],post=r["hashes"],
              report=dict(errors=False,warnings=False),
              classification=dict(status="EMPTY",solid_count=0,signed_mm3=0.0))
          for i,r in enumerate(requests)]
    return requests,rows

class ScheduleTests(unittest.TestCase):
    def test_pair_good(self):
        q,r=fixtures()
        check_pair(r,q,0)
    def test_pair_rejects_incomplete_alias_missing_native_and_drift(self):
        q,r=fixtures()
        invalid=[r[:1]]
        for field,value in (("pid",r[1]["pid"]),("pid",False),("status","HOLD"),
                           ("direction","ba"),("post",{"a":"changed"}),
                           ("report",{}),("report",{"errors":False,"warnings":True}),
                           ("classification",dict(status="EMPTY",solid_count=1,signed_mm3=0.0)),
                           ("classification",dict(status="EMPTY",solid_count=0,signed_mm3=float("nan")))):
            changed=copy.deepcopy(r)
            changed[0][field]=value
            invalid.append(changed)
        for x in invalid:
            with self.subTest(x=x):
                with self.assertRaises(RuntimeError):
                    check_pair(x,q,0)
    def test_timeout_and_nonzero(self):
        q,_=fixtures()
        with patch("subprocess.run",side_effect=subprocess.TimeoutExpired("child",25)):
            self.assertEqual(launch(q[0])["status"],"HOLD")
        child=dict(status="HOLD",reason="operand serialized mutation")
        with patch("subprocess.run",return_value=subprocess.CompletedProcess("child",2,json.dumps(child),"")):
            row=launch(q[0])
            self.assertEqual(row["status"],"HOLD")
            self.assertEqual(row["child"],child)
    def test_malformed_and_wrong_zero_status(self):
        q,_=fixtures()
        for output in ("not JSON",json.dumps({"status":"HOLD"}),json.dumps([])):
            with patch("subprocess.run",return_value=subprocess.CompletedProcess("child",0,output,"")):
                self.assertEqual(launch(q[0])["status"],"HOLD")
    def test_serial_stop(self):
        q,_=fixtures()
        with patch("directional_schedule.launch",return_value={"status":"HOLD"}) as fake:
            rows,_=schedule(q,False)
            self.assertEqual(len(rows),1)
            self.assertEqual(fake.call_count,1)
if __name__=="__main__":
    unittest.main()
