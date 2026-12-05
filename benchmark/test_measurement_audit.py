import unittest
from benchmark.measurement_audit import audit
from benchmark.run import dataset
from benchmark.targets import TARGETS
class MeasureAuditTests(unittest.TestCase):
    def test_identity_rule_applies_to_both_conditions(self):
        case=next(c for c in dataset()["cases"] if c["id"]=="workplace-reassign-ar-en")
        rows=[dict(case_id=case["id"],variant=v,status="ok",checks={"owner":"correct" if v=="mixed" else "wrong"},
                   target_score=1 if v=="mixed" else 0,critical_failures=[],action_correct=True,prediction=case["expected"])
              for v in ("english","mixed")]
        result=audit(rows)
        self.assertEqual(result["strict_targets"]["means"], {"english":0,"mixed":1})
        self.assertEqual(result["without_positive_person_names"]["n"],0)
        self.assertEqual(result["without_positive_person_names"]["excluded_pairs"],[case["id"]])
    def test_no_submission_cannot_be_rescued(self):
        case=next(c for c in dataset()["cases"] if c["id"]=="revenue-ar-en-correction")
        rows=[dict(case_id=case["id"],variant=v,status="ok",checks={"seats":"correct"},target_score=0,
                   critical_failures=["submission_protocol"],action_correct=False,prediction={}) for v in ("english","mixed")]
        self.assertEqual(audit(rows)["strict_targets"]["means"],{"english":0,"mixed":0})
if __name__=="__main__": unittest.main()
