"""Submission boundaries shared by the dashboard, queue and ledger."""

import datetime as dt, re
from zoneinfo import ZoneInfo
from urllib.parse import urlsplit, parse_qs, unquote

EASTERN = ZoneInfo("America/New_York")
HARD_CAP = 50


def cap(answers):
    return max(0, min(HARD_CAP, answers["daily_max"]))


ACTIVE = {"confirmed", "pending", "unknown"}


def today():
    return dt.datetime.now(EASTERN).date()


def used(log, day=None):
    day = day or today()
    # Uncertain attempts reserve a slot. A definitely unsent form releases it.
    return sum(
        any(
            e["state"] in ACTIVE
            and dt.datetime.fromisoformat(e["at"]).astimezone(EASTERN).date() == day
            for e in v.get("events") or [v]
        )
        for v in log.values()
        if v["state"] in ACTIVE
    )


def identity(url):
    p = urlsplit(url)
    host = (p.hostname or "").lower()
    path = unquote(p.path).rstrip("/").removesuffix("/application").lower()
    if host == "jobs.ashbyhq.com" or host == "jobs.lever.co":
        return host + "/" + path.split("/")[-1]
    if host.endswith(".greenhouse.io") and "/jobs/" in path:
        return "gh/" + path.split("/jobs/")[-1].split("/")[0]
    q = parse_qs(p.query)
    if q.get("gh_jid"):
        return "gh/" + q["gh_jid"][0]
    return (
        host
        + path
        + (
            "?" + p.query
            if p.query and path in ("", "/careers", "/job", "/jobs")
            else ""
        )
    )


def normalized(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def duplicate(j, log):
    for prev in log.values():
        if prev["state"] not in ACTIVE:
            continue
        if identity(j["url"]) == identity(prev["url"]):
            return True
        if normalized(prev["company"]) == normalized(j["company"]) and normalized(
            prev["title"]
        ) == normalized(j["title"]):
            return True
    return False


def gate(j, log, answers, now):
    if (
        not answers["submit_verified_matches"]
        or j.get("tier") not in answers["authorized_tiers"]
    ):
        return "Outside authorized scope"
    if (
        j.get("state") != "Check fit"
        or j.get("geo") != "US"
        or (j.get("floor") or 0) < answers["min_base_usd"]
        or not j.get("extra")
        or not j.get("pdf")
    ):
        return "Resolve eligibility first"
    if urlsplit(j["url"]).scheme != "https":
        return "Unverified destination"
    if log.get(j.get("key"), {}).get("state") == "video":
        return "Applicant recording required"
    if duplicate(j, log):
        return "Prior application or unresolved attempt"
    if used(log, now.astimezone(EASTERN).date()) >= cap(answers):
        return "Daily cap reached"
    return ""
