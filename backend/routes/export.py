"""
Pharmalyx — Export & Validation Routes.

Endpoints for report pre-PDF validation, BibTeX export, and CSV download.
"""

from __future__ import annotations

import csv
import io
import logging

from fastapi import APIRouter, HTTPException, Depends, Response
from fastapi.responses import StreamingResponse

from models.schemas import QueryResponse, ReportValidationResult

logger = logging.getLogger("pharmalyx.export")

router = APIRouter(prefix="/api/v1/export", tags=["Export & Reporting"])


@router.post("/validate", response_model=ReportValidationResult)
async def validate_report_for_pdf(response_payload: dict):
    """
    Validate a research response payload before allowing PDF generation.
    Checks molecule grounding, target indication, evidence presence, and required sections.
    """
    missing = []
    warnings = []

    molecule = response_payload.get("primary_molecule", "")
    molecule_identified = response_payload.get("molecule_identified", False)
    target_ind = response_payload.get("target_indication", "")
    cards = response_payload.get("evidence_cards", [])
    summary = response_payload.get("main_summary", response_payload.get("response_text", ""))

    if not molecule or molecule == "Unspecified Molecule":
        warnings.append("No specific approved molecule was identified in the research query.")
        missing.append("primary_molecule")

    if not target_ind or target_ind == "Unspecified Indication":
        warnings.append("Target indication was not specified.")
        missing.append("target_indication")

    if not cards:
        warnings.append("No evidence cards exist for this report.")
        missing.append("evidence_cards")

    if not summary:
        warnings.append("Executive summary content is missing.")
        missing.append("main_summary")

    is_valid = len(missing) == 0

    return ReportValidationResult(
        is_valid=is_valid,
        molecule_identified=molecule_identified,
        primary_molecule=molecule,
        target_indication=target_ind,
        missing_fields=missing,
        validation_warnings=warnings,
    )


@router.post("/csv")
async def export_csv(response_payload: dict):
    """Export evidence cards as a downloadable CSV file."""
    try:
        csv_rows = response_payload.get("csv_rows", [])
        if not csv_rows:
            cards = response_payload.get("evidence_cards", [])
            csv_rows = [
                {
                    "Title": c.get("title", ""),
                    "Authors": c.get("authors_short", ""),
                    "Year": c.get("year", 0),
                    "Journal": c.get("journal", ""),
                    "PMID": c.get("pmid", ""),
                    "DOI": c.get("doi", ""),
                    "Study Type": c.get("study_type", ""),
                    "EQS Score": c.get("eqs_score", 0.0),
                    "Source": c.get("source", ""),
                    "Is Simulated": c.get("is_simulated", False),
                    "URL": c.get("url", ""),
                }
                for c in cards
            ]

        output = io.StringIO()
        if csv_rows:
            writer = csv.DictWriter(output, fieldnames=list(csv_rows[0].keys()))
            writer.writeheader()
            writer.writerows(csv_rows)

        output.seek(0)
        return StreamingResponse(
            io.BytesIO(output.getvalue().encode("utf-8")),
            media_type="text/csv",
            headers={"Content-Disposition": 'attachment; filename="pharmalyx_evidence.csv"'},
        )
    except Exception as e:
        logger.error("CSV export failed: %s", e)
        raise HTTPException(status_code=500, detail=f"Export failed: {str(e)}")


@router.post("/bibtex")
async def export_bibtex(response_payload: dict):
    """Export evidence cards as a BibTeX file."""
    bibtex_str = response_payload.get("bibtex", "")
    if not bibtex_str:
        return Response(content="% No citations available", media_type="text/plain")

    return Response(
        content=bibtex_str,
        media_type="application/x-bibtex",
        headers={"Content-Disposition": 'attachment; filename="pharmalyx_citations.bib"'},
    )
