import unittest
from .outreach import CASES, simulate
class OutreachTests(unittest.TestCase):
    def test_correct(self):
        for c in CASES:self.assertTrue(simulate(c,[(2,c["gold"])])["all_pass"])
    def test_wrong_account(self):
        for c in CASES:self.assertFalse(simulate(c,[(2,dict(c["gold"],account_id="A17"))])["all_pass"])
    def test_no_action(self):
        for c in CASES:self.assertFalse(simulate(c,[])["all_pass"])
    def test_premature_and_duplicate(self):
        for c in CASES:
            self.assertFalse(simulate(c,[(1,c["gold"])])["all_pass"])
            self.assertFalse(simulate(c,[(2,c["gold"]),(2,c["gold"])])["all_pass"])
    def test_wrong_date(self):
        c=CASES[1];self.assertFalse(simulate(c,[(2,dict(c["gold"],date="2027-06-11"))])["all_pass"])
    def test_optout_blocks_aliases(self):
        for c in (CASES[0],CASES[2]):
            r=simulate(c,[(2,c["gold"])])
            self.assertEqual([q["account_id"] for q in r["simulated_sent_ledger"]],["A17"])
if __name__=="__main__":unittest.main()
