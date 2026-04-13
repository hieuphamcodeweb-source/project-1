"""Outline generator: produces a structured academic outline via OpenAI."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from openai import AsyncOpenAI

_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "outline.txt"

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI()
    return _client


def _load_prompt() -> str:
    return _PROMPT_PATH.read_text(encoding="utf-8")


async def generate_outline(topic: str) -> list[dict[str, Any]]:
    """Generate a structured academic outline for *topic*.

    Returns a list of dicts with keys ``section`` and ``subsections``.
    Max 5 sections, max 3 subsections each, as enforced by the prompt.
    """
    prompt_template = _load_prompt()
    prompt = prompt_template.format(topic=topic)

    client = _get_client()
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0.2,
        response_format={"type": "json_object"},
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an academic writing assistant. "
                    "Always respond with valid JSON."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    )

    raw = response.choices[0].message.content or "{}"
    data = json.loads(raw)

    # The model may wrap the list in a key (e.g. {"outline": [...]})
    if isinstance(data, list):
        outline = data
    else:
        # Find the first list value in the dict
        outline = next(
            (v for v in data.values() if isinstance(v, list)),
            [],
        )

    # Enforce spec constraints
    outline = outline[:5]
    for entry in outline:
        entry["subsections"] = entry.get("subsections", [])[:3]

    return outline
