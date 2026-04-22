#!/bin/bash

# ============================================================================
# Django Development Server with GCP Logging
# ============================================================================
#
# This script starts the Django development server with:
# - Real-time console logging for all GCP operations
# - File logging for persistent records
# - Proper environment variable configuration
#
# Usage:
#   ./run_server.sh                    # Run with default settings
#   ./run_server.sh --gcp              # Run with GCP enabled
#   ./run_server.sh --no-gcp           # Run with GCP disabled (mock mode)
#   ./run_server.sh --watch-logs       # Run and watch GCP logs in another terminal
#
# ============================================================================

set -e  # Exit on error

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
BASE_DIR="$SCRIPT_DIR"

# Color codes for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Parse command line arguments
USE_GCP="${USE_GCP:-True}"
WATCH_LOGS=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --gcp)
            USE_GCP=True
            shift
            ;;
        --no-gcp)
            USE_GCP=False
            shift
            ;;
        --watch-logs)
            WATCH_LOGS=true
            shift
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

# Display startup information
echo ""
echo -e "${BLUE}╔════════════════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${BLUE}║${NC}                                                                            ${BLUE}║${NC}"
echo -e "${BLUE}║${NC}          Django Development Server - GCP Operations Logging              ${BLUE}║${NC}"
echo -e "${BLUE}║${NC}                                                                            ${BLUE}║${NC}"
echo -e "${BLUE}╚════════════════════════════════════════════════════════════════════════════╝${NC}"
echo ""

# Display configuration
echo -e "${YELLOW}📋 Configuration:${NC}"
echo -e "  ${GREEN}✓${NC} Project Directory: $BASE_DIR"
echo -e "  ${GREEN}✓${NC} GCP Enabled: $USE_GCP"
echo -e "  ${GREEN}✓${NC} Logs Directory: $BASE_DIR/logs"
echo ""

# Display log files
echo -e "${YELLOW}📁 Log Files:${NC}"
echo -e "  ${GREEN}✓${NC} Console: Real-time output below"
echo -e "  ${GREEN}✓${NC} Django Log: logs/django.log"
echo -e "  ${GREEN}✓${NC} GCP Operations: logs/gcp_operations.log"
echo ""

# Display how to monitor logs
echo -e "${YELLOW}📊 Monitor Logs in Another Terminal:${NC}"
echo -e "  ${BLUE}# Watch GCP operations only${NC}"
echo -e "  tail -f logs/gcp_operations.log"
echo ""
echo -e "  ${BLUE}# Watch all operations${NC}"
echo -e "  tail -f logs/django.log"
echo ""
echo -e "  ${BLUE}# Search for account creations${NC}"
echo -e "  tail -f logs/gcp_operations.log | grep 'ACCOUNT CREATION'"
echo ""
echo -e "  ${BLUE}# Search for errors${NC}"
echo -e "  tail -f logs/gcp_operations.log | grep '✗\|FAILED\|Error'"
echo ""

# Display API examples
echo -e "${YELLOW}🚀 API Examples:${NC}"
echo -e "  ${BLUE}# Create an account${NC}"
echo -e "  curl -X POST http://localhost:8000/api/accounts/ \\\\"
echo -e "    -H 'Content-Type: application/json' \\\\"
echo -e "    -d '{\"name\": \"Test Account\", \"project\": 1}'"
echo ""
echo -e "  ${BLUE}# Create a datasource${NC}"
echo -e "  curl -X POST http://localhost:8000/api/datasources/ \\\\"
echo -e "    -H 'Content-Type: application/json' \\\\"
echo -e "    -d '{\"name\": \"Test DataSource\", \"account\": 1, \"schema\": {\"columns\": []}}'"
echo ""

# Display what to look for in logs
echo -e "${YELLOW}🔍 Look for these markers in logs:${NC}"
echo -e "  ${GREEN}✓${NC} ${GREEN}ACCOUNT CREATION INITIATED${NC}      - Account creation started"
echo -e "  ${GREEN}✓${NC} ${GREEN}✓ ACCOUNT CREATION COMPLETED${NC}    - Account created successfully"
echo -e "  ${GREEN}✓${NC} ${GREEN}DATASOURCE CREATION INITIATED${NC}   - DataSource creation started"
echo -e "  ${GREEN}✓${NC} ${GREEN}✓ DATASOURCE CREATION COMPLETED${NC} - DataSource created successfully"
echo -e "  ${GREEN}✓${NC} ${GREEN}FILE UPLOAD INITIATED${NC}           - File upload started"
echo -e "  ${RED}✗${NC} ${RED}GCP RESOURCE CREATION FAILED${NC}      - GCP operation failed"
echo -e "  ${RED}✗${NC} ${RED}BIGQUERY TABLE CREATION FAILED${NC}    - BigQuery error"
echo ""

echo -e "${YELLOW}⚙️  Environment Variables Set:${NC}"
echo -e "  USE_GCP=${GREEN}$USE_GCP${NC}"
echo ""

# Set environment variables
export USE_GCP=$USE_GCP
export PYTHONUNBUFFERED=1
export DJANGO_SETTINGS_MODULE=data_storage_app.settings

# Start the server
echo -e "${GREEN}════════════════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}Starting Django Development Server...${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════════════════════════════${NC}"
echo ""

python3 manage.py runserver 0.0.0.0:8000

