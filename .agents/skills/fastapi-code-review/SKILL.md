---
name: fastapi-code-review
description: >-
  Use this skill when reviewing Python, FastAPI, Pydantic, pgvector, Pandas,
  Dockerfile, or CI/CD changes in the Bank Employee Intranet repository.
---

# FastAPI & GCP Code Review Checklist

Perform a structured engineering review of modified or newly created files.

## Review Procedure

1. Inspect changes with `git status` and `git diff` and read relevant files.
2. Run automated checks if configured (`uv run pytest`, `uv run ruff check .`).
3. Evaluate across five areas:
   - **API & Architecture**: clean separation of `routers/`, `services/`, `models/`, and `core/`; appropriate HTTP status codes and error handling.
   - **Pydantic & Typing**: strict Pydantic v2 validation for inputs, LLM structured outputs, and webhook payloads; complete type annotations.
   - **Data & RAG**: parameterized SQL / SQLAlchemy queries, safe `pgvector` distance queries, deterministic chunking and source attribution.
   - **GCP & Security**: no hardcoded credentials or secrets in logs; ADC / Secret Manager usage; OIDC verification and idempotency on Pub/Sub webhooks.
   - **Tests**: deterministic unit tests that mock external Vertex AI and Google Workspace API calls.
4. Report findings grouped by:
   - **Must-fix** (bugs, security issues, broken contracts)
   - **Suggestions** (idiomatic improvements, maintainability, performance)
   - **Verification** (commands run and test/lint results)

