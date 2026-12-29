"""Typed domain objects shared by ingestion, storage, and the API."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

SPONSORSHIP_RULE_VERSION = "rules-1.2"


class SponsorshipTier(StrEnum):
    """Evidence tier; deliberately not a probability of sponsorship."""

    EXPLICIT_YES = "A"
    STRONG_HISTORY = "B"
    EMPLOYER_HISTORY = "C"
    INSUFFICIENT = "D"
    EXPLICIT_NO = "E"


@dataclass(frozen=True)
class SponsorshipAssessment:
    tier: SponsorshipTier
    evidence_score: int
    reasons: tuple[str, ...]
    policy_excerpt: str | None = None
    rule_version: str = SPONSORSHIP_RULE_VERSION
