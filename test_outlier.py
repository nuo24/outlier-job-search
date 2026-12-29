import unittest
from unittest.mock import patch
from outlier import ROOT, shortlist, render, benchmark, DEMO_PEERS, json
from feeds import scan


class PipelineTests(unittest.TestCase):
    def test_walkthrough(self):
        rows = json.loads((ROOT / "demo.json").read_text())
        results = shortlist(rows, DEMO_PEERS)
        self.assertEqual(len(results), 5)
        self.assertEqual(results[0]["floor"], 175000)
        self.assertEqual(results[0]["tier"], 1)
        self.assertEqual(
            set(r["state"] for r in results),
            {
                "Verify base",
                "Check fit",
                "Confirm floor",
                "Outside US",
                "Check recording requirement",
            },
        )
        self.assertEqual(results[0]["sponsorship"], "A")
        self.assertEqual(
            next(j for j in results if j["company"] == "Signal Demo")["sponsorship"],
            "E",
        )

    def test_general_company_language_is_insufficient(self):
        from third_party.openrole.sponsorship import assess_sponsorship

        self.assertEqual(
            assess_sponsorship("We provide visa sponsorship.").tier.value, "D"
        )

    def test_report(self):
        rows = json.loads((ROOT / "demo.json").read_text())
        rows[0]["company"] = "<strong>example</strong>"
        html = render(shortlist(rows[:1], DEMO_PEERS), "demo", [])
        self.assertIn("&lt;strong&gt;example", html)
        self.assertNotIn(DEMO_PEERS[0], html)
        self.assertEqual(benchmark(["SQL SQL", "CRM"])["SQL"][1], 1)

    @patch("feeds.get_public")
    def test_adapters(self, get):
        for kind in ("g", "a", "l"):
            job = dict(
                title="GTM Engineer",
                location="NYC",
                jobUrl="https://example.org/1",
                descriptionPlain="US base salary",
            )
            if kind == "g":
                job.update(
                    absolute_url=job["jobUrl"],
                    location={"name": "NYC"},
                    content="US base salary",
                )
            if kind == "l":
                job.update(
                    text=job["title"],
                    hostedUrl=job["jobUrl"],
                    categories={"location": "NYC"},
                )
            get.return_value = [job] if kind == "l" else {"jobs": [job]}
            b = scan(dict(kind=kind, slug="example", company="Example", ai=False))
            self.assertEqual(b["state"], "ok", b)
            self.assertEqual(b["jobs"][0]["location"], "NYC")
