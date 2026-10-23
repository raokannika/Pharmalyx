
import 'dart:convert';

/// Helper functions for safe numeric parsing from dynamic backend/database values.
double _toDouble(dynamic val, [double def = 0.0]) {
  if (val == null) return def;
  if (val is num) return val.toDouble();
  if (val is String) return double.tryParse(val) ?? def;
  return def;
}

int _toInt(dynamic val, [int def = 0]) {
  if (val == null) return def;
  if (val is num) return val.toInt();
  if (val is String) return int.tryParse(val) ?? def;
  return def;
}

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

  factory EQSComponents.fromJson(dynamic json) {
    if (json == null || json is! Map) return EQSComponents();
    final map = Map<String, dynamic>.from(json);
    return EQSComponents(
      semanticSimilarity: _toDouble(map['semantic_similarity'] ?? map['semanticSimilarity']),
      journalImpact: _toDouble(map['journal_impact'] ?? map['impact_factor'] ?? map['journalImpact']),
      recency: _toDouble(map['recency'] ?? map['recency_score'] ?? map['recencyScore']),
      citationImpact: _toDouble(map['citation_impact'] ?? map['citation_score'] ?? map['citationImpact']),
      studyQuality: _toDouble(map['study_quality'] ?? map['study_type_score'] ?? map['studyQuality']),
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

  factory PharmalyxEvidenceCard.fromJson(dynamic json) {
    if (json == null || json is! Map) {
      return PharmalyxEvidenceCard(
        docId: '',
        title: '',
        authorsShort: '',
        journal: '',
        year: 0,
        url: '',
        abstractExcerpt: '',
        studyType: 'unknown',
        eqsScore: 0.0,
        eqsComponents: EQSComponents(),
        source: 'pubmed',
        hasContradiction: false,
      );
    }
    final map = Map<String, dynamic>.from(json);
    return PharmalyxEvidenceCard(
      docId: map['doc_id']?.toString() ?? map['identifier']?.toString() ?? map['id']?.toString() ?? '',
      title: map['title']?.toString() ?? '',
      authorsShort: map['authors_short']?.toString() ?? map['authors']?.toString() ?? map['study_type']?.toString() ?? '',
      journal: map['journal']?.toString() ?? map['source']?.toString() ?? '',
      year: _toInt(map['year'] ?? (map['publication_date'] != null && map['publication_date'].toString().length >= 4 ? map['publication_date'].toString().substring(0, 4) : 0)),
      pmid: map['pmid']?.toString() ?? (map['doc_id'] != null && map['doc_id'].toString().startsWith('PMID:') ? map['doc_id'].toString() : null),
      doi: map['doi']?.toString(),
      url: map['url']?.toString() ?? map['source_url']?.toString() ?? '',
      abstractExcerpt: map['abstract_excerpt']?.toString() ?? map['abstract_content']?.toString() ?? map['snippet']?.toString() ?? '',
      studyType: map['study_type']?.toString() ?? 'unknown',
      eqsScore: _toDouble(map['eqs_score'] ?? map['eqs'] ?? map['score']),
      eqsComponents: EQSComponents.fromJson(map['eqs_components'] ?? map['score_components'] ?? {}),
      source: map['source']?.toString() ?? 'pubmed',
      hasContradiction: map['has_contradiction'] == true,
      contradictionBadge: map['contradiction_badge']?.toString(),
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'doc_id': docId,
      'title': title,
      'authors_short': authorsShort,
      'journal': journal,
      'year': year,
      'pmid': pmid,
      'doi': doi,
      'url': url,
      'abstract_excerpt': abstractExcerpt,
      'study_type': studyType,
      'eqs_score': eqsScore,
      'source': source,
      'has_contradiction': hasContradiction,
      'contradiction_badge': contradictionBadge,
    };
  }

  /// Formats a concise standard reference citation string from available fields.
  String toFormattedCitation() {
    final parts = <String>[];

    if (authorsShort.trim().isNotEmpty) {
      final a = authorsShort.trim();
      parts.add(a.endsWith('.') ? a : '$a.');
    }

    if (year > 0) {
      parts.add('($year).');
    }

    if (title.trim().isNotEmpty) {
      final t = title.trim();
      parts.add(t.endsWith('.') ? t : '$t.');
    }

    if (journal.trim().isNotEmpty) {
      final j = journal.trim();
      parts.add(j.endsWith('.') ? j : '$j.');
    }

    if (pmid != null && pmid!.trim().isNotEmpty) {
      final p = pmid!.trim();
      parts.add(p.toUpperCase().startsWith('PMID') ? p : 'PMID: $p');
    } else if (doi != null && doi!.trim().isNotEmpty) {
      final d = doi!.trim();
      parts.add(d.toLowerCase().startsWith('doi:') ? d : 'doi: $d');
    } else if (url.trim().isNotEmpty) {
      parts.add(url.trim());
    } else if (docId.trim().isNotEmpty) {
      parts.add(docId.trim());
    }

    if (parts.isEmpty) {
      return title.trim().isNotEmpty ? title.trim() : 'Unspecified Reference';
    }

    return parts.join(' ');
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
  final String endpoint;
  final String differenceSummary;
  final String conflictNature;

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
    this.endpoint = '',
    this.differenceSummary = '',
    this.conflictNature = '',
  });

  factory PharmalyxContradictionAlert.fromJson(dynamic json) {
    if (json == null || json is! Map) {
      return PharmalyxContradictionAlert(
        alertId: '',
        severity: 'medium',
        entity: '',
        headline: '',
        claim1Excerpt: '',
        claim1Source: '',
        claim2Excerpt: '',
        claim2Source: '',
        contraScore: 0.0,
        explanation: '',
        endpoint: '',
        differenceSummary: '',
        conflictNature: '',
      );
    }
    final map = Map<String, dynamic>.from(json);
    return PharmalyxContradictionAlert(
      alertId: map['alert_id']?.toString() ?? map['contradiction_id']?.toString() ?? '',
      severity: map['severity']?.toString() ?? 'medium',
      entity: map['entity']?.toString() ?? '',
      headline: map['headline']?.toString() ?? '',
      claim1Excerpt: map['claim_1_excerpt']?.toString() ?? map['claim_1']?.toString() ?? '',
      claim1Source: map['claim_1_source']?.toString() ?? '',
      claim2Excerpt: map['claim_2_excerpt']?.toString() ?? map['claim_2']?.toString() ?? '',
      claim2Source: map['claim_2_source']?.toString() ?? '',
      contraScore: _toDouble(map['contra_score'] ?? map['score']),
      explanation: map['explanation']?.toString() ?? '',
      endpoint: map['endpoint']?.toString() ?? '',
      differenceSummary: map['difference_summary']?.toString() ?? '',
      conflictNature: map['conflict_nature']?.toString() ?? '',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'alert_id': alertId,
      'severity': severity,
      'entity': entity,
      'headline': headline,
      'claim_1_excerpt': claim1Excerpt,
      'claim_1_source': claim1Source,
      'claim_2_excerpt': claim2Excerpt,
      'claim_2_source': claim2Source,
      'contra_score': contraScore,
      'explanation': explanation,
      'endpoint': endpoint,
      'difference_summary': differenceSummary,
      'conflict_nature': conflictNature,
    };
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

  factory KeyFinding.fromJson(dynamic json) {
    if (json == null || json is! Map) {
      return KeyFinding(finding: json?.toString() ?? '', citation: '', evidenceLevel: 'Moderate');
    }
    final map = Map<String, dynamic>.from(json);
    return KeyFinding(
      finding: map['finding']?.toString() ?? '',
      citation: map['citation']?.toString() ?? '',
      pmid: map['pmid']?.toString(),
      evidenceLevel: map['evidence_level']?.toString() ?? 'Moderate',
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

  factory RecommendedReading.fromJson(dynamic json) {
    if (json == null || json is! Map) {
      return RecommendedReading(title: json?.toString() ?? '', citation: '', justification: '');
    }
    final map = Map<String, dynamic>.from(json);
    return RecommendedReading(
      title: map['title']?.toString() ?? '',
      citation: map['citation']?.toString() ?? '',
      pmid: map['pmid']?.toString(),
      justification: map['justification']?.toString() ?? '',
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
  final String study_populations;
  final String methodological_limitations;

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
    this.study_populations = '',
    this.methodological_limitations = '',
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
        study_populations: map['study_populations']?.toString() ?? '',
        methodological_limitations: map['methodological_limitations']?.toString() ?? '',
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
  final bool relaxationApplied;
  final String relaxationNotes;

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
    this.relaxationApplied = false,
    this.relaxationNotes = '',
  });

  factory PharmalyxQueryResponse.fromJson(dynamic rawJson) {
    if (rawJson == null) {
      return PharmalyxQueryResponse(
        primaryMolecule: 'Unspecified Molecule',
        targetIndication: 'Unspecified Indication',
        moleculeIdentified: false,
        responseText: '',
        intentLabel: '',
        entityLabels: [],
        evidenceCards: [],
        contradictionAlerts: [],
        followUpSuggestions: [],
        evidenceStrength: 'Moderate',
        evidenceStrengthRationale: '',
        evidenceSummary: PharmalyxEvidenceSummary(),
        mainSummary: '',
        keyFindings: [],
        studyPopulations: '',
        methodologicalLimitations: '',
        recommendedReadings: [],
        sourceStatuses: {},
        totalSourcesRetrieved: 0,
        sourcesAnalysed: 0,
        processingTimeMs: 0,
        sessionId: '',
        isValidForPdf: true,
        validationWarnings: [],
        bibtex: '',
      );
    }

    Map<String, dynamic> json;
    if (rawJson is String) {
      try {
        json = jsonDecode(rawJson) as Map<String, dynamic>;
      } catch (_) {
        json = {'response_text': rawJson};
      }
    } else if (rawJson is Map) {
      json = Map<String, dynamic>.from(rawJson);
    } else {
      json = {};
    }

    // Safely parse source statuses
    final sourceMap = <String, String>{};
    if (json['source_statuses'] is Map) {
      (json['source_statuses'] as Map).forEach((k, v) {
        sourceMap[k.toString()] = v.toString();
      });
    }

    return PharmalyxQueryResponse(
      primaryMolecule: json['primary_molecule']?.toString() ?? 'Unspecified Molecule',
      targetIndication: json['target_indication']?.toString() ?? 'Unspecified Indication',
      moleculeIdentified: json['molecule_identified'] == true || json['molecule_identified'] == null,
      responseText: json['response_text']?.toString() ?? json['final_answer']?.toString() ?? '',
      intentLabel: json['intent_label']?.toString() ?? '',
      entityLabels: (json['entity_labels'] as List? ?? []).map((e) => e.toString()).toList(),
      evidenceCards: (json['evidence_cards'] as List? ?? [])
          .map((c) => PharmalyxEvidenceCard.fromJson(c))
          .toList(),
      contradictionAlerts: (json['contradiction_alerts'] as List? ?? [])
          .map((a) => PharmalyxContradictionAlert.fromJson(a))
          .where((a) => a.claim1Excerpt.trim().isNotEmpty && a.claim2Excerpt.trim().isNotEmpty)
          .toList(),
      followUpSuggestions: (json['follow_up_suggestions'] as List? ?? json['suggested_followups'] as List? ?? [])
          .map((f) => f.toString())
          .toList(),
      evidenceStrength: json['evidence_strength']?.toString() ?? 'Moderate',
      evidenceStrengthRationale: json['evidence_strength_rationale']?.toString() ?? '',
      evidenceSummary: PharmalyxEvidenceSummary.fromJson(json['structured_synthesis'] ?? json['evidence_summary'] ?? {}),
      mainSummary: json['main_summary']?.toString() ?? json['final_answer']?.toString() ?? '',
      keyFindings: (json['key_findings'] as List? ?? [])
          .map((k) => KeyFinding.fromJson(k))
          .toList(),
      studyPopulations: json['study_populations']?.toString() ?? '',
      methodologicalLimitations: json['methodological_limitations']?.toString() ?? '',
      recommendedReadings: (json['recommended_readings'] as List? ?? [])
          .map((r) => RecommendedReading.fromJson(r))
          .toList(),
      sourceStatuses: sourceMap,
      totalSourcesRetrieved: _toInt(json['total_sources_retrieved']),
      sourcesAnalysed: _toInt(json['sources_analysed']),
      processingTimeMs: _toInt(json['processing_time_ms']),
      sessionId: json['session_id']?.toString() ?? '',
      isValidForPdf: json['is_valid_for_pdf'] == true || json['is_valid_for_pdf'] == null,
      validationWarnings: (json['validation_warnings'] as List? ?? []).map((w) => w.toString()).toList(),
      bibtex: json['bibtex']?.toString() ?? '',
      relaxationApplied: json['relaxation_applied'] == true,
      relaxationNotes: json['relaxation_notes']?.toString() ?? '',
    );
  }

  Map<String, dynamic> toJson() {
    return {
      'primary_molecule': primaryMolecule,
      'target_indication': targetIndication,
      'molecule_identified': moleculeIdentified,
      'response_text': responseText,
      'intent_label': intentLabel,
      'entity_labels': entityLabels,
      'evidence_cards': evidenceCards.map((c) => c.toJson()).toList(),
      'contradiction_alerts': contradictionAlerts.map((a) => {
        'alert_id': a.alertId,
        'severity': a.severity,
        'entity': a.entity,
        'headline': a.headline,
        'claim_1_excerpt': a.claim1Excerpt,
        'claim_1_source': a.claim1Source,
        'claim_2_excerpt': a.claim2Excerpt,
        'claim_2_source': a.claim2Source,
        'contra_score': a.contraScore,
        'explanation': a.explanation,
      }).toList(),
      'follow_up_suggestions': followUpSuggestions,
      'evidence_strength': evidenceStrength,
      'evidence_strength_rationale': evidenceStrengthRationale,
      'main_summary': mainSummary,
      'key_findings': keyFindings.map((k) => {
        'finding': k.finding,
        'citation': k.citation,
        'pmid': k.pmid,
        'evidence_level': k.evidenceLevel,
      }).toList(),
      'study_populations': studyPopulations,
      'methodological_limitations': methodologicalLimitations,
      'recommended_readings': recommendedReadings.map((r) => {
        'title': r.title,
        'citation': r.citation,
        'pmid': r.pmid,
        'justification': r.justification,
      }).toList(),
      'source_statuses': sourceStatuses,
      'total_sources_retrieved': totalSourcesRetrieved,
      'sources_analysed': sourcesAnalysed,
      'processing_time_ms': processingTimeMs,
      'session_id': sessionId,
      'is_valid_for_pdf': isValidForPdf,
      'validation_warnings': validationWarnings,
      'bibtex': bibtex,
      'relaxation_applied': relaxationApplied,
      'relaxation_notes': relaxationNotes,
    };
  }
}
