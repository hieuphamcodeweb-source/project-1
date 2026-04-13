# Academic Report Generator (Paper-Only Mode)

A Python backend service that generates academic reports in LaTeX format from a given topic and a set of PDF papers.

All content is derived exclusively from the provided papers — no external search, no hallucinated references.

## Setup

### Requirements

- Python 3.11+
- An OpenAI API key

### Installation

```bash
pip install -r requirements.txt
```

### Environment

```bash
export OPENAI_API_KEY=sk-...
```

## Running

```bash
uvicorn app.main:app --reload
```

The service starts on `http://localhost:8000`.

## API

### `POST /generate`

**Request body:**

```json
{
  "topic": "Transformer models in NLP",
  "papers": [
    "/path/to/attention_is_all_you_need.pdf",
    "/path/to/bert.pdf"
  ],
  "max_tokens": 4000
}
```

- `topic` — The subject of the report.
- `papers` — List of absolute or relative paths to PDF files (max 10).
- `max_tokens` — Maximum tokens for the LaTeX body generation (default: 4000).

**Response:**

```json
{
  "latex": "\\documentclass{article}\n...",
  "sections": [
    {
      "section": "Introduction",
      "subsections": ["Background", "Motivation"]
    }
  ]
}
```

## Pipeline

1. Generate a structured outline (max 5 sections, max 3 subsections each)
2. Load all PDFs into PaperQA
3. Generate 1–2 questions per section/subsection
4. Query PaperQA for grounded answers with citations
5. Aggregate notes by section
6. Generate LaTeX report body via OpenAI
7. Wrap with LaTeX template and return

## Constraints

- Max papers: 10
- Max questions per subsection: 2
- Max retrieved sources per query: 1
- LLM temperature: 0.2
- No authentication, frontend, database, or caching
# project-1
