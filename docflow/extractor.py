"""Core of docflow: text in -> validated Pydantic object out.

Flow:
  1. Build a prompt containing the JSON Schema of the target model.
  2. Ask the LLM for JSON only.
  3. Validate with Pydantic.
  4. If validation fails, send the errors back to the LLM and retry
     (self-correction loop) up to `max_retries` times.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field

from pydantic import BaseModel, ValidationError

from .llm import LLMClient

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a precise data-extraction engine.
Extract information from the user's document and return ONLY a JSON object
that matches this JSON Schema:

{schema}

Rules:
- Use null for fields that are not present. Never invent data.
- Dates must be ISO format (YYYY-MM-DD).
- Numbers must be plain numbers (no currency symbols or thousands separators).
- Output JSON only, no explanations, no markdown fences."""


class ExtractionError(Exception):
    pass


@dataclass
class ExtractionResult:
    data: BaseModel
    attempts: int
    raw_outputs: list[str] = field(default_factory=list)


def _strip_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1] if "\n" in text else ""
        text = text.rsplit("```", 1)[0]
    return text.strip()


def extract(
    text: str,
    schema: type[BaseModel],
    llm: LLMClient,
    max_retries: int = 2,
) -> ExtractionResult:
    schema_json = json.dumps(schema.model_json_schema(), indent=2)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT.format(schema=schema_json)},
        {"role": "user", "content": text},
    ]
    raw_outputs: list[str] = []

    for attempt in range(1, max_retries + 2):
        raw = llm.complete_json(messages)
        raw_outputs.append(raw)
        try:
            data = schema.model_validate_json(_strip_fences(raw))
            return ExtractionResult(data=data, attempts=attempt, raw_outputs=raw_outputs)
        except ValidationError as e:
            log.warning("Attempt %d failed validation: %s", attempt, e.error_count())
            messages += [
                {"role": "assistant", "content": raw},
                {
                    "role": "user",
                    "content": "Your JSON did not match the schema. Fix these errors and return the "
                    f"full corrected JSON only:\n{e}",
                },
            ]

    raise ExtractionError(f"Could not get valid output after {max_retries + 1} attempts")
