import unittest
from engine import pay


class TestReportedBase(unittest.TestCase):
    def test_open_range(self):
        for text, expected in [
            (
                "US base salary only. The estimated base salary range for this role is $220,000+ and equity",
                ("Check fit", 220000, None),
            ),
            (
                "US base salary range for this role is $135,000+ plus equity",
                ("Confirm floor", 135000, None),
            ),
            (
                "US base salary range for this role is $180,000+ OTE and equity",
                ("Verify base", None, None),
            ),
            (
                "Canadian base salary range for this role is $200,000+ and equity",
                ("Verify base", None, None),
            ),
            ("US base pay: $175K+ and equity", ("Check fit", 175000, None)),
            (
                "US base pay: $175K+ and bonus points for SQL",
                ("Check extra", 175000, None),
            ),
            (
                "US base salary range for this role is $150,000 – $180,000 plus equity",
                ("Check fit", 150000, 180000),
            ),
        ]:
            with self.subTest(text=text):
                self.assertEqual(
                    pay(dict(body=text, pay="", low=None, high=None))[:3], expected
                )


if __name__ == "__main__":
    unittest.main()
