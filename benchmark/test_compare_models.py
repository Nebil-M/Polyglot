import unittest
from benchmark.compare_models import select,paired_comparison
from benchmark.run import dataset

class CompareTests(unittest.TestCase):
    def test_selection_balanced_stable(self):
        cases=dataset()["cases"]
        chosen=select(cases)
        self.assertEqual(len(chosen),12)
        self.assertEqual(len({(c["domain"],c["language_pair"]) for c in chosen}),12)
        self.assertEqual(chosen,select(list(reversed(cases))))
    def test_complete_pairs_and_discordance(self):
        def row(case,v,ok,status="ok"):
            return dict(case_id=case,variant=v,status=status,target_pass=ok,all_pass=ok)
        a=[row("a","english",True),row("a","mixed",False),row("b","english",True),row("b","mixed",True)]
        b=[row("a","english",False),row("a","mixed",True),row("b","english",True)]
        s=paired_comparison(a,b)
        self.assertEqual(s["case_ids"],["a"])
        self.assertEqual(s["discordant_calls"]["english"]["primary_only"],1)
        self.assertEqual(s["discordant_calls"]["mixed"]["comparison_only"],1)

if __name__=="__main__":unittest.main()
