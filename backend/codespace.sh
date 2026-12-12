#!/usr/bin/env bash
# Starts the test backend inside GitHub Codespaces. Test data only.
set -e
cd "$(dirname "$0")"

if [ ! -f .env ]; then
  printf 'JWT_SECRET=%s\n' "$(python3 -c 'import secrets; print(secrets.token_hex(32))')" > .env
fi

if [ -n "$CODESPACE_NAME" ]; then
  address="${CODESPACE_NAME}-8000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
  (
    # The port can only be made public after the server is listening.
    sleep 10
    if gh codespace ports visibility 8000:public -c "$CODESPACE_NAME" >/dev/null 2>&1; then
      printf '\n==> Server address for the app:  %s\n\n' "$address"
    else
      printf '\n==> Open the Ports tab and set port 8000 to Public.\n==> Then enter this in the app:  %s\n\n' "$address"
    fi
  ) &
fi

exec python3 -m uvicorn --env-file .env app:app --host 0.0.0.0 --port 8000
