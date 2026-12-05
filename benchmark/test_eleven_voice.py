import tempfile
import unittest
from pathlib import Path
from benchmark.eleven_voice import caller_turns,spoken,agent_config,evaluate_submissions,synthesize,TOOL
from benchmark.run import dataset
from benchmark.actions.audio import wav

class ElevenTests(unittest.TestCase):
    def setUp(self):
        self.data=dataset(); self.c=next(c for c in self.data["cases"] if c["domain"]=="healthcare")
        self.spec=self.data["domains"][self.c["domain"]]
    def test_target_annotation_coverage(self):
        from benchmark.targets import TARGETS
        self.assertEqual(set(TARGETS),{c["id"] for c in self.data["cases"]})
        for c in self.data["cases"]:
            self.assertTrue(set(TARGETS[c["id"]]) <= c["expected"].keys())
    def test_spoken(self):
        self.assertEqual(spoken("Order B206, 150 licenses, $12,000."),"Order B two zero six, one hundred fifty licenses, twelve thousand dollars.")
    def test_pair_shared_turns(self):
        a,b=(caller_turns(self.c,v) for v in ("english","mixed"))
        self.assertEqual(a[0],b[0]); self.assertEqual(a[2],b[2]); self.assertNotEqual(a[1],b[1])
    def test_schema_no_gold(self):
        cfg=agent_config(self.c["domain"],self.spec,"tool","voice")
        self.assertNotIn(self.c["expected"]["caller"],str(cfg))
    def test_premature_submission(self):
        import json
        call={"turn":2,"tool_name":TOOL,"parameters":{"record_json":json.dumps(self.c["expected"])}}
        self.assertTrue(evaluate_submissions([call],self.c,self.spec)[1]["all_pass"])
        self.assertFalse(evaluate_submissions([dict(call,turn=0),call],self.c,self.spec)[1]["all_pass"])
    def test_cache(self):
        calls=[]
        def render(text,voice,model):
            calls.append(text); return wav(bytes([len(calls),0])*16000)
        with tempfile.TemporaryDirectory() as d:
            manifest=synthesize([self.c],Path(d),"voice","model",renderer=render)
            self.assertEqual(len(manifest),6); self.assertEqual(len(calls),4)
            self.assertEqual(manifest[0]["sha256"],manifest[3]["sha256"])
            self.assertEqual(manifest[2]["sha256"],manifest[5]["sha256"])
