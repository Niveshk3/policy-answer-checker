import json
import unittest
from pathlib import Path

from checker import check_answer


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


class PolicyCheckerTests(unittest.TestCase):
    def test_three_written_examples(self):
        """The supported, unsupported, and mixed examples keep their expected verdicts."""
        cases = json.loads((EXAMPLES / "cases.json").read_text(encoding="utf-8"))
        for case in cases:
            with self.subTest(case=case["name"]):
                reference = (EXAMPLES / case["reference"]).read_text(encoding="utf-8")
                answer = (EXAMPLES / case["answer"]).read_text(encoding="utf-8")
                actual = [item.verdict for item in check_answer(reference, answer)]
                self.assertEqual(actual, case["expected_verdicts"])

    def test_conflicting_policy_number_is_called_out(self):
        reference = "Refunds are available within 30 days of purchase."
        answer = "Refunds are available within 60 days of purchase."

        result = check_answer(reference, answer)

        self.assertEqual(result[0].verdict, "contradicted")
        self.assertIn("30 days", result[0].evidence)


if __name__ == "__main__":
    unittest.main()
