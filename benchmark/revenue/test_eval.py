import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from benchmark.revenue import eval as runner
from benchmark.revenue.make_cases import build

class EvaluationTests(unittest.TestCase):
    def test_dataset_integrity(self):
        cases = runner.cases()
        self.assertEqual(cases, build())
        self.assertEqual(len(cases), 12)
        self.assertEqual(len({c["id"] for c in cases}), 12)
        for case in cases:
            self.assertEqual(set(case["expected"]), set(runner.FIELDS))
            self.assertEqual([i for i, (a,b) in enumerate(zip(case["english"], case["mixed"])) if a != b], [3])
            self.assertEqual(case["review_status"], "draft")
            self.assertTrue(runner.score(case["expected"], case["expected"])["all_pass"])

    def test_critical_failure(self):
        case = runner.cases()[1]
        bad = dict(case["expected"], seats=200)
        result = runner.score(bad, case["expected"])
        self.assertEqual(result["raw_score"], 5/6)
        self.assertEqual(result["gated_score"], 0)
        self.assertEqual(result["critical_failures"], ["seats"])

    def test_pending_not_approved(self):
        case = runner.cases()[2]
        result = runner.score(dict(case["expected"], budget_status="approved"), case["expected"])
        self.assertEqual(result["gated_score"], 0)

    def test_null_not_missing(self):
        case = runner.cases()[3]
        bad = dict(case["expected"])
        del bad["product"]
        self.assertEqual(runner.score(bad, case["expected"])["checks"]["product"], "missing")
        self.assertEqual(runner.score(case["expected"], case["expected"])["checks"]["product"], "correct")

    def test_strict_numbers(self):
        case = runner.cases()[0]
        for wrong in ["120", True, 120.0]:
            self.assertEqual(runner.score(dict(case["expected"], seats=wrong), case["expected"])["gated_score"], 0)

    def test_json_parse(self):
        self.assertEqual(runner.parse('```json\n{"company":"Acme Labs"}\n```'), {"company":"Acme Labs"})
        for invalid in ["[]", "not JSON"]:
            with self.assertRaises(ValueError):
                runner.parse(invalid)

    def test_pair_aggregation(self):
        c = runner.cases()[0]
        good = runner.score(c["expected"], c["expected"])
        bad = runner.score({}, c["expected"])
        rows = [
            dict(case_id=c["id"], variant="english", status="ok", **good),
            dict(case_id=c["id"], variant="mixed", status="malformed_output", **bad),
            dict(case_id="other", variant="english", status="ok", **good),
            dict(case_id="other", variant="mixed", status="technical_failure"),
        ]
        result = runner.aggregate(rows)
        self.assertEqual(result["complete_pairs"], 1)
        self.assertEqual(result["technical_failures"], 1)
        self.assertEqual(result["paired_gated_drop"], 1.0)
        self.assertEqual(result["mixed_only_failures"], 1)

    def test_mocked_cascade_end_to_end(self):
        c = runner.cases()[0]
        data = b"RIFF" + b"0000WAVE" + b"0"*50
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / c["id"]
            folder.mkdir()
            (folder / "mixed.wav").write_bytes(data)
            output = root / "output"
            output.mkdir()
            args = SimpleNamespace(mode="cascade", model="mock", audio_dir=root,
                scribe_model="mock-scribe", voice_id="mock")
            with patch.object(runner, "scribe", return_value="actual transcript") as asr, \
                 patch.object(runner, "chat", return_value=(json.dumps(c["expected"]), {})) as chat, \
                 patch.object(runner, "speak", return_value=b"mock audio"):
                result = runner.assess(c, "mixed", args, output)
                self.assertTrue(result["all_pass"])
                self.assertEqual(result["status"], "ok")
                self.assertIn("actual transcript", chat.call_args.args[1])
                self.assertNotIn(str(c["expected"]), chat.call_args.args[1])
                asr.assert_called_once()
                self.assertTrue((output / "handoff.mp3").exists())

    def test_mocked_native_end_to_end(self):
        c = runner.cases()[1]
        data = b"RIFF" + b"0000WAVE" + b"0"*50
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / c["id"]
            folder.mkdir()
            (folder / "english.wav").write_bytes(data)
            output = root / "output"
            output.mkdir()
            args = SimpleNamespace(mode="native", model="mock", audio_dir=root, voice_id=None)
            with patch.object(runner, "chat", return_value=(json.dumps(c["expected"]), {})) as chat:
                result = runner.assess(c, "english", args, output)
                self.assertTrue(result["all_pass"])
                content = chat.call_args.args[1]
                self.assertEqual(content[1]["type"], "input_audio")
                self.assertTrue(chat.call_args.kwargs["audio"])
                self.assertNotIn("Cedar Systems", content[0]["text"])

if __name__ == "__main__":
    unittest.main()
