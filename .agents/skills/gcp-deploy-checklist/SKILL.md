---
name: gcp-deploy-checklist
description: >-
  Use this skill when preparing a Docker image, GitHub Actions CI/CD workflow,
  Cloud Run deployment, Canary traffic split, or Secret Manager / Pub/Sub setup
  for the Bank Employee Intranet project.
---

# GCP Cloud Run & Canary Deployment Checklist

Verify cloud deployment readiness and rollback safety before shipping changes.

## Pre-Deployment Verification

1. **Container**: multi-stage `Dockerfile`, non-root user, minimal runtime image, `PORT` env var respected (`8080` default on Cloud Run).
2. **Secrets & IAM**: sensitive config loaded via Secret Manager or Cloud Run secret mounts; dedicated least-privilege Service Account attached (no exported JSON keys).
3. **CI/CD**: tests and linter pass in GitHub Actions; authentication uses Workload Identity Federation; image pushed to Artifact Registry in `europe-central2`.
4. **Webhooks & Scale-to-Zero**: stateless container design; `/health` endpoint responds quickly; Pub/Sub push subscription verifies OIDC token and handles duplicate deliveries safely.

## Canary Rollout Procedure

1. Deploy new revision with `--no-traffic --tag canary`.
2. Smoke-test the tagged canary revision URL and inspect Cloud Logging for errors.
3. Shift traffic gradually (e.g., 90% stable / 10% canary) via `gcloud run services update-traffic`.
4. Promote to 100% after verification, or roll back immediately to the previous stable revision if error rates spike.

