"""Agent pipeline orchestration for generating and persisting leads."""

from __future__ import annotations

import json
import re
from asyncio import gather
from dataclasses import dataclass
from typing import Any, Iterable, Literal, Optional

import google.generativeai as genai
from sqlalchemy import select
from sqlalchemy.orm import Session

from .extractor import fetch_and_extract
from .models import Lead
from .programmable_search import ProgrammableSearch
from .schemas import SearchRequest
from .utils import domain

SourceType = Literal["maps", "linkedin", "instagram", "web"]


@dataclass(frozen=True)
class SearchQuery:
    """Structured representation of a search query."""

    text: str
    source: SourceType


class QueryGenerator:
    """Generates search queries using Gemini with graceful fallbacks."""

    def __init__(self, api_key: Optional[str]) -> None:
        self.api_key = api_key

    def generate_queries(self, request: SearchRequest) -> list[SearchQuery]:
        if not self.api_key:
            return self._fallback_queries(request)

        try:
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel("gemini-1.5-pro")
            prompt = self._build_prompt(request)
            response = model.generate_content(prompt)
            raw_text = response.text or ""
            queries = self._parse_queries(raw_text)
            if 3 <= len(queries) <= 5:
                return queries
        except Exception:
            # Ignore Gemini errors and rely on fallback queries.
            pass

        return self._fallback_queries(request)

    def _build_prompt(self, request: SearchRequest) -> str:
        filters = {
            "niche": request.niche or "any niche",
            "city": request.city or "any city",
            "criteria": request.criteria or "no extra criteria",
        }
        objective = request.objective or "Generate high-intent leads"
        return (
            "You are a lead generation strategist. "
            "Produce between 3 and 5 search queries as JSON array. "
            "Each entry must contain fields 'query' and 'source_type' "
            "where source_type is one of ['maps','linkedin','instagram','web']. "
            "Focus on high-intent leads respecting the constraints.\n"
            f"Objective: {objective}\n"
            f"Niche: {filters['niche']}\n"
            f"City: {filters['city']}\n"
            f"Extra criteria: {filters['criteria']}\n"
            "Return only JSON."
        )

    def _parse_queries(self, raw_text: str) -> list[SearchQuery]:
        json_payload = self._extract_json(raw_text)
        if not json_payload:
            return []

        try:
            data = json.loads(json_payload)
        except json.JSONDecodeError:
            return []
        if not isinstance(data, list):
            return []

        queries: list[SearchQuery] = []
        for entry in data:
            if not isinstance(entry, dict):
                continue
            query_text = entry.get("query") or entry.get("search_query")
            if not query_text:
                continue
            source_value = entry.get("source_type") or entry.get("source")
            source = self._normalize_source(source_value)
            queries.append(SearchQuery(text=query_text.strip(), source=source))

        # Ensure we stay within the expected 3-5 range if possible.
        return queries[:5]

    def _extract_json(self, raw: str) -> Optional[str]:
        raw = raw.strip()
        fenced = re.search(r"```json\s*(.*?)```", raw, re.DOTALL | re.IGNORECASE)
        if fenced:
            return fenced.group(1).strip()

        bracketed = re.search(r"\[\s*{.*}\s*]", raw, re.DOTALL)
        if bracketed:
            return bracketed.group(0).strip()

        if raw.startswith("{") or raw.startswith("["):
            return raw
        return None

    def _normalize_source(self, value: Optional[str]) -> SourceType:
        if not value:
            return "web"
        lowered = value.lower()
        if "map" in lowered or "google" in lowered:
            return "maps"
        if "linkedin" in lowered:
            return "linkedin"
        if "instagram" in lowered:
            return "instagram"
        return "web"

    def _fallback_queries(self, request: SearchRequest) -> list[SearchQuery]:
        base_terms = " ".join(
            filter(
                None,
                [
                    request.objective,
                    request.niche,
                    request.city,
                    request.criteria,
                ],
            )
        ).strip()
        if not base_terms:
            base_terms = "potential clients contact info"

        return [
            SearchQuery(text=f"{base_terms} site:linkedin.com", source="linkedin"),
            SearchQuery(text=f"{base_terms} site:instagram.com", source="instagram"),
            SearchQuery(text=f"{base_terms} \"contato\" OR \"telefone\"", source="web"),
            SearchQuery(text=f"{base_terms} site:maps.google.com", source="maps"),
            SearchQuery(text=f"{base_terms} site:about.me OR site:me", source="web"),
        ][:5]


class SearchCollector:
    """Collects search results from Google Programmable Search."""

    def __init__(self, search_client: ProgrammableSearch) -> None:
        self.search_client = search_client

    def collect(self, queries: list[SearchQuery], max_results: int) -> list[dict[str, Any]]:
        seen_urls: set[str] = set()
        collected: list[dict[str, Any]] = []

        for query in queries:
            if len(collected) >= max_results:
                break
            remaining = max_results - len(collected)
            num = max(1, min(10, remaining))
            try:
                items = self.search_client.search(query.text, num=num)
            except Exception:
                continue

            for item in items:
                url = item.get("link")
                if not url or url in seen_urls:
                    continue

                seen_urls.add(url)
                collected.append(
                    {
                        "url": url,
                        "title": item.get("title"),
                        "snippet": item.get("snippet"),
                        "source_hint": query.source,
                        "search_query": query.text,
                    }
                )
                if len(collected) >= max_results:
                    break

        return collected


