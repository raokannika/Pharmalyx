"""
Pharmalyx — Unified LLM API Service (Gemini & Groq).

Supports switching between Google Gemini (using the official google-genai SDK)
and Groq (Llama-3.3-70b/Mixtral) via config flags `USE_GEMINI` and `USE_GROQ` or environment variables.
All agent operations route through this service seamlessly.
"""

from __future__ import annotations

import json
import asyncio
import logging
import re
from typing import Any, Optional, Set, Tuple

import httpx
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception

from config import settings

logger = logging.getLogger("pharmalyx.llm")


def is_retryable_error(exception: BaseException) -> bool:
    """Determine whether an API error is transient and safe to retry.

    HTTP 429 / RESOURCE_EXHAUSTED / Quota limit errors are NOT retried
    so that the pipeline can immediately fall back to the deterministic/controlled fallback
    without wasting 1-2 minutes in repeated backoffs.
    """
    err_msg = str(exception)
    if any(q in err_msg for q in ("429", "RESOURCE_EXHAUSTED", "Too Many Requests", "Quota exceeded", "quota")):
        logger.warning("Quota/Rate-limit encountered (429/RESOURCE_EXHAUSTED). Skipping retries to trigger fallback immediately.")
        return False
    if any(q in err_msg for q in ("401", "403", "404", "NOT_FOUND", "INVALID_ARGUMENT")):
        return False

    code = getattr(exception, "code", None) or getattr(exception, "status_code", None)
    if code in (429, 401, 403, 404, 400):
        return False

    return True


def validate_citations(synthesis_dict: dict[str, Any], allowed_identifiers: Set[str]) -> Tuple[bool, list[str]]:
    """Scan all string values in synthesis_dict for evidence identifiers (PMID, NCT, DB).

    Returns (is_valid, invalid_identifiers_found).
    """
    pattern = re.compile(r'\b(?:PMID[:\s\-_]*(\d+)|(NCT\d+)|(DB\d+))\b', re.IGNORECASE)
    invalid_found: list[str] = []

    # Normalize allowed_identifiers for robust matching
    allowed_norm: set[str] = set()
    for ident in allowed_identifiers:
        raw_upper = ident.strip().upper()
        allowed_norm.add(raw_upper)
        # Extract digits if PMID format
        pmid_match = re.search(r'\d+', raw_upper)
        if pmid_match:
            allowed_norm.add(pmid_match.group(0))
            allowed_norm.add(f"PMID:{pmid_match.group(0)}")

    def _scan_val(val: Any):
        if isinstance(val, str):
            for m in pattern.finditer(val):
                pmid_num = m.group(1)
                nct_id = m.group(2)
                db_id = m.group(3)
                if pmid_num:
                    if pmid_num not in allowed_norm and f"PMID:{pmid_num}" not in allowed_norm:
                        invalid_found.append(f"PMID:{pmid_num}")
                elif nct_id:
                    if nct_id.upper() not in allowed_norm:
                        invalid_found.append(nct_id.upper())
                elif db_id:
                    if db_id.upper() not in allowed_norm:
                        invalid_found.append(db_id.upper())
        elif isinstance(val, dict):
            for v in val.values():
                _scan_val(v)
        elif isinstance(val, list):
            for item in val:
                _scan_val(item)

    _scan_val(synthesis_dict)
    return (len(invalid_found) == 0, invalid_found)


