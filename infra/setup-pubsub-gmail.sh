#!/usr/bin/env bash
set -euo pipefail

# Provision Cloud Pub/Sub Topic + OIDC-authenticated Push Subscription for POST /webhooks/pubsub/gmail.
# Required env vars: PROJECT_ID
# Optional env vars: REGION, SERVICE_NAME, TOPIC_NAME, SUBSCRIPTION_NAME, PUBSUB_SA_NAME, SCHEDULER_SA_NAME

: "${PROJECT_ID:?Set PROJECT_ID to your GCP project ID}"
REGION="${REGION:-europe-central2}"
SERVICE_NAME="${SERVICE_NAME:-bank-intranet-backend}"
TOPIC_NAME="${TOPIC_NAME:-gmail-notifications}"
SUBSCRIPTION_NAME="${SUBSCRIPTION_NAME:-gmail-push-sub}"
PUBSUB_SA_NAME="${PUBSUB_SA_NAME:-bank-intranet-pubsub-push}"
SCHEDULER_SA_NAME="${SCHEDULER_SA_NAME:-bank-intranet-scheduler}"

PUBSUB_SA="${PUBSUB_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
SCHEDULER_SA="${SCHEDULER_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
EXPECTED_SUB="projects/${PROJECT_ID}/subscriptions/${SUBSCRIPTION_NAME}"

echo "==> Enabling Pub/Sub API"
gcloud services enable pubsub.googleapis.com --project="${PROJECT_ID}" --quiet

echo "==> Ensuring Pub/Sub topic ${TOPIC_NAME} and Gmail publisher IAM binding"
gcloud pubsub topics describe "${TOPIC_NAME}" --project="${PROJECT_ID}" >/dev/null 2>&1 || \
  gcloud pubsub topics create "${TOPIC_NAME}" --project="${PROJECT_ID}" --quiet

gcloud pubsub topics add-iam-policy-binding "${TOPIC_NAME}" \
  --project="${PROJECT_ID}" \
  --member="serviceAccount:gmail-api-push@system.gserviceaccount.com" \
  --role="roles/pubsub.publisher" \
  --quiet >/dev/null

echo "==> Ensuring least-privilege Pub/Sub Push Service Account"
gcloud iam service-accounts describe "${PUBSUB_SA}" --project="${PROJECT_ID}" >/dev/null 2>&1 || \
  gcloud iam service-accounts create "${PUBSUB_SA_NAME}" \
    --display-name="Bank Intranet Pub/Sub Push Invoker" \
    --project="${PROJECT_ID}" \
    --quiet

gcloud run services add-iam-policy-binding "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --member="serviceAccount:${PUBSUB_SA}" \
  --role="roles/run.invoker" \
  --quiet >/dev/null

SERVICE_URL="$(gcloud run services describe "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --format='value(status.url)')"

echo "==> Updating Cloud Run OIDC allowlist, subscription check, and dual-MCP URL"
gcloud run services update "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --update-env-vars="OIDC_ALLOWED_EMAILS=${SCHEDULER_SA},${PUBSUB_SA},PUBSUB_EXPECTED_SUBSCRIPTION=${EXPECTED_SUB},CRM_MCP_SERVER_URL=${SERVICE_URL}/mcp-crm" \
  --quiet

echo "==> Creating or updating OIDC-authenticated Push Subscription ${SUBSCRIPTION_NAME}"
if gcloud pubsub subscriptions describe "${SUBSCRIPTION_NAME}" --project="${PROJECT_ID}" >/dev/null 2>&1; then
  gcloud pubsub subscriptions modify-push-config "${SUBSCRIPTION_NAME}" \
    --project="${PROJECT_ID}" \
    --push-endpoint="${SERVICE_URL}/webhooks/pubsub/gmail" \
    --push-auth-service-account="${PUBSUB_SA}" \
    --push-auth-token-audience="${SERVICE_URL}" \
    --quiet
else
  gcloud pubsub subscriptions create "${SUBSCRIPTION_NAME}" \
    --project="${PROJECT_ID}" \
    --topic="${TOPIC_NAME}" \
    --push-endpoint="${SERVICE_URL}/webhooks/pubsub/gmail" \
    --push-auth-service-account="${PUBSUB_SA}" \
    --push-auth-token-audience="${SERVICE_URL}" \
    --ack-deadline=60 \
    --min-retry-delay=10s \
    --max-retry-delay=300s \
    --quiet
fi

echo "==> Done! Publish test event:"
echo "gcloud pubsub topics publish ${TOPIC_NAME} --project=${PROJECT_ID} --message='{\"emailAddress\":\"employee@meridian.bank\",\"historyId\":\"987654\"}'"
