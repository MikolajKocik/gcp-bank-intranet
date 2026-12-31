# GCP Cloud Run + Secret Manager + Cloud Scheduler Runbook

Produkcyjna konfiguracja wzorca **Cloud Scheduler (Cron) → OIDC JWT → Cloud Run (FastAPI + OIDC-protected `/mcp`) → Google ADK `SequentialAgent`** w regionie `europe-central2`.

> **Architektura bezpieczeństwa (fail-closed / banking-grade):**
> - Brak kluczy JSON Service Account w repozytorium ani w obrazie Dockera.
> - Token OAuth (`token.json`) przechowywany wyłącznie w **Google Cloud Secret Manager** i montowany read-only (`/secrets/google-oauth/token.json`).
> - Usługa Cloud Run wdrożona z `--no-allow-unauthenticated` (IAM gate) **oraz** aplikacyjną weryfikacją **Google OIDC JWT** (`aud` + `email_verified` + allowlista `OIDC_ALLOWED_EMAILS`) na `/tasks/*` i `/mcp`.
> - Atomowa idempotencja dla `POST /tasks/daily-briefing` (ponowne uruchomienie tego samego dnia zwraca `already_processed` bez dublowania szkiców Gmaila).

---

## 0. Zmienne środowiskowe (ustaw przed uruchomieniem komend)

```bash
export PROJECT_ID="twoj-projekt-gcp"
export REGION="europe-central2"
export REPO_NAME="bank-intranet"
export SERVICE_NAME="bank-intranet-backend"
export IMAGE_TAG="v0.5.0"

export RUNTIME_SA_NAME="bank-intranet-runtime"
export SCHEDULER_SA_NAME="bank-intranet-scheduler"
export RUNTIME_SA="${RUNTIME_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
export SCHEDULER_SA="${SCHEDULER_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
export JOB_NAME="meridian-daily-briefing"
```

Możesz wykonać wszystkie poniższe kroki automatycznie skryptem:

```bash
PROJECT_ID="twoj-projekt-gcp" IMAGE_TAG="v0.5.0" ./infra/setup-cloud-scheduler.sh
```

---

## 1. Włączenie wymaganych API GCP

```bash
gcloud services enable \
  run.googleapis.com \
  cloudscheduler.googleapis.com \
  secretmanager.googleapis.com \
  artifactregistry.googleapis.com \
  aiplatform.googleapis.com \
  logging.googleapis.com \
  --project="${PROJECT_ID}"
```

---

## 2. Dedykowane konta Service Account (zasada najmniejszych uprawnień)

```bash
# Runtime SA dla Cloud Run (dostęp do Secret Manager + Vertex AI)
gcloud iam service-accounts create "${RUNTIME_SA_NAME}" \
  --display-name="Bank Intranet Cloud Run Runtime" \
  --project="${PROJECT_ID}"

gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
  --member="serviceAccount:${RUNTIME_SA}" \
  --role="roles/aiplatform.user"

# Dedykowany SA dla Cloud Scheduler (wyłącznie prawo wywołania usługi Cloud Run)
gcloud iam service-accounts create "${SCHEDULER_SA_NAME}" \
  --display-name="Bank Intranet Cloud Scheduler Invoker" \
  --project="${PROJECT_ID}"
```

---

## 3. Przeniesienie sekretów do Google Cloud Secret Manager

Nigdy nie dodawaj `token.json` ani `.env` do repozytorium ani obrazu kontenera.

```bash
# Utwórz sekrety (jednorazowo)
gcloud secrets create bank-intranet-oauth-token --replication-policy="user-managed" --locations="${REGION}" --project="${PROJECT_ID}"
gcloud secrets create bank-intranet-oauth-client-secret --replication-policy="user-managed" --locations="${REGION}" --project="${PROJECT_ID}"

# Wgraj aktualny token.json (po ponownym /auth/login ze scope gmail.compose)
gcloud secrets versions add bank-intranet-oauth-token \
  --data-file="backend/token.json" \
  --project="${PROJECT_ID}"

# Wgraj OAuth Client Secret (bez nowej linii)
printf '%s' "${GOOGLE_OAUTH_CLIENT_SECRET}" | \
  gcloud secrets versions add bank-intranet-oauth-client-secret \
    --data-file=- \
    --project="${PROJECT_ID}"

# Nadaj uprawnienie odczytu TYLKO dla konkretnych sekretów (least privilege)
for SECRET_NAME in bank-intranet-oauth-token bank-intranet-oauth-client-secret; do
  gcloud secrets add-iam-policy-binding "${SECRET_NAME}" \
    --member="serviceAccount:${RUNTIME_SA}" \
    --role="roles/secretmanager.secretAccessor" \
    --project="${PROJECT_ID}"
done
```