class GeminiService:
    """Unified LLM wrapper supporting both Gemini (google-genai SDK) and Groq providers."""

    GROQ_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"
    validate_citations = staticmethod(validate_citations)

    def __init__(self):
        self.use_gemini = settings.USE_GEMINI
        self.use_groq = settings.USE_GROQ
        self._client: Optional[genai.Client] = None

        # Default provider resolution:
        if settings.USE_GROQ and settings.GROQ_API_KEY:
            self.primary_provider = "groq"
        elif settings.USE_GEMINI and settings.GEMINI_API_KEY:
            self.primary_provider = "gemini"
        elif settings.GROQ_API_KEY:
            self.primary_provider = "groq"
        else:
            self.primary_provider = "gemini"

        logger.info("LLM Service initialized. Primary provider: %s (USE_GEMINI=%s, USE_GROQ=%s)",
                    self.primary_provider, self.use_gemini, self.use_groq)

        # Init official google-genai Client if key available
        if settings.GEMINI_API_KEY:
            try:
                self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
            except Exception as e:
                logger.warning("Gemini SDK configuration warning: %s", e)

        self._semaphore = asyncio.Semaphore(5)  # max concurrent calls

    def _get_client(self) -> genai.Client:
        if self._client is None and settings.GEMINI_API_KEY:
            self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
        if not self._client:
            raise RuntimeError("Gemini Client not initialized (missing GEMINI_API_KEY)")
        return self._client

    # -------------------------------------------------------------------------
    # Core generation (routes to Groq or Gemini based on flags/fallback)
    # -------------------------------------------------------------------------

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.4,
    ) -> dict[str, Any]:
        """Generate a JSON response from active LLM provider (Groq or Gemini)."""
        if not settings.GEMINI_API_KEY and not settings.GROQ_API_KEY:
            raise RuntimeError("No LLM API key configured (GEMINI_API_KEY / GROQ_API_KEY)")

        if self.primary_provider == "groq" and settings.GROQ_API_KEY:
            try:
                return await self._generate_json_groq(system_prompt, user_prompt, temperature)
            except Exception as e:
                logger.warning("Groq JSON generation failed (%s), falling back to Gemini", e)
                if settings.GEMINI_API_KEY:
                    return await self._generate_json_gemini(system_prompt, user_prompt, temperature)
                raise
        else:
            try:
                return await self._generate_json_gemini(system_prompt, user_prompt, temperature)
            except Exception as e:
                if settings.GROQ_API_KEY:
                    logger.warning("Gemini JSON generation failed (%s), falling back to Groq", e)
                    return await self._generate_json_groq(system_prompt, user_prompt, temperature)
                raise

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.5,
    ) -> str:
        """Generate a plain text response from active LLM provider."""
        if not settings.GEMINI_API_KEY and not settings.GROQ_API_KEY:
            raise RuntimeError("No LLM API key configured (GEMINI_API_KEY / GROQ_API_KEY)")

        if self.primary_provider == "groq" and settings.GROQ_API_KEY:
            try:
                return await self._generate_text_groq(system_prompt, user_prompt, temperature)
            except Exception as e:
                logger.warning("Groq text generation failed (%s), falling back to Gemini", e)
                if settings.GEMINI_API_KEY:
                    return await self._generate_text_gemini(system_prompt, user_prompt, temperature)
                raise
        else:
            try:
                return await self._generate_text_gemini(system_prompt, user_prompt, temperature)
            except Exception as e:
                if settings.GROQ_API_KEY:
                    logger.warning("Gemini text generation failed (%s), falling back to Groq", e)
                    return await self._generate_text_groq(system_prompt, user_prompt, temperature)
                raise

    # -------------------------------------------------------------------------
    # Groq Implementation
    # -------------------------------------------------------------------------

    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=0.5, min=1, max=3),
        retry=retry_if_exception(is_retryable_error),
        reraise=True,
    )
    async def _generate_json_groq(
        self, system_prompt: str, user_prompt: str, temperature: float
    ) -> dict[str, Any]:
        async with self._semaphore:
            headers = {
                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                "Content-Type": "application/json",
            }
            sys_msg = f"{system_prompt}\n\nIMPORTANT: Return ONLY valid JSON."
            payload = {
                "model": settings.GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": sys_msg},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
                "response_format": {"type": "json_object"},
            }
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(self.GROQ_ENDPOINT, headers=headers, json=payload)
                r.raise_for_status()
                data = r.json()
                content = data["choices"][0]["message"]["content"].strip()
                return self._parse_json_string(content)

    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=0.5, min=1, max=3),
        retry=retry_if_exception(is_retryable_error),
        reraise=True,
    )
    async def _generate_text_groq(
        self, system_prompt: str, user_prompt: str, temperature: float
    ) -> str:
        async with self._semaphore:
            headers = {
                "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": settings.GROQ_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                "temperature": temperature,
            }
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.post(self.GROQ_ENDPOINT, headers=headers, json=payload)
                r.raise_for_status()
                data = r.json()
                return data["choices"][0]["message"]["content"].strip()

    # -------------------------------------------------------------------------
    # Gemini Implementation (google-genai SDK)
    # -------------------------------------------------------------------------

    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=0.5, min=1, max=3),
        retry=retry_if_exception(is_retryable_error),
        reraise=True,
    )
    async def _generate_json_gemini(
        self, system_prompt: str, user_prompt: str, temperature: float
    ) -> dict[str, Any]:
        async with self._semaphore:
            client = self._get_client()
            full_prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"
            config = types.GenerateContentConfig(
                temperature=temperature,
                response_mime_type="application/json",
            )
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=settings.GEMINI_MODEL,
                contents=full_prompt,
                config=config,
            )
            return self._parse_json_string(response.text)

    @retry(
        stop=stop_after_attempt(2),
        wait=wait_exponential(multiplier=0.5, min=1, max=3),
        retry=retry_if_exception(is_retryable_error),
        reraise=True,
    )
    async def _generate_text_gemini(
        self, system_prompt: str, user_prompt: str, temperature: float
    ) -> str:
        async with self._semaphore:
            client = self._get_client()
            full_prompt = f"{system_prompt}\n\n---\n\n{user_prompt}"
            config = types.GenerateContentConfig(
                temperature=temperature,
            )
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=settings.GEMINI_MODEL,
                contents=full_prompt,
                config=config,
            )
            return response.text.strip()

    # -------------------------------------------------------------------------
    # Helper: Robust JSON Parser
    # -------------------------------------------------------------------------

    def _parse_json_string(self, text: str) -> dict[str, Any]:
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1] if "\n" in text else text[3:]
            if text.endswith("```"):
                text = text[:-3]
            text = text.strip()

        try:
            return json.loads(text)
        except json.JSONDecodeError:
            start = text.find("{")
            end = text.rfind("}") + 1
            if start != -1 and end > start:
                return json.loads(text[start:end])
            start_arr = text.find("[")
            end_arr = text.rfind("]") + 1
            if start_arr != -1 and end_arr > start_arr:
                return {"items": json.loads(text[start_arr:end_arr])}
            raise

    async def generate_synthesis(
        self,
        system_prompt: str,
        user_prompt: str,
        allowed_identifiers: Set[str],
        temperature: float = 0.4,
    ) -> Tuple[Optional[dict[str, Any]], str, Optional[str]]:
        """Generate 17-section synthesis from active LLM provider with citation validation.

        Returns:
            tuple of (synthesis_dict, generation_mode, model_name)
            generation_mode is either 'gemini' or 'deterministic_fallback'
        """
        if not settings.GEMINI_API_KEY and not settings.GROQ_API_KEY:
            logger.info("No LLM API key configured. Utilizing deterministic_fallback.")
            return None, "deterministic_fallback", None

        try:
            raw_dict = await self.generate_json(system_prompt, user_prompt, temperature=temperature)
            is_valid, invalid_ids = validate_citations(raw_dict, allowed_identifiers)
            if not is_valid:
                logger.warning(
                    "LLM generated invalid/unauthorized citations not present in evidence set: %s. Falling back to deterministic_fallback.",
                    invalid_ids,
                )
                return None, "deterministic_fallback", None

            provider_model = settings.GEMINI_MODEL if self.primary_provider == "gemini" else settings.GROQ_MODEL
            return raw_dict, "gemini", provider_model

        except Exception as e:
            logger.warning("LLM synthesis generation failed: %s. Utilizing deterministic_fallback.", e)
            return None, "deterministic_fallback", None

    # -------------------------------------------------------------------------
    # Specialised operations
    # -------------------------------------------------------------------------

    async def classify_intent(self, query: str) -> str:
        """Classify query intent into one of 6 categories."""
        system = (
            "You are a pharmaceutical research query classifier. "
            "Classify the following query into EXACTLY ONE category:\n"
            "- evidence_retrieval\n- drug_interaction\n- clinical_trial\n"
            "- contradiction_check\n- drug_comparison\n- general_summary\n\n"
            "Respond with ONLY the category label. No punctuation. No explanation."
        )
        result = await self.generate_text(system, query, temperature=0.1)
        result = result.strip().lower().replace(" ", "_")
        valid = {
            "evidence_retrieval", "drug_interaction", "clinical_trial",
            "contradiction_check", "drug_comparison", "general_summary",
        }
        return result if result in valid else "evidence_retrieval"

    async def classify_study_type(self, title: str, abstract: str) -> str:
        """Classify a paper's study design type."""
        system = (
            "You are a biomedical research methodology expert.\n"
            "Given a paper title and abstract, classify the study design into "
            "EXACTLY ONE category:\n"
            "- meta_analysis\n- systematic_review\n- RCT\n- cohort\n"
            "- case_control\n- cross_sectional\n- review_narrative\n"
            "- in_vitro\n- computational\n- case_report\n\n"
            "Respond with ONLY the category label. No punctuation. No explanation."
        )
        user = f"TITLE: {title}\nABSTRACT: {abstract[:1000]}"
        result = await self.generate_text(system, user, temperature=0.1)
        result = result.strip().lower()
        valid = {
            "meta_analysis", "systematic_review", "rct", "cohort",
            "case_control", "cross_sectional", "review_narrative",
            "in_vitro", "computational", "case_report",
        }
        return result if result in valid else "unknown"

    async def nli_inference(
        self, premise: str, hypothesis: str
    ) -> dict[str, float]:
        """Perform Natural Language Inference between two claims."""
        system = (
            "You are a biomedical NLI (Natural Language Inference) expert.\n"
            "Given a PREMISE and a HYPOTHESIS, determine the relationship.\n\n"
            "Return a JSON object with exactly three keys:\n"
            '{"entailment": 0.0, "neutral": 0.0, "contradiction": 0.0}\n'
            "The three values must sum to 1.0.\n"
            "No explanation. Only valid JSON."
        )
        user = f"PREMISE: {premise}\nHYPOTHESIS: {hypothesis}"
        try:
            result = await self.generate_json(system, user, temperature=0.1)
            return {
                "entailment": float(result.get("entailment", 0)),
                "neutral": float(result.get("neutral", 0)),
                "contradiction": float(result.get("contradiction", 0)),
            }
        except Exception:
            return {"entailment": 0.33, "neutral": 0.34, "contradiction": 0.33}

    async def extract_entities(self, text: str) -> list[dict[str, Any]]:
        """Extract biomedical named entities from text."""
        system = (
            "You are a biomedical NER system. Extract ALL pharmaceutical/biomedical "
            "entities from the text.\n\n"
            "Return a JSON array of objects:\n"
            '[{"entity_text": "...", "entity_type": "Drug|Disease|Gene|Protein|Outcome|Population|Procedure", '
            '"canonical_name": "...", "confidence": 0.0}]\n\n'
            "Rules:\n"
            "- Use canonical drug names (e.g. 'metformin' not 'Glucophage')\n"
            "- Map diseases to standard names\n"
            "- Return ONLY valid JSON. No explanation."
        )
        try:
            result = await self.generate_json(
                system, f"TEXT: {text}", temperature=0.1
            )
            if isinstance(result, list):
                return result
            if isinstance(result, dict) and "entities" in result:
                return result["entities"]
            if isinstance(result, dict) and "items" in result:
                return result["items"]
            return []
        except Exception:
            return []

    async def get_embedding(self, text: str) -> list[float]:
        """Get text embedding via Gemini or fallback term-frequency embedding."""
        clean_text = (text or "").strip()
        if not clean_text:
            return self._hash_vector("", 768)

        if settings.GEMINI_API_KEY:
            try:
                client = self._get_client()
                result = await asyncio.to_thread(
                    client.models.embed_content,
                    model=settings.GEMINI_EMBEDDING_MODEL,
                    contents=clean_text[:2048],
                )
                if hasattr(result, "embeddings") and result.embeddings:
                    return list(result.embeddings[0].values)
            except Exception as e:
                logger.warning("Gemini embedding failed: %s", e)

        return self._hash_vector(clean_text, 768)

    async def get_query_embedding(self, text: str) -> list[float]:
        """Get query embedding."""
        clean_text = (text or "").strip()
        if not clean_text:
            return self._hash_vector("", 768)

        if settings.GEMINI_API_KEY:
            try:
                client = self._get_client()
                result = await asyncio.to_thread(
                    client.models.embed_content,
                    model=settings.GEMINI_EMBEDDING_MODEL,
                    contents=clean_text[:2048],
                )
                if hasattr(result, "embeddings") and result.embeddings:
                    return list(result.embeddings[0].values)
            except Exception as e:
                logger.warning("Gemini query embedding failed: %s", e)

        return self._hash_vector(clean_text, 768)

    @staticmethod
    def _hash_vector(text: str, dim: int = 768) -> list[float]:
        """Produce a deterministic normalized vector for text based on word hashes."""
        import hashlib
        vec = [0.0] * dim
        words = text.lower().split()
        if not words:
            return vec
        for word in words:
            h = int(hashlib.md5(word.encode()).hexdigest(), 16)
            idx = h % dim
            val = ((h >> 8) % 1000) / 1000.0 - 0.5
            vec[idx] += val
        # Normalise
        norm = sum(x * x for x in vec) ** 0.5
        if norm > 0:
            vec = [x / norm for x in vec]
        return vec
