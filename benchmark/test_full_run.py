import unittest
from benchmark.full_run import audit, report
from benchmark.run import dataset

class FullRunTests(unittest.TestCase):
    def test_full_design(self):
        d=audit(dataset()["cases"])
        self.assertEqual(d["pairs"],40)
        self.assertEqual(d["dialogues"],80)
        self.assertEqual(d["unique_customer_utterances"],105)
