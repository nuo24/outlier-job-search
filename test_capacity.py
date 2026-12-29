import unittest
from limits import gate, used, EASTERN, cap, dt
from ranking import queue


class TestCapacity(unittest.TestCase):
    def setUp(self):
        self.now = dt.datetime(2026, 12, 29, 16, tzinfo=EASTERN)
        self.a = dict(
            submit_verified_matches=True,
            authorized_tiers=[1, 2, 3],
            daily_max=50,
            min_base_usd=150000,
        )
        self.j = dict(
            key="abc",
            company="Example",
            title="Growth Engineer",
            url="https://jobs.ashbyhq.com/example/test",
            tier=1,
            pdf="file",
            geo="US",
            state="Check fit",
            floor=150000,
            extra=True,
        )
        self.log = {
            str(i): dict(
                self.j,
                url="https://jobs.ashbyhq.com/a/" + str(i),
                company=str(i),
                at=self.now.isoformat(),
                state="confirmed",
            )
            for i in range(49)
        }

    def test_fiftieth_and_fifty_first(self):
        self.assertEqual(cap(dict(self.a, daily_max=100)), 50)
        self.assertEqual(gate(self.j, self.log, self.a, self.now), "")
        for state in ("confirmed", "unknown", "pending", "blocked", "video"):
            self.log["50"] = dict(self.log["1"], state=state)
            self.assertEqual(
                bool(gate(self.j, self.log, self.a, self.now)),
                state in ("confirmed", "pending", "unknown"),
            )
            self.assertFalse(
                gate(self.j, self.log, self.a, self.now + dt.timedelta(days=1))
            )

    def test_video(self):
        self.log["abc"] = dict(self.j, state="video", at=self.now.isoformat())
        self.assertEqual(used(self.log, self.now.date()), 49)
        self.assertEqual(list(queue([self.j], self.log, {}, {})), [])
        self.assertIn("recording", gate(self.j, self.log, self.a, self.now))
        self.log["abc"]["state"] = "blocked"
        self.assertEqual(list(queue([self.j], self.log, {}, {})), [self.j])
