
import 'dart:convert';

/// Flutter Dart models matching Pharmalyx backend JSON response.

class EQSComponents {
  final double semanticSimilarity;
  final double journalImpact;
  final double recency;
  final double citationImpact;
  final double studyQuality;

  EQSComponents({
    this.semanticSimilarity = 0.0,
    this.journalImpact = 0.0,
    this.recency = 0.0,
    this.citationImpact = 0.0,
    this.studyQuality = 0.0,
  });

  factory EQSComponents.fromJson(Map<String, dynamic> json) {
    return EQSComponents(
      semanticSimilarity: (json['semantic_similarity'] as num?)?.toDouble() ?? 0.0,
      journalImpact: (json['journal_impact'] as num?)?.toDouble() ?? 0.0,
      recency: (json['recency'] as num?)?.toDouble() ?? 0.0,
      citationImpact: (json['citation_impact'] as num?)?.toDouble() ?? 0.0,
      studyQuality: (json['study_quality'] as num?)?.toDouble() ?? 0.0,
    );
  }
}

class PharmalyxEvidenceCard {
  final String docId;
  final String title;
  final String authorsShort;
  final String journal;
  final int year;
  final String? pmid;
  final String? doi;
  final String url;
  final String abstractExcerpt;
  final String studyType;
  final double eqsScore;
  final EQSComponents eqsComponents;
  final String source;
  final bool hasContradiction;
  final String? contradictionBadge;

  PharmalyxEvidenceCard({
    required this.docId,
    required this.title,
    required this.authorsShort,
    required this.journal,
    required this.year,
    this.pmid,
    this.doi,
    required this.url,
    required this.abstractExcerpt,
    required this.studyType,
    required this.eqsScore,
    required this.eqsComponents,
    required this.source,
    required this.hasContradiction,
    this.contradictionBadge,
  });

  factory PharmalyxEvidenceCard.fromJson(Map<String, dynamic> json) {
    return PharmalyxEvidenceCard(
      docId: json['doc_id'] ?? '',
      title: json['title'] ?? '',
      authorsShort: json['authors_short'] ?? '',
      journal: json['journal'] ?? '',
      year: (json['year'] as num?)?.toInt() ?? 0,
      pmid: json['pmid'],
      doi: json['doi'],
      url: json['url'] ?? '',
      abstractExcerpt: json['abstract_excerpt'] ?? '',
      studyType: json['study_type'] ?? 'unknown',
      eqsScore: (json['eqs_score'] as num?)?.toDouble() ?? 0.0,
      eqsComponents: EQSComponents.fromJson(json['eqs_components'] ?? {}),
      source: json['source'] ?? 'pubmed',
      hasContradiction: json['has_contradiction'] ?? false,
      contradictionBadge: json['contradiction_badge'],
    );
  }
}

class PharmalyxContradictionAlert {
  final String alertId;
  final String severity; // high | medium | low
  final String entity;
  final String headline;
  final String claim1Excerpt;
  final String claim1Source;
  final String claim2Excerpt;
  final String claim2Source;
  final double contraScore;
  final String explanation;

  PharmalyxContradictionAlert({
    required this.alertId,
    required this.severity,
    required this.entity,
    required this.headline,
    required this.claim1Excerpt,
    required this.claim1Source,
    required this.claim2Excerpt,
    required this.claim2Source,
    required this.contraScore,
    required this.explanation,
  });

  factory PharmalyxContradictionAlert.fromJson(Map<String, dynamic> json) {
    return PharmalyxContradictionAlert(
      alertId: json['alert_id'] ?? '',
      severity: json['severity'] ?? 'medium',
      entity: json['entity'] ?? '',
      headline: json['headline'] ?? '',
      claim1Excerpt: json['claim_1_excerpt'] ?? '',
      claim1Source: json['claim_1_source'] ?? '',
      claim2Excerpt: json['claim_2_excerpt'] ?? '',
      claim2Source: json['claim_2_source'] ?? '',
      contraScore: (json['contra_score'] as num?)?.toDouble() ?? 0.0,
      explanation: json['explanation'] ?? '',
    );
  }
}

class KeyFinding {
  final String finding;
  final String citation;
  final String? pmid;
  final String evidenceLevel;

  KeyFinding({
    required this.finding,
    required this.citation,
    this.pmid,
    required this.evidenceLevel,
  });

  factory KeyFinding.fromJson(Map<String, dynamic> json) {
    return KeyFinding(
      finding: json['finding'] ?? '',
      citation: json['citation'] ?? '',
      pmid: json['pmid'],
      evidenceLevel: json['evidence_level'] ?? 'Moderate',
    );
  }
}

