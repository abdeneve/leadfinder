"""Utilities for fetching and extracting information from web pages."""

from __future__ import annotations

from typing import Any, Optional

import httpx
from bs4 import BeautifulSoup

from .utils import extract_contacts, is_blocked_for_scrape

USER_AGENT = (
    "LeadFinderBot/1.0 (+https://example.com/leadfinder; contact: support@example.com)"
)
MAX_TEXT_LENGTH = 200_000
HTTP_TIMEOUT = 10.0


async def fetch_and_extract(url: str) -> dict[str, Optional[Any]]:
    """Fetch a page and extract structured contact information."""
    if is_blocked_for_scrape(url):
        return {
            "url": url,
            "title": None,
            "text": None,
            "contacts": {"emails": set(), "phones": set(), "whatsapps": set()},
        }

    headers = {"User-Agent": USER_AGENT}

    async with httpx.AsyncClient(
        timeout=HTTP_TIMEOUT,
        headers=headers,
        follow_redirects=True,
    ) as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
        except (httpx.RequestError, httpx.HTTPStatusError):
            return {
                "url": url,
                "title": None,
                "text": None,
                "contacts": {"emails": set(), "phones": set(), "whatsapps": set()},
            }

    # Parse HTML content
    soup = BeautifulSoup(response.text, "html.parser")
    title = soup.title.string.strip() if soup.title and soup.title.string else None
    text = soup.get_text(separator=" ", strip=True)

    if len(text) > MAX_TEXT_LENGTH:
        text = text[:MAX_TEXT_LENGTH]

    contacts = extract_contacts(text)

    return {
        "url": url,
        "title": title,
        "text": text,
        "contacts": contacts,
    }
