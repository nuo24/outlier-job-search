"""Conservative first-pass signals for a human or a private execution agent."""

import re
from third_party.openrole.sponsorship import assess_sponsorship

answers = {"min_base_usd": 150000}


def pay(j):
    text = j["body"]
    lo, hi = j["low"], j["high"]
    if re.search(r"(?i)offers commission", j["pay"]):
        lo = hi = None
    if lo is None:
        for m in re.finditer(
            r"(?i)\$([1-9]\d{1,2})(?:,000|k)\s*(?:[-–—]|to)\s*\$?([1-9]\d{1,2})(?:,000|k)",
            text,
        ):
            before = text[max(m.start() - 100, 0) : m.start()].lower()
            if (
                re.search(
                    r"base (?:pay|compensation|salary)|expected base|base range", before
                )
                or (
                    "salary:" in before
                    and "estimate of the base pay range" in text.lower()
                )
            ) and not re.search(r"\bote\b|total comp|on.target|cad|canadian", before):
                lo, hi = [int(v) * 1000 for v in m.groups()]
                break
    # A posted US base can be a lower bound with no published ceiling.
    if lo is None and re.search(
        r"(?i)\b(?:US|U\.S\.|USD) (?:annual )?base (?:salary|pay)\b", text
    ):
        m = re.search(
            r"(?i)\bbase (?:salary|pay)(?: range)?(?: for this (?:position|role))?\s*(?:is|:)\s*\$([1-9]\d{2})(?:,000|K)\+(?!\s*(?:CAD|per month|monthly))",
            text,
        )
        if m:
            lo, hi = int(m[1]) * 1000, None
    if re.search(
        r"(?i)(?:\$[\d,]+k?\+?\s*(?:USD\s*)?(?:in\s+)?(?:OTE\b|on.target earnings)|\b(?:OTE|on.target earnings)\s*[:=]?\s*\$)",
        text + " " + j["pay"],
    ):
        lo = hi = None
    benefits = re.sub(
        r"(?i)\b(?:diversity[, ]+equity|pay equity|equity and inclusion|private equity|bonus points|bonus if|equity in hiring|no equity|no bonus|equity,? inclusion)\b",
        "",
        text,
    )
    bonus = bool(
        re.search(
            r"(?i)\bequity\b|restricted stock units|stock options|\bRSUs?\b|(?:offers|performance|annual|cash|quarterly|plus|signing|target|incentive|eligible for a) bonus|bonus (?:eligible|plan|program|opportunity|compensation)",
            j["pay"] + " " + benefits,
        )
    )
    threshold = answers["min_base_usd"]
    state = (
        "Verify base"
        if lo is None
        else "Below floor"
        if hi is not None and hi < threshold
        else "Confirm floor"
        if lo < threshold
        else "Check extra"
        if not bonus
        else "Check fit"
    )
    return state, lo, hi, bonus


def us(j):
    country = j.get("country", "").strip().lower()
    loc = j["location"].lower()
    if country in ["united states", "united states of america", "us", "usa", "u.s."]:
        return "US"
    if country and not re.search(
        r"(?i)united states|\bUSA?\b|new york|san francisco", loc
    ):
        return "Outside US"
    if re.search(
        r"\b(latin america|south america|north america|central america)\b", loc
    ):
        return "Verify US"
    if (
        re.search(
            r"\b(united states|us|usa|san francisco|new york|chicago|boston|austin|seattle|los angeles|san diego|atlanta|denver|washington dc|brooklyn|miami|california|palo alto|dallas|boulder|pittsburgh|philadelphia|mountain view|nyc|manhattan)\b",
            loc,
        )
        or re.search(
            r", (?:AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC)\b",
            j["location"],
        )
        and not country
    ):
        return "Verify US" if "north america" in loc or "latin america" in loc else "US"
    if country or re.search(
        r"\b(berlin|london|germany|ireland|australia|paris|canada|india|uk|emea|apac|singapore|netherlands|poland|japan|mexico|israel|toronto|vancouver|spain|france|europe)\b",
        loc,
    ):
        return "Outside US"
    return "Verify US"


def evaluate(j, bench):

    text = j["body"]
    visa = assess_sponsorship(text)
    j.update(
        sponsorship=visa.tier.value,
        visa_rule=visa.rule_version,
        visa_quote=visa.policy_excerpt or "",
        visa_reasons=visa.reasons,
    )
    j["overlap"] = [
        f"{key} ({count} peers)"
        for key, (pat, count) in bench.items()
        if re.search(pat, text, re.I)
    ]
    j["gaps"] = [
        k
        for k in [
            "HubSpot",
            "Salesforce",
            "Clay",
            "Marketo",
            "Snowflake",
            "dbt",
            "TypeScript",
            "React",
            "Braze",
            "Segment",
        ]
        if re.search(r"\b" + k + r"\b", text)
    ]
    j["years"] = re.findall(
        r"(?i)\b(?:\d{1,2}(?:\s*[-–]\s*\d{1,2})?\+? (?:years|yrs)\b).{0,82}", text
    )[:5]
    j["state"], j["floor"], j["ceiling"], j["extra"] = pay(j)
    j["geo"] = us(j)
    if j["geo"] != "US":
        j["state"] = j["geo"]
    j["role"] = (
        "Growth"
        if "growth" in j["title"].lower()
        else "GTM"
        if re.search("GTM|revenue|go.to.market", j["title"], re.I)
        else "Marketing"
    )
    if re.search(
        r"\b(manager|director|head|vp|android|design engineer)\b", j["title"], re.I
    ):
        j["state"] = "Adjacent"
    if re.search(
        r"(?i)\b(?:talent acquisition|land acquisition|sales engineer|marketing manager|solutions architect|intern|internship|recruiter|data acquisition|legal engineer|(?:datacenter|infra|compute|asset|facilities) lifecycle|machine learning engineer|test engineer|revenue accounting|electrical engineer|mechanical engineer|data conversion|revenue recognition)\b",
        j["title"],
    ):
        j["state"] = "Adjacent"
    if not text:
        j["state"] = "Read posting"
    if re.search(r"(?i)\b(forward[ -]deploy(?:ed|ment)|fde|fdse)\b", j["title"]):
        j["role"] = "Forward Deployed"
    return j
