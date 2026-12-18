# Bank Employee Intranet

Internal employee portal combining Google Workspace APIs (Gmail, Drive, Calendar) with Vertex AI / Gemini, automated document processing, and RAG over internal banking procedures.

> **Note on the frontend:** Everything under `frontend/` is 100% AI-generated. The primary engineering focus of this repository is the backend, Google Cloud / Workspace integrations, PromptOps, containerization, and CI/CD security pipeline.

## Status

Work in progress. Core backend endpoints, authentication, document processing, and CI/CD pipelines are implemented; remaining Workspace and RAG endpoints currently return `501 Not Implemented`.

| Area | Status | Details |
| :--- | :--- | :--- |
| Health check | Implemented | `GET /health` |
| Google OAuth 2.0 (PKCE) | Implemented | `GET /auth/login`, `GET /auth/callback` |
| Google Calendar | Implemented | `GET /api/v1/calendar/events` via `CalendarService` |
| Document processing | Partial | `POST /api/v1/documents/process` supports CSV and PDF (up to 10 MB) with Pandas, `pypdf`, and Gemini summarization; other formats return `501` |
| PromptOps | Implemented | Versioned YAML prompt templates under `backend/prompts/`, validated in CI |
| Dashboard aggregation | Planned | `GET /api/v1/dashboard` returns `501` |
| Gmail AI assistant | Planned | `GET /api/v1/gmail/messages` returns `501` |
| Google Drive integration | Planned | `GET /api/v1/drive/documents` returns `501` |
| Knowledge base (RAG) | Planned | `POST /api/v1/knowledge/query` (Vertex AI + `pgvector`) returns `501` |
| Frontend UI | Implemented | 100% AI-generated React + Tailwind SPA with views and mock data |

## Tech Stack

- **Backend:** Python 3.13+, FastAPI, Pydantic v2, `pydantic-settings`, `uv`, Pandas, `pypdf`
- **AI / ML:** Gemini / Vertex AI via the official `google-genai` SDK
- **Google APIs:** `google-api-python-client`, `google-auth-oauthlib` (OAuth 2.0 with PKCE)
- **Database:** PostgreSQL 16 with `pgvector` (via Docker Compose for local development)
- **Frontend (100% AI-generated, not the goal of this repository):** React 19, TypeScript, Tailwind CSS 4, Vite 8, `lucide-react`, served in Docker via Apache HTTP Server (`httpd:2.4-alpine`)
- **Cloud & Deployment:** Docker, Docker Compose, GitHub Actions, GHCR, Google Cloud Run (canary revisions and rollback in `europe-central2`), Workload Identity Federation (WIF)

## Repository Structure

```text
.
|-- .github/
|   |-- actions/          # Composite actions (Trivy, Grype, OSV-Scanner, Gitleaks, Semgrep, image build/SBOM/attest)
|   |-- workflows/
|   |   |-- main.yml                  # Build, lint, test, security scans, image build/push/attest
|   |   |-- prompts-ci.yml            # Prompt template lint and pytest validation
|   |   |-- deploy-canary.yml         # Manual Cloud Run canary rollout (10% -> 50% -> 100% / rollback)
|   |   `-- dependabot-auto-merge.yml # Auto-approve and squash-merge patch/minor Dependabot PRs
|   `-- dependabot.yml    # Weekly updates for GitHub Actions, npm (grouped vite), and Docker
|-- backend/
|   |-- app/
|   |   |-- core/         # Settings, FastAPI dependency providers, Google OAuth 2.0 helpers
|   |   |-- models/       # Pydantic v2 request/response schemas
|   |   |-- routers/      # HTTP endpoints (auth, intranet)
|   |   |-- services/     # Business logic (CalendarService, DocumentService, GeminiService)
|   |   |-- utils/        # Versioned YAML prompt loader
|   |   `-- main.py       # FastAPI application entrypoint
|   |-- prompts/          # Versioned YAML prompts (e.g., summarize_prompt.yml)
|   |-- tests/            # Unit tests (pytest)
|   |-- Dockerfile        # Multi-stage build, non-root user, OS patching, PORT support
|   |-- pyproject.toml
|   `-- uv.lock
|-- frontend/             # 100% AI-generated React + TypeScript + Tailwind SPA
|   |-- src/
|   |-- apache.conf       # Reverse proxy (/api, /health -> backend:8000) and SPA fallback
|   |-- Dockerfile        # Multi-stage build (Vite -> httpd:2.4-alpine with apk upgrade)
|   `-- package.json
|-- infra/                # Infrastructure definitions (placeholder)
|-- sample_data/          # Sample input data (placeholder)
|-- .env.example
`-- docker-compose.yml
```

