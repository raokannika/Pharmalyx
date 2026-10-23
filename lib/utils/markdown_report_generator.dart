import '../models/research_models.dart';

/// Utility class to generate structured, production-grade Markdown research reports
/// from a [PharmalyxQueryResponse].
class MarkdownReportGenerator {
  /// Generates a comprehensive Markdown report string.
  static String generate(PharmalyxQueryResponse resp) {
    final buffer = StringBuffer();

    // Title
    buffer.writeln('# Pharmalyx Research Intelligence Report');
    buffer.writeln();

    // Investigation Metadata
    buffer.writeln('## Investigation Details');
    buffer.writeln();
    if (resp.primaryMolecule.isNotEmpty && resp.primaryMolecule != 'Unspecified Molecule') {
      buffer.writeln('- **Primary Molecule**: ${resp.primaryMolecule}');
    } else {
      buffer.writeln('- **Primary Molecule**: Not Specified');
    }
    if (resp.targetIndication.isNotEmpty && resp.targetIndication != 'Unspecified Indication') {
      buffer.writeln('- **Target Indication**: ${resp.targetIndication}');
    } else {
      buffer.writeln('- **Target Indication**: Not Specified');
    }
    if (resp.intentLabel.isNotEmpty) {
      buffer.writeln('- **Investigation Intent**: ${resp.intentLabel}');
    }
    if (resp.evidenceStrength.isNotEmpty) {
      buffer.writeln('- **Evidence Strength**: ${resp.evidenceStrength}');
    }
    if (resp.evidenceStrengthRationale.isNotEmpty) {
      buffer.writeln('- **Evidence Strength Rationale**: ${resp.evidenceStrengthRationale}');
    }
    if (resp.totalSourcesRetrieved > 0) {
      buffer.writeln('- **Sources Retrieved / Analyzed**: ${resp.totalSourcesRetrieved} retrieved (${resp.sourcesAnalysed} analyzed)');
    }
    if (resp.processingTimeMs > 0) {
      buffer.writeln('- **Pipeline Execution Time**: ${resp.processingTimeMs} ms');
    }
    buffer.writeln('- **Generated Date**: ${DateTime.now().toUtc().toIso8601String().split('T')[0]}');
    buffer.writeln();

    // Data Provenance / Source Statuses
    if (resp.sourceStatuses.isNotEmpty) {
      buffer.writeln('### Source Provenance Status');
      buffer.writeln();
      for (final entry in resp.sourceStatuses.entries) {
        buffer.writeln('- **${entry.key.toUpperCase()}**: ${entry.value.toUpperCase()}');
      }
      buffer.writeln();
    }

    // Query Relaxation Notice
    if (resp.relaxationApplied && resp.relaxationNotes.isNotEmpty) {
      buffer.writeln('> ℹ️ **Query Relaxation Applied:** ${resp.relaxationNotes}');
      buffer.writeln();
    }

    // 1. Executive Summary
    buffer.writeln('## 1. Executive Summary');
    buffer.writeln();
    final rawSummary = resp.evidenceSummary.executive_summary.trim().isNotEmpty
        ? resp.evidenceSummary.executive_summary.trim()
        : (resp.mainSummary.trim().isNotEmpty ? resp.mainSummary.trim() : resp.responseText.trim());
    final summaryText = sanitizeSummaryText(rawSummary, resp.sourceStatuses, resp.evidenceCards);
    buffer.writeln(summaryText.isNotEmpty ? summaryText : 'No executive summary provided.');
    buffer.writeln();

    // 2. Molecule Overview
    if (resp.evidenceSummary.molecule_overview.trim().isNotEmpty ||
        resp.evidenceSummary.current_approved_uses.trim().isNotEmpty) {
      buffer.writeln('## 2. Molecule Overview & Approved Uses');
      buffer.writeln();
      if (resp.evidenceSummary.molecule_overview.trim().isNotEmpty) {
        buffer.writeln(resp.evidenceSummary.molecule_overview.trim());
        buffer.writeln();
      }
      if (resp.evidenceSummary.current_approved_uses.trim().isNotEmpty) {
        buffer.writeln('### Current Approved Uses');
        buffer.writeln(resp.evidenceSummary.current_approved_uses.trim());
        buffer.writeln();
      }
    }

    // 3. Target Indication & Unmet Need
    if (resp.evidenceSummary.target_indication_analysis.trim().isNotEmpty ||
        resp.evidenceSummary.unmet_medical_need.trim().isNotEmpty) {
      buffer.writeln('## 3. Target Indication & Medical Need');
      buffer.writeln();
      if (resp.evidenceSummary.target_indication_analysis.trim().isNotEmpty) {
        buffer.writeln(resp.evidenceSummary.target_indication_analysis.trim());
        buffer.writeln();
      }
      if (resp.evidenceSummary.unmet_medical_need.trim().isNotEmpty) {
        buffer.writeln('### Unmet Medical Need');
        buffer.writeln(resp.evidenceSummary.unmet_medical_need.trim());
        buffer.writeln();
      }
    }

    // 4. Clinical Evidence Synthesis & Key Findings
    buffer.writeln('## 4. Clinical Evidence & Key Findings');
    buffer.writeln();
    if (resp.evidenceSummary.clinical_evidence_synthesis.trim().isNotEmpty) {
      buffer.writeln(resp.evidenceSummary.clinical_evidence_synthesis.trim());
      buffer.writeln();
    }
    if (resp.evidenceSummary.ongoing_completed_trials.trim().isNotEmpty) {
      buffer.writeln('### Ongoing & Completed Trials');
      buffer.writeln(resp.evidenceSummary.ongoing_completed_trials.trim());
      buffer.writeln();
    }
    if (resp.keyFindings.isNotEmpty) {
      buffer.writeln('### Key Clinical Findings');
      buffer.writeln();
      for (final kf in resp.keyFindings) {
        final citationPart = kf.citation.isNotEmpty ? ' (${kf.citation})' : '';
        final levelPart = kf.evidenceLevel.isNotEmpty ? ' [Level: ${kf.evidenceLevel}]' : '';
        buffer.writeln('- ${kf.finding}$citationPart$levelPart');
      }
      buffer.writeln();
    }
    final populations = resp.studyPopulations.trim().isNotEmpty
        ? resp.studyPopulations.trim()
        : resp.evidenceSummary.study_populations.trim();
    if (populations.isNotEmpty) {
      buffer.writeln('### Study Populations & Cohorts');
      buffer.writeln(populations);
      buffer.writeln();
    }
    final limitations = resp.methodologicalLimitations.trim().isNotEmpty
        ? resp.methodologicalLimitations.trim()
        : resp.evidenceSummary.methodological_limitations.trim();
    if (limitations.isNotEmpty) {
      buffer.writeln('### Methodological Limitations');
      buffer.writeln(limitations);
      buffer.writeln();
    }

    // 5. Contradictions & Safety Uncertainties
    buffer.writeln('## 5. Contradictions & Safety Uncertainties');
    buffer.writeln();
    if (resp.contradictionAlerts.isNotEmpty) {
      for (final alert in resp.contradictionAlerts) {
        buffer.writeln('### ⚠️ ${alert.headline} (Severity: ${alert.severity.toUpperCase()}, ContraScore: ${alert.contraScore.toStringAsFixed(3)})');
        buffer.writeln();
        if (alert.endpoint.isNotEmpty) {
          buffer.writeln('- **Compared Endpoint / Outcome**: ${alert.endpoint}');
        }
        if (alert.claim1Excerpt.isNotEmpty) {
          buffer.writeln('- **Finding 1 (${alert.claim1Source})**: "${alert.claim1Excerpt}"');
        }
        if (alert.claim2Excerpt.isNotEmpty) {
          buffer.writeln('- **Finding 2 (${alert.claim2Source})**: "${alert.claim2Excerpt}"');
        }
        if (alert.differenceSummary.isNotEmpty) {
          buffer.writeln('- **Study Differences & Context**: ${alert.differenceSummary}');
        }
        if (alert.conflictNature.isNotEmpty) {
          buffer.writeln('- **Conflict Assessment**: ${alert.conflictNature}');
        }
        if (alert.explanation.isNotEmpty) {
          buffer.writeln('- **Explanation & Synthesis**: ${alert.explanation}');
        }
        buffer.writeln();
      }
    } else if (resp.evidenceSummary.contradictions_uncertainties.trim().isNotEmpty) {
      buffer.writeln(resp.evidenceSummary.contradictions_uncertainties.trim());
      buffer.writeln();
    } else if (resp.totalSourcesRetrieved < 2 && resp.evidenceCards.length < 2) {
      buffer.writeln('Available evidence is insufficient to establish a contradiction: fewer than two evidence records were retrieved for comparative analysis.');
      buffer.writeln();
    } else {
      buffer.writeln('No contradictions detected: analysis completed across retrieved records and demonstrates directional consistency.');
      buffer.writeln();
    }

    if (resp.evidenceSummary.risks_limitations.trim().isNotEmpty) {
      buffer.writeln('### Safety & Risk Considerations');
      buffer.writeln(resp.evidenceSummary.risks_limitations.trim());
      buffer.writeln();
    }

    // 6. Patents & IP Landscape
    if (resp.evidenceSummary.patent_ip_landscape.trim().isNotEmpty ||
        resp.evidenceSummary.fto_considerations.trim().isNotEmpty) {
      buffer.writeln('## 6. Patents & Intellectual Property');
      buffer.writeln();
      if (resp.evidenceSummary.patent_ip_landscape.trim().isNotEmpty) {
        buffer.writeln(resp.evidenceSummary.patent_ip_landscape.trim());
        buffer.writeln();
      }
      if (resp.evidenceSummary.fto_considerations.trim().isNotEmpty) {
        buffer.writeln('### Freedom to Operate (FTO)');
        buffer.writeln(resp.evidenceSummary.fto_considerations.trim());
        buffer.writeln();
      }
    }

    // 7. Market & Regulatory Landscape
    if (resp.evidenceSummary.market_opportunity.trim().isNotEmpty ||
        resp.evidenceSummary.competitive_landscape.trim().isNotEmpty ||
        resp.evidenceSummary.regulatory_feasibility.trim().isNotEmpty) {
      buffer.writeln('## 7. Market & Regulatory Feasibility');
      buffer.writeln();
      if (resp.evidenceSummary.market_opportunity.trim().isNotEmpty) {
        buffer.writeln('### Market Opportunity');
        buffer.writeln(resp.evidenceSummary.market_opportunity.trim());
        buffer.writeln();
      }
      if (resp.evidenceSummary.competitive_landscape.trim().isNotEmpty) {
        buffer.writeln('### Competitive Landscape');
        buffer.writeln(resp.evidenceSummary.competitive_landscape.trim());
        buffer.writeln();
      }
      if (resp.evidenceSummary.regulatory_feasibility.trim().isNotEmpty) {
        buffer.writeln('### Regulatory Pathway');
        buffer.writeln(resp.evidenceSummary.regulatory_feasibility.trim());
        buffer.writeln();
      }
    }

    // 8. Strategic Recommendation
    if (resp.evidenceSummary.repurposing_opportunity_assessment.trim().isNotEmpty ||
        resp.evidenceSummary.final_decision_recommendation.trim().isNotEmpty) {
      buffer.writeln('## 8. Repurposing Assessment & Recommendation');
      buffer.writeln();
      if (resp.evidenceSummary.repurposing_opportunity_assessment.trim().isNotEmpty) {
        buffer.writeln(resp.evidenceSummary.repurposing_opportunity_assessment.trim());
        buffer.writeln();
      }
      if (resp.evidenceSummary.final_decision_recommendation.trim().isNotEmpty) {
        buffer.writeln('### Final Strategic Decision');
        buffer.writeln('**Recommendation**: ${resp.evidenceSummary.final_decision_recommendation.trim()}');
        buffer.writeln();
      }
    }

    // 9. Evidence Cards Table
    if (resp.evidenceCards.isNotEmpty) {
      buffer.writeln('## 9. Ranked Evidence Table (${resp.evidenceCards.length} Sources)');
      buffer.writeln();
      buffer.writeln('| # | Title | Authors | Year | Source | Study Type | EQS Score | PMID / Identifier |');
      buffer.writeln('|---|---|---|---|---|---|---|---|');
      for (int i = 0; i < resp.evidenceCards.length; i++) {
        final card = resp.evidenceCards[i];
        final cleanTitle = card.title.replaceAll('|', '/').replaceAll('\n', ' ').trim();
        final cleanAuthors = card.authorsShort.replaceAll('|', '/').trim();
        final year = card.year > 0 ? card.year.toString() : '-';
        final source = card.source.toUpperCase();
        final studyType = card.studyType;
        final eqs = card.eqsScore.toStringAsFixed(3);
        final id = (card.pmid != null && card.pmid!.isNotEmpty)
            ? card.pmid!
            : (card.docId.isNotEmpty ? card.docId : '-');
        final titleWithLink = (card.url.isNotEmpty)
            ? '[$cleanTitle](${card.url})'
            : cleanTitle;

        buffer.writeln('| ${i + 1} | $titleWithLink | $cleanAuthors | $year | $source | $studyType | $eqs | $id |');
      }
      buffer.writeln();
    }

    // 10. Recommended Readings
    if (resp.recommendedReadings.isNotEmpty) {
      buffer.writeln('## 10. Recommended Priority Reading');
      buffer.writeln();
      for (final rec in resp.recommendedReadings) {
        buffer.writeln('- **${rec.title}** (${rec.citation})');
        if (rec.justification.isNotEmpty) {
          buffer.writeln('  - *Rationale*: ${rec.justification}');
        }
      }
      buffer.writeln();
    }

    // 11. Citations / BibTeX
    if (resp.bibtex.trim().isNotEmpty) {
      buffer.writeln('## 11. Scientific Citations (BibTeX)');
      buffer.writeln();
      buffer.writeln('```bibtex');
      buffer.writeln(resp.bibtex.trim());
      buffer.writeln('```');
      buffer.writeln();
    }

    buffer.writeln('---');
    buffer.writeln('*Report generated by Pharmalyx Research Intelligence System.*');

    return buffer.toString();
  }