class RecommendedReading {
  final String title;
  final String citation;
  final String? pmid;
  final String justification;

  RecommendedReading({
    required this.title,
    required this.citation,
    this.pmid,
    required this.justification,
  });

  factory RecommendedReading.fromJson(Map<String, dynamic> json) {
    return RecommendedReading(
      title: json['title'] ?? '',
      citation: json['citation'] ?? '',
      pmid: json['pmid'],
      justification: json['justification'] ?? '',
    );
  }
}

class PharmalyxEvidenceSummary {
  final String executive_summary;
  final String molecule_overview;
  final String current_approved_uses;
  final String target_indication_analysis;
  final String unmet_medical_need;
  final String clinical_evidence_synthesis;
  final String ongoing_completed_trials;
  final String patent_ip_landscape;
  final String fto_considerations;
  final String market_opportunity;
  final String competitive_landscape;
  final String regulatory_feasibility;
  final String evidence_strength;
  final String evidence_strength_rationale;
  final String contradictions_uncertainties;
  final String risks_limitations;
  final String repurposing_opportunity_assessment;
  final String final_decision_recommendation;

  PharmalyxEvidenceSummary({
    this.executive_summary = '',
    this.molecule_overview = '',
    this.current_approved_uses = '',
    this.target_indication_analysis = '',
    this.unmet_medical_need = '',
    this.clinical_evidence_synthesis = '',
    this.ongoing_completed_trials = '',
    this.patent_ip_landscape = '',
    this.fto_considerations = '',
    this.market_opportunity = '',
    this.competitive_landscape = '',
    this.regulatory_feasibility = '',
    this.evidence_strength = 'Moderate',
    this.evidence_strength_rationale = '',
    this.contradictions_uncertainties = '',
    this.risks_limitations = '',
    this.repurposing_opportunity_assessment = '',
    this.final_decision_recommendation = '',
  });

  factory PharmalyxEvidenceSummary.fromJson(dynamic json) {
    if (json == null) return PharmalyxEvidenceSummary();
    if (json is String) {
      try {
        final decoded = jsonDecode(json);
        if (decoded is Map<String, dynamic>) {
          return PharmalyxEvidenceSummary.fromJson(decoded);
        }
      } catch (_) {}
      return PharmalyxEvidenceSummary(executive_summary: json);
    }
    if (json is List) {
      final buffer = StringBuffer();
      for (final item in json) {
        if (item is Map<String, dynamic>) {
          return PharmalyxEvidenceSummary.fromJson(item);
        } else if (item is Map) {
          return PharmalyxEvidenceSummary.fromJson(Map<String, dynamic>.from(item));
        } else {
          buffer.writeln(item.toString());
        }
      }
      return PharmalyxEvidenceSummary(executive_summary: buffer.toString());
    }
    if (json is Map) {
      final map = json.map((key, value) => MapEntry(key.toString(), value));
      return PharmalyxEvidenceSummary(
        executive_summary: map['executive_summary']?.toString() ?? '',
        molecule_overview: map['molecule_overview']?.toString() ?? '',
        current_approved_uses: map['current_approved_uses']?.toString() ?? map['approved_uses']?.toString() ?? '',
        target_indication_analysis: map['target_indication_analysis']?.toString() ?? '',
        unmet_medical_need: map['unmet_medical_need']?.toString() ?? '',
        clinical_evidence_synthesis: map['clinical_evidence_synthesis']?.toString() ?? map['clinical_evidence']?.toString() ?? '',
        ongoing_completed_trials: map['ongoing_completed_trials']?.toString() ?? map['active_trials']?.toString() ?? '',
        patent_ip_landscape: map['patent_ip_landscape']?.toString() ?? map['patent_landscape']?.toString() ?? '',
        fto_considerations: map['fto_considerations']?.toString() ?? map['freedom_to_operate']?.toString() ?? '',
        market_opportunity: map['market_opportunity']?.toString() ?? '',
        competitive_landscape: map['competitive_landscape']?.toString() ?? '',
        regulatory_feasibility: map['regulatory_feasibility']?.toString() ?? '',
        evidence_strength: map['evidence_strength']?.toString() ?? 'Moderate',
        evidence_strength_rationale: map['evidence_strength_rationale']?.toString() ?? map['evidence_strength']?.toString() ?? '',
        contradictions_uncertainties: map['contradictions_uncertainties']?.toString() ?? map['contradictions_summary']?.toString() ?? '',
        risks_limitations: map['risks_limitations']?.toString() ?? map['safety_risks']?.toString() ?? '',
        repurposing_opportunity_assessment: map['repurposing_opportunity_assessment']?.toString() ?? map['repurposing_assessment']?.toString() ?? '',
        final_decision_recommendation: map['final_decision_recommendation']?.toString() ?? map['strategic_decision_go_no_go']?.toString() ?? map['strategic_decision']?.toString() ?? '',
      );
    }
    return PharmalyxEvidenceSummary();
  }
}

