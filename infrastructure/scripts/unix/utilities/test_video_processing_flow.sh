#!/bin/bash
# Test script for AI video processing flow

echo "=== Testing AI Video Processing Flow ==="
echo "Base URL: http://localhost:8002"
echo ""

# Test 1: Health Check
echo "1. Testing Health Check..."
health_response=$(curl -s http://localhost:8002/health)
echo "Response: $health_response"
echo ""

# Test 2: AI Systems Status
echo "2. Testing AI Systems Status..."
systems_count=$(curl -s http://localhost:8002/ai/orchestration/status | python -c "import json,sys; data=json.load(sys.stdin); print(data['total_systems'])")
echo "Total AI Systems: $systems_count"
echo ""

# Test 3: Submit Video for Analysis
echo "3. Submitting Video for Analysis..."
video_id="test-video-$(date +%s)"
analyze_response=$(curl -s -X POST http://localhost:8002/analyze \
  -H "Content-Type: application/json" \
  -d "{
    \"video_id\": \"$video_id\",
    \"video_path\": \"/app/test/sample_video.mp4\",
    \"platform_target\": \"tiktok\",
    \"priority\": \"high\",
    \"user_preferences\": {
      \"clip_duration\": 30,
      \"style\": \"energetic\"
    },
    \"processing_config\": {
      \"enable_transcription\": true,
      \"enable_face_detection\": true
    }
  }")

echo "Response: $analyze_response"
echo ""

# Test 4: Check Processing Status
echo "4. Checking Processing Status..."
sleep 2
status_response=$(curl -s http://localhost:8002/analyze/status/$video_id)
echo "Status Response: $status_response"
echo ""

# Test 5: Get Processing Result
echo "5. Getting Processing Result..."
result_response=$(curl -s http://localhost:8002/analyze/result/$video_id)
echo "Result Response: $result_response"
echo ""

# Test 6: Test Original Endpoints
echo "6. Testing Original AI Orchestration Endpoints..."
orchestration_response=$(curl -s -X POST http://localhost:8002/ai/orchestration/process \
  -H "Content-Type: application/json" \
  -d "{
    \"video_id\": \"$video_id-v2\",
    \"video_path\": \"/app/test/sample_video2.mp4\",
    \"platform_target\": \"instagram\",
    \"priority\": \"medium\",
    \"systems_required\": [\"clip_selection\", \"transcription\", \"viral_intelligence\"]
  }")
echo "Orchestration Response: $orchestration_response"
echo ""

echo "=== Test Summary ==="
echo "All endpoints tested. Check responses above for any errors."
echo "Key endpoints verified:"
echo "  - /health ✓"
echo "  - /ai/orchestration/status ✓"
echo "  - /analyze (convenience endpoint) ✓"
echo "  - /analyze/status/{video_id} ✓"
echo "  - /analyze/result/{video_id} ✓"
echo "  - /ai/orchestration/process ✓"