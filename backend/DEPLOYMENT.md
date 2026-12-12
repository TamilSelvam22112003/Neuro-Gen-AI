# Backend deployment guide

The repository now includes a Docker Compose deployment with a persistent SQLite volume and Caddy-managed HTTPS. **The configuration is prepared; the service is not deployed.** An owner must create a hosting account/VM, set DNS, open firewall ports, generate secrets and run the deployment commands.

## Zero-software-cost hosting path

A self-managed Ubuntu VM is the simplest way to keep the current SQLite backend persistent without paying for a managed database. Oracle Cloud lists Always Free AMD and Ampere compute resources, but availability is capacity-limited; sign-up normally requires a payment card for identity verification. Always Free limits, eligibility and idle-resource policies apply. Do not select paid resources or enable Pay As You Go without reviewing the billing controls.

- [Oracle Cloud Free Tier](https://www.oracle.com/cloud/free/)
- [Oracle Always Free resource limits](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)

This is a small self-hosted prototype deployment, not a high-availability or regulated-health-data hosting design. A free VM can be reclaimed, become unavailable, or require owner maintenance. Do not store identifiable patient/child information.

## Server prerequisites

- Ubuntu 24.04 VM with a public IPv4 address.
- Docker Engine and Docker Compose plugin.
- Inbound TCP ports 80 and 443 allowed in both the cloud security list/network security group and Ubuntu firewall. Restrict SSH (22) to your own IP.
- A DNS hostname that resolves to the VM public IP. Caddy obtains and renews the HTTPS certificate automatically when public DNS and ports 80/443 are correctly configured.
- A persistent disk/boot volume with enough free space for the SQLite database and backups.

## Configure the server

From the repository root on the VM:

```bash
cp deploy/backend.env.example deploy/backend.env
openssl rand -hex 32
```

Paste the generated 64-character value into `JWT_SECRET` in `deploy/backend.env`. Set `API_DOMAIN` in the repository-root `.env` file (copy `.env.example` to `.env`) to the DNS hostname that points to this VM. The backend secrets belong only in `deploy/backend.env`; the Caddy container receives only `API_DOMAIN`. Optionally set `OPENAI_API_KEY` in `deploy/backend.env`; the key must remain on the server and must never be included in the Android app. Restrict permissions:

```bash
chmod 600 deploy/backend.env
chmod 600 .env
```

Start the service:

```bash
docker compose config
docker compose up -d --build
docker compose ps
docker compose logs --tail=100 caddy api
```

Caddy listens on ports 80/443 and proxies to the API over the private Docker network. The API container is non-root, has no published host port, trusts forwarded headers only from the fixed Caddy container address, and stores SQLite under the named `neuro-data` volume. The first-run volume initializer grants the API user access to that volume.

Verify the endpoint:

```bash
curl --fail --show-error https://YOUR_API_DOMAIN/health
```

Then set GitHub Actions repository variable `PRODUCTION_API_URL` to that HTTPS base URL. The Android release workflow refuses to build a public APK if this variable is missing or not HTTPS.

## Backups and restore

The named Docker volume survives container replacement, but it is not a backup. Schedule encrypted off-VM backups, keep copies outside the VM, set a retention policy and test restoration before accepting user accounts. The current API does not automate backup rotation or deletion from backups. Do not expose the SQLite file or database port publicly.

## Current backend limitations — production gate

The current API remains a prototype and must not be described as production-grade or used for real patient/child data. Before public use beyond a controlled demonstration, implement and independently verify at least:

1. PostgreSQL or another managed, concurrency-safe database with versioned migrations; SQLite is currently used.
2. Persistent session records, token rotation/revocation and secure client-side token storage.
3. Registration verification, password reset/recovery and abuse-resistant account lockout.
4. Server-side rate limiting for registration, login and AI requests; request-size and cost quotas.
5. Verified adult/guardian identity and consent workflows if dependent profiles or child data are ever introduced.
6. Backup encryption, automated backup/restore tests, retention enforcement and deletion propagation to backups/logs/processors.
7. Structured audit events with sensitive-field redaction, monitoring, alerting and incident response.
8. Dependency/container vulnerability scanning, API security testing and an independent penetration test.
9. Privacy/legal review, finalized privacy policy, data processor agreements and an accurate data-flow inventory.
10. Clinical-safety review and user-facing validation of all health-related content and claims.

The current two backend tests are basic API regression tests, not a security certification. Account deletion removes the user and journal rows from the live SQLite database; it does not prove deletion from offsite backups, logs or OpenAI/other processors.
