"""Read-only adapters for public ATS postings."""

import html, json, re, time, gzip, threading
from urllib.request import Request, urlopen
from urllib.parse import urlsplit
from urllib.error import HTTPError


def addr(t, k):
    return {
        "a": (
            "https://jobs.ashbyhq.com/" + k,
            "https://api.ashbyhq.com/posting-api/job-board/"
            + k
            + "?includeCompensation=true",
        ),
        "g": (
            "https://job-boards.greenhouse.io/" + k,
            "https://boards-api.greenhouse.io/v1/boards/" + k + "/jobs?content=true",
        ),
    }[t]


def clean(s):
    return " ".join(
        html.unescape(re.sub("<[^>]*>", " ", html.unescape(s or ""))).split()
    )


def parse(b, s):
    t, k = b
    jobs = json.loads(s)["jobs"]
    out = []
    for j in jobs:
        if not j.get("isListed", True):
            continue
        low = high = None
        pay = country = ""
        if t == "a":
            url = j["jobUrl"]
            body = j.get("descriptionPlain") or clean(j["descriptionHtml"])
            country = ((j.get("address") or {}).get("postalAddress") or {}).get(
                "addressCountry"
            ) or ""
            places = [j.get("location")] + [
                p.get("location") for p in j.get("secondaryLocations") or []
            ]
            loc = " / ".join(dict.fromkeys(filter(None, places)))
            comp = j.get("compensation") or {}
            pay = comp.get("compensationTierSummary") or ""
            amounts = [
                c
                for p in comp.get("compensationTiers", [])
                for c in p["components"]
                if c.get("compensationType") == "Salary"
                and c.get("currencyCode") == "USD"
                and c.get("interval") == "1 YEAR"
                and c.get("minValue")
                and c.get("maxValue")
            ]
            if amounts and not re.search(r"OTE|on.target earnings", pay, re.I):
                low = min(c["minValue"] for c in amounts)
                high = max(c["maxValue"] for c in amounts)
        if t == "g":
            url = j["absolute_url"]
            body = clean(j.get("content"))
            loc = (j.get("location") or {}).get("name", "")
        if urlsplit(url).scheme != "https":
            raise ValueError("Unexpected posting link")
        out.append(
            dict(
                title=j["title"],
                url=url,
                location=loc,
                country=country,
                body=" ".join(body.split()),
                pay=pay,
                low=low,
                high=high,
            )
        )
    return out


locks = {t: threading.Lock() for t in "agl"}
due = {t: 0.0 for t in "agl"}
target = re.compile(
    r"(?i)(?:engineer|developer|builder|technical|programmer|architect|martech|automation).*(?:\bgtm\b|growth|marketing|go.to.market|acquisition|revenue|lifecycle|funnel|activation|martech|demand gen|monetization|conversion|retention|revops)|(?:\bgtm\b|growth|marketing|go.to.market|acquisition|revenue|lifecycle|funnel|activation|martech|demand gen|monetization|conversion|retention|revops).*(?:engineer|developer|builder|technical|programmer|architect|automation)"
)


def get_public(t, url):
    if urlsplit(url).hostname not in {
        "boards-api.greenhouse.io",
        "api.ashbyhq.com",
        "api.lever.co",
    }:
        raise ValueError("Unexpected feed")
    with locks[t]:
        time.sleep(max(0, due[t] - time.monotonic()))
        due[t] = time.monotonic() + 0.15
    req = Request(
        url,
        headers={
            "User-Agent": "Outlier-public-job-review/2.0",
            "Accept-Encoding": "gzip",
        },
    )
    with urlopen(req, timeout=16) as response:
        raw = response.read(30000000)
        if response.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
        return json.loads(raw)


def scan(row):
    t, k = row["kind"], row["slug"]
    if t == "l":
        src, feed = (
            "https://jobs.lever.co/" + k,
            "https://api.lever.co/v0/postings/" + k + "?mode=json",
        )
    else:
        src, feed = addr(t, k)
    if t == "g":
        feed = feed.split("?")[0]
    b = dict(
        company=row["company"],
        source=src,
        feed=feed,
        state="ok",
        jobs=[],
        count=0,
        seed=row["ai"],
        tier=3,
    )
    for attempt in range(2):
        try:
            d = get_public(t, feed)
            if t == "l":
                entries = d
                jobs = []
                for j in entries:
                    if not target.search(j["text"]):
                        continue
                    s = j.get("salaryRange") or {}
                    body = clean(
                        " ".join(
                            str(j.get(x) or "")
                            for x in (
                                "descriptionPlain",
                                "additionalPlain",
                                "salaryDescriptionPlain",
                            )
                        )
                        + " "
                        + " ".join(x["content"] for x in j.get("lists", []))
                    )
                    jobs.append(
                        dict(
                            title=j["text"],
                            url=j["hostedUrl"],
                            location=j["categories"].get("location", ""),
                            body=body,
                            country="",
                            low=None,
                            high=None,
                            pay=str(s),
                        )
                    )
            else:
                entries = [j for j in d["jobs"] if j.get("isListed", True)]
                short = [j for j in entries if target.search(j["title"])]
                if t == "g" and short:
                    short = [
                        j
                        for j in get_public(t, feed + "?content=true")["jobs"]
                        if target.search(j["title"])
                    ]
                jobs = parse((t, k), json.dumps({"jobs": short}))
            b["count"] = len(entries)
            b["jobs"] = jobs
            sample = " ".join(
                str(j.get("descriptionPlain") or j.get("title") or "")[:1350]
                for j in entries[:5]
            )
            b["ai_signal"] = bool(
                re.search(
                    r"(?i)\b(AI[- ](?:powered|native|first|platform|agents?|infrastructure|company|models?)|generative AI|large language models?|artificial intelligence|machine learning|robotics|agentic AI)\b",
                    sample,
                )
            )
            b["growth_signal"] = bool(
                re.search(
                    r"(?i)\b(series [a-f]\b|raised \$|fastest.growing|hypergrowth|rapidly growing|high.growth|year.over.year|venture.backed)",
                    sample,
                )
            )
            return b
        except Exception as exc:
            if isinstance(exc, HTTPError) and exc.code == 429:
                with locks[t]:
                    due[t] = time.monotonic() + min(
                        120,
                        max(
                            10,
                            int(exc.headers.get("Retry-After", "30"))
                            if exc.headers.get("Retry-After", "").isdigit()
                            else 30,
                        ),
                    )
            if (
                attempt
                or isinstance(exc, HTTPError)
                and exc.code in (400, 401, 403, 404, 410)
            ):
                b.update(state="error", reason=str(exc)[:125])
                return b
            time.sleep(2)
