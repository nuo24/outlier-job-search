import unittest
from limits import *


class TestLimits(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 12, 29, 18, tzinfo=EASTERN)
        self.j = dict(
            tier=2,
            company="Sample",
            title="Growth Engineer",
            url="https://jobs.ashbyhq.com/acme/test",
            pdf="x",
            geo="US",
            state="Check fit",
            floor=150000,
            extra=True,
        )
        self.a = dict(
            submit_verified_matches=True,
            authorized_tiers=[1, 2, 3],
            daily_max=10,
            min_base_usd=150000,
        )
        self.log = {
            n: dict(
                company=str(n),
                title="Growth Engineer",
                url="https://jobs.ashbyhq.com/co/" + str(n),
                at=self.now.isoformat(),
                state="confirmed",
            )
            for n in range(9)
        }

    def test_ceiling(self):
        self.assertFalse(gate(self.j, self.log, self.a, self.now))
        for state in ["pending", "confirmed", "unknown", "blocked"]:
            self.log[9] = dict(self.log[1], state=state)
            self.assertEqual(
                bool(gate(self.j, self.log, self.a, self.now)), state != "blocked"
            )

    def test_resets_eastern(self):
        self.log[9] = dict(self.log[0], at="2026-12-30T04:59:00+00:00")
        self.assertTrue(gate(self.j, self.log, self.a, self.now))
        self.assertFalse(
            gate(self.j, self.log, self.a, self.now + dt.timedelta(days=1))
        )

    def test_duplicate(self):
        self.log[1]["url"] = self.j["url"] + "/application?utm_medium=another"
        self.assertTrue(duplicate(self.j, self.log))
        self.assertEqual(
            identity("https://job-boards.greenhouse.io/a/jobs/12121"),
            identity("https://example.com/jobs?gh_jid=12121"),
        )

    def test_scope(self):
        for k, v in [
            ("floor", 149999),
            ("geo", "Verify US"),
            ("state", "Adjacent"),
            ("tier", 4),
            ("extra", False),
            ("pdf", None),
        ]:
            self.assertTrue(gate(dict(self.j, **{k: v}), self.log, self.a, self.now))


if __name__ == "__main__":
    unittest.main()
