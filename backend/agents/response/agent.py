"""
Agent 6: Response Generation Agent (RGA).

Final agent in the pipeline. Assembles outputs of all prior agents into
the final QueryResponse payload, attaches source health statuses, and performs
strict pre-export PDF validation checks.
"""

from __future__ import annotations

import json
import time
import logging
from typing import Any

from models.schemas import (
    StructuredQuery, RankedDocument, ContradictionReport,
    EvidenceSummary, EvidenceCard, ContradictionAlert,
    QueryResponse, EQSComponents, Severity, ReportValidationResult,
)
from services.gemini_service import GeminiService

logger = logging.getLogger("pharmalyx.agent.response")

RGA_SYSTEM_PROMPT = """You are Pharmalyx, an AI-powered pharmaceutical research
intelligence assistant. You respond to pharmaceutical researchers,
drug discovery scientists, and clinical research analysts.

PRIMARY MOLECULE: {primary_molecule} (Identified: {molecule_identified})
TARGET INDICATION: {target_indication}

SESSION CONTEXT:
  Query: {user_query}
  Intent: {intent}
  Conversation history (last 5 turns): {conversation_history}

PIPELINE OUTPUTS:
  Executive Summary: {executive_summary}
  Clinical Synthesis: {clinical_synthesis}
  Top ranked documents: {top_docs_brief}
  Contradictions flagged ({contra_count}): {contradiction_alerts}
  Evidence strength: {evidence_strength}
  Repurposing Recommendation: {recommendation}

Generate a JSON response with these fields:
{{
  "response_text": "Your full, executive-level research response formatted in Markdown with clear headers for Executive Summary, Clinical Evidence, Patent & FTO, Market & Regulatory, and Final Recommendation. Include inline citations [Author, Year, PMID]. Begin with a direct 1-2 sentence answer explicitly naming {primary_molecule} and {target_indication}.",
  "follow_up_suggestions": ["string", "string", "string"]
}}

RULES:
- REMAIN MOLECULE-CENTRIC TO {primary_molecule}.
- Do NOT make prescriptive clinical recommendations.
- Include "⚠ CONFLICTING EVIDENCE" section if contradictions exist.
- Return ONLY valid JSON."""


class ResponseGenerationAgent:
    """Agent 6: Assembles final QueryResponse and validates report completeness."""

    def __init__(self, gemini: GeminiService):
        self.gemini = gemini

    async def process(
        self,
        original_query: str,
        sq: StructuredQuery,
        ranked_documents: list[RankedDocument],
        contradiction_report: ContradictionReport,
        evidence_summary: EvidenceSummary,
        conversation_history: list[dict] | None = None,
        session_id: str = "",
        source_statuses: dict[str, str] | None = None,
    ) -> QueryResponse:
        start = time.time()
        g = sq.grounding
        logger.info("RGA assembling final response for molecule='%s'", g.primary_molecule)

        # Build evidence cards
        evidence_cards = self._build_evidence_cards(
            ranked_documents[:20], contradiction_report
        )

        # Build contradiction alerts
        contradiction_alerts = self._build_contradiction_alerts(contradiction_report)

        # Generate response text via Gemini
        top_docs_brief = []
        for i, d in enumerate(ranked_documents[:10]):
            first_author = d.authors[0].split()[0] if d.authors else "Unknown"
            sim_tag = " (Simulated)" if d.is_simulated else ""
            top_docs_brief.append(
                f"[{i+1}] {first_author} et al. ({d.publication_year or 'N/A'}) "
                f"\"{d.title[:80]}\" - {d.study_type}{sim_tag}, EQS={d.eqs_score:.3f}"
            )

        contra_alert_text = "None"
        if contradiction_report.contradiction_alert:
            lines = []
            for p in contradiction_report.contradiction_pairs[:5]:
                lines.append(
                    f"- {p.shared_entity}: \"{p.claim_1_text[:80]}...\" vs "
                    f"\"{p.claim_2_text[:80]}...\" [ContraScore={p.contra_score}]"
                )
            contra_alert_text = "\n".join(lines)

        history_str = json.dumps(conversation_history[-5:] if conversation_history else [], indent=2)

        prompt = RGA_SYSTEM_PROMPT.format(
            primary_molecule=g.primary_molecule,
            molecule_identified=str(g.molecule_identified),
            target_indication=g.target_indication,
            user_query=original_query,
            intent=g.user_intent.value,
            conversation_history=history_str,
            executive_summary=evidence_summary.executive_summary[:800],
            clinical_synthesis=evidence_summary.clinical_evidence_synthesis[:800],
            top_docs_brief="\n".join(top_docs_brief),
            contra_count=contradiction_report.contradiction_count,
            contradiction_alerts=contra_alert_text,
            evidence_strength=evidence_summary.evidence_strength.value,
            recommendation=evidence_summary.final_decision_recommendation,
        )

        try:
            result = await self.gemini.generate_json(
                system_prompt=prompt,
                user_prompt=original_query,
                temperature=0.4,
            )
            response_text = result.get("response_text", evidence_summary.executive_summary)
            follow_ups = result.get("follow_up_suggestions", [])
        except Exception as e:
            logger.warning("RGA Gemini generation failed (%s), using summary text fallback", e)
            response_text = self._build_markdown_fallback(g, evidence_summary)
            follow_ups = []

        if not follow_ups or len(follow_ups) < 3:
            follow_ups = self._generate_default_followups(g)

        # Pre-export Validation Check
        validation = self.validate_report_for_export(
            grounding=g,
            summary=evidence_summary,
            cards=evidence_cards,
        )

        # Build BibTeX & CSV
        bibtex = self._generate_bibtex(ranked_documents[:10])
        csv_rows = self._generate_csv_rows(ranked_documents[:20])

        elapsed = int((time.time() - start) * 1000)

        response = QueryResponse(
            primary_molecule=g.primary_molecule,
            target_indication=g.target_indication,
            molecule_identified=g.molecule_identified,
            response_text=response_text,
            intent_label=g.user_intent.value,
            entity_labels=[e.canonical_name or e.entity_text for e in sq.entities],
            evidence_cards=evidence_cards,
            contradiction_alerts=contradiction_alerts,
            follow_up_suggestions=follow_ups[:3],
            evidence_strength=evidence_summary.evidence_strength.value,
            evidence_strength_rationale=evidence_summary.evidence_strength_rationale,
            evidence_summary=evidence_summary,
            main_summary=evidence_summary.executive_summary,
            key_findings=evidence_summary.key_findings,
            study_populations=evidence_summary.study_populations,
            methodological_limitations=evidence_summary.methodological_limitations,
            recommended_readings=evidence_summary.recommended_readings,
            source_statuses=source_statuses or {},
            total_sources_retrieved=len(ranked_documents),
            sources_analysed=min(len(ranked_documents), 10),
            processing_time_ms=elapsed,
            session_id=session_id,
            is_valid_for_pdf=validation.is_valid,
            validation_warnings=validation.validation_warnings,
            bibtex=bibtex,
            csv_rows=csv_rows,
        )

        logger.info("RGA complete: valid_for_pdf=%s (%d warnings) in %dms",
                    response.is_valid_for_pdf, len(response.validation_warnings), elapsed)
        return response

    def validate_report_for_export(
        self,
        grounding: Any,
        summary: EvidenceSummary,
        cards: list[EvidenceCard],
    ) -> ReportValidationResult:
        """Validate report completeness before allowing PDF export."""
        warnings = []
        missing = []

        if not grounding.molecule_identified:
            warnings.append("No specific molecule identified in the research query.")
            missing.append("primary_molecule")

        if grounding.target_indication == "Unspecified Indication":
            warnings.append("Target indication was not clearly specified.")
            missing.append("target_indication")

        if not cards:
            warnings.append("No evidence documents retrieved.")
            missing.append("evidence_cards")

        if not summary.executive_summary:
            warnings.append("Executive summary section is empty.")
            missing.append("executive_summary")

        is_valid = len(missing) == 0 or (len(missing) == 1 and missing[0] == "primary_molecule")

        return ReportValidationResult(
            is_valid=is_valid,
            molecule_identified=grounding.molecule_identified,
            primary_molecule=grounding.primary_molecule,
            target_indication=grounding.target_indication,
            missing_fields=missing,
            validation_warnings=warnings,
        )

    def _build_evidence_cards(
        self,
        ranked_docs: list[RankedDocument],
        contradiction_report: ContradictionReport,
    ) -> list[EvidenceCard]:
        contra_doc_ids: dict[str, str] = {}
        for pair in contradiction_report.contradiction_pairs:
            badge = f"⚠ Conflicts with {pair.claim_2_source[:30]}"
            if pair.claim_1_pmid:
                contra_doc_ids[pair.claim_1_pmid] = badge
            badge2 = f"⚠ Conflicts with {pair.claim_1_source[:30]}"
            if pair.claim_2_pmid:
                contra_doc_ids[pair.claim_2_pmid] = badge2

        cards: list[EvidenceCard] = []
        for doc in ranked_docs:
            first_author = doc.authors[0].split()[0] if doc.authors else "Unknown"
            authors_short = f"{first_author} et al." if len(doc.authors) > 1 else first_author
            has_contra = doc.pmid in contra_doc_ids if doc.pmid else False

            cards.append(EvidenceCard(
                doc_id=doc.doc_id,
                title=doc.title,
                authors_short=authors_short,
                journal=doc.journal or "",
                year=doc.publication_year or 0,
                pmid=doc.pmid,
                doi=doc.doi,
                url=doc.url,
                abstract_excerpt=doc.abstract[:300] if doc.abstract else "",
                study_type=doc.study_type,
                eqs_score=doc.eqs_score,
                eqs_components=doc.eqs_components,
                source=doc.source.value,
                is_simulated=doc.is_simulated,
                has_contradiction=has_contra,
                contradiction_badge=contra_doc_ids.get(doc.pmid, "") if doc.pmid else None,
            ))
        return cards

    def _build_contradiction_alerts(
        self, report: ContradictionReport
    ) -> list[ContradictionAlert]:
        alerts: list[ContradictionAlert] = []
        for pair in report.contradiction_pairs[:10]:
            severity = Severity.HIGH if pair.contra_score >= 0.85 else (
                Severity.MEDIUM if pair.contra_score >= 0.72 else Severity.LOW
            )
            alerts.append(ContradictionAlert(
                severity=severity,
                entity=pair.shared_entity,
                headline=f"Conflicting evidence on {pair.shared_entity}",
                claim_1_excerpt=pair.claim_1_text[:200],
                claim_1_source=pair.claim_1_source,
                claim_2_excerpt=pair.claim_2_text[:200],
                claim_2_source=pair.claim_2_source,
                contra_score=pair.contra_score,
                explanation=pair.explanation,
            ))
        return alerts

    def _generate_default_followups(self, g: Any) -> list[str]:
        mol = g.primary_molecule
        ind = g.target_indication
        if g.molecule_identified:
            return [
                f"What are the active Phase 3 clinical trials for {mol} in {ind}?",
                f"What is the patent expiry timeline and FTO status for {mol}?",
                f"What are the primary drug interactions for {mol}?",
            ]
        return [
            "What clinical trials are currently active in this indication?",
            "Are there contradictory findings in recent meta-analyses?",
            "What FDA regulatory pathways apply to this therapy area?",
        ]

    def _build_markdown_fallback(self, g: Any, s: EvidenceSummary) -> str:
        mol = g.primary_molecule
        ind = g.target_indication
        return f"""# Repurposing Assessment: {mol} for {ind}

## Executive Summary
{s.executive_summary or 'No executive summary generated.'}

## Clinical Evidence & Trials
{s.clinical_evidence_synthesis or 'No clinical synthesis available.'}

## Patent & Market Opportunity
{s.patent_ip_landscape or 'Patent data unavailable.'}

## Final Recommendation
{s.final_decision_recommendation or 'GO WITH CAUTION — detailed analysis pending.'}
"""

    def _generate_bibtex(self, docs: list[RankedDocument]) -> str:
        entries = []
        for i, doc in enumerate(docs):
            if not doc.pmid and not doc.doi:
                continue
            first_author = doc.authors[0].split()[0] if doc.authors else "Unknown"
            key = f"{first_author.lower()}{doc.publication_year or 'nd'}_{i}"
            entry = f"@article{{{key},\n"
            entry += f"  title = {{{doc.title}}},\n"
            if doc.authors:
                entry += f"  author = {{{' and '.join(doc.authors[:5])}}},\n"
            if doc.journal:
                entry += f"  journal = {{{doc.journal}}},\n"
            if doc.publication_year:
                entry += f"  year = {{{doc.publication_year}}},\n"
            if doc.pmid:
                entry += f"  pmid = {{{doc.pmid}}},\n"
            if doc.doi:
                entry += f"  doi = {{{doc.doi}}},\n"
            entry += "}\n"
            entries.append(entry)
        return "\n".join(entries)

    def _generate_csv_rows(self, docs: list[RankedDocument]) -> list[dict]:
        rows = []
        for doc in docs:
            first_author = doc.authors[0] if doc.authors else "Unknown"
            rows.append({
                "Title": doc.title,
                "Authors": first_author,
                "Year": doc.publication_year,
                "Journal": doc.journal or "",
                "PMID": doc.pmid or "",
                "DOI": doc.doi or "",
                "Study Type": doc.study_type,
                "EQS Score": doc.eqs_score,
                "Source": doc.source.value,
                "Is Simulated": doc.is_simulated,
                "URL": doc.url,
            })
        return rows
