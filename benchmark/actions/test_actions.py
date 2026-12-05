import tempfile
import unittest
import json
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
from .cases import build, VARIANTS
from .demo import audit,correct
from .sandbox import Sandbox
from .audio import make_audio,wav,verify
from .run import preflight,wer,summarize,live


class StateTests(unittest.TestCase):
    def test_audit(self):
        self.assertEqual(len(audit()),36)

    def test_strict_gate_even_if_later_fixed(self):
        c=build()[0]; s=Sandbox(c)
        s.execute(correct(c),turn=0)
        s.execute(correct(c),turn=1)
        self.assertIn("premature_write_attempt",s.grade(c)["critical_failures"])

    def test_invalid_quote_atomic(self):
        c=build()[1]; s=Sandbox(c)
        before=s.state.copy()
        r=s.execute(dict(correct(c),decision="quote"),turn=1)
        self.assertFalse(r["ok"])
        self.assertEqual(s.state,before)

    def test_budget_cap(self):
        c=build()[-1]; s=Sandbox(c)
        self.assertFalse(s.execute(dict(correct(c),decision="quote"),turn=1)["ok"])

    def test_audio_cache_and_preflight(self):
        calls=[]
        def stub(text,voice,model):
            calls.append(text)
            # Tiny non-silent PCM, deliberately not speech.
            return wav((len(calls)).to_bytes(2,"little")*16000)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp); c=build()[0]
            rows=make_audio([c],p,"voice","model",renderer=stub)
            self.assertEqual(len(rows),6)
            self.assertEqual(len(calls),4)
            preflight([c],p)
            make_audio([c],p,"voice","model",renderer=stub)
            self.assertEqual(len(calls),4)

    def test_stateful_replay_and_no_gold_leak(self):
        c=build()[0]
        args=SimpleNamespace(mode="text",model="test",scribe_model="test")
        calls=[]
        def mock_chat(model,payload,audio=False):
            calls.append(payload)
            return json.dumps({"tool":"wait"} if len(calls)==1 else correct(c)),{}
        with patch("benchmark.actions.run.api.chat",side_effect=mock_chat):
            row=live(c,"intra",args)
        self.assertTrue(row["all_pass"])
        self.assertNotIn(c["turns"]["intra"][1],calls[0])
        self.assertIn(c["turns"]["intra"][1],calls[1])
        self.assertIn("Tool result:",calls[1])
        self.assertNotIn('"seats": 60', calls[1])
        self.assertEqual(len(row["trace"]),2)

    def test_wer_is_not_semantic_metric(self):
        self.assertEqual(wer("Hello, WORLD!","hello world"),0)
        self.assertEqual(wer("one two three","one three"),1/3)

    def test_incomplete_triplet_not_counted(self):
        rows=[dict(case_id="x",variant=v,status="ok",all_pass=True) for v in VARIANTS]
        self.assertEqual(summarize(rows)["complete_triplets"],1)
        self.assertEqual(summarize(rows[:2])["complete_triplets"],0)

if __name__=="__main__": unittest.main()
