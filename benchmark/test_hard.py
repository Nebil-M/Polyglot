import json
import tempfile
import unittest
from pathlib import Path

from benchmark import hard_run as hr
from benchmark import hard_report as rep
from benchmark import eleven_voice as ev
from benchmark.run import dataset, score

FIXTURE = {
    "version": "polyglot-hard-v2",
    "variants": ["english", "mixed", "intra", "native"],
    "finish": "That's all. Please submit the handoff now.",
    "cases": [{
        "id": "hard-revenue-ar-en-x", "domain": "revenue", "language_pair": "ar-en",
        "voice": "ar-gulf", "dialect": "gulf",
        "phenomena": ["multi_revision"],
        "setup": "We're Acme Labs. We need one hundred seats.",
        "switch": {"english": "Actually, make that ninety seats.",
                   "mixed": "في الحقيقة خليها تسعين مقعد.",
                   "intra": "Actually, خليها ninety seats."},
        "native": {"setup": "معكم سارة من شركة أكمي، محتاجين مية مقعد.",
                   "switch": "في الحقيقة خليها تسعين مقعد.",
                   "finish": "هذا كل شيء، فضلاً سلّم التسليم الآن."},
        "expected": {"company": "Acme Labs", "seats": 90, "budget_usd": 18000,
                     "budget_status": "approved", "product": "basic",
                     "next_action": "prepare_quote"},
        "targets": ["seats"], "rationale": "revision"}]}


