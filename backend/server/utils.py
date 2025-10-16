"""Utility helpers for data extraction and validation."""

from __future__ import annotations

import re
from typing import Iterable
from urllib.parse import urlparse

EMAIL_REGEX = re.compile(
    r"\b[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}\b",
    re.IGNORECASE,
)

# Matches common international phone formats, allowing separators.
PHONE_REGEX = re.compile(
    r"""
    (?<!\w)                # ensure the match is not part of a larger token
    (?:\+?\d{1,3}[\s.-]?)? # optional country code
    (?:\(?\d{2,4}\)?[\s.-]?)? # optional area code
    \d{3,4}                # first number block
    [\s.-]?                # optional separator
    \d{3,4}                # second number block
    (?:[\s.-]?\d{1,4})?    # optional extension block
    (?!\w)                 # ensure the match ends cleanly
    """,
    re.VERBOSE,
)

WHATSAPP_REGEX = re.compile(
    r"https?://(?:www\.)?wa\.me/\d+",
    re.IGNORECASE,
)


def domain(url: str) -> str:
    """Return the normalized domain for the given URL."""
    parsed = urlparse(url.strip())
    host = parsed.hostname or ""
    if host.startswith("www."):
        host = host[4:]
    return host.lower()


BLOCKED_HOSTS = {
    "linkedin.com",
    "instagram.com",
    "google.com",
    "business.google.com",
    "goo.gl",
    "maps.google.com",
}


def _normalize_matches(matches: Iterable[str]) -> set[str]:
    return {match.strip() for match in matches if match and match.strip()}


def extract_contacts(text: str) -> dict[str, set[str]]:
    """Extract email, phone and WhatsApp references from a text blob."""
    if not text:
        return {"emails": set(), "phones": set(), "whatsapps": set()}

    emails = _normalize_matches(EMAIL_REGEX.findall(text))
    phones = _normalize_matches(PHONE_REGEX.findall(text))
    whatsapps = _normalize_matches(WHATSAPP_REGEX.findall(text))

    return {"emails": emails, "phones": phones, "whatsapps": whatsapps}


def is_blocked_for_scrape(url: str) -> bool:
    """Return True if the URL belongs to a host we are not allowed to scrape."""
    host = domain(url)
    return any(host == blocked or host.endswith(f".{blocked}") for blocked in BLOCKED_HOSTS)
