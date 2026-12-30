"""OUTLIER | explainable job triage. The default run stays entirely offline."""

import argparse
from collections import Counter
from html import escape
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit
from engine import evaluate, answers
from feeds import scan
from limits import identity
from ranking import normalize_title, priority, tiers

ROOT = Path(__file__).resolve().parent
THEMES = {
    "Automation": r"automat|workflows?",
    "SQL": r"\bSQL\b",
    "Python": r"\bPython\b",
    "CRM": r"\b(CRM|salesforce|hubspot)\b",
    "Routing": r"routing|enrichment",
    "Funnel": r"acquisition|activation|conversion|funnel",
    "APIs": r"\bAPIs?\b|webhooks",
}
DEMO_PEERS = [
    "Built CRM automation and API integrations",
    "Used SQL to measure activation",
    "Python workflows and CRM routing",
]


def benchmark(summaries):
    """Count mentions once per summary. Only aggregate counts reach the report."""
    return {
        k: (pattern, sum(bool(re.search(pattern, s, re.I)) for s in summaries))
        for k, pattern in THEMES.items()
    }


def live(path):
    entries = json.loads(path.read_text())
    boards = []
    for row in entries:
        if row["kind"] not in ("a", "g", "l") or not re.fullmatch(
            r"[A-Za-z0-9_.-]+(?:%20[A-Za-z0-9_.-]+)*", row["slug"]
        ):
            raise ValueError("Invalid ATS or board slug")
        b = scan({"ai": False, **row})
        if row.get("priority"):
            b["tier"] = 1
        boards.append(b)
    tiers([b for b in boards if b["tier"] != 1])
    rows = [
        dict(job, company=b["company"], tier=b["tier"])
        for b in boards
        for job in b["jobs"]
    ]
    return rows, boards


def shortlist(rows, summaries):
    bench = benchmark(summaries)
    titles = [j["title"] + " / " + normalize_title(j["title"]) for j in rows]
    hits = json.loads(
        subprocess.check_output(
            ["node", str(ROOT / "matcher.mjs")], input=json.dumps(titles).encode()
        )
    )
    seen = set()
    result = []
    for j, hit in sorted(zip(rows, hits, strict=True), key=lambda p: p[0]["tier"]):
        if not hit or urlsplit(j["url"]).scheme != "https":
            continue
        key = identity(j["url"])
        if key in seen:
            continue
        seen.add(key)
        row = evaluate(
            {"pay": "", "country": "", "low": None, "high": None, **j}, bench
        )
        row["priority"] = priority(row)
        if re.search(
            r"(?i)\b(?:loom|video (?:introduction|submission|pitch)|record a video)\b",
            j["body"],
        ):
            row["state"] = "Check recording requirement"
        result.append(row)
    return sorted(
        result, key=lambda r: (
            r["state"] != "Check fit",
            r["role"] == "Forward Deployed",
            urlsplit(r["url"]).hostname != "jobs.ashbyhq.com",
            r["tier"],
            -r["priority"],
        )
    )


def render(rows, label, boards):
    counts = Counter(r["state"] for r in rows)
    out = [
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>OUTLIER • Review queue</title>
<style>body{background:#f5f5ef;color:#152f34;max-width:940px;margin:5% auto;padding:0 5%;font:16px/1.5 system-ui}h1{font-size:clamp(34px,7vw,68px);margin:0;letter-spacing:-.06em}h2{margin:6px 0;font-size:21px}strong,small{letter-spacing:.06em;color:#265b59}article{border-top:1px solid #9cb1ac;padding:22px 0}b{display:inline-block;background:#e4e4d9;border-radius:5px;padding:3px 10px}b.go{background:#c9edc1}section{padding:18px 0}a{color:#145e5a}p{max-width:76ch}</style>"""
    ]
    out.append(
        f"<strong>OUTLIER &nbsp; / &nbsp; {escape(label)}</strong><h1>Opportunity review</h1>"
    )
    out.append(
        f"<section>{len(rows)} unique matches · {counts['Check fit']} ready for experience review · 0 submitted</section>"
    )
    out.append(
        "<p>Review US base pay, bonus or equity, job level and actual requirements before applying. Peer counts describe the reference sample.</p>"
    )
    for b in boards:
        out.append(
            f"<div>{escape(b['company'])} · {escape(b['state'])} · {b['count']} listings {escape(str(b.get('reason', '')))}</div>"
        )
    for r in rows:
        esc = lambda k: escape(str(r[k]))
        band = (
            ("$" + format(r["floor"], ",") + " minimum")
            if r["floor"]
            else "Base unverified"
        )
        tag = "go" if r["state"] == "Check fit" else "hold"
        themes = escape(" · ".join(r["overlap"])) or "No matching themes"
        reasons = escape(" ".join(r["visa_reasons"])) or "No explicit evidence"
        out.append(f"""<article><small>TIER {esc("tier")} / {esc("company")}</small>
        <h2><a href="{esc("url")}">{esc("title")}</a></h2>
        <b class="{tag}">{esc("state")}</b> &nbsp; {esc("location")} · {band}
        <p>{themes}</p><details><summary>Sponsorship evidence · {esc("sponsorship")}</summary>
        {reasons}<p>{esc("visa_quote")}</p></details></article>""")
    return "".join(out) + "</html>"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live", type=Path, metavar="BOARDS")
    p.add_argument(
        "--peers", type=Path, help="Local JSON array of anonymized work summaries"
    )
    p.add_argument("--minimum", type=int, default=150000, help="Annual minimum US base in dollars")
    a = p.parse_args()
    if a.minimum < 1:
        p.error("Minimum must be positive")
    answers["min_base_usd"] = a.minimum
    summaries = json.loads(a.peers.read_text()) if a.peers else DEMO_PEERS
    if not isinstance(summaries, list) or not all(
        isinstance(s, str) for s in summaries
    ):
        p.error("Expected a list of text summaries")
    rows, boards = (
        live(a.live) if a.live else (json.loads((ROOT / "demo.json").read_text()), [])
    )
    label = ("PUBLIC FEEDS" if a.live else "SYNTHETIC EXAMPLE") + (
        " · LOCAL PEERS" if a.peers else " · SAMPLE PEERS"
    )
    result = shortlist(rows, summaries)
    path = ROOT / "private" / ("live.html" if a.live else "demo.html")
    path.parent.mkdir(mode=0o700, exist_ok=True)
    path.write_text(render(result, label, boards))
    print(label, len(result), "matches", dict(Counter(r["state"] for r in result)))
    print(path)
    if any(b["state"] != "ok" for b in boards):
        raise SystemExit("Incomplete coverage. See the report.")


if __name__ == "__main__":
    main()
