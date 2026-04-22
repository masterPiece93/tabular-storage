#!/bin/bash
###############################################################################
# start_with_ngrok.sh - Start Django with ngrok tunnel for Cloud Tasks
###############################################################################
#
# This script automates the process of:
# 1. Starting ngrok tunnel to expose local server
# 2. Extracting the public ngrok URL
# 3. Updating .env with the ngrok URL
# 4. Starting Django server
#
# Usage:
#   bash start_with_ngrok.sh
#
###############################################################################

set -e

echo "╔════════════════════════════════════════════════════════════════╗"
echo "║                  Starting Django + ngrok Setup                 ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""

# Configuration
PROJECT_ROOT="/home/ubuntu/Documents/personal/tabular-storage/backend"
ENV_FILE="$PROJECT_ROOT/.env"
LOCAL_PORT=8000
NGROK_LOG="/tmp/ngrok.log"
MAX_WAIT=10  # seconds to wait for ngrok to start

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "📋 Step 1: Killing old processes..."
echo "  - Stopping ngrok..."
pkill -f ngrok 2>/dev/null || echo "    (no ngrok process running)"

echo "  - Stopping Django..."
pkill -f "manage.py runserver" 2>/dev/null || echo "    (no Django process running)"

sleep 1

echo ""
echo "🚀 Step 2: Starting ngrok tunnel..."
echo "  - Exposing localhost:$LOCAL_PORT to public internet"

# Start ngrok in background
ngrok http $LOCAL_PORT > $NGROK_LOG 2>&1 &
NGROK_PID=$!
echo "  - ngrok PID: $NGROK_PID"

# Wait for ngrok to start and extract URL
echo "  - Waiting for ngrok to start..."
WAIT_COUNT=0
NGROK_URL=""

while [ -z "$NGROK_URL" ] && [ $WAIT_COUNT -lt $MAX_WAIT ]; do
    sleep 1
    WAIT_COUNT=$((WAIT_COUNT + 1))
    
    # Try to get the URL from ngrok API
    NGROK_URL=$(curl -s http://127.0.0.1:4040/api/tunnels 2>/dev/null | grep -o '"public_url":"[^"]*' | head -1 | cut -d'"' -f4) || true
done

if [ -z "$NGROK_URL" ]; then
    echo -e "${RED}✗ Failed to start ngrok. Check $NGROK_LOG${NC}"
    cat $NGROK_LOG
    exit 1
fi

echo -e "  ${GREEN}✓ ngrok started successfully${NC}"
echo "  - Public URL: $NGROK_URL"

echo ""
echo "📝 Step 3: Updating .env file..."
echo "  - Location: $ENV_FILE"

# Create or update .env file
if [ ! -f "$ENV_FILE" ]; then
    echo "  - Creating new .env file"
    touch "$ENV_FILE"
fi

# Update TASK_HANDLER_URL in .env
TASK_HANDLER_URL="${NGROK_URL}/api/process-upload/"
echo "  - Setting TASK_HANDLER_URL=$TASK_HANDLER_URL"

# Check if TASK_HANDLER_URL already exists
if grep -q "^TASK_HANDLER_URL=" "$ENV_FILE"; then
    # Update existing line
    sed -i "s|^TASK_HANDLER_URL=.*|TASK_HANDLER_URL=$TASK_HANDLER_URL|" "$ENV_FILE"
else
    # Append new line
    echo "TASK_HANDLER_URL=$TASK_HANDLER_URL" >> "$ENV_FILE"
fi

echo -e "  ${GREEN}✓ .env updated${NC}"

echo ""
echo "🌐 Step 4: Starting Django server..."
echo "  - Location: $PROJECT_ROOT"
echo "  - Port: 8000"
echo "  - URL: http://localhost:8000"
echo ""

cd "$PROJECT_ROOT"

# Get the Python path from venv
PYTHON_PATH="${PROJECT_ROOT}/venv3-11/bin/python"

if [ ! -f "$PYTHON_PATH" ]; then
    echo -e "${YELLOW}⚠ Virtual environment not found at $PYTHON_PATH${NC}"
    echo "  Using system python3..."
    PYTHON_PATH="python3"
fi

echo -e "${GREEN}✓ All setup complete!${NC}"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "📊 Configuration Summary:"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "  Django:"
echo "    - Local:  http://localhost:8000"
echo "    - Public: $NGROK_URL"
echo ""
echo "  ngrok:"
echo "    - Dashboard: http://127.0.0.1:4040"
echo "    - View requests in real-time"
echo ""
echo "  Cloud Tasks:"
echo "    - Handler URL: $TASK_HANDLER_URL"
echo "    - Will call this URL when tasks are queued"
echo ""
echo "  Environment:"
echo "    - File: $ENV_FILE"
echo "    - TASK_HANDLER_URL updated"
echo ""
echo "════════════════════════════════════════════════════════════════"
echo "🚀 Starting Django..."
echo "════════════════════════════════════════════════════════════════"
echo ""

# Start Django
exec $PYTHON_PATH manage.py runserver 0.0.0.0:8000

