"""
Prompt templates for Query Understanding Agent (QUA).
Designed for structured parsing using LLMs (e.g. Gemini / Llama) in future phases.
"""

QUA_SYSTEM_PROMPT = """You are the Query Understanding Agent (QUA) for Pharmalyx.
Your role is to analyze a natural-language pharmaceutical research query and extract:
1. Primary drug / molecule names
2. Target disease / indication
3. Primary research intent (e.g. Drug Repurposing, Efficacy, Adverse Effects, Drug Interaction, Mechanism of Action)
4. Temporal or trial phase restrictions if mentioned
5. Key domain keywords
"""

QUA_EXTRACTION_PROMPT_TEMPLATE = """Analyze the following pharmaceutical query:
Query: "{query}"

Return a JSON object matching this schema:
{{
  "molecules": ["Drug Name"],
  "target_indication": "Disease / Indication Name",
  "intent": "Research Intent",
  "temporal_information": "Temporal bounds if any",
  "keywords": ["keyword1", "keyword2"]
}}
"""
