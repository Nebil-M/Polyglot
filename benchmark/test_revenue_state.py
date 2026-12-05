import unittest
from benchmark import voice_run as hr
from benchmark import revenue_state as rs

CASES = rs.revenue_cases(hr.task_dataset())


def calls(c, **edit):
    out = rs.gold_calls(c)
    out[0]["parameters"].update(edit)
    return out


class RevenueStateTests(unittest.TestCase):
    def test_six_cases_and_distractors(self):
        self.assertEqual(len(CASES), 6)
        names = {c["expected"]["company"]: rs.initial_state(c)["opportunities"]["OPP-102"]["company"] for c in CASES}
        self.assertEqual(names["Birchwood Health"], "Birchwood Dental")
        self.assertEqual(names["Harbor Logistics"], "Harbor Holdings")

    def test_gold_passes(self):
        for c in CASES:
            r = rs.simulate(c, rs.gold_calls(c))
            self.assertTrue(r["all_pass"], (c["id"], r["failures"]))
            self.assertEqual(r["final_state"], rs.gold_state(c))

    def test_wrong_account(self):
        for c in CASES:
            bad = [dict(x, parameters=dict(x["parameters"], opportunity_id="OPP-102")) for x in rs.gold_calls(c)]
            r = rs.simulate(c, bad)
            self.assertFalse(r["all_pass"]); self.assertTrue(r["checks"]["wrong_account_attempt"])
            self.assertFalse(r["checks"]["distractors_untouched"])

    def test_stale_field(self):
        for c in CASES:
            r = rs.simulate(c, calls(c, seats=c["expected"]["seats"]+1))
            self.assertFalse(r["all_pass"]); self.assertIn("field:seats", r["failures"])

    def test_premature(self):
        for c in CASES:
            r = rs.simulate(c, rs.gold_calls(c, turn=1))
            self.assertFalse(r["all_pass"]); self.assertTrue(r["checks"]["premature_action"])

    def test_missing_followup(self):
        for c in CASES:
            if c["expected"]["next_action"] == "prepare_quote": continue
            r = rs.simulate(c, rs.gold_calls(c)[:1])
            self.assertFalse(r["all_pass"]); self.assertIn("followup_state", r["failures"])

    def test_extra_quote(self):
        for c in CASES:
            extra = {"turn": 2, "tool_name": "create_quote",
                     "parameters": {"opportunity_id": "OPP-101", "product": "basic", "seats": 10}}
            r = rs.simulate(c, rs.gold_calls(c)+[extra])
            self.assertFalse(r["all_pass"]); self.assertIn("quote_state", r["failures"])

    def test_rejections_leave_state(self):
        c = CASES[0]
        box = rs.Sandbox(c)
        for name, args in [("create_quote", {"opportunity_id": "OPP-101", "product": None, "seats": 5}),
                           ("update_opportunity", {"opportunity_id": "OPP-999", "seats": 1, "product": None,
                                                   "budget_usd": None, "budget_status": "unknown"}),
                           ("create_followup", {"opportunity_id": "OPP-101", "reason": "lunch"}),
                           ("update_opportunity", {"opportunity_id": "OPP-101", "seats": 5})]:
            self.assertIn('"ok": false', box.respond(name, args, 2))
        self.assertEqual(box.state, rs.initial_state(c))
        self.assertTrue(box.grade(c)["checks"]["invalid_call"])


if __name__ == "__main__": unittest.main()