class HardTests(unittest.TestCase):
    def test_caller_turns_and_audit(self):
        c = FIXTURE["cases"][0]
        turns = {v: hr.caller_turns(FIXTURE, c, v) for v in hr.VARIANTS}
        self.assertEqual(turns["english"][0], turns["mixed"][0])
        self.assertEqual(turns["english"][2], turns["intra"][2])
        self.assertEqual(turns["native"][1], turns["mixed"][1])
        self.assertNotEqual(turns["native"][0], turns["english"][0])
        self.assertEqual(len({t[1] for t in turns.values()}), 3)
        a = hr.audit(FIXTURE)
        self.assertEqual(a["cases"], 1)
        self.assertEqual(a["unique_caller_utterances"], 7)
        bad = json.loads(json.dumps(FIXTURE))
        bad["cases"][0]["switch"]["intra"] = bad["cases"][0]["switch"]["english"]
        self.assertRaises(AssertionError, hr.audit, bad)
        bad = json.loads(json.dumps(FIXTURE))
        bad["cases"][0]["native"]["setup"] = bad["cases"][0]["setup"]
        self.assertRaises(AssertionError, hr.audit, bad)

    def test_normalize(self):
        spec = {"role": "an intake clerk", "critical": [], "policy": "Use only the call.",
                "fields": {"phone": "digits", "acct": "alnum", "when": "date", "name": "string"},
                "normalize": {"phone": "digits", "acct": "alnum", "when": "date"}}
        case = {"id": "v3-x", "targets": ["phone"],
                "expected": {"phone": "+1 (555) 010-2299", "acct": "ab-12 34",
                             "when": "2026-12-06", "name": "Sara"}}
        pred = {"phone": "15550102299", "acct": "AB1234", "when": "2026-12-06", "name": "sara"}
        calls = [{"turn": 2, "tool_name": ev.TOOL,
                  "parameters": {"record_json": json.dumps(pred)}}]
        out, result = hr.evaluate_submissions(calls, case, spec)
        self.assertEqual(result["checks"]["phone"], "correct")
        self.assertEqual(result["checks"]["acct"], "correct")
        self.assertEqual(result["checks"]["when"], "correct")
        self.assertEqual(result["checks"]["name"], "correct")
        self.assertTrue(result["all_pass"])
        self.assertEqual(out["phone"], "15550102299")  # raw prediction preserved
        bad = [dict(calls[0], parameters={"record_json": json.dumps(
            dict(pred, phone="15550102298"))})]
        self.assertEqual(hr.evaluate_submissions(bad, case, spec)[1]["checks"]["phone"], "wrong")
        self.assertEqual(hr.normalize_value("date", "on 2026-12-06 please"), "12-06")
        self.assertIsNone(hr.normalize_value("digits", None))

    def test_domains_override(self):
        v3 = dict(FIXTURE, domains={"revenue": {"role": "x", "fields": {}, "critical": [],
                                                "policy": "", "normalize": {"seats": "digits"}}})
        specs = hr.domain_specs(v3, dataset()["domains"], FIXTURE["cases"])
        self.assertEqual(specs["revenue"]["normalize"], {"seats": "digits"})
        specs = hr.domain_specs(FIXTURE, dataset()["domains"], FIXTURE["cases"])
        self.assertEqual(specs["revenue"], dataset()["domains"]["revenue"])

    def test_targets_override(self):
        data = dataset()
        spec = data["domains"]["revenue"]
        case = {"id": "not-in-targets", "expected": dict(FIXTURE["cases"][0]["expected"]),
                "targets": ["seats"]}
        call = {"turn": 2, "tool_name": ev.TOOL,
                "parameters": {"record_json": json.dumps(case["expected"])}}
        _, result = ev.evaluate_submissions([call], case, spec, targets=case["targets"])
        self.assertEqual(result["target_fields"], ["seats"])
        self.assertTrue(result["target_pass"])
        self.assertRaises(KeyError, ev.evaluate_submissions, [call], case, spec)

    def test_mcnemar(self):
        self.assertEqual(rep.mcnemar_p(0, 0), 1.0)
        self.assertEqual(rep.mcnemar_p(1, 0), 1.0)
        self.assertAlmostEqual(rep.mcnemar_p(9, 1), 22/1024)
        self.assertAlmostEqual(rep.mcnemar_p(5, 0), 2/32)

    def test_report_synthetic(self):
        spec = dataset()["domains"]["revenue"]
        case = FIXTURE["cases"][0]
        def score_row(variant, pred):
            row = {"case_id": case["id"], "variant": variant, "domain": "revenue",
                   "language_pair": "ar-en", "dialect": "gulf", "phenomena": case["phenomena"],
                   "status": "ok", "prediction": pred, "expected": case["expected"],
                   "user_transcripts": {"1": hr.caller_turns(FIXTURE, case, variant)[1]},
                   "agent_text": {},
                   "technical_attempts": [], **score(pred, case["expected"], spec)}
            row.update({"target_fields": ["seats"],
                        "target_pass": row["checks"]["seats"] == "correct",
                        "action_correct": row["checks"]["next_action"] == "correct"})
            return row
        with tempfile.TemporaryDirectory() as d:
            runs = Path(d)
            right, wrong = dict(case["expected"]), dict(case["expected"], seats=91)
            for sys_name, preds in (("sys-a", (right, wrong, right, right)), ("sys-b", (right,)*4)):
                for v, pred in zip(hr.VARIANTS, preds):
                    folder = runs/sys_name/"calls"/case["id"]/v
                    folder.mkdir(parents=True)
                    (folder/"score.json").write_text(json.dumps(score_row(v, pred)))
            rows = rep.collect(runs)
            self.assertEqual(len(rows), 8)
            trips = rep.triplets(rows)
            self.assertEqual(len(trips), 2)
            d = rep.discordance({k: t for k, t in trips.items() if k[0] == "sys-a"},
                                "english", "mixed")
            self.assertEqual((d["ref_pass_other_fail"], d["other_pass_ref_fail"]), (1, 0))
            d = rep.discordance({k: t for k, t in trips.items() if k[0] == "sys-a"},
                                "native", "mixed")
            self.assertEqual((d["ref_pass_other_fail"], d["other_pass_ref_fail"]), (1, 0))
            report = rep.build(rows)
            self.assertIn("english→mixed", report)
            self.assertIn("| seats | 90 | 91 |", report)
            self.assertIn("sys-b", report)
            main_out = runs/"out"; main_out.mkdir()
            import benchmark.hard_report as module
            for r in rows: self.assertIn("switch_transcript", rep.curated(r))

    def test_name_normalization_and_accept(self):
        base = {"status": "ok", "critical_failures": [], "unexpected_fields": [],
                "expected": {"company": "Northwind Robotics", "seats": 90},
                "prediction": {"company": "North Wind Robotics", "seats": 90},
                "checks": {"company": "wrong", "seats": "correct"}}
        self.assertTrue(rep.all_pass_normalized(base))
        self.assertTrue(rep.all_pass_normalized(dict(base, prediction={"company": "northwind-robotics!", "seats": 90})))
        self.assertFalse(rep.all_pass_normalized(dict(base, prediction={"company": "Harper Robotics", "seats": 90})))
        mark = {"expected": {"caller": "Mark Evans"}, "prediction": {"caller": "Marc Evans"},
                "checks": {"caller": "wrong"}, "status": "ok", "critical_failures": [], "unexpected_fields": []}
        self.assertFalse(rep.all_pass_normalized(mark))
        self.assertTrue(rep.all_pass_normalized(mark, {"caller": ["Marc Evans"]}))
        self.assertFalse(rep.all_pass_normalized(dict(base, checks={"company": "wrong", "seats": "wrong"})))
        self.assertFalse(rep.all_pass_normalized(dict(base, critical_failures=["submission_protocol"])))

    def test_date_rule_is_year_insensitive(self):
        self.assertEqual(hr.normalize_value("date", "2027-04-27"), "04-27")
        self.assertEqual(hr.normalize_value("date", "2026-04-27"), hr.normalize_value("date", "2027-04-27"))
        self.assertEqual(hr.normalize_value("date", "on 2025-12-03 please"), "12-03")
        self.assertNotEqual(hr.normalize_value("date", "2027-04-27"), hr.normalize_value("date", "2027-04-24"))
        self.assertEqual(hr.normalize_value("date", "04-27"), "04-27")

    def test_wilson(self):
        from benchmark import leaderboard as lb
        lo, hi = lb.wilson(8, 10)
        self.assertAlmostEqual(lo, 0.4902, 3); self.assertAlmostEqual(hi, 0.9433, 3)
        self.assertIsNone(lb.wilson(0, 0))
        self.assertEqual(lb.wilson(0, 5)[0], 0.0)

    def test_trials_and_reliability(self):
        case = FIXTURE["cases"][0]
        def row(variant, ok):
            return {"case_id": case["id"], "variant": variant, "status": "ok", "domain": "revenue",
                    "language_pair": "ar-en", "dialect": "gulf", "phenomena": case["phenomena"],
                    "target_pass": ok, "action_correct": ok, "all_pass": ok, "raw_score": float(ok)}
        with tempfile.TemporaryDirectory() as d:
            runs = Path(d)
            for trial, ok in ((1, True), (2, False)):
                base = runs/"sys-a"/("calls" if trial == 1 else f"trial-{trial}/calls")
                for v in hr.VARIANTS:
                    folder = base/case["id"]/v; folder.mkdir(parents=True)
                    (folder/"score.json").write_text(json.dumps(row(v, ok)))
            rows = rep.collect(runs)
            self.assertEqual(sorted({r["trial"] for r in rows}), [1, 2])
            report = rep.build(rows)
            self.assertIn("| sys-a | voice | english | 2 | 1 | 0.500 | 0.000 |", report)
            self.assertIn("| sys-a | voice | english | 1 | 1.000 | 0.000 | 0 | 1.000 | 1.000 | 1.000 |", report)


@unittest.skipUnless((hr.HARD/"cases.json").exists(), "benchmark/hard/cases.json not authored yet")
class HardDatasetTests(unittest.TestCase):
    def test_dataset_invariants(self):
        data = hr.hard_dataset()
        self.assertEqual(data["version"], "polyglot-hard-v2")
        self.assertEqual(list(data["variants"]), list(hr.VARIANTS))
        specs = dataset()["domains"]
        for c in data["cases"]:
            self.assertIn(c["domain"], specs)
            self.assertEqual(set(c["expected"]), set(specs[c["domain"]]["fields"]))
            self.assertTrue(set(c["targets"]) <= set(c["expected"]))
        a = hr.audit(data)
        self.assertEqual(a["dialogues"], len(hr.VARIANTS)*len(data["cases"]))


if __name__ == "__main__":
    unittest.main()
