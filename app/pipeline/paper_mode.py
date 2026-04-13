"""PaperQA integration: load PDFs, generate questions, query for answers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openai import AsyncOpenAI
from paperqa import Docs, Settings

from app.utils.citation import filename_to_key

_QUESTIONS_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "questions.txt"

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI()
    return _client


def _load_questions_prompt() -> str:
    return _QUESTIONS_PROMPT_PATH.read_text(encoding="utf-8")


def _paperqa_settings() -> Settings:
    """Return PaperQA Settings tuned to the spec constraints."""
    settings = Settings()
    settings.temperature = 0.2
    settings.answer.answer_max_sources = 1
    return settings


async def _generate_questions(section: str, subsection: str) -> list[str]:
    """Ask the LLM for 1–2 research questions for the given section/subsection."""
    prompt_template = _load_questions_prompt()
    prompt = prompt_template.format(section=section, subsection=subsection)

    client = _get_client()
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0.2,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an academic research assistant. "
                    "Return only a JSON array of question strings."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    )

    raw = (response.choices[0].message.content or "[]").strip()
    # Strip markdown fences if the model adds them
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        questions: list[str] = json.loads(raw)
    except json.JSONDecodeError:
        # Fallback: treat the whole response as a single question
        questions = [raw] if raw else []

    # Enforce max 2 questions per subsection
    return questions[:2]


async def _query_paper(
    docs: Docs,
    question: str,
    paper_keys: list[str],
    settings: Settings,
) -> dict[str, Any]:
    """Query PaperQA and return a structured answer with citation keys."""
    session = await docs.aquery(question, settings=settings)

    answer_text: str = session.answer or ""

    # Extract citation keys from the context chunks that PaperQA selected
    cited_keys: list[str] = []
    for ctx in session.contexts:
        try:
            docname: str = ctx.text.doc.docname
        except AttributeError:
            continue
        # Map PaperQA's docname back to our citation key.
        # We set docname = filename_to_key(path) during aadd, so they match.
        if docname in paper_keys:
            if docname not in cited_keys:
                cited_keys.append(docname)

    return {
        "answer": answer_text,
        "citations": cited_keys,
    }


async def run_paper_mode(
    topic: str,
    outline: list[dict[str, Any]],
    paper_paths: list[str],
) -> dict[str, list[dict[str, Any]]]:
    """Full paper-only pipeline.

    Loads all PDFs into PaperQA, then for every section/subsection pair
    generates questions and queries PaperQA for grounded answers.

    Returns notes dict keyed by section name:
    {
        "Introduction": [
            {"question": "...", "answer": "...", "citations": ["key1"]}
        ],
        ...
    }
    """
    # Map cite key → original path for reference
    paper_keys = [filename_to_key(p) for p in paper_paths]

    settings = _paperqa_settings()

    # Load all PDFs into PaperQA with explicit docname = citation key
    docs = Docs()
    for path, key in zip(paper_paths, paper_keys):
        await docs.aadd(path, docname=key, settings=settings)

    notes: dict[str, list[dict[str, Any]]] = {}

    for section_entry in outline:
        section: str = section_entry.get("section", "")
        subsections: list[str] = section_entry.get("subsections", [])
        section_notes: list[dict[str, Any]] = []

        for subsection in subsections:
            questions = await _generate_questions(section, subsection)

            for question in questions:
                result = await _query_paper(docs, question, paper_keys, settings)
                section_notes.append(
                    {
                        "subsection": subsection,
                        "question": question,
                        "answer": result["answer"],
                        "citations": result["citations"],
                    }
                )

        notes[section] = section_notes

    return notes
