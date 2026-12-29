import re
from limits import duplicate
from urllib.parse import urlsplit


def tiers(boards):
    # Active boards with AI signals. Growth language indicates a lead, not verified revenue.
    candidates = [
        b
        for b in boards
        if b["count"] and b["state"] == "ok" and (b.get("seed") or b.get("ai_signal"))
    ]
    candidates.sort(
        key=lambda b: (
            -int(b.get("growth_signal", False)),
            -int(b.get("ai_signal", False)),
            -int(b.get("seed", False)),
            -min(50, b["count"]),
            b["company"],
        )
    )
    for i, b in enumerate(candidates[:1000]):
        b["tier"] = 2


def normalize_title(title):
    return re.sub(r"\s+", " ", re.sub(r"\s*[|/–—:-]\s*", ", ", title)).strip()


def priority(j):
    t = j["title"]
    y = [
        int(x)
        for x in re.findall(
            r"(?i)\b(\d{1,2})\+? years? (?:of |in |as |building |working |shipping )",
            j["body"],
        )
        if int(x) < 15
    ]
    score = (
        30
        if re.search(r"(?i)marketing engineer|growth engineer|engineer, growth", t)
        else 20
    )
    score += sum(
        3
        for k in [
            "python",
            "sql",
            "javascript",
            "acquisition",
            "automation",
            "analytics",
            "webhooks",
            "attribution",
            "experiments",
            "creative",
            "n8n",
        ]
        if re.search(r"\b" + k + r"\b", j["body"], re.I)
    )
    score += 6 if j["tier"] == 1 else 2 if j["tier"] == 2 else 0
    score -= sum(
        4 for x in j["gaps"] if x in ["Salesforce", "HubSpot", "Clay", "dbt", "Marketo"]
    )
    if re.search(r"(?i)\b(staff|lead|senior|sr\.?|principal|founding)\b", t):
        score -= 18
    if y and max(y) > 3:
        score -= 25
    return score


def queue(jobs, log, reviews, history):
    for j in jobs:
        if j["state"] != "Check fit" or duplicate(j, log):
            continue
        if log.get(j["key"], {}).get("state") == "video":
            continue
        note = reviews.get(j["key"])
        if note and note["version"] == history[j["key"]]["version"]:
            continue
        if urlsplit(j["url"]).scheme != "https":
            continue
        yield j
