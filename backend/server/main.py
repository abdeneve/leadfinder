"""FastAPI application entrypoint for the LeadFinder backend."""

from __future__ import annotations

import csv
import io
import os
from datetime import datetime

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .db import Base, engine, get_db
from .models import Lead
from .places_enricher import PlacesEnricher
from .pipeline import run_pipeline
from .programmable_search import ProgrammableSearch
from .schemas import LeadRead, SearchRequest, SearchResponse

# Ensure database tables exist on application startup.
Base.metadata.create_all(bind=engine)

# Load environment variables from a local .env file when available.
load_dotenv()

ALLOWED_ORIGINS_ENV = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000")
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in ALLOWED_ORIGINS_ENV.split(",")
    if origin.strip()
] or ["*"]

app = FastAPI(title="LeadFinder API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

USE_CREW_PIPELINE = os.getenv("USE_CREW_PIPELINE", "").lower() in {
    "1",
    "true",
    "yes",
    "on",
}
ENABLE_PLACES_ENRICHMENT = os.getenv("ENABLE_PLACES_ENRICHMENT", "").lower() in {
    "1",
    "true",
    "yes",
    "on",
}
GOOGLE_PLACES_API_KEY = os.getenv("GOOGLE_PLACES_API_KEY")


@app.get("/api/health")
def health() -> dict[str, str]:
    """Simple health check endpoint."""
    return {"status": "ok"}


@app.post("/api/search", response_model=SearchResponse)
async def search_leads(
    request: SearchRequest,
    gemini_api_key: str = Header(..., alias="X-GEMINI-API-KEY"),
    db: Session = Depends(get_db),
) -> SearchResponse:
    """Trigger the lead generation pipeline for the current request."""
    google_api_key = os.getenv("GOOGLE_CSE_API_KEY")
    google_cx = os.getenv("GOOGLE_CSE_CX")

    if not google_api_key or not google_cx:
        raise HTTPException(
            status_code=500,
            detail="Google Programmable Search credentials not configured.",
        )

    try:
        programmable_search = ProgrammableSearch(api_key=google_api_key, cse_id=google_cx)
    except ValueError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    pipeline_kwargs = {
        "request": request,
        "session": db,
        "gemini_api_key": gemini_api_key,
        "programmable_search": programmable_search,
    }

    if USE_CREW_PIPELINE:
        try:
            from .crew_pipeline import run_pipeline_with_crew
        except ImportError as exc:  # pragma: no cover - dependency misconfiguration
            raise HTTPException(
                status_code=500,
                detail="CrewAI pipeline não disponível. Verifique dependências.",
            ) from exc

        leads = await run_pipeline_with_crew(**pipeline_kwargs)
    else:
        leads = await run_pipeline(**pipeline_kwargs)

    lead_payload = [LeadRead.model_validate(lead) for lead in leads]

    return SearchResponse(
        leads=lead_payload,
        total=len(lead_payload),
        query=request.objective,
    )


@app.get("/api/leads", response_model=SearchResponse)
def list_leads(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db),
) -> SearchResponse:
    """Return a paginated list of leads stored in the database."""
    offset = (page - 1) * page_size
    stmt = (
        select(Lead)
        .order_by(Lead.score.desc(), Lead.created_at.desc())
        .offset(offset)
        .limit(page_size)
    )
    leads = db.execute(stmt).scalars().all()
    total = db.execute(select(func.count(Lead.id))).scalar_one()

    lead_payload = [LeadRead.model_validate(lead) for lead in leads]

    return SearchResponse(
        leads=lead_payload,
        total=total,
        query=None,
    )


@app.get("/api/export.csv", response_class=Response)
def export_leads_csv(db: Session = Depends(get_db)) -> Response:
    """Export all leads as a CSV file."""
    stmt = select(Lead).order_by(Lead.created_at.desc())
    leads = db.execute(stmt).scalars().all()

    fieldnames = [column.name for column in Lead.__table__.columns]
    csv_buffer = io.StringIO()
    writer = csv.DictWriter(csv_buffer, fieldnames=fieldnames)
    writer.writeheader()

    for lead in leads:
        row = {}
        for field in fieldnames:
            value = getattr(lead, field, "")
            if isinstance(value, datetime):
                row[field] = value.isoformat()
            elif value is None:
                row[field] = ""
            else:
                row[field] = value
        writer.writerow(row)

    csv_buffer.seek(0)

    return Response(
        content=csv_buffer.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads_export.csv"},
    )


@app.post("/api/enrich/places")
async def enrich_places(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, int]:
    """Optionally enrich Google Maps leads using Places Details API."""
    if not ENABLE_PLACES_ENRICHMENT:
        raise HTTPException(status_code=404, detail="Places enrichment is disabled.")

    if not GOOGLE_PLACES_API_KEY:
        raise HTTPException(
            status_code=500, detail="Google Places API key not configured."
        )

    stmt = (
        select(Lead)
        .where(Lead.source_type.in_(["maps", "googlemaps"]))
        .order_by(Lead.updated_at.asc())
        .limit(limit)
    )
    leads = db.execute(stmt).scalars().all()

    if not leads:
        return {"attempted": 0, "updated": 0}

    enricher = PlacesEnricher(api_key=GOOGLE_PLACES_API_KEY)
    updated = await enricher.enrich(leads, db)

    return {"attempted": len(leads), "updated": updated}
