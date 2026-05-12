from __future__ import annotations

import json

from google import genai
from google.genai import types

from app.config import settings
from app.schemas import ExtractedFields, GeminiExtractionPayload


EXTRACTION_INSTRUCTIONS = """You extract structured First Notice of Loss (FNOL) insurance fields.

Rules:
- Read ONLY what is supported by the attached document text.
- Copy values faithfully (normalize spacing; do not invent identifiers or amounts).
- Strings: use an empty string "" when the document does not provide the value.
- Numbers (estimatedDamage, initialEstimate): use JSON null when not provided or not parseable as a number.
- effectiveDates may be a single date range text if shown that way (e.g. "2024-01-01 to 2025-01-01").
- attachments should summarize referenced attachments if mentioned (otherwise "").
- thirdParties should list other involved parties if any (otherwise "").
"""


def _wrap_plain_text_prompt(document_text: str, filename: str) -> str:
    return (
        EXTRACTION_INSTRUCTIONS
        + "\n--- DOCUMENT START ---\n"
        + document_text
        + "\n--- DOCUMENT END ---\n"
        + f"\nDocument filename hint: {filename}\n"
        + "Return JSON matching the response schema."
    )


def _build_client() -> genai.Client:
    if settings.gemini_api_key:
        return genai.Client(api_key=settings.gemini_api_key)
    return genai.Client()


def _generate_extracted_fields(contents: str | list[types.Part]) -> ExtractedFields:
    client = _build_client()
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=contents,
        config=types.GenerateContentConfig(
            temperature=0.2,
            response_mime_type="application/json",
            response_schema=GeminiExtractionPayload.model_json_schema(),
        ),
    )
    raw = (response.text or "").strip()
    if not raw:
        raise RuntimeError("Gemini returned an empty response.")
    payload = json.loads(raw)
    wrapped = GeminiExtractionPayload.model_validate(payload)
    return wrapped.extractedFields


def extract_fnol_from_document(*, mime_type: str, data: bytes, filename: str) -> ExtractedFields:
    prompt = EXTRACTION_INSTRUCTIONS + (
        f"\nDocument filename hint: {filename}\nReturn JSON matching the response schema."
    )
    parts: list[types.Part] = [
        types.Part.from_bytes(data=data, mime_type=mime_type),
        types.Part.from_text(text=prompt),
    ]
    return _generate_extracted_fields(parts)


def extract_fnol_from_plain_text(*, text: str, filename: str) -> ExtractedFields:
    prompt = _wrap_plain_text_prompt(text, filename)
    return _generate_extracted_fields(prompt)
