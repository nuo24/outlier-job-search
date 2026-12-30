import hashlib
import tempfile
import unittest
from applications import database, record, counts, job_key
from pathlib import Path

URL = "https://jobs.ashbyhq.com/demo/00000000-0000-4000-8000-000000000001"
DAY = "2026-01-01"


class LocalApplications(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.db = database(Path(d.name))
        self.addCleanup(self.db.close)
        self.pdf = b"%PDF-fixture"
        self.p = dict(company="Sample", title="Growth Engineer", posting="Description",
                      practice="Test fixture", evidence="Demo", url=URL, verified=True,
                      answers={"example": "sample"}, resume_sha256=hashlib.sha256(self.pdf).hexdigest())

    def test_identity(self):
        self.assertEqual(job_key(URL), job_key(URL + "/application"))
        with self.assertRaises(ValueError):
            job_key(URL.replace("hq.com", "hq.com.example.org"))

    def test_record(self):
        record(self.db, "pending", URL, DAY, self.p, self.pdf)
        record(self.db, "unknown", URL, DAY, note="No receipt")
        url = URL[:-1] + "2"
        with self.assertRaises(ValueError):
            record(self.db, "pending", url, DAY, dict(self.p, company="Second", url=url), self.pdf)
        with self.assertRaises(ValueError):
            record(self.db, "pending", url, DAY, dict(self.p, url=url), self.pdf, limit=2)
        record(self.db, "confirmed", URL, DAY, note="Receipt")
        self.assertEqual(counts(self.db, DAY), {"confirmed": 1})
        with self.assertRaises(ValueError):
            record(self.db, "unknown", URL, DAY, note="Cannot undo")

    def test_verification(self):
        for update in ({"verified": False}, {"answers": {}}, {"resume_sha256": "wrong"}):
            with self.assertRaises(ValueError):
                record(self.db, "pending", URL, DAY, dict(self.p, **update), self.pdf)
        with self.assertRaises(ValueError):
            record(self.db, "confirmed", URL, DAY, note="No reservation")
