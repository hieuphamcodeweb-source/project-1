"""FastAPI entry point for the Academic Report Generator (paper-only mode)."""

from __future__ import annotations

import os
from typing import Any

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.pipeline.outline import generate_outline
from app.pipeline.paper_mode import run_paper_mode
from app.pipeline.writer import generate_latex_body

app = FastAPI(
    title="Academic Report Generator",
    description=(
        "Generates academic LaTeX reports from a topic and a set of PDF papers. "
        "All content is grounded in the provided papers — no external search, "
        "no hallucinated references."
    ),
    version="1.0.0",
)

_MAX_PAPERS = 10


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------


class GenerateRequest(BaseModel):
    topic: str = Field(..., min_length=1, description="Academic topic for the report")
    papers: list[str] = Field(
        ...,
        min_length=1,
        description="Paths to PDF files (max 10)",
    )
    max_tokens: int = Field(
        default=4000,
        gt=0,
        le=16000,
        description="Maximum tokens for the LaTeX body generation",
    )

    @field_validator("papers")
    @classmethod
    def validate_papers(cls, papers: list[str]) -> list[str]:
        if len(papers) > _MAX_PAPERS:
            raise ValueError(f"Maximum {_MAX_PAPERS} papers allowed.")
        for path in papers:
            if not os.path.isfile(path):
                raise ValueError(f"Paper not found: {path!r}")
        return papers


class SectionEntry(BaseModel):
    section: str
    subsections: list[str]


class GenerateResponse(BaseModel):
    latex: str
    sections: list[SectionEntry]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@app.post("/generate", response_model=GenerateResponse)
async def generate_report(request: GenerateRequest) -> GenerateResponse:
    """Run the full paper-only pipeline and return a LaTeX report."""
    try:
        # 1. Generate outline
        outline: list[dict[str, Any]] = await generate_outline(request.topic)

        # 2–5. PaperQA: load docs, generate questions, query, aggregate notes
        notes: dict[str, Any] = await run_paper_mode(
            topic=request.topic,
            outline=outline,
            paper_paths=request.papers,
        )

        # 6–7. Generate LaTeX body and wrap with template
        latex: str = await generate_latex_body(
            topic=request.topic,
            outline=outline,
            notes=notes,
            paper_paths=request.papers,
            max_tokens=request.max_tokens,
        )

    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    sections = [
        SectionEntry(
            section=entry.get("section", ""),
            subsections=entry.get("subsections", []),
        )
        for entry in outline
    ]

    return GenerateResponse(latex=latex, sections=sections)
