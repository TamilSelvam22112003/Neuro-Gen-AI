# Backend deployment guide (container)

This repository now includes a generic Docker image definition. It is not deployed until an owner-controlled hosting account, domain, secrets and persistent storage are configured.

## Required production configuration

- `APP_ENV=production`
- `JWT_SECRET`: at least 32 random bytes, stored in the hosting provider's secret manager.
- `DATABASE_PATH=/data/neuro_gen_ai.sqlite3` and a persistent volume mounted at `/data`; do not rely on an ephemeral container filesystem.
- `CORS_ORIGINS`: explicit HTTPS origins only if a browser client is used. Native Android requests do not require permissive CORS.
- `OPENAI_API_KEY`: optional; store only in the provider secret manager. Never ship it in the Android app.
- `OPENAI_MODEL`: approved model identifier.
- `PORT`: supplied by the hosting platform.

## Deployment requirements before real users

1. Put the container behind a managed HTTPS ingress with TLS 1.2+ and HSTS.
2. Configure a health check against `/health`.
3. Use encrypted persistent storage and tested backups with a documented retention/deletion schedule.
4. Restrict inbound traffic to the HTTPS ingress; do not expose the database.
5. Configure rate limiting/WAF at the ingress for registration, login and assistant endpoints.
6. Configure log redaction; never log passwords, bearer tokens, prompts containing personal data, or health notes.
7. Add verified email, account recovery, account/data deletion, audit logging, abuse monitoring and a production database before launch.
8. Perform dependency, container, API, penetration and restore testing.

## Current limitation

The existing API is a prototype using SQLite and custom HMAC bearer tokens. It does not yet provide email verification, account recovery, verified guardian/role management, server-side rate limiting, or a user-facing account deletion flow. Do not deploy it for real patient or child data until these controls are implemented and independently reviewed.
