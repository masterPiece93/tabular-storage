#!/usr/bin/env bash
# ============================================================
# get_ngrok_url.sh
# Prints the current public ngrok URL by querying the local
# ngrok API (port 4040). Run AFTER docker compose is up.
#
# Usage:
#   ./get_ngrok_url.sh
# ============================================================

set -e

NGROK_API="http://localhost:4040/api/tunnels"
MAX_RETRIES=10
WAIT_SECONDS=2

echo "Waiting for ngrok tunnel to be ready..."

for i in $(seq 1 $MAX_RETRIES); do
  URL=$(curl -s "$NGROK_API" 2>/dev/null \
        | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    tunnels = data.get('tunnels', [])
    for t in tunnels:
        if t.get('proto') == 'https':
            print(t['public_url'])
            break
except Exception:
    pass
" 2>/dev/null)

  if [ -n "$URL" ]; then
    echo ""
    echo "╔══════════════════════════════════════════════════════════╗"
    echo "║  ✅  NGROK TUNNEL IS ACTIVE                             ║"
    echo "╠══════════════════════════════════════════════════════════╣"
    echo "║  Public URL : $URL"
    echo "║  Dashboard  : http://localhost:4040"
    echo "╠══════════════════════════════════════════════════════════╣"
    echo "║  Update TASK_HANDLER_URL in backend/.env to:         ║"
    echo "║  ${URL}/api/process/process_upload/"
    echo "╚══════════════════════════════════════════════════════════╝"
    echo ""
    exit 0
  fi

  echo "  Attempt $i/$MAX_RETRIES — tunnel not ready yet, retrying in ${WAIT_SECONDS}s..."
  sleep $WAIT_SECONDS
done

echo ""
echo "❌ Could not get ngrok URL after $MAX_RETRIES attempts."
echo "   Check: docker compose -f docker-compose.full.yml logs ngrok"
echo "   Or open: http://localhost:4040"
exit 1
