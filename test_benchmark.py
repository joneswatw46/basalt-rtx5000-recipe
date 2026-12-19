import json
import tempfile
import unittest
from pathlib import Path
from benchmark import CASES, replay


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name, count in CASES.items():
            rows = []
            for i in range(count):
                n = ([1024] * 4 + [256, 128])[i] if name == "mixed" else 256
                start = i * .1 if name == "mixed" else 0
                rows.append(dict(index=i, role="normal", start=start, end=start+2,
                                 events=[.1, .2, .4], done=True, error=None, finish="length",
                                 limit=n, usage=dict(completion_tokens=n, prompt_tokens=20,
                                 prompt_tokens_details=dict(cached_tokens=0))))
            sample = dict(running=min(count, 6), queued=max(count-6, 0), preemptions=0)
            (self.root / (name + ".batch")).write_text(json.dumps(dict(rows=rows, samples=[[0, sample]])))

    def test_tokens_are_not_events(self):
        lanes = []
        rows = replay(self.root, lanes)
        self.assertEqual(len(lanes), 28)
        self.assertEqual(rows[4]["running"], 6)
        self.assertEqual(rows[4]["requests"], 9)
        self.assertEqual(rows[4]["events"], 27)
        self.assertEqual(rows[4]["output"], 2304)
        self.assertAlmostEqual(rows[4]["p99"], 200)

    def test_reject_truncated_stream(self):
        p = self.root / "n1.batch"
        d = json.loads(p.read_text())
        d["rows"][0]["done"] = False
        p.write_text(json.dumps(d))
        with self.assertRaises(ValueError):
            replay(self.root)

    def test_reject_missing_overlap(self):
        p = self.root / "mixed.batch"
        d = json.loads(p.read_text())
        d["rows"][4]["start"] = 0
        p.write_text(json.dumps(d))
        with self.assertRaises(ValueError):
            replay(self.root)
