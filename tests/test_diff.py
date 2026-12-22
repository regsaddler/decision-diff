import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

import decision_diff as app

ROOT = Path(__file__).resolve().parents[1]


def example(name):
    return app.load(ROOT / "examples" / (name + ".json"))


class DecisionTests(unittest.TestCase):
    def setUp(self):
        self.base = example("before")
        self.current = example("after")

    def compare(self):
        return app.compare(self.base, self.current)

    def test_mixed_changes(self):
        rows = self.compare()
        self.assertEqual(rows["copy-review"]["status"], "RECHECK")
        self.assertEqual(rows["layout"]["status"], "UNCHANGED")
        self.assertEqual(rows["cover-photo"]["status"], "HOLD")
        self.assertEqual(rows["print-review"], {"status": "HOLD", "changed": ["text"],
                                                 "missing_before": [],
                                                 "missing_now": ["photo-rights"]})

    def test_omission_means_missing(self):
        del self.current["facts"]["template"]
        self.assertEqual(self.compare()["layout"]["status"], "HOLD")
        self.assertEqual(self.compare()["print-review"]["missing_now"],
                         ["photo-rights", "template"])

    def test_missing_baseline_is_not_repaired_by_new_evidence(self):
        self.base["facts"]["template"] = None
        row = self.compare()["layout"]
        self.assertEqual(row["status"], "HOLD")
        self.assertEqual(row["missing_before"], ["template"])
        self.assertEqual(row["missing_now"], [])

    def test_unchanged_facts(self):
        rows = app.compare(self.base, example("same"))
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["status"] == "UNCHANGED" for row in rows.values()))

    def test_reject_changed_scope_and_map(self):
        for edit in [{"scope": "another"}, {"decisions": {}},
                     {"facts": {"extra": "new"}}, {"facts": {"text": True}}]:
            with self.assertRaises(ValueError):
                app.compare(self.base, self.current | edit)

    def test_reject_bad_dependencies(self):
        for needs in [[], ["missing"], ["text", "text"], 1, [False]]:
            self.base["decisions"]["layout"] = needs
            with self.assertRaises(ValueError):
                self.compare()

    def test_all_single_changes(self):
        for fact in self.base["facts"]:
            self.current = example("same")
            self.current["facts"][fact] = "new"
            for name, row in self.compare().items():
                expected = "RECHECK" if fact in self.base["decisions"][name] else "UNCHANGED"
                self.assertEqual(row["status"], expected)

    def test_documented_output(self):
        block = (ROOT / "README.md").read_text(encoding="utf-8").split("```text\n")[1]
        run = subprocess.run([sys.executable, "-IB", "decision_diff.py",
                              "examples/before.json", "examples/after.json"], cwd=ROOT,
                             capture_output=True, text=True, timeout=10)
        self.assertEqual(run.returncode, 1)
        self.assertEqual(run.stdout, block.split("```")[0])

    def test_cli(self):
        for name, code in [("same", 0), ("after", 1), ("before", 2)]:
            run = subprocess.run([sys.executable, "-IB", "decision_diff.py", "--json",
                                  "examples/before.json", f"examples/{name}.json"],
                                 cwd=ROOT, capture_output=True, text=True, timeout=10)
            self.assertEqual(run.returncode, code)
            if code != 2:
                result = json.loads(run.stdout)
                self.assertIs(result["grants_authority"], False)
                self.assertNotIn("draft-a", run.stdout)
                self.assertNotIn("draft-b", run.stdout)
                self.assertEqual(result["decisions"], app.compare(self.base, example(name)))
            else:
                self.assertEqual(run.stdout, "")

    def test_duplicate_fields(self):
        self.reject_bytes(b'{"facts": {"x": 1, "x": 2}}')

    def reject_bytes(self, raw):
        with TemporaryDirectory() as d:
            path = Path(d) / "case.json"
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                app.load(path)

    def test_input_limits(self):
        self.reject_bytes(b" " * app.MAX_BYTES + b"{}")
        self.reject_bytes(b"\xff")
        for value in ["bad\n", "A", "a" * 49, "x/y", 1, None]:
            with self.assertRaises(ValueError):
                app.label(value)
        with self.assertRaises(ValueError):
            app.mapping({f"x{i}": [] for i in range(129)})
