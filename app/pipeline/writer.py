"""LaTeX writer: converts topic + outline + notes into a LaTeX body."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from openai import AsyncOpenAI

_WRITER_PROMPT_PATH = Path(__file__).parent.parent / "prompts" / "writer.txt"
_TEMPLATE_PATH = Path(__file__).parent.parent / "latex" / "template.tex"

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI()
    return _client


def _load_writer_prompt() -> str:
    return _WRITER_PROMPT_PATH.read_text(encoding="utf-8")


def _load_template() -> str:
    return _TEMPLATE_PATH.read_text(encoding="utf-8")


def _format_notes_for_prompt(notes: dict[str, list[dict[str, Any]]]) -> str:
    """Render the notes dict as a readable string for the writer prompt."""
    lines: list[str] = []
    for section, entries in notes.items():
        lines.append(f"## {section}")
        for entry in entries:
            subsection = entry.get("subsection", "")
            question = entry.get("question", "")
            answer = entry.get("answer", "")
            citations = entry.get("citations", [])

            lines.append(f"  Subsection: {subsection}")
            lines.append(f"  Q: {question}")
            lines.append(f"  A: {answer}")
            if citations:
                cite_list = ", ".join(f"\\cite{{{c}}}" for c in citations)
                lines.append(f"  Citations: {cite_list}")
            lines.append("")
    return "\n".join(lines)


def _build_bibliography(paper_paths: list[str]) -> str:
    """Build a LaTeX thebibliography block from the list of PDF paths."""
    from app.utils.citation import filename_to_key

    items: list[str] = []
    for path in paper_paths:
        key = filename_to_key(path)
        # Use the filename as the human-readable label
        label = Path(path).stem
        items.append(f"  \\bibitem{{{key}}}\n  {label}.")

    if not items:
        return ""

    body = "\n\n".join(items)
    return f"\\begin{{thebibliography}}{{99}}\n\n{body}\n\n\\end{{thebibliography}}"


async def generate_latex_body(
    topic: str,
    outline: list[dict[str, Any]],
    notes: dict[str, list[dict[str, Any]]],
    paper_paths: list[str],
    max_tokens: int = 4000,
) -> str:
    """Call OpenAI to write the LaTeX body, then wrap it in the template.

    Returns the full LaTeX document string.
    """
    prompt_template = _load_writer_prompt()

    outline_text = json.dumps(outline, indent=2)
    notes_text = _format_notes_for_prompt(notes)

    prompt = prompt_template.format(
        topic=topic,
        outline=outline_text,
        notes=notes_text,
    )

    client = _get_client()
    response = await client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0.2,
        max_tokens=max_tokens,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an academic LaTeX writer. "
                    "Output only valid LaTeX body content — "
                    "no \\documentclass, no \\begin{document}, no preamble."
                ),
            },
            {"role": "user", "content": prompt},
        ],
    )

    body: str = response.choices[0].message.content or ""
    body = body.strip()

    # Strip accidental markdown fences
    if body.startswith("```"):
        parts = body.split("```")
        body = parts[1] if len(parts) > 1 else body
        if body.startswith("latex") or body.startswith("tex"):
            body = body.split("\n", 1)[1] if "\n" in body else body

    # Append bibliography
    bibliography = _build_bibliography(paper_paths)
    if bibliography:
        body = body + "\n\n" + bibliography

    # Inject body into template
    template = _load_template()
    full_doc = template.replace("% CONTENT HERE", body)

    return full_doc