  /// Sanitizes executive summary text so source claims accurately reflect actual availability.
  static String sanitizeSummaryText(
    String text,
    Map<String, String> sourceStatuses,
    List<PharmalyxEvidenceCard> evidenceCards,
  ) {
    var cleaned = text;
    final isDrugBankUnavailable = (sourceStatuses['drugbank']?.toLowerCase() == 'unavailable' ||
            sourceStatuses['drugbank']?.toLowerCase() == 'failed' ||
            sourceStatuses['drugbank']?.toLowerCase() == 'error') ||
        (sourceStatuses.containsKey('drugbank') && !evidenceCards.any((c) => c.source.toLowerCase() == 'drugbank'));

    if (isDrugBankUnavailable) {
      cleaned = cleaned.replaceAll('PubMed, ClinicalTrials.gov, and DrugBank', 'PubMed and ClinicalTrials.gov');
      cleaned = cleaned.replaceAll('PubMed, ClinicalTrials.gov and DrugBank', 'PubMed and ClinicalTrials.gov');
      cleaned = cleaned.replaceAll('PubMed, ClinicalTrials.gov, and DrugBank.', 'PubMed and ClinicalTrials.gov.');
      cleaned = cleaned.replaceAll(', and DrugBank', '');
      cleaned = cleaned.replaceAll('and DrugBank', '');
    }
    return cleaned;
  }
}
