import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from benchmark import build_dataset as builder, run
from benchmark.revenue import eval as provider

class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.data=run.dataset()

    def test_dataset_reproducible(self):
        self.assertEqual(self.data,builder.build())
        self.assertEqual(Counter(c["domain"] for c in self.data["cases"]),
                         {"revenue":16,"healthcare":8,"support":8,"workplace":8})
        self.assertEqual(len(set(c["id"] for c in self.data["cases"])),40)

    def test_schema_and_pair_invariants(self):
        for case in self.data["cases"]:
            spec=self.data["domains"][case["domain"]]
            self.assertEqual(set(case["expected"]),set(spec["fields"]))
            self.assertTrue(set(spec["critical"])<=set(spec["fields"]))
            self.assertEqual(case["review_status"],"draft")
            self.assertEqual(len(case["english"]),len(case["mixed"]))
            self.assertEqual([i for i,(a,b) in enumerate(zip(case["english"],case["mixed"])) if a!=b],[3])
            self.assertEqual(case["english"][3][0],case["mixed"][3][0])
            self.assertTrue(run.score(case["expected"],case["expected"],spec)["all_pass"])

    def test_critical_gate_each_domain(self):
        for domain,spec in self.data["domains"].items():
            case=next(c for c in self.data["cases"] if c["domain"]==domain)
            for critical_field in spec["critical"]:
                prediction=dict(case["expected"])
                del prediction[critical_field]
                result=run.score(prediction,case["expected"],spec)
                self.assertEqual(result["gated_score"],0)
                self.assertIn(critical_field,result["critical_failures"])

    def test_missing_vs_null_and_exact_numeric(self):
        case=next(c for c in self.data["cases"] if c["id"]=="revenue-missing-quantity-ar-en")
        spec=self.data["domains"]["revenue"]
        self.assertEqual(run.score(case["expected"],case["expected"],spec)["checks"]["seats"],"correct")
        for value in [True, "40000", 40000.0]:
            result=run.score(dict(case["expected"],budget_usd=value),case["expected"],spec)
            self.assertEqual(result["gated_score"],0)

    def test_extra_output(self):
        c=self.data["cases"][0]
        result=run.score(dict(c["expected"],fabricated="confirmed"),c["expected"],self.data["domains"]["revenue"])
        self.assertFalse(result["all_pass"])
        self.assertEqual(result["unexpected_fields"],["fabricated"])

    def test_reporting_grouping_and_coverage(self):
        rows=[]
        for c in self.data["cases"]:
            spec=self.data["domains"][c["domain"]]
            for v in run.VARIANTS:
                rows.append(dict(case_id=c["id"],domain=c["domain"],language_pair=c["language_pair"],
                      phenomenon=c["phenomenon"],variant=v,status="ok",trial=1,
                      **run.score(c["expected"] if v=="english" else {},c["expected"],spec)))
        out=run.summarize(rows)
        self.assertEqual(out["overall"]["complete_pairs"],40)
        self.assertEqual(out["by_domain"]["revenue"]["complete_pairs"],16)
        self.assertEqual(out["overall"]["paired_gated_drop"],1)
        self.assertEqual(out["overall"]["mixed_only_failures"],40)
        rows[1]["status"]="technical_failure"
        self.assertEqual(run.summarize(rows)["overall"]["complete_pairs"],39)

    def test_mocked_all_modes_and_domains(self):
        for domain,spec in self.data["domains"].items():
            c=next(c for c in self.data["cases"] if c["domain"]==domain)
            for mode in ("native","cascade","text"):
                with self.subTest(domain=domain,mode=mode), tempfile.TemporaryDirectory() as tmp:
                    root=Path(tmp)
                    (root/c["id"]).mkdir()
                    (root/c["id"]/"mixed.wav").write_bytes(b"RIFF0000WAVE"+b"0"*50)
                    args=SimpleNamespace(mode=mode,model="mock",audio_dir=root,scribe_model="mock-scribe",voice_id="mock-voice")
                    with patch.object(provider,"chat",return_value=(json.dumps(c["expected"]),{})) as chat, \
                        patch.object(provider,"scribe",return_value="mock spoken content") as scribe, \
                        patch.object(provider,"speak",return_value=b"mock"):
                        row=run.one(c,"mixed",spec,args,root)
                    self.assertTrue(row["all_pass"])
                    self.assertTrue((root/"handoff.mp3").exists())
                    self.assertNotIn(str(c["expected"]),str(chat.call_args))
                    if mode=="native":
                        self.assertEqual(chat.call_args.args[1][1]["type"],"input_audio")
                    elif mode=="cascade":
                        self.assertIn("mock spoken content",chat.call_args.args[1])
                        scribe.assert_called_once()
                    else:
                        self.assertIn(c["mixed"][3][1],chat.call_args.args[1])

    def test_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            run.export_scripts(self.data["cases"],root)
            self.assertEqual(len(list(root.glob("*/*.txt"))),80)
            case=self.data["cases"][0]
            self.assertIn(case["mixed"][3][1],(root/case["id"]/"mixed.txt").read_text())

if __name__=="__main__":
    unittest.main()
