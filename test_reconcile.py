import itertools
import json
from pathlib import Path
import random
import unittest

from reconcile import reconcile


class Cases(unittest.TestCase):
    def setUp(self):
        self.b = json.loads((Path(__file__).parent / "examples/short.json").read_text())
        self.e = self.b["events"]

    def test_split_credit_and_partial_refunds(self):
        result = reconcile(self.b)
        self.assertEqual(result, dict(batch="demo-42", currency="USD", replays=1, status="SHORT",
                         expected=1520, observed=1500, gap=-20, closing_reserve=100,
                         totals=dict(capture=2050, fee=80, hold=100, refund=350, release=0)))

    def test_reorder_and_replay(self):
        rng = random.Random(42)
        expected = reconcile(self.b)
        self.e.extend(self.e[:])
        for _ in range(40):
            rng.shuffle(self.e)
            self.assertEqual(reconcile(self.b), dict(expected, replays=10))

    def test_partial_credit_reversal(self):
        self.e[3]["amount"] = 1101
        with self.assertRaisesRegex(ValueError, "OVER_REFUND"):
            reconcile(self.b)

    def test_link_required(self):
        self.e[4]["order"] = "unknown"
        with self.assertRaisesRegex(ValueError, "MISSING_CAPTURE"):
            reconcile(self.b)

    def test_id_collision(self):
        self.e[1]["amount"] = 100
        with self.assertRaisesRegex(ValueError, "ID_CONFLICT"):
            reconcile(self.b)

    def test_no_credit_vs_zero(self):
        del self.e[-2:]
        self.assertEqual(reconcile(self.b)["status"], "NO_BANK_EVIDENCE")
        self.assertIsNone(reconcile(self.b)["gap"])
        self.e.append(dict(id="z", type="bank", amount=0))
        self.assertEqual(reconcile(self.b)["gap"], -1520)

    def test_balanced_and_surplus(self):
        for extra, state in [(20, "MATCH"), (21, "SURPLUS")]:
            self.e[-1]["amount"] = 500 + extra
            self.assertEqual(reconcile(self.b)["status"], state)

    def test_release(self):
        self.e.append(dict(id="r", type="release", amount=250))
        with self.assertRaisesRegex(ValueError, "RESERVE_UNDERFLOW"):
            reconcile(self.b)
        self.b["opening_reserve"] = 300
        result = reconcile(self.b)
        self.assertEqual((result["closing_reserve"], result["expected"]), (150, 1770))

    def test_malformed_amounts(self):
        for amount in (True, None, -1, 2.5, "20"):
            self.e[-1]["amount"] = amount
            with self.assertRaisesRegex(ValueError, "AMOUNT"):
                reconcile(self.b)

    def test_no_silent_coercion(self):
        for edits in (dict(currency="EUR"), dict(type="pending"), dict(order="")):
            with self.assertRaises(ValueError):
                reconcile(dict(self.b, events=[dict(self.e[0], **edits)]))
        with self.assertRaisesRegex(ValueError, "DEBIT_OUT_OF_SCOPE"):
            reconcile(dict(self.b, events=[dict(id="fee", type="fee", amount=1)]))

    def test_equal_distinct_captures(self):
        events = [dict(self.e[0], id=key) for key in ("one", "two")]
        self.assertEqual(reconcile(dict(self.b, events=events))["expected"], 2500)

    def test_refund_boundary(self):
        for x, y in itertools.product([1, 2, 3], repeat=2):
            b = dict(self.b, events=[dict(self.e[0], amount=4), dict(self.e[3], amount=x),
                                     dict(self.e[4], amount=y)])
            if x + y > 4:
                with self.assertRaisesRegex(ValueError, "OVER_REFUND"):
                    reconcile(b)
            else:
                self.assertEqual(reconcile(b)["expected"], 4-x-y)


if __name__ == "__main__":
    unittest.main()