## Getting Started

### Prerequisites

- Python 3.13+ and [uv](https://docs.astral.sh/uv/) (for local backend development)
- Node.js 22+ and npm (for local frontend development)
- Docker and Docker Compose (for containerized runs and PostgreSQL + `pgvector`)

### Environment Configuration

Copy the example environment file and fill in any values needed for the integrations you want to test:

```bash
cp .env.example .env
```

Key variable groups in `.env.example`:

- **App & ports:** `APP_ENV`, `LOG_LEVEL`, `BACKEND_PORT` (default `8000`), `FRONTEND_PORT` (default `8080`)
- **Database:** `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT`, `DATABASE_URL`
- **GCP:** `GCP_PROJECT_ID`, `GCP_LOCATION`, `GCS_BUCKET_NAME`, `PUBSUB_GMAIL_TOPIC`
- **Gemini / Vertex AI:** `GEMINI_API_KEY`, `USE_VERTEX_AI`, `GEMINI_MODEL`, `GEMINI_EMBEDDING_MODEL`
- **Google OAuth 2.0:** `GOOGLE_OAUTH_CLIENT_ID`, `GOOGLE_OAUTH_CLIENT_SECRET`, `GOOGLE_OAUTH_REDIRECT_URI`

Never commit `.env`, `client_secret*.json`, `token.json`, or service account key files.

### Run with Docker Compose

Starts PostgreSQL 16 (`pgvector`), the FastAPI backend, and the Apache-served frontend:

```bash
docker compose up --build
```

- Frontend: `http://localhost:8080` (proxies `/api/` and `/health` to `backend:8000`)
- Backend API: `http://localhost:8000`
- OpenAPI docs: `http://localhost:8000/docs`

### Run Backend Locally

```bash
cd backend
uv sync --dev
uv run uvicorn app.main:app --reload --port 8000
```

### Run Frontend Locally

```bash
cd frontend
npm ci
npm run dev
```

The Vite dev server runs at `http://localhost:5173` and proxies `/api` and `/health` to `http://localhost:8000`.

## API Endpoints

| Method | Path | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Liveness check |
| `GET` | `/auth/login` | Starts Google OAuth 2.0 PKCE login flow |
| `GET` | `/auth/callback` | Exchanges authorization code for token |
| `GET` | `/api/v1/calendar/events` | Lists upcoming Google Calendar events |
| `POST` | `/api/v1/documents/process` | Uploads and processes a CSV or PDF document (max 10 MB) |
| `GET` | `/api/v1/dashboard` | Dashboard summary (placeholder, `501`) |
| `GET` | `/api/v1/gmail/messages` | Gmail messages list (placeholder, `501`) |
| `GET` | `/api/v1/drive/documents` | Google Drive documents list (placeholder, `501`) |
| `POST` | `/api/v1/knowledge/query` | RAG knowledge base query (placeholder, `501`) |

## Testing and Linting

### Backend

Unit tests are isolated from live GCP and Google APIs using dependency overrides and mocks:

```bash
cd backend
uv run ruff check .
uv run pytest
```

### Frontend

```bash
cd frontend
npm run build
```

## CI/CD and Security

- **Main CI (`main.yml`):** Runs on pushes/PRs to `main`. Executes backend lint and tests, frontend TypeScript/Vite build, dependency scanning (Trivy, Grype, OSV-Scanner), secret scanning (Gitleaks), SAST (Semgrep), ignore-policy validation, and SARIF upload to GitHub Code Scanning. Builds backend and frontend Docker images, gates on fixable `HIGH`/`CRITICAL` vulnerabilities with Trivy, generates Syft SBOMs, and on `main` pushes images to GHCR with provenance and SBOM attestations.
- **PromptOps (`prompts-ci.yml`):** Validates changes to `backend/prompts/**` and the prompt loader.
- **Canary deployment (`deploy-canary.yml`):** Manual workflow for Cloud Run (`europe-central2`) supporting `deploy-canary-10`, `shift-50`, `promote-100`, and `rollback` using Workload Identity Federation.
- **Dependabot (`dependabot.yml` + `dependabot-auto-merge.yml`):** Checks weekly for updates to GitHub Actions, frontend npm packages (with `vite` and `@vitejs/*` grouped), and Docker base images. Automatically approves and enables squash auto-merge for `patch` and `minor` updates; `major` updates remain manual.

## Cloud Run Notes

- The backend container runs as a non-root user and listens on `${PORT}` (defaulting to `8000` locally).
- `frontend/apache.conf` currently targets `http://backend:8000` and port `80` for Docker Compose; update the proxy upstream and listen port (`PORT`) before deploying the frontend container to Cloud Run.