class PharmalyxQueryResponse {
  final String primaryMolecule;
  final String targetIndication;
  final bool moleculeIdentified;
  final String responseText;
  final String intentLabel;
  final List<String> entityLabels;
  final List<PharmalyxEvidenceCard> evidenceCards;
  final List<PharmalyxContradictionAlert> contradictionAlerts;
  final List<String> followUpSuggestions;
  final String evidenceStrength;
  final String evidenceStrengthRationale;
  final PharmalyxEvidenceSummary evidenceSummary;
  final String mainSummary;
  final List<KeyFinding> keyFindings;
  final String studyPopulations;
  final String methodologicalLimitations;
  final List<RecommendedReading> recommendedReadings;
  final Map<String, String> sourceStatuses;
  final int totalSourcesRetrieved;
  final int sourcesAnalysed;
  final int processingTimeMs;
  final String sessionId;
  final bool isValidForPdf;
  final List<String> validationWarnings;
  final String bibtex;

  PharmalyxQueryResponse({
    required this.primaryMolecule,
    required this.targetIndication,
    required this.moleculeIdentified,
    required this.responseText,
    required this.intentLabel,
    required this.entityLabels,
    required this.evidenceCards,
    required this.contradictionAlerts,
    required this.followUpSuggestions,
    required this.evidenceStrength,
    required this.evidenceStrengthRationale,
    required this.evidenceSummary,
    required this.mainSummary,
    required this.keyFindings,
    required this.studyPopulations,
    required this.methodologicalLimitations,
    required this.recommendedReadings,
    required this.sourceStatuses,
    required this.totalSourcesRetrieved,
    required this.sourcesAnalysed,
    required this.processingTimeMs,
    required this.sessionId,
    required this.isValidForPdf,
    required this.validationWarnings,
    required this.bibtex,
  });

  factory PharmalyxQueryResponse.fromJson(Map<String, dynamic> json) {
    return PharmalyxQueryResponse(
      primaryMolecule: json['primary_molecule'] ?? 'Unspecified Molecule',
      targetIndication: json['target_indication'] ?? 'Unspecified Indication',
      moleculeIdentified: json['molecule_identified'] ?? true,
      responseText: json['response_text'] ?? '',
      intentLabel: json['intent_label'] ?? '',
      entityLabels: List<String>.from(json['entity_labels'] ?? []),
      evidenceCards: (json['evidence_cards'] as List? ?? [])
          .map((c) => PharmalyxEvidenceCard.fromJson(c))
          .toList(),
      contradictionAlerts: (json['contradiction_alerts'] as List? ?? [])
          .map((a) => PharmalyxContradictionAlert.fromJson(a))
          .where((a) => a.claim1Excerpt.trim().isNotEmpty && a.claim2Excerpt.trim().isNotEmpty)
          .toList(),
      followUpSuggestions: List<String>.from(json['follow_up_suggestions'] ?? []),
      evidenceStrength: json['evidence_strength'] ?? 'Moderate',
      evidenceStrengthRationale: json['evidence_strength_rationale'] ?? '',
      evidenceSummary: PharmalyxEvidenceSummary.fromJson(json['structured_synthesis'] ?? json['evidence_summary'] ?? {}),
      mainSummary: json['main_summary'] ?? '',
      keyFindings: (json['key_findings'] as List? ?? [])
          .map((k) => KeyFinding.fromJson(k))
          .toList(),
      studyPopulations: json['study_populations'] ?? '',
      methodologicalLimitations: json['methodological_limitations'] ?? '',
      recommendedReadings: (json['recommended_readings'] as List? ?? [])
          .map((r) => RecommendedReading.fromJson(r))
          .toList(),
      sourceStatuses: Map<String, String>.from(json['source_statuses'] ?? {}),
      totalSourcesRetrieved: (json['total_sources_retrieved'] as num?)?.toInt() ?? 0,
      sourcesAnalysed: (json['sources_analysed'] as num?)?.toInt() ?? 0,
      processingTimeMs: (json['processing_time_ms'] as num?)?.toInt() ?? 0,
      sessionId: json['session_id'] ?? '',
      isValidForPdf: json['is_valid_for_pdf'] ?? true,
      validationWarnings: List<String>.from(json['validation_warnings'] ?? []),
      bibtex: json['bibtex'] ?? '',
    );
  }
}
