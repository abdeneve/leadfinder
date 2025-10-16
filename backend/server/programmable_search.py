"""Wrapper around Google Programmable Search API."""

from __future__ import annotations

import os
from typing import Any, Optional

from googleapiclient.discovery import build


class ProgrammableSearch:
    """Helper class to interact with Google Programmable Search."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        cse_id: Optional[str] = None,
    ) -> None:
        self.api_key = api_key or os.getenv("GOOGLE_CSE_API_KEY")
        self.cse_id = cse_id or os.getenv("GOOGLE_CSE_CX")
        if not self.api_key or not self.cse_id:
            raise ValueError("Google CSE credentials are missing")
        self._service = build("customsearch", "v1", developerKey=self.api_key)

    def search(self, query: str, start: int = 1, num: int = 10) -> list[dict[str, Any]]:
        """Execute a search query and return the items from the response."""
        response = (
            self._service.cse()  # type: ignore[attr-defined]
            .list(q=query, cx=self.cse_id, start=start, num=num)
            .execute()
        )
        return response.get("items", [])