class DataExtractor:
    """Fetches pages concurrently and extracts contact information."""

    async def enrich(self, items: list[dict[str, Any]]) -> list[dict[str, Any]]:
        items_with_url = [item for item in items if item.get("url")]
        if not items_with_url:
            return []

        tasks = [fetch_and_extract(item["url"]) for item in items_with_url]
        responses = await gather(*tasks, return_exceptions=True)

        enriched: list[dict[str, Any]] = []
        for item, result in zip(items_with_url, responses, strict=False):
            if isinstance(result, Exception) or not isinstance(result, dict):
                result = {
                    "url": item["url"],
                    "title": None,
                    "text": None,
                    "contacts": {"emails": set(), "phones": set(), "whatsapps": set()},
                }
            enriched.append({**item, "extraction": result})

        return enriched


class Persister:
    """Persists enriched leads into SQLite via SQLAlchemy."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def persist(self, items: list[dict[str, Any]], request: SearchRequest) -> list[Lead]:
        persisted: list[Lead] = []

        for item in items:
            url = item.get("url")
            if not url:
                continue

            extraction = item.get("extraction") or {}
            contacts = extraction.get("contacts") or {}
            emails = self._join_contacts(contacts.get("emails"))
            phones = self._join_contacts(contacts.get("phones"))
            whatsapps = self._join_contacts(contacts.get("whatsapps"))
            title = extraction.get("title") or item.get("title")
            snippet = item.get("snippet")
            source_type = self._detect_source_type(url, item.get("source_hint"))

            lead = self._upsert(
                url=url,
                title=title,
                snippet=snippet,
                source_type=source_type,
                request=request,
                emails=emails,
                phones=phones,
                whatsapps=whatsapps,
            )

            persisted.append(lead)

        self.session.commit()
        return persisted

    def _upsert(
        self,
        *,
        url: str,
        title: Optional[str],
        snippet: Optional[str],
        source_type: str,
        request: SearchRequest,
        emails: Optional[str],
        phones: Optional[str],
        whatsapps: Optional[str],
    ) -> Lead:
        stmt = select(Lead).where(Lead.source_url == url)
        existing = self.session.execute(stmt).scalar_one_or_none()

        linkedin_url = url if source_type == "linkedin" else None
        instagram_url = url if source_type == "instagram" else None
        website_url = url if source_type in {"web", "maps"} else None
        criteria_text = request.criteria or snippet or request.objective or "lead generation"

        if existing:
            if title:
                existing.name = existing.name or title
            existing.email = self._merge_values(existing.email, emails)
            existing.phone = self._merge_values(existing.phone, phones)
            existing.whatsapp = self._merge_values(existing.whatsapp, whatsapps)
            existing.linkedin = existing.linkedin or linkedin_url
            existing.instagram = existing.instagram or instagram_url
            existing.site = existing.site or website_url
            existing.niche = request.niche or existing.niche
            existing.city = request.city or existing.city
            existing.criteria = existing.criteria or criteria_text
            existing.source_type = existing.source_type or source_type
            existing.score = self._calculate_score(
                email=existing.email,
                phone=existing.phone,
                whatsapp=existing.whatsapp,
                site=existing.site,
            )
            return existing

        lead = Lead(
            name=title,
            company=None,
            phone=phones,
            whatsapp=whatsapps,
            email=emails,
            linkedin=linkedin_url,
            instagram=instagram_url,
            site=website_url,
            source_url=url,
            source_type=source_type,
            niche=request.niche,
            city=request.city,
            criteria=criteria_text,
            score=self._calculate_score(
                email=emails,
                phone=phones,
                whatsapp=whatsapps,
                site=website_url,
            ),
        )
        self.session.add(lead)
        return lead

    def _detect_source_type(self, url: str, hint: Optional[str]) -> str:
        host = domain(url)
        if "linkedin.com" in host:
            return "linkedin"
        if "instagram.com" in host:
            return "instagram"
        if host.startswith("maps.google.") or "google." in host and "maps" in host:
            return "maps"
        if host.endswith(".google.com"):
            return "maps"
        if hint in {"maps", "linkedin", "instagram"}:
            return hint
        return "web"

    def _join_contacts(self, values: Optional[Iterable[str]]) -> Optional[str]:
        if not values:
            return None
        cleaned = {value.strip() for value in values if value and value.strip()}
        if not cleaned:
            return None
        return ", ".join(sorted(cleaned))

    def _merge_values(self, current: Optional[str], new: Optional[str]) -> Optional[str]:
        if not current:
            return new
        if not new:
            return current
        current_set = {value.strip() for value in current.split(",") if value.strip()}
        new_set = {value.strip() for value in new.split(",") if value.strip()}
        merged = sorted(current_set.union(new_set))
        if not merged:
            return None
        return ", ".join(merged)

    def _calculate_score(
        self,
        *,
        email: Optional[str],
        phone: Optional[str],
        whatsapp: Optional[str],
        site: Optional[str],
    ) -> int:
        score = 0
        if self._has_value(email):
            score += 2
        if self._has_value(phone):
            score += 1
        if self._has_value(whatsapp):
            score += 1
        if self._has_value(site):
            score += 1
        return score

    @staticmethod
    def _has_value(value: Optional[str]) -> bool:
        return bool(value and value.strip())


async def run_pipeline(
    request: SearchRequest,
    session: Session,
    gemini_api_key: Optional[str],
    programmable_search: Optional[ProgrammableSearch] = None,
) -> list[Lead]:
    """Orchestrate all agents to fetch and persist leads."""
    query_generator = QueryGenerator(gemini_api_key)
    queries = query_generator.generate_queries(request)
    if not queries:
        return []

    search_client = programmable_search or ProgrammableSearch()
    collector = SearchCollector(search_client)
    search_results = collector.collect(queries, max_results=request.max_results)
    if not search_results:
        return []

    extractor = DataExtractor()
    enriched_results = await extractor.enrich(search_results)
    if not enriched_results:
        return []

    persister = Persister(session)
    leads = persister.persist(enriched_results, request)
    return leads
