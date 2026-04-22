#!/bin/sh
# ──────────────────────────────────────────────────────────────────────────────
# Writes the PostgreSQL connection config into the CloudBeaver workspace so the
# connection appears pre-configured on first launch (no manual wizard needed).
#
# Runs ONCE before CloudBeaver starts (called from the compose entrypoint).
# Safe to re-run on restarts — it always writes the latest credentials.
# ──────────────────────────────────────────────────────────────────────────────

DATASOURCES_DIR="/opt/cloudbeaver/workspace/GlobalConfiguration/.dbeaver"
DATASOURCES_FILE="${DATASOURCES_DIR}/data-sources.json"

mkdir -p "${DATASOURCES_DIR}"

# Only write if the connection is not already saved (preserves any UI edits)
if [ ! -f "${DATASOURCES_FILE}" ] || ! grep -q "postgres-cross-platform" "${DATASOURCES_FILE}" 2>/dev/null; then
    echo "[ init-datasource ] Writing PostgreSQL connection config..."
    cat > "${DATASOURCES_FILE}" <<EOF
{
  "folders": {},
  "connections": {
    "postgres-cross-platform": {
      "provider": "postgresql",
      "driver": "postgres-jdbc",
      "name": "PostgreSQL (${POSTGRES_DB:-cross_platform})",
      "save-password": true,
      "show-system-objects": true,
      "read-only": false,
      "configuration": {
        "host": "postgres",
        "port": "5432",
        "database": "${POSTGRES_DB:-cross_platform}",
        "user": "${POSTGRES_USER:-django_user}",
        "password": "${POSTGRES_PASSWORD}",
        "url": "jdbc:postgresql://postgres:5432/${POSTGRES_DB:-cross_platform}",
        "auth-model": "native",
        "keep-alive-interval": 0,
        "close-idle-connection": false
      }
    }
  }
}
EOF
    echo "[ init-datasource ] Done — connection 'PostgreSQL (${POSTGRES_DB:-cross_platform})' registered."
else
    echo "[ init-datasource ] Connection already configured — skipping."
fi
