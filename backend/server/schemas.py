"""Pydantic schemas used across the lead finder backend."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import AliasChoices, BaseModel, ConfigDict, Field


class SearchRequest(BaseModel):
    """Payload describing the desired lead search parameters."""

    model_config = ConfigDict(populate_by_name=True)

    objective: Optional[str] = Field(
        None,
        description="High-level description of the lead generation goal. Optional when using predefined templates.",
    )
    niche: Optional[str] = Field(
        None,
        description="Industry or market segment to prioritize.",
    )
    city: Optional[str] = Field(
        None,
        description="Target city or region for the search.",
    )
    criteria: Optional[str] = Field(
        None,
        description="Additional filtering instructions or heuristics.",
    )
    max_results: int = Field(
        25,
        ge=1,
        le=200,
        description="Maximum number of leads the agents should return.",
        validation_alias=AliasChoices("max_results", "page_size"),
    )


class LeadRead(BaseModel):
    """Lead representation returned to API clients."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: Optional[str] = None
    company: Optional[str] = None
    phone: Optional[str] = None
    whatsapp: Optional[str] = None
    email: Optional[str] = None
    linkedin: Optional[str] = None
    instagram: Optional[str] = None
    site: Optional[str] = None
    source_url: str
    source_type: Optional[str] = None
    niche: Optional[str] = None
    city: Optional[str] = None
    criteria: Optional[str] = None
    score: int = 0
    created_at: datetime
    updated_at: datetime


class SearchResponse(BaseModel):
    """Response wrapper returned by the search endpoint."""

    leads: list[LeadRead]
    total: int = Field(
        ...,
        description="Total number of leads returned.",
    )
    query: Optional[str] = Field(
        None,
        description="Final search query executed by the agent pipeline.",
    )
