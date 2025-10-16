"""Google Places enrichment utilities for Google Maps leads."""

from __future__ import annotations

import re
from typing import Iterable, Optional
from urllib.parse import parse_qs, unquote, urlparse

import httpx
from sqlalchemy.orm import Session

from .models import Lead

PLACE_ID_PATTERNS = [
    re.compile(r"place_id:([A-Za-z0-9_-]+)"),
    re.compile(r"query_place_id=([A-Za-z0-9_-]+)"),
    re.compile(r"!1s([A-Za-z0-9_-]{10,})"),
]

DETAILS_FIELDS = ",".join(
    [
        "place_id",
        "name",
        "formatted_phone_number",
        "international_phone_number",
        "website",
        "url",
    ]
)


class PlacesEnricher:
    """Fetches official phone numbers and websites from Google Places."""

    details_endpoint = "https://maps.googleapis.com/maps/api/place/details/json"

    def __init__(self, api_key: str, *, timeout: float = 10.0) -> None:
        if not api_key:
            raise ValueError("Google Places API key is required.")
        self.api_key = api_key
        self.timeout = timeout

    async def enrich(self, leads: Iterable[Lead], session: Session) -> int:
        """Enrich the given leads in place returning the amount of updates."""
        leads = list(leads)
        if not leads:
            return 0

        updated = 0
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            for lead in leads:
                place_id = self._extract_place_id(lead.source_url)
                if not place_id:
                    continue

                details = await self._fetch_details(client, place_id)
                if not details:
                    continue

                if self._apply_details(lead, details):
                    updated += 1

        if updated:
            session.commit()

        return updated

    async def _fetch_details(
        self, client: httpx.AsyncClient, place_id: str
    ) -> Optional[dict]:
        params = {
            "place_id": place_id,
            "fields": DETAILS_FIELDS,
            "key": self.api_key,
            "language": "pt-BR",
        }
        try:
            response = await client.get(self.details_endpoint, params=params)
            response.raise_for_status()
        except httpx.HTTPError:
            return None

        payload = response.json()
        if payload.get("status") != "OK":
            return None
        return payload.get("result")

    def _apply_details(self, lead: Lead, details: dict) -> bool:
        updated = False

        phone = details.get("international_phone_number") or details.get(
            "formatted_phone_number"
        )
        website = details.get("website")

        if phone:
            merged_phone = self._merge_values(lead.phone, phone)
            if merged_phone != lead.phone:
                lead.phone = merged_phone
                updated = True

        if website and not lead.site:
            lead.site = website
            updated = True

        return updated

    def _extract_place_id(self, url: str) -> Optional[str]:
        if not url:
            return None

        decoded = unquote(url)
        parsed = urlparse(decoded)
        query_params = parse_qs(parsed.query)

        for key in ("query_place_id", "place_id"):
            if key in query_params:
                candidate = query_params[key][0]
                if self._looks_like_place_id(candidate):
                    return candidate

        match = re.search(r"place_id:([A-Za-z0-9_-]+)", decoded)
        if match and self._looks_like_place_id(match.group(1)):
            return match.group(1)

        for pattern in PLACE_ID_PATTERNS:
            match = pattern.search(decoded)
            if match:
                candidate = match.group(1)
                if self._looks_like_place_id(candidate):
                    return candidate

        return None

    def _looks_like_place_id(self, value: str) -> bool:
        return bool(value and len(value) >= 20 and value[0].isalpha())

    def _merge_values(self, current: Optional[str], new: Optional[str]) -> Optional[str]:
        if not current:
            return new
        if not new:
            return current
        current_set = {part.strip() for part in current.split(",") if part.strip()}
        new_set = {part.strip() for part in new.split(",") if part.strip()}
        merged = sorted(current_set.union(new_set))
        if not merged:
            return None
        return ", ".join(merged)