---

## 4. Deploy backendu + zamontowanego `/mcp` na Cloud Run

Serwer MCP jest zamontowany pod `/mcp` w tej samej usłudze FastAPI (`stateless_http=True`, chroniony middleware'em `OidcProtectedASGIApp`).

```bash
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${SERVICE_NAME}:${IMAGE_TAG}"

# Pierwszy deploy (aby poznać docelowy URL usługi Cloud Run)
gcloud run deploy "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --image="${IMAGE}" \
  --service-account="${RUNTIME_SA}" \
  --no-allow-unauthenticated \
  --min-instances=0 \
  --max-instances=2 \
  --cpu=1 \
  --memory=512Mi \
  --timeout=120 \
  --set-env-vars="APP_ENV=production,LOG_LEVEL=INFO,USE_VERTEX_AI=true,GCP_PROJECT_ID=${PROJECT_ID},GCP_LOCATION=${REGION},GOOGLE_TOKEN_PATH=/secrets/google-oauth/token.json,OIDC_ALLOWED_EMAILS=${SCHEDULER_SA}" \
  --set-secrets="/secrets/google-oauth/token.json=bank-intranet-oauth-token:latest,GOOGLE_OAUTH_CLIENT_SECRET=bank-intranet-oauth-client-secret:latest"

SERVICE_URL="$(gcloud run services describe "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --format='value(status.url)')"

# Ustaw jawny OIDC_AUDIENCE oraz HTTPS MCP_SERVER_URL (fail-closed)
gcloud run services update "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --update-env-vars="OIDC_AUDIENCE=${SERVICE_URL},MCP_SERVER_URL=${SERVICE_URL}/mcp"

# Nadaj Cloud Scheduler SA rolę roles/run.invoker wyłącznie na tej usłudze
gcloud run services add-iam-policy-binding "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --member="serviceAccount:${SCHEDULER_SA}" \
  --role="roles/run.invoker"
```

---

## 5. Konfiguracja Cloud Scheduler (Cron → Agent)

Harmonogram: dni robocze o **08:00** czasu warszawskiego (`0 8 * * 1-5`, `Europe/Warsaw`), z włączonym **OIDC JWT**.

```bash
gcloud scheduler jobs create http "${JOB_NAME}" \
  --project="${PROJECT_ID}" \
  --location="${REGION}" \
  --schedule="0 8 * * 1-5" \
  --time-zone="Europe/Warsaw" \
  --uri="${SERVICE_URL}/tasks/daily-briefing" \
  --http-method="POST" \
  --headers="Content-Type=application/json" \
  --message-body='{}' \
  --oidc-service-account-email="${SCHEDULER_SA}" \
  --oidc-token-audience="${SERVICE_URL}" \
  --attempt-deadline="120s"
```

---

## 6. Weryfikacja End-to-End i inspekcja Cloud Logging

### 6.1 Test negatywny (brak autoryzacji musi zostać odrzucony: `401` / `403`)

```bash
curl -i -X POST "${SERVICE_URL}/tasks/daily-briefing" -H "Content-Type: application/json" -d '{}'
curl -i -X POST "${SERVICE_URL}/mcp" -H "Content-Type: application/json" -d '{}'
```

### 6.2 Test `/health` (z tokenem ID zalogowanego operatora)

```bash
curl -fsS -H "Authorization: Bearer $(gcloud auth print-identity-token)" "${SERVICE_URL}/health"
```

### 6.3 Ręczne wywołanie zadania z Cloud Scheduler

```bash
gcloud scheduler jobs run "${JOB_NAME}" \
  --project="${PROJECT_ID}" \
  --location="${REGION}"
```

### 6.4 Inspekcja logów audytowych w Cloud Logging

```bash
gcloud logging read \
  "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${SERVICE_NAME}\"" \
  --project="${PROJECT_ID}" \
  --limit=50 \
  --format="table(timestamp,severity,textPayload)"
```

Szukaj wpisów pełnego łańcucha:
1. `OIDC authentication succeeded: caller=...`
2. `ADK pipeline agent=intranet_analyst called tool=...`
3. `Daily briefing completed: key=daily-briefing:...`
4. Przy ponownym wywołaniu tego samego dnia: `Idempotent replay detected: key=daily-briefing:...`

### 6.5 Zapauzowanie joba po testach (kontrola kosztów)

```bash
gcloud scheduler jobs pause "${JOB_NAME}" \
  --project="${PROJECT_ID}" \
  --location="${REGION}"
```
