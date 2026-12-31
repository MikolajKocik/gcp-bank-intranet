#!/usr/bin/env bash
set -euo pipefail

# Provision Cloud Run (with OIDC-protected /tasks/* and /mcp) + Secret Manager + Cloud Scheduler.
# Required env vars: PROJECT_ID
# Optional env vars: REGION (europe-central2), REPO_NAME, SERVICE_NAME, IMAGE_TAG, JOB_NAME, TOKEN_FILE

: "${PROJECT_ID:?Set PROJECT_ID to your GCP project ID}"
REGION="${REGION:-europe-central2}"
REPO_NAME="${REPO_NAME:-bank-intranet}"
SERVICE_NAME="${SERVICE_NAME:-bank-intranet-backend}"
IMAGE_TAG="${IMAGE_TAG:-latest}"
JOB_NAME="${JOB_NAME:-meridian-daily-briefing}"
TOKEN_FILE="${TOKEN_FILE:-backend/token.json}"

RUNTIME_SA_NAME="${RUNTIME_SA_NAME:-bank-intranet-runtime}"
SCHEDULER_SA_NAME="${SCHEDULER_SA_NAME:-bank-intranet-scheduler}"
RUNTIME_SA="${RUNTIME_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
SCHEDULER_SA="${SCHEDULER_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
OAUTH_TOKEN_SECRET="${OAUTH_TOKEN_SECRET:-bank-intranet-oauth-token}"
IMAGE="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPO_NAME}/${SERVICE_NAME}:${IMAGE_TAG}"

echo "==> Enabling required GCP APIs"
gcloud services enable \
  run.googleapis.com \
  cloudscheduler.googleapis.com \
  secretmanager.googleapis.com \
  artifactregistry.googleapis.com \
  aiplatform.googleapis.com \
  logging.googleapis.com \
  --project="${PROJECT_ID}" \
  --quiet

echo "==> Ensuring least-privilege Service Accounts exist"
gcloud iam service-accounts describe "${RUNTIME_SA}" --project="${PROJECT_ID}" >/dev/null 2>&1 || \
  gcloud iam service-accounts create "${RUNTIME_SA_NAME}" \
    --display-name="Bank Intranet Cloud Run Runtime" \
    --project="${PROJECT_ID}" \
    --quiet

gcloud iam service-accounts describe "${SCHEDULER_SA}" --project="${PROJECT_ID}" >/dev/null 2>&1 || \
  gcloud iam service-accounts create "${SCHEDULER_SA_NAME}" \
    --display-name="Bank Intranet Cloud Scheduler Invoker" \
    --project="${PROJECT_ID}" \
    --quiet

gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
  --member="serviceAccount:${RUNTIME_SA}" \
  --role="roles/aiplatform.user" \
  --quiet >/dev/null

echo "==> Ensuring OAuth token secret in Secret Manager"
gcloud secrets describe "${OAUTH_TOKEN_SECRET}" --project="${PROJECT_ID}" >/dev/null 2>&1 || \
  gcloud secrets create "${OAUTH_TOKEN_SECRET}" \
    --replication-policy="user-managed" \
    --locations="${REGION}" \
    --project="${PROJECT_ID}" \
    --quiet

if [[ -f "${TOKEN_FILE}" ]]; then
  gcloud secrets versions add "${OAUTH_TOKEN_SECRET}" \
    --data-file="${TOKEN_FILE}" \
    --project="${PROJECT_ID}" \
    --quiet >/dev/null
else
  echo "WARNING: ${TOKEN_FILE} not found; assuming secret ${OAUTH_TOKEN_SECRET} already has a version."
fi

gcloud secrets add-iam-policy-binding "${OAUTH_TOKEN_SECRET}" \
  --member="serviceAccount:${RUNTIME_SA}" \
  --role="roles/secretmanager.secretAccessor" \
  --project="${PROJECT_ID}" \
  --quiet >/dev/null

echo "==> Deploying ${SERVICE_NAME} to Cloud Run (--no-allow-unauthenticated)"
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
  --set-secrets="/secrets/google-oauth/token.json=${OAUTH_TOKEN_SECRET}:latest" \
  --quiet

SERVICE_URL="$(gcloud run services describe "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --format='value(status.url)')"

echo "==> Setting fail-closed OIDC_AUDIENCE and HTTPS MCP_SERVER_URL (${SERVICE_URL})"
gcloud run services update "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --update-env-vars="OIDC_AUDIENCE=${SERVICE_URL},MCP_SERVER_URL=${SERVICE_URL}/mcp" \
  --quiet

gcloud run services add-iam-policy-binding "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --member="serviceAccount:${SCHEDULER_SA}" \
  --role="roles/run.invoker" \
  --quiet >/dev/null

echo "==> Creating or updating Cloud Scheduler job ${JOB_NAME}"
if gcloud scheduler jobs describe "${JOB_NAME}" --project="${PROJECT_ID}" --location="${REGION}" >/dev/null 2>&1; then
  gcloud scheduler jobs update http "${JOB_NAME}" \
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
    --attempt-deadline="120s" \
    --quiet
else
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
    --attempt-deadline="120s" \
    --quiet
fi

echo "==> Done! Service URL: ${SERVICE_URL}"
echo "Trigger test run:  gcloud scheduler jobs run ${JOB_NAME} --project=${PROJECT_ID} --location=${REGION}"
echo "Pause after test:  gcloud scheduler jobs pause ${JOB_NAME} --project=${PROJECT_ID} --location=${REGION}"
