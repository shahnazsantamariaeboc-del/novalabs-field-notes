import json
from pathlib import Path
import unittest
from ladder import audit


class ScoreAudit(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path(__file__).with_name("20261218.json").read_bytes())["entries"]

    def test_snapshot(self):
        out = audit(self.data)
        self.assertEqual(out["rows"], 500)
        self.assertEqual(out["difference"][0], 424)
        self.assertEqual(len(out["reversed"]), 6)
        self.assertIn((143, 144), out["reversed"])
        self.assertEqual(len(out["new_ties"]), 26)

    def test_display_order_survives_file_shuffle(self):
        self.assertEqual(audit(self.data), audit(list(reversed(self.data))))

    def test_reject_invalid_fields_and_rank_gaps(self):
        for field, value in [("rating", True), ("score", 10.5), ("rd", -1),
                             ("rank", 1), ("rank", 3), ("score", 99999)]:
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                audit([self.data[0], {**self.data[1], field: value}])
        for short in ([], self.data[:1]):
            with self.assertRaises(ValueError):
                audit(short)


if __name__ == "__main__":
    unittest.main()
