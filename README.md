# Grounded Incident Copilot

[한국어 README](README.ko.md)

An evidence-grounded incident triage app that redacts sensitive logs, retrieves local runbooks, produces a structured analysis, and exposes every step for review.

![Grounded Incident Copilot demo](docs/demo.png)

This is a deliberately small production-style AI application. It demonstrates the parts that a chatbot demo usually skips: trust boundaries, citations, deterministic fallback, persistence, evaluation, and human approval before operational changes.

## What it proves

- Python and FastAPI API design with generated OpenAPI docs
- Retrieval-augmented analysis over an inspectable runbook corpus
- Optional OpenAI Responses API integration with Pydantic structured output
- Secret and email redaction before retrieval or model calls
- SQLite persistence and a usable vanilla JavaScript interface
- Trace data for redaction, retrieval, analysis, and persistence
- Regression evaluation for retrieval, severity, and citation coverage
- Docker and GitHub Actions delivery paths

## Run locally

PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open <http://127.0.0.1:8000>. API documentation is available at <http://127.0.0.1:8000/docs>.

The default `demo` provider is deterministic and needs no API key. It exercises the same redaction, retrieval, citation, persistence, trace, and evaluation paths as the model-backed mode.

## Optional OpenAI mode

Set the provider explicitly so an API key is never used by accident:

```powershell
$env:AI_PROVIDER = "openai"
$env:OPENAI_MODEL = "gpt-5.6-luna"
$env:OPENAI_API_KEY = "your-key"
.\.venv\Scripts\python -m uvicorn app.main:app --reload
```

`OPENAI_MODEL` is configurable. `gpt-5.6-luna` is the default because it supports structured output and is the cost-sensitive GPT-5.6 tier at the time of this release. Do not commit `.env` or API keys.

## Architecture

```mermaid
flowchart LR
    A[Incident logs] --> B[Secret redaction]
    B --> C[BM25 runbook retrieval]
    C --> D[Structured analysis]
    D --> E[Citations and trace]
    E --> F[(SQLite)]
    D -. optional .-> G[OpenAI Responses API]
    D --> H[Deterministic fallback]
```

The app never executes remediation. It recommends bounded checks and marks every result as requiring human approval.

## Evaluation

Run the unit and API checks, then the small golden dataset:

```powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python scripts\evaluate.py
```

The evaluator fails when any case misses its expected runbook in the top three results, assigns the wrong severity, or returns an uncited result. See [`data/evals.json`](data/evals.json) for the inspectable cases.

Baseline on 2026-07-21:

| Check | Result |
| --- | --- |
| Retrieval hit@3 | 6/6 (100%) |
| Severity accuracy | 6/6 (100%) |
| Citation coverage | 6/6 (100%) |
| Unit and API tests | 4/4 passed |

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Provider and runbook status |
| `POST` | `/api/analyze` | Redact, retrieve, analyze, trace, and persist |
| `GET` | `/api/incidents` | List recent analyses |
| `GET` | `/api/incidents/{id}` | Retrieve one saved analysis |

## Security boundaries

- Request fields have explicit size limits.
- Credentials, bearer tokens, password-like assignments, and email addresses are redacted before retrieval or model input.
- Logs and runbooks are identified as untrusted data in the model prompt.
- Model output is schema-validated; OpenAI failure degrades to the deterministic analyzer.
- Citations come from the local retrieval result, not model-generated paths.
- The browser receives a restrictive Content Security Policy and framing protections.
- No operational tool or shell command is available to the analyzer.

## Scope

The five-runbook demo uses explainable local BM25 retrieval instead of a vector database. Add embeddings or hybrid search only when a larger corpus causes measured retrieval misses. Authentication, multi-user tenancy, and automated remediation are intentionally outside this portfolio slice.

## License

MIT — see [LICENSE](LICENSE).
