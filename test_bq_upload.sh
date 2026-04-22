#!/bin/bash

# Test BigQuery CSV Upload with Autodetection
# This script tests the fixed load_from_gcs function

set -e

echo "🧪 Testing BigQuery CSV Upload with Autodetection"
echo "=================================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
API_URL="http://localhost:8000/api/process/process_upload/"
FILE_UPLOAD_ID=3
DATASOURCE_ID=3
GCS_PATH="datasource/3/sales_transactions/2026-04-01T08:54:24.809618_tableConvert.com_xz9lt6.csv"
BQ_DATASET="account_3_finance_account"
BQ_TABLE="table_3_sales_transactions"

echo -e "${BLUE}Configuration:${NC}"
echo "  API URL: $API_URL"
echo "  File Upload ID: $FILE_UPLOAD_ID"
echo "  Datasource ID: $DATASOURCE_ID"
echo "  GCS Path: $GCS_PATH"
echo "  BigQuery Dataset: $BQ_DATASET"
echo "  BigQuery Table: $BQ_TABLE"
echo ""

# Check if Django is running
echo -e "${BLUE}Checking Django server...${NC}"
if ! curl -s http://localhost:8000/api/file-uploads/ > /dev/null 2>&1; then
    echo -e "${RED}❌ Django server not running on localhost:8000${NC}"
    echo "Start Django with: python manage.py runserver"
    exit 1
fi
echo -e "${GREEN}✅ Django server is running${NC}"
echo ""

# Make API request
echo -e "${BLUE}Sending process request...${NC}"
RESPONSE=$(curl -s -X POST "$API_URL" \
  -H "Content-Type: application/json" \
  -d "{
    \"file_upload_id\": $FILE_UPLOAD_ID,
    \"datasource_id\": $DATASOURCE_ID,
    \"gcs_path\": \"$GCS_PATH\",
    \"bq_dataset\": \"$BQ_DATASET\",
    \"bq_table\": \"$BQ_TABLE\"
  }")

echo "Response:"
echo "$RESPONSE" | jq . 2>/dev/null || echo "$RESPONSE"
echo ""

# Check for success
if echo "$RESPONSE" | grep -q "COMPLETED\|FAILED"; then
    echo -e "${BLUE}Parsing response...${NC}"
    STATUS=$(echo "$RESPONSE" | jq -r '.status' 2>/dev/null)
    
    if [ "$STATUS" = "COMPLETED" ]; then
        echo -e "${GREEN}✅ Upload processed successfully!${NC}"
        ROWS=$(echo "$RESPONSE" | jq -r '.rows_uploaded' 2>/dev/null)
        echo "   Rows uploaded: $ROWS"
    elif [ "$STATUS" = "FAILED" ]; then
        echo -e "${RED}❌ Upload processing failed${NC}"
        ERROR=$(echo "$RESPONSE" | jq -r '.error_message' 2>/dev/null)
        echo "   Error: $ERROR"
        exit 1
    else
        echo -e "${BLUE}Status: $STATUS${NC}"
    fi
else
    if echo "$RESPONSE" | grep -q "error"; then
        echo -e "${RED}❌ API returned error${NC}"
        exit 1
    fi
fi

echo ""
echo -e "${BLUE}Testing complete!${NC}"
echo ""
echo "What to check next:"
echo "1. BigQuery Console:"
echo "   https://console.cloud.google.com/bigquery?project=YOUR_PROJECT"
echo "   Look for dataset: $BQ_DATASET"
echo "   Look for table: $BQ_TABLE"
echo ""
echo "2. Django Shell:"
echo "   python manage.py shell"
echo "   >>> from core.models import FileUpload"
echo "   >>> FileUpload.objects.get(id=$FILE_UPLOAD_ID)"
echo ""
echo "3. Check logs:"
echo "   tail -f /tmp/django.log | grep -E 'COMPLETED|FAILED|Error loading'"

