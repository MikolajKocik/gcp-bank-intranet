---
description: Architecture standards, coding conventions, and GCP security guidelines for the Bank Employee Intranet repository.
---

# AGENTS.md — Bank Employee Intranet

## 1. Project Overview

**Bank Employee Intranet** is an internal employee portal integrating Google Workspace APIs (Gmail, Drive, Calendar) with Vertex AI / Gemini, RAG over internal banking procedures, and automated document analytics.

## 2. Technology Stack & Architecture

- **Backend**: Python 3.13, FastAPI, Pydantic v2, managed with `uv`.
- **AI / ML**: Vertex AI / Gemini via the official `google-genai` SDK (prefer structured Pydantic outputs over brittle text parsing).
- **Database**: PostgreSQL 16 + `pgvector` (run via `docker-compose.yml` for local development).
- **Storage & Messaging**: Google Cloud Storage (GCS) for documents and reports; Google Cloud Pub/Sub for event-driven Gmail/Drive ingestion.
- **Google APIs**: Gmail API, Google Drive API, Google Calendar API, Google OAuth 2.0 / OIDC.
- **Frontend**: React + TypeScript + Tailwind CSS (Vite), served via Apache HTTP Server (`httpd`) in Docker, connecting to FastAPI REST endpoints.
- **Deployment**: Docker, Docker Compose, GitHub Actions, Artifact Registry, Google Cloud Run (revisions + Canary traffic splitting), Google Cloud Secret Manager.

## 3. Code Organization & Standards

- Keep clear layer separation inside `backend/app/`:
  - `routers/` — HTTP transport, request/response schemas, status codes, dependency injection.
  - `services/` — business logic and integrations with Vertex AI, Google APIs, GCS, Pandas, and RAG.
  - `models/` — Pydantic v2 DTOs and database models.
  - `core/` — configuration (`pydantic-settings`), logging, and OAuth/OIDC security helpers.
- Validate all external inputs, LLM structured outputs, and Pub/Sub webhook payloads with Pydantic v2.
- Keep unit tests isolated from live GCP / Google APIs using dependency overrides or mocks (`uv run pytest`).
- Format and lint with `ruff` before committing (`uv run ruff check .`).

## 4. Security & GCP Operational Hygiene

- **Never commit secrets**: `.env`, OAuth `client_secret*.json`, `token.json`, or Service Account key files must never enter version control.
- Prefer keyless authentication: Application Default Credentials (ADC) locally, attached Service Accounts on Cloud Run, and Workload Identity Federation (WIF) in GitHub Actions.
- Verify OIDC tokens on all Cloud Pub/Sub push webhook endpoints and design webhook handlers to be idempotent.
- Design services for Cloud Run scale-to-zero and respect GCP budget/free-tier limits.
- **Git safety**: Never run `git commit` or `git push` autonomously without explicit user approval.

## 5. Project Skills

- `.agents/skills/fastapi-code-review/SKILL.md` — engineering review checklist for FastAPI endpoints, Pydantic models, RAG/pgvector queries, and GCP security.
- `.agents/skills/gcp-deploy-checklist/SKILL.md` — pre-deployment and Canary rollout checklist for Cloud Run, Artifact Registry, Secret Manager, and Pub/Sub.
- `.agents/skills/meridian-ui-design/SKILL.md` — UI/UX design system for the Meridian Bank Intranet frontend (sharp tiles, Google light palette, office-focused copy, and module layout patterns).
