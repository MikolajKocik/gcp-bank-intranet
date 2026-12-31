# GCP Event-Driven Gmail Automation: Cloud Pub/Sub Push → Cloud Run → Dual-MCP ADK

Produkcyjna konfiguracja reaktywnego przepływu zdarzeń **Gmail Watch → Cloud Pub/Sub Push (OIDC JWT) → Cloud Run (`POST /webhooks/pubsub/gmail`) → Idempotency (`messageId`) → Dual-MCP ADK Agent**.

> **Bezpieczeństwo (fail-closed / banking-grade):**
> - Dedykowany Service Account `bank-intranet-pubsub-push` z wyłącznie `roles/run.invoker`.
> - Podwójna weryfikacja: Cloud Run IAM (`--no-allow-unauthenticated`) **oraz** aplikacyjna weryfikacja OIDC JWT (`OIDC_AUDIENCE` + `OIDC_ALLOWED_EMAILS` + `PUBSUB_EXPECTED_SUBSCRIPTION`).
> - Idempotencja per `pubsub-gmail:<messageId>`: powtórne dostawy *at-least-once* zwracają `200` (`already_processed`), dzięki czemu Pub/Sub dostaje ACK bez dublowania akcji.
> - Uszkodzony payload base64/JSON zwraca `400` (bez nieskończonego retry); przejściowy błąd agenta zwraca `502` (Pub/Sub ponawia z exponential backoff).

---

## 1. Zmienne środowiskowe

```bash
export PROJECT_ID="twoj-projekt-gcp"
export REGION="europe-central2"
export SERVICE_NAME="bank-intranet-backend"
export TOPIC_NAME="gmail-notifications"
export SUBSCRIPTION_NAME="gmail-push-sub"
export PUBSUB_SA_NAME="bank-intranet-pubsub-push"
export PUBSUB_SA="${PUBSUB_SA_NAME}@${PROJECT_ID}.iam.gserviceaccount.com"
```

Automatyczne wykonanie wszystkich kroków:

```bash
PROJECT_ID="twoj-projekt-gcp" ./infra/setup-pubsub-gmail.sh
```

---

## 2. Temat Pub/Sub i uprawnienia Gmail Push

```bash
gcloud services enable pubsub.googleapis.com --project="${PROJECT_ID}"

gcloud pubsub topics create "${TOPIC_NAME}" --project="${PROJECT_ID}"

# Zezwól usłudze Gmail API na publikację powiadomień o nowych wiadomościach
gcloud pubsub topics add-iam-policy-binding "${TOPIC_NAME}" \
  --project="${PROJECT_ID}" \
  --member="serviceAccount:gmail-api-push@system.gserviceaccount.com" \
  --role="roles/pubsub.publisher"
```

---

## 3. Service Account i Push Subscription z OIDC JWT

```bash
gcloud iam service-accounts create "${PUBSUB_SA_NAME}" \
  --display-name="Bank Intranet Pub/Sub Push Invoker" \
  --project="${PROJECT_ID}"

gcloud run services add-iam-policy-binding "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --member="serviceAccount:${PUBSUB_SA}" \
  --role="roles/run.invoker"

SERVICE_URL="$(gcloud run services describe "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --format='value(status.url)')"

# Dopisz PUBSUB_SA do OIDC_ALLOWED_EMAILS oraz ustaw PUBSUB_EXPECTED_SUBSCRIPTION + CRM_MCP_SERVER_URL
SCHEDULER_SA="bank-intranet-scheduler@${PROJECT_ID}.iam.gserviceaccount.com"
gcloud run services update "${SERVICE_NAME}" \
  --project="${PROJECT_ID}" \
  --region="${REGION}" \
  --update-env-vars="OIDC_ALLOWED_EMAILS=${SCHEDULER_SA},${PUBSUB_SA},PUBSUB_EXPECTED_SUBSCRIPTION=projects/${PROJECT_ID}/subscriptions/${SUBSCRIPTION_NAME},CRM_MCP_SERVER_URL=${SERVICE_URL}/mcp-crm"

gcloud pubsub subscriptions create "${SUBSCRIPTION_NAME}" \
  --project="${PROJECT_ID}" \
  --topic="${TOPIC_NAME}" \
  --push-endpoint="${SERVICE_URL}/webhooks/pubsub/gmail" \
  --push-auth-service-account="${PUBSUB_SA}" \
  --push-auth-token-audience="${SERVICE_URL}" \
  --ack-deadline=60 \
  --min-retry-delay=10s \
  --max-retry-delay=300s
```

---

## 4. Test End-to-End i inspekcja logów

```bash
# Symulacja powiadomienia Gmail Watch przez ręczną publikację na temat Pub/Sub
gcloud pubsub topics publish "${TOPIC_NAME}" \
  --project="${PROJECT_ID}" \
  --message='{"emailAddress":"employee@meridian.bank","historyId":"987654"}'

# Podgląd logów Cloud Run
gcloud logging read \
  "resource.type=\"cloud_run_revision\" AND resource.labels.service_name=\"${SERVICE_NAME}\"" \
  --project="${PROJECT_ID}" \
  --limit=30 \
  --format="table(timestamp,severity,textPayload)"
```
