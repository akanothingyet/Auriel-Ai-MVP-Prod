#!/bin/bash
# Comprehensive E2E Video Processing Test Runner
# ==============================================

echo "=========================================="
echo "Auriel AI - Video Processing E2E Test"
echo "=========================================="

# Set environment variables
export API_BASE_URL="${API_BASE_URL:-http://localhost:8000}"
export UPLOAD_SERVICE_URL="${UPLOAD_SERVICE_URL:-http://localhost:3002}"
export AI_ORCHESTRATOR_URL="${AI_ORCHESTRATOR_URL:-http://localhost:8002}"
export WEBSOCKET_URL="${WEBSOCKET_URL:-ws://localhost:8000}"
export EXPORT_SERVICE_URL="${EXPORT_SERVICE_URL:-http://localhost:8003}"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Create directories
mkdir -p test_reports
mkdir -p test_videos
mkdir -p logs

# Function to check service health
check_service() {
    local name=$1
    local url=$2
    
    echo -n "Checking $name... "
    if curl -s -f -o /dev/null "$url/health"; then
        echo -e "${GREEN}✓ Online${NC}"
        return 0
    else
        echo -e "${RED}✗ Offline${NC}"
        return 1
    fi
}

# Pre-flight checks
echo ""
echo "Pre-flight Service Checks:"
echo "--------------------------"

services_ok=true

check_service "API Gateway" "$API_BASE_URL" || services_ok=false
check_service "Upload Service" "$UPLOAD_SERVICE_URL" || services_ok=false
check_service "AI Orchestrator" "$AI_ORCHESTRATOR_URL" || services_ok=false
check_service "Export Service" "$EXPORT_SERVICE_URL" || services_ok=false

if [ "$services_ok" = false ]; then
    echo ""
    echo -e "${YELLOW}Warning: Some services are offline.${NC}"
    echo "The test will continue but may fail for offline services."
    echo ""
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# Check for FFmpeg (optional but recommended)
echo ""
echo "Checking optional dependencies:"
echo "------------------------------"
if command -v ffmpeg &> /dev/null; then
    echo -e "FFmpeg: ${GREEN}✓ Installed${NC}"
else
    echo -e "FFmpeg: ${YELLOW}✗ Not installed${NC} (mock videos will be used)"
fi

# Generate test videos if needed
echo ""
echo "Preparing test videos..."
echo "-----------------------"
if [ ! -f "test_videos/test_standard.mp4" ]; then
    echo "Generating test videos..."
    python tests/utils/test_video_generator.py
else
    echo "Test videos already exist"
fi

# Run the comprehensive E2E test
echo ""
echo "Running E2E Tests..."
echo "===================="
echo ""

# Set Python path
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

# Run with detailed logging
python -u tests/comprehensive_e2e_video_pipeline_test.py 2>&1 | tee logs/e2e_test_$(date +%Y%m%d_%H%M%S).log

# Capture exit code
test_exit_code=${PIPESTATUS[0]}

# Display results summary
echo ""
echo "=========================================="
echo "Test Execution Complete"
echo "=========================================="

if [ $test_exit_code -eq 0 ]; then
    echo -e "${GREEN}✅ ALL TESTS PASSED!${NC}"
    echo "The video processing pipeline is working correctly."
elif [ $test_exit_code -eq 1 ]; then
    echo -e "${YELLOW}⚠️  SOME TESTS FAILED OR WERE SKIPPED${NC}"
    echo "Review the test report for details."
elif [ $test_exit_code -eq 2 ]; then
    echo -e "${RED}❌ TESTS FAILED!${NC}"
    echo "Critical issues found in the video processing pipeline."
else
    echo -e "${RED}💥 CRITICAL ERROR!${NC}"
    echo "The test suite encountered a critical error."
fi

# Show report location
echo ""
echo "Reports saved to:"
echo "  - JSON: test_reports/e2e_test_report_*.json"
echo "  - Markdown: test_reports/e2e_test_report_*.md"
echo "  - Logs: logs/e2e_test_*.log"

# Optional: Open the latest report
if command -v open &> /dev/null; then
    echo ""
    read -p "Open the latest report? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        latest_report=$(ls -t test_reports/*.md 2>/dev/null | head -1)
        if [ -n "$latest_report" ]; then
            open "$latest_report"
        fi
    fi
fi

exit $test_exit_code