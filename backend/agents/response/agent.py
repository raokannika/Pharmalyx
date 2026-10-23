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
    IntentType,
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
        retrieval_stats: Any = None,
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

        if not ranked_documents:
            logger.info("Zero evidence documents retrieved. Generating grounded response text.")
            response_text = self._build_markdown_fallback(
                g, evidence_summary, sq, ranked_documents, contradiction_report,
                source_statuses=source_statuses, retrieval_stats=retrieval_stats
            )
            follow_ups = self._generate_default_followups(g, sq)
        else:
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
                response_text = self._build_markdown_fallback(
                    g, evidence_summary, sq, ranked_documents, contradiction_report,
                    source_statuses=source_statuses, retrieval_stats=retrieval_stats
                )
                follow_ups = []

            if not follow_ups or len(follow_ups) < 3:
                follow_ups = self._generate_default_followups(g, sq)

        # Pre-export Validation Check
        validation = self.validate_report_for_export(
            grounding=g,
            summary=evidence_summary,
            cards=evidence_cards,
            user_intent=sq.grounding.user_intent,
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
            relaxation_applied=getattr(retrieval_stats, "relaxation_applied", False) if retrieval_stats else False,
            relaxation_notes=getattr(retrieval_stats, "relaxation_notes", "") if retrieval_stats else "",
        )

        logger.info("RGA complete: valid_for_pdf=%s (%d warnings) in %dms",
                    response.is_valid_for_pdf, len(response.validation_warnings), elapsed)
        return response

    def validate_report_for_export(
        self,
        grounding: Any,
        summary: EvidenceSummary,
        cards: list[EvidenceCard],
        user_intent: Any = None,
    ) -> ReportValidationResult:
        """Validate report completeness before allowing PDF export."""
        warnings = []
        missing = []

        if not grounding.molecule_identified:
            warnings.append("No specific molecule identified in the research query.")
            missing.append("primary_molecule")

        if grounding.target_indication == "Unspecified Indication":
            intent_val = getattr(user_intent, "value", str(user_intent)) if user_intent else ""
            if intent_val == "Drug Repurposing" or (hasattr(user_intent, "name") and user_intent.name == "DRUG_REPURPOSING"):
                warnings.append("Target indication was not clearly specified for drug repurposing.")
                missing.append("target_indication")
            else:
                warnings.append("Target indication was not specified (broad / general scope).")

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
                final_rank_score=doc.final_rank_score or doc.eqs_score,
                relevance_tier=doc.relevance_tier,
                relevance_label=doc.relevance_label,
                query_relevance_score=doc.query_relevance_score,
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
                endpoint=pair.endpoint,
                difference_summary=pair.difference_summary,
                conflict_nature=pair.conflict_nature,
            ))
        return alerts

    def _generate_default_followups(self, g: Any, sq: StructuredQuery | None = None) -> list[str]:
        mol = g.primary_molecule
        ind = g.target_indication
        has_ind = ind and ind not in ("Unspecified Indication", "None", "")
        if g.molecule_identified:
            if sq and sq.comparison_mode and sq.comparison_entities:
                comp = sq.comparison_entities[0]
                return [
                    f"What head-to-head clinical trials compare {mol} directly with {comp}?",
                    f"How do the adverse event and tolerability profiles of {mol} and {comp} differ?",
                    f"What is the comparative cost-effectiveness and market positioning between {mol} and {comp}?",
                ]
            if has_ind:
                return [
                    f"What are the active Phase 3 clinical trials for {mol} in {ind}?",
                    f"What is the patent expiry timeline and FTO status for {mol}?",
                    f"What are the primary drug interactions for {mol}?",
                ]
            return [
                f"What are the most common adverse events and contraindications reported for {mol}?",
                f"What is the pharmacological mechanism of action and primary receptor target of {mol}?",
                f"What active clinical trials are investigating {mol} across indications?",
            ]
        return [
            "What clinical trials are currently active in this indication?",
            "Are there contradictory findings in recent meta-analyses?",
            "What FDA regulatory pathways apply to this therapy area?",
        ]

    def _build_markdown_fallback(
        self,
        g: Any,
        s: EvidenceSummary,
        sq: StructuredQuery | None = None,
        ranked_docs: list[RankedDocument] | None = None,
        contradiction_report: ContradictionReport | None = None,
        source_statuses: dict[str, str] | None = None,
        retrieval_stats: Any = None,
    ) -> str:
        mol = g.primary_molecule
        ind = g.target_indication
        intent = sq.grounding.user_intent if sq else (getattr(g, "user_intent", None) or IntentType.GENERAL_SUMMARY)
        has_ind = ind and ind not in ("Unspecified Indication", "None", "")
        docs = ranked_docs or []

        # Check for established indication vs de novo repurposing
        is_established = False
        if has_ind:
            established_pairs = {
                "sotorasib": ["non-small cell lung cancer", "non-small-cell lung cancer", "nsclc", "kras g12c", "lung cancer", "lung adenocarcinoma"],
                "amg 510": ["non-small cell lung cancer", "non-small-cell lung cancer", "nsclc", "kras g12c", "lung cancer", "lung adenocarcinoma"],
                "lumakras": ["non-small cell lung cancer", "non-small-cell lung cancer", "nsclc", "kras g12c", "lung cancer", "lung adenocarcinoma"],
                "adagrasib": ["non-small cell lung cancer", "non-small-cell lung cancer", "nsclc", "kras g12c", "lung cancer"],
                "krazati": ["non-small cell lung cancer", "non-small-cell lung cancer", "nsclc", "kras g12c", "lung cancer"],
                "montelukast": ["asthma", "allergic rhinitis", "bronchospasm"],
                "metformin": ["type 2 diabetes", "diabetes", "hyperglycemia", "t2d", "t2dm"],
                "atorvastatin": ["hypercholesterolemia", "dyslipidemia", "cardiovascular disease", "lipid"],
                "aspirin": ["pain", "fever", "inflammation", "cardiovascular prophylaxis", "thrombosis"],
                "pembrolizumab": ["melanoma", "nsclc", "lung cancer", "hodgkin lymphoma"],
                "propranolol": ["hypertension", "angina", "arrhythmia", "infantile hemangioma", "migraine"],
                "donepezil": ["alzheimer", "dementia"],
                "sildenafil": ["erectile dysfunction", "pulmonary arterial hypertension", "pah"],
                "losartan": ["hypertension", "diabetic nephropathy"],
                "omeprazole": ["gerd", "peptic ulcer", "acid reflux"],
            }
            m_lower = mol.lower().strip()
            i_lower = ind.lower().strip()
            for established_mol, keywords in established_pairs.items():
                if established_mol in m_lower and any(kw in i_lower for kw in keywords):
                    is_established = True
                    break

        # Determine Report Title
        query_text = (sq.pubmed_query_string or " ".join(e.canonical_name or e.entity_text for e in sq.entities)).lower() if sq else ""
        is_safety_query = intent == IntentType.CONTRADICTION_CHECK or any(w in query_text for w in ["safety", "adverse", "risk", "side effect", "toxic", "tolerability"])

        if intent == IntentType.DRUG_COMPARISON and sq and sq.comparison_entities:
            comp_str = ", ".join(sq.comparison_entities)
            title = f"Comparative Evidence Analysis: {mol} vs {comp_str}" + (f" in {ind}" if has_ind else "")
        elif intent == IntentType.DRUG_INTERACTION:
            title = f"Mechanism of Action & Interaction Profile: {mol}" + (f" in {ind}" if has_ind else "")
        elif is_safety_query:
            title = f"Safety & Adverse Effect Assessment: {mol}" + (f" in {ind}" if has_ind else "")
        elif intent == IntentType.CLINICAL_TRIAL:
            title = f"Clinical Trial Evidence Briefing: {mol}" + (f" in {ind}" if has_ind else "")
        elif is_established:
            title = f"Clinical Evidence & Indication Review: {mol} for {ind}"
        elif not has_ind or intent == IntentType.GENERAL_SUMMARY:
            title = f"Drug Intelligence & Evidence Overview: {mol}"
        else:
            title = f"Drug Repurposing Assessment: {mol} for {ind}"


        # Evidence accounting: distinguish retrieved records, unique sources, unique studies,
        # records used for primary synthesis, and safety-relevant records.
        retrieved_count = len(docs)
        unique_sources = set()
        study_identifiers = set()
        for d in docs:
            src = getattr(d, "source", None)
            src_str = src.value if hasattr(src, "value") else str(src or "unknown")
            unique_sources.add(src_str)
            sid = getattr(d, "nct_id", None) or getattr(d, "pmid", None) or getattr(d, "doi", None) or getattr(d, "doc_id", None)
            if sid:
                study_identifiers.add(str(sid).strip().lower())

        unique_sources_count = len(unique_sources)
        unique_studies_count = getattr(s, "unique_studies_count", 0) or len(study_identifiers)
        synthesized_count = getattr(s, "primary_synthesis_count", 0) or min(len(docs), 12)
        safety_count = getattr(s, "safety_relevant_count", 0)

        cited_sources = {
            str(
                getattr(d, "pmid", None)
                or getattr(d, "doi", None)
                or getattr(d, "nct_id", None)
                or getattr(d, "title", None)
                or ""
            ).strip().lower()
            for d in docs[:synthesized_count]
            if (
                getattr(d, "pmid", None)
                or getattr(d, "doi", None)
                or getattr(d, "nct_id", None)
                or getattr(d, "title", None)
            )
        }
        cited_count = len(cited_sources)

        # Bioequivalence / Healthy Volunteer PK audit
        bioeq_docs = [
            d for d in docs
            if (
                "bioequivalence" in (getattr(d, "relevance_label", "") or "").lower()
                or "indirect bioequivalence" in (getattr(d, "relevance_label", "") or "").lower()
                or (
                    "bioequivalence" in (getattr(d, "title", "") or "").lower()
                    and "healthy" in (getattr(d, "abstract", "") or "").lower()
                )
            )
        ]

        bioeq_note = ""
        if bioeq_docs:
            bioeq_lines = [
                f"- **[{getattr(d, 'pmid', None) or getattr(d, 'nct_id', None) or 'Doc'}]** "
                f"{getattr(d, 'title', 'Untitled')} (Healthy Volunteer PK / Bioequivalence). "
                "*Note: Classified as indirect evidence; does not replace patient outcome studies.*"
                for d in bioeq_docs[:3]
            ]
            bioeq_note = (
                "\n\n### Indirect Pharmacokinetic / Bioequivalence Evidence\n"
                + "\n".join(bioeq_lines)
            )


        # Section 1: Executive Summary
        exec_text = s.executive_summary or "No executive summary generated."
        evidence_accounting_block = (
            f"\n\n*Evidence Accounting: {retrieved_count} record(s) supplied to response generation | "
            f"{synthesized_count} record(s) considered for primary synthesis | "
            f"{cited_count} distinct source record(s) represented in the response-stage evidence set.*"
        )
        if unique_studies_count > 0 or safety_count > 0:
            evidence_accounting_block += (
                f"\n*Study Provenance Accounting: {unique_sources_count} distinct source(s) | "
                f"{unique_studies_count} unique study identifier(s) | "
                f"{safety_count} safety-relevant record(s) evaluated.*"
            )


        # Section 2: Molecule & Indication Background
        mol_text = s.molecule_overview or f"{mol} evaluated across indexed biomedical literature."
        app_text = s.current_approved_uses or f"{mol} is indicated for established therapeutic indications."
        sec2 = f"{mol_text}\n\n**Approved Uses & Regulatory Status:**\n{app_text}"

        # Section 3: Clinical Evidence Synthesis
        clin_text = (s.clinical_evidence_synthesis or "No clinical synthesis available.") + bioeq_note

        # Section 4: Key Findings — Grouped by Direct vs Indirect vs Incomplete Evidence
        if s.key_findings:
            direct_kfs = []
            indirect_kfs = []
            incomplete_kfs = []

            for kf in s.key_findings:
                cit_part = f" — *{kf.citation}*" if kf.citation else ""
                lvl_part = f" [{kf.evidence_level}]" if kf.evidence_level else ""
                line = f"- **Finding{lvl_part}:** {kf.finding}{cit_part}"

                if "[Incomplete Finding]" in kf.finding:
                    incomplete_kfs.append(line)
                elif any(p in kf.finding for p in ["[Active Comparator", "[Indirect", "[Background"]):
                    indirect_kfs.append(line)
                else:
                    direct_kfs.append(line)

            sec4_blocks = []
            if direct_kfs:
                sec4_blocks.append("### Direct Primary Evidence Findings\n" + "\n".join(direct_kfs))
            if indirect_kfs:
                sec4_blocks.append("### Related, Comparator & Indirect Evidence\n" + "\n".join(indirect_kfs))
            if incomplete_kfs:
                sec4_blocks.append("### Incomplete / Context-Limited Findings (Excluded from Primary Conclusions)\n" + "\n".join(incomplete_kfs))

            sec4 = "\n\n".join(sec4_blocks) if sec4_blocks else "\n".join(f"- **Finding:** {kf.finding}" for kf in s.key_findings)
        else:
            sec4 = "No structured key findings available in the retrieved records."

        # Section 5: Clinical Trials & Registry Activity
        trials_text = s.ongoing_completed_trials or "No clinical trial registry records available."

        # Section 6: Contradictions & Evidence Consistency
        if contradiction_report and contradiction_report.contradiction_pairs:
            contra_items = []
            for p in contradiction_report.contradiction_pairs[:5]:
                contra_items.append(
                    f"### ⚠️ Conflicting Evidence on {p.shared_entity} (ContraScore: {p.contra_score:.3f})\n"
                    f"- **Compared Endpoint**: {p.endpoint or 'Clinical therapeutic outcomes'}\n"
                    f"- **Finding 1 ({p.claim_1_source})**: \"{p.claim_1_text}\"\n"
                    f"- **Finding 2 ({p.claim_2_source})**: \"{p.claim_2_text}\"\n"
                    f"- **Contextual Differences**: {p.difference_summary or 'Comparable cohorts evaluated without reported dosage or demographic disparities.'}\n"
                    f"- **Conflict Assessment**: {p.conflict_nature or 'Opposing clinical findings reported on comparable evaluation criteria.'}\n"
                    f"- **Detailed Explanation**: {p.explanation}"
                )
            sec6 = "\n\n".join(contra_items)
        elif s.contradictions_uncertainties:
            sec6 = f"**Evidence Consistency Status:**\n{s.contradictions_uncertainties}"
        elif not docs or len(docs) < 2:
            sec6 = "**Evidence Consistency Status:**\nAvailable evidence is insufficient to establish a contradiction: fewer than two evidence records were retrieved for comparative analysis."
        else:
            sec6 = (
                "**Evidence Consistency Status:**\n"
                "No direct contradictions detected among analyzed claims: comparative analysis completed without flagged conflicting endpoints. "
                "*Note: Absence of detected contradictions indicates no opposing findings met the conflict threshold, but does not prove complete agreement across all unanalyzed endpoints.*"
            )

        # Section 7: Safety Profile & Limitations
        risks_text = s.risks_limitations or "Safety risks could not be established from retrieved records."
        limits_text = s.methodological_limitations or "Findings are based on indexed records and abstracts."
        pops_text = s.study_populations or ""
        sec7_parts = [risks_text]
        if pops_text:
            sec7_parts.append(f"**Study Populations & Cohorts:**\n{pops_text}")
        sec7_parts.append(f"**Methodological Limitations:**\n{limits_text}")
        sec7 = "\n\n".join(sec7_parts)

        # Section 8: Patent, FTO & Commercial Intelligence
        patent_text = s.patent_ip_landscape or "Patent data unavailable."
        fto_text = s.fto_considerations or "Freedom-to-operate evaluation unavailable."
        market_text = s.market_opportunity or "Commercial market data unavailable."
        comp_text = s.competitive_landscape or "Competitive landscape data unavailable."
        sec8 = (
            f"**Patent & Exclusivity Landscape:**\n{patent_text}\n\n"
            f"**Freedom to Operate:**\n{fto_text}\n\n"
            f"**Commercial Market Opportunity:**\n{market_text}\n\n"
            f"**Competitive Landscape:**\n{comp_text}"
        )

        # Section 9: Strategic Recommendation & Evidence Strength Factors
        strength_val = getattr(s.evidence_strength, "value", str(s.evidence_strength))
        rationale = s.evidence_strength_rationale or "Evidence strength evaluated from study designs and quality scores."
        rec_text = s.final_decision_recommendation or "GO WITH CAUTION — detailed analysis pending."
        sec9 = (
            f"**Evidence Strength Rating:** {strength_val.upper()}\n\n"
            f"**Evaluation Factors & Rationale:**\n{rationale}\n\n"
            f"**Strategic Recommendation:**\n{rec_text}"
        )

        # References
        ref_lines = []
        if docs:
            for i, doc in enumerate(docs[:synthesized_count], start=1):
                first_author = doc.authors[0].split()[0] if doc.authors else "Unknown"
                et_al = " et al." if doc.authors and len(doc.authors) > 1 else ""
                year_str = f" ({doc.publication_year})" if doc.publication_year else ""
                id_parts = []
                if doc.pmid:
                    id_parts.append(f"PMID: {doc.pmid}")
                if doc.nct_id:
                    id_parts.append(f"NCT: {doc.nct_id}")
                if doc.doi:
                    id_parts.append(f"DOI: {doc.doi}")
                id_str = f" [{', '.join(id_parts)}]" if id_parts else ""
                src_val = doc.source.value if hasattr(doc.source, "value") else str(doc.source)
                ref_lines.append(f"[{i}] {first_author}{et_al}{year_str}. \"{doc.title}\". *{src_val.upper()}*{id_str}.")
        elif s.recommended_readings:
            for i, rr in enumerate(s.recommended_readings, start=1):
                ref_lines.append(f"[{i}] \"{rr.title}\". {rr.citation}")

        references_sec = ""
        if ref_lines:
            references_sec = "\n\n## References & Primary Sources\n" + "\n".join(ref_lines)

        banners = []
        if retrieval_stats and getattr(retrieval_stats, "relaxation_applied", False):
            stage_num = getattr(retrieval_stats, "relaxation_stage", 1)
            r_notes = getattr(retrieval_stats, "relaxation_notes", "")
            banners.append(f"> ℹ️ **Query Relaxation Notice (Stage {stage_num}):** {r_notes}")

        if not docs:
            has_error = False
            if source_statuses:
                error_sources = [src for src, st in source_statuses.items() if st in ("timeout", "error")]
                if error_sources:
                    has_error = True
                    banners.append(
                        f"> ⚠️ **Provider Retrieval Notice:** Upstream biomedical literature services ({', '.join(error_sources).upper()}) "
                        "encountered timeouts or connection errors during this session. "
                        "Findings below reflect deterministic system knowledge rather than full live search results."
                    )
            if not has_error:
                banners.append(
                    f"> ℹ️ **Literature Search Notice:** No indexed biomedical literature or clinical trial records matching '{mol}' "
                    f"and '{ind}' were retrieved under current query parameters. "
                    "Findings reflect established pharmacological context without unsupported external claims."
                )

        banner_text = ("\n\n" + "\n\n".join(banners) + "\n\n") if banners else "\n\n"

        return f"""# {title}{banner_text}## 1. Executive Summary
{exec_text}{evidence_accounting_block}

## 2. Molecule & Indication Background
{sec2}

## 3. Clinical Evidence Synthesis
{clin_text}

## 4. Key Findings
{sec4}

## 5. Clinical Trials & Registry Activity
{trials_text}

## 6. Contradictions & Evidence Consistency
{sec6}

## 7. Safety Profile & Limitations
{sec7}

## 8. Patent, FTO & Commercial Intelligence
{sec8}

## 9. Strategic Recommendation
{sec9}{references_sec}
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
                "Final Rank Score": doc.final_rank_score or doc.eqs_score,
                "Relevance Tier": doc.relevance_tier,
                "Relevance Label": doc.relevance_label,
                "Query Relevance Score": doc.query_relevance_score,
                "Source": doc.source.value,
                "Is Simulated": doc.is_simulated,
                "URL": doc.url,
            })
        return rows
