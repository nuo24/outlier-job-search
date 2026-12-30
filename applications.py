"""Local application tracking for a Codex-assisted workflow. No network writes."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

from limits import EASTERN, HARD_CAP, identity, normalized

PRIVATE = Path(__file__).resolve().parent / "private"
DIRECT = re.compile(r"/[a-zA-Z0-9_.-]+(?:%20[a-zA-Z0-9_.-]+)*/[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}(?:/application)?/?")


def job_key(url):
    p = urlsplit(url)
    if (p.scheme != "https" or p.netloc != "jobs.ashbyhq.com" or p.query
            or p.fragment or not DIRECT.fullmatch(p.path)
            or p.path.split("/")[1] in (".", "..")):
        raise ValueError("Use the exact direct Ashby job URL without tracking parameters")
    return hashlib.sha256(identity(url).encode()).hexdigest()[:16]


def database(root=PRIVATE):
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    db = sqlite3.connect(root / "applications.sqlite3", isolation_level="IMMEDIATE")
    db.execute("""CREATE TABLE IF NOT EXISTS attempts (
                id TEXT PRIMARY KEY, day TEXT, company TEXT, title TEXT,
                state TEXT, packet TEXT, resume BLOB, receipt TEXT)""")
    return db


def counts(db, day):
    return dict(db.execute("SELECT state, count(*) FROM attempts WHERE day=? GROUP BY state", (day,)))


def record(db, state, url, day, packet=None, pdf=None, note="", limit=1):
    key = job_key(url)
    with db:
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT state FROM attempts WHERE id=?", (key,)).fetchone()
        if state == "pending":
            if old or not 1 <= limit <= HARD_CAP:
                raise ValueError("Duplicate or invalid daily limit")
            if not pdf or not pdf.startswith(b"%PDF-") or not isinstance(packet, dict):
                raise ValueError("Need a PDF and a reviewed JSON packet")
            if packet.get("url") != url or packet.get("verified") is not True:
                raise ValueError("Verify the exact URL and complete live review")
            for name in ("company", "title", "posting", "evidence", "practice"):
                if not isinstance(packet.get(name), str) or not packet[name].strip():
                    raise ValueError("Missing field: " + name)
            if not isinstance(packet.get("answers"), dict) or not packet["answers"]:
                raise ValueError("Record exact non-secret answers")
            if packet.get("resume_sha256") != hashlib.sha256(pdf).hexdigest():
                raise ValueError("Check the final resume hash")
            pair = tuple(normalized(packet[f]) for f in ("company", "title"))
            if not all(pair) or db.execute(
                "SELECT id FROM attempts WHERE company=? AND title=? AND state!='blocked'", pair
            ).fetchone():
                raise ValueError("Missing or repeated employer and title")
            used = counts(db, day)
            if sum(used.get(s, 0) for s in ("confirmed", "pending", "unknown")) >= limit:
                raise ValueError("Daily capacity reached")
            db.execute("INSERT INTO attempts VALUES(?,?,?,?,?,?,?,?)",
                       (key, day, *pair, state, json.dumps(packet), pdf, ""))
        else:
            if state not in ("confirmed", "unknown", "blocked") or not note.strip():
                raise ValueError("Supply the receipt or the reason for the hold")
            if not old or old[0] not in ("pending", "unknown"):
                raise ValueError("No unresolved application")
            db.execute("UPDATE attempts SET state=?, receipt=? WHERE id=?", (state, note, key))
    return key


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["pending", "confirmed", "unknown", "blocked", "status", "export"])
    p.add_argument("url", nargs="?")
    p.add_argument("--packet", type=Path)
    p.add_argument("--resume", type=Path)
    p.add_argument("--note", default="")
    p.add_argument("--limit", type=int, default=1)
    a = p.parse_args()
    day = datetime.now(EASTERN).date().isoformat()
    with closing(database()) as db:
        if a.action == "status":
            print(day, counts(db, day))
            for item in db.execute("SELECT day, state, company, title FROM attempts ORDER BY rowid DESC"):
                print(*item)
            return
        if not a.url:
            p.error("Provide the job URL")
        if a.action == "export":
            key = job_key(a.url)
            row = db.execute("SELECT packet, resume, state, receipt FROM attempts WHERE id=?", (key,)).fetchone()
            if not row:
                p.error("No such application")
            out = PRIVATE / key
            out.mkdir(exist_ok=True)
            (out / "resume.pdf").write_bytes(row[1])
            (out / "record.json").write_text(json.dumps(dict(packet=json.loads(row[0]), state=row[2], note=row[3]), indent=2))
            print(out)
            return
        print(record(db, a.action, a.url, day, json.loads(a.packet.read_text()) if a.packet else None,
                     a.resume.read_bytes() if a.resume else None, a.note, a.limit))


if __name__ == "__main__":
    main()
