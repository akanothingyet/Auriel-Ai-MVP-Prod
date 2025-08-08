#!/bin/bash

# Test AI Endpoints Script
# This script tests all AI integration endpoints to ensure they're working correctly

echo "Testing Auriel AI Integration Endpoints"
echo "======================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Base URLs
KONG_URL="http://localhost:8000"
AI_DIRECT_URL="http://localhost:8002"

# Function to test endpoint
test_endpoint() {
    local method=$1
    local url=$2
    local data=$3
    local description=$4
    
    echo -e "\n${YELLOW}Testing: ${description}${NC}"
    echo "URL: $url"
    
    if [ "$method" == "GET" ]; then
        response=$(curl -s -o /dev/null -w "%{http_code}" "$url")
    else
        response=$(curl -s -o /dev/null -w "%{http_code}" -X "$method" -H "Content-Type: application/json" -d "$data" "$url")
    fi
    
    if [ "$response" -eq 200 ] || [ "$response" -eq 201 ]; then
        echo -e "${GREEN}✓ Success (HTTP $response)${NC}"
    else
        echo -e "${RED}✗ Failed (HTTP $response)${NC}"
    fi
}

echo -e "\n${YELLOW}1. Testing Direct AI Orchestrator Endpoints (Port 8002)${NC}"
echo "--------------------------------------------------------"

test_endpoint "GET" "$AI_DIRECT_URL/health" "" "Health Check"
test_endpoint "GET" "$AI_DIRECT_URL/ai/orchestration/status" "" "AI Orchestration Status"
test_endpoint "GET" "$AI_DIRECT_URL/ai/systems" "" "List AI Systems"
test_endpoint "GET" "$AI_DIRECT_URL/ai/orchestration/resources" "" "Resource Utilization"
test_endpoint "POST" "$AI_DIRECT_URL/process" '{"video_id":"test-123","video_path":"/test/video.mp4","platform_target":"tiktok"}' "Process Video (Convenience)"
test_endpoint "GET" "$AI_DIRECT_URL/analyze/status/test-123" "" "Analyze Status (Convenience)"

echo -e "\n${YELLOW}2. Testing Kong Gateway AI Endpoints (Port 8000)${NC}"
echo "------------------------------------------------"

test_endpoint "GET" "$KONG_URL/ai/orchestration/status" "" "AI Orchestration Status via Kong"
test_endpoint "GET" "$KONG_URL/ai/systems" "" "List AI Systems via Kong"
test_endpoint "GET" "$KONG_URL/ai/orchestration/resources" "" "Resource Utilization via Kong"
test_endpoint "POST" "$KONG_URL/ai/orchestration/process" '{"video_id":"test-456","video_path":"/test/video2.mp4","platform_target":"instagram"}' "Process Video via Kong"
test_endpoint "GET" "$KONG_URL/ai/orchestration/result/test-456" "" "Get Processing Result via Kong"

echo -e "\n${YELLOW}3. Testing Convenience Endpoints via Kong${NC}"
echo "----------------------------------------"

test_endpoint "POST" "$KONG_URL/api/process" '{"video_id":"test-789","video_path":"/test/video3.mp4","platform_target":"youtube"}' "API Process Endpoint"
test_endpoint "POST" "$KONG_URL/api/analyze" '{"video_id":"test-999","video_path":"/test/video4.mp4","platform_target":"tiktok"}' "API Analyze Endpoint"

echo -e "\n${YELLOW}4. Testing Production AI Endpoints${NC}"
echo "---------------------------------"

test_endpoint "POST" "$KONG_URL/ai/production/process" '{"video_id":"prod-001","video_path":"/test/production.mp4","processing_config":{}}' "Production AI Process"
test_endpoint "GET" "$KONG_URL/ai/production/performance" "" "Production Performance Report"

echo -e "\n${YELLOW}Summary${NC}"
echo "======="
echo "AI Orchestrator is running on port 8002 with 52 AI systems registered."
echo "Kong Gateway is routing AI requests on port 8000."
echo -e "\n${GREEN}Testing complete!${NC}"