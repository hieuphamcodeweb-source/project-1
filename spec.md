# Academic Report Generator (Paper-Only Mode)

## 1. Overview

Build a Python backend service that generates academic reports in LaTeX format from a given topic and a set of PDF papers.

This system uses a **paper-only pipeline**:
- All content must be derived from provided papers
- No external search
- No hallucinated references

The system must prioritize:
- Citation accuracy
- Deterministic structure
- Low cost

---

## 2. Tech Stack

- Python 3.11
- FastAPI
- Async/await
- OpenAI API
- PaperQA (for document QA)
- pypdf (PDF parsing if needed)
- No database
- No frontend

---

## 3. API Specification

### POST /generate

#### Request

```json
{
  "topic": "string",
  "papers": ["path/to/file1.pdf", "path/to/file2.pdf"],
  "max_tokens": 4000
}

### Response 

{
  "latex": "full latex document",
  "sections": [
    {
      "section": "Introduction",
      "subsections": ["Background", "Motivation"]
    }
  ]
}

4. System Architecture

Pipeline:

Generate outline
Load papers into PaperQA
Generate questions per section
Query PaperQA for answers + citations
Aggregate notes
Generate LaTeX report
Wrap with LaTeX template

5. Project Structure

app/
  main.py
  pipeline/
    outline.py
    paper_mode.py
    writer.py
  prompts/
    outline.txt
    questions.txt
    writer.txt
  latex/
    template.tex
  utils/
    citation.py

    6. Functional Components
6.1 Outline Generator
Goal

Generate structured academic outline.

Constraints
Max 5 sections
Each section max 3 subsections
Output must be JSON
Output format
[
  {
    "section": "Introduction",
    "subsections": ["Background", "Problem Statement"]
  }
]
6.2 Question Generator

For each section + subsection, generate 1–2 questions.

Example

Section: "Methodology"

Questions:

What are the main methods used?
How does method A differ from method B?
6.3 PaperQA Integration
Requirements
Use PaperQA Docs API
Load all PDFs
Query using generated questions
Expected Output

Each query returns:

Answer text
Supporting citations
Rules
Answers must be grounded in documents
No external knowledge
Keep answers concise (3–6 sentences)
6.4 Notes Aggregation

Aggregate all Q&A into structured notes:

{
  "Introduction": [
    {
      "question": "...",
      "answer": "...",
      "citations": ["paper1.pdf"]
    }
  ]
}
6.5 Writer (LaTeX Generation)
Goal

Convert:

topic
outline
notes

→ into valid LaTeX document body

Requirements
Use:
\section{}
\subsection{}
Formal academic tone
Do NOT hallucinate references
Use citations if available
Citation Format

Use:

\cite{key}

Where:

key = filename without extension

Example:

attention_is_all_you_need.pdf → \cite{attention_is_all_you_need}
6.6 LaTeX Template

Use this template:

\documentclass{article}
\usepackage{amsmath}
\usepackage{hyperref}

\title{Generated Report}
\author{}
\date{}

\begin{document}

\maketitle

% CONTENT HERE

\end{document}
6.7 Final Output
Replace % CONTENT HERE with generated body
Return full LaTeX string
7. Prompt Design
7.1 outline.txt
Generate an academic outline for the topic: {topic}

Constraints:
- Max 5 sections
- Each section max 3 subsections
- Return JSON only
7.2 questions.txt
Given the section: {section}
and subsection: {subsection}

Generate 1-2 academic questions to extract key information.
7.3 writer.txt
Write an academic report in LaTeX.

Topic:
{topic}

Outline:
{outline}

Notes:
{notes}

Requirements:
- Use \section and \subsection
- Formal academic tone
- Include citations using \cite{}
- Do not hallucinate references
- Output only LaTeX body
8. Citation Utility

Create helper:

def filename_to_key(path: str) -> str:
    # remove directory + extension
    # replace spaces with underscore
9. Constraints
Max papers: 10
Max questions per subsection: 2
Max retrieved answers per query: 1
Temperature: 0.2
10. Non-Goals

Do NOT implement:

authentication
frontend
database
caching
distributed workers
11. Success Criteria

System is correct if:

Accepts topic + PDFs
Produces structured LaTeX
Uses citations from papers
No hallucinated references
Runs locally with minimal setup