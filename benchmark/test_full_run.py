import unittest
from benchmark.full_run import audit, report
from benchmark.analyze_full import template_family, paired_details
from benchmark.run import dataset

class FullRunTests(unittest.TestCase):
    def test_full_design(self):
        d=audit(dataset()["cases"])
        self.assertEqual(d["pairs"],40)
        self.assertEqual(d["dialogues"],80)
        self.assertEqual(d["unique_customer_utterances"],105)
    def test_cluster(self):
        self.assertEqual(template_family("revenue-ar-en-capture"),template_family("revenue-pl-en-capture"))
        self.assertNotEqual(template_family("support-wrong-order-ar-en"),template_family("support-wrong-item-pl-en"))
    def test_no_false_pairs(self):
        r={"status":"ok","case_id":"x","variant":"english","target_score":1,"target_pass":True}
        self.assertEqual(paired_details([r])["complete_pairs"],0)
    def test_paired_transition(self):
        a={"status":"ok","case_id":"x","variant":"english","target_score":1,"target_pass":True}
        b=dict(a,variant="mixed",target_score=0,target_pass=False)
        d=paired_details([a,b])
        self.assertEqual(d["english_pass_mixed_fail"],1)
        self.assertEqual(d["template_macro_target_drop"],1)
