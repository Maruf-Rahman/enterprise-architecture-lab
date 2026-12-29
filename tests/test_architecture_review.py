import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from architecture_review import InputError, review, strict_json

ROOT = Path(__file__).resolve().parents[1]
GOOD = ROOT / "examples/hybrid-good.json"
BAD = ROOT / "examples/hybrid-review-needed.json"


class ReviewTests(unittest.TestCase):
    def config(self):
        return json.loads(GOOD.read_text())

    def test_pass_fixture(self):
        result = review(self.config())
        self.assertEqual(result["result"], "PASS")
        self.assertEqual(result["recovery_estimates_minutes"]["rto_estimate"], 95)
        self.assertEqual(result["recovery_estimates_minutes"]["rpo_estimate"], 13)
        self.assertEqual(len(result["findings"]), 16)

    def test_fail_fixture(self):
        result = review(json.loads(BAD.read_text()))
        failed = {x["control"] for x in result["findings"] if x["status"] == "FAIL"}
        self.assertTrue({"ID-01", "NET-02", "NET-03", "BKP-03", "DR-01", "DR-02"} <= failed)

    def test_strict_boolean(self):
        config = self.config()
        config["identity"]["privileged_mfa"] = "true"
        with self.assertRaises(InputError):
            review(config)

    def test_unknown_flow(self):
        config = self.config()
        config["network"]["allowed_flows"][0]["destination"] = "not-declared"
        with self.assertRaises(InputError):
            review(config)

    def test_duplicate_zone(self):
        config = self.config()
        config["network"]["zones"].append(copy.deepcopy(config["network"]["zones"][0]))
        with self.assertRaises(InputError):
            review(config)

    def test_invalid_numeric(self):
        for value in (float("nan"), float("inf"), -1, True, 10**500):
            config = self.config()
            config["recovery"]["decision_minutes"] = value
            with self.subTest(value=value), self.assertRaises(InputError):
                review(config)

    def test_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "duplicate.json"
            p.write_text('{"name":"a","name":"b"}')
            with self.assertRaises(InputError):
                strict_json(p)

    def test_bad_port(self):
        config = self.config()
        config["network"]["allowed_flows"][0]["port"] = 0
        with self.assertRaises(InputError):
            review(config)

    def test_cli_statuses(self):
        for filename, expected in ((GOOD, 0), (BAD, 1), (ROOT / "absent.json", 2)):
            proc = subprocess.run([sys.executable, str(ROOT/"architecture_review.py"),
                                   str(filename), "--format", "json"],
                                  text=True, capture_output=True)
            self.assertEqual(proc.returncode, expected, proc.stderr)
            if expected != 2:
                self.assertIn("findings", json.loads(proc.stdout))

if __name__ == "__main__":
    unittest.main()
