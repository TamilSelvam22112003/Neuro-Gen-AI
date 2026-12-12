# Backend deployment guide (container)

This repository includes a generic Docker image definition. It is not deployed until an owner-controlled hosting account, domain, secrets and persistent storage are configured.

## Required production configuration

- `APP_ENV=production`
- `JWT_SECRET`: at least 32 random bytes, stored in the hosting provider's secret manager.
- `DATABASE_PATH=/data/neuro_gen_ai.sqlite3` and a persistent volume mounted at `/data`; do not rely on an ephemeral container filesystem.
- `CORS_ORIGINS`: explicit HTTPS origins only if a browser client is used. Native Android requests do not require permissive CORS. Wildcard CORS is rejected.
- `OPENAI_API_KEY`: optional; store only in the provider secret manager. Never ship it in the Android app.
- `OPENAI_MODEL`: approved model identifier.
- `PORT`: supplied by the hosting platform.

## Deployment requirements before real users

1. Put the container behind a managed HTTPS ingress with TLS 1.2+ and HSTS.
2. Configure a health check against `/health`.
3. Use encrypted persistent storage and tested backups with a documented retention/deletion schedule.
4. Restrict inbound traffic to the HTTPS ingress; do not expose the database. Set `FORWARDED_ALLOW_IPS` only to the trusted ingress proxy addresses; do not use `*`.
5. Configure rate limiting/WAF at the ingress for registration, login and assistant endpoints.
6. Configure log redaction; never log passwords, bearer tokens, prompts containing personal data, or health notes.
7. Implement verified email, password reset, session revocation, verified guardian/role management and production-grade account recovery before launch.
8. Test account deletion end-to-end, including backup retention and third-party processor deletion where applicable.
9. Perform dependency, container, API, penetration and restore testing.

## Current limitation

The API now supports deletion of an account and its journal rows from the live application database. This does not delete copies in backups, logs or external processors. The service still uses SQLite and custom HMAC bearer tokens, has no email verification, no password recovery, no server-side rate limiting and no verified guardian/role management. Do not deploy it for real patient or child data until these controls are implemented and independently reviewed.
