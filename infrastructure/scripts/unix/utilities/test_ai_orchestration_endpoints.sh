#!/bin/bash
# Quick AI Orchestration Endpoints Test
# Tests critical endpoints for 52 AI systems deployment

set -e

BASE_URL="http://localhost:8001"
echo "🚀 Testing AI Orchestration Service at $BASE_URL"

# Test 1: Health Check
echo "📊 Testing health endpoint..."
curl -s -w "Status: %{http_code}\n" "$BASE_URL/health" | head -10
echo

# Test 2: AI Systems Status
echo "🧠 Testing AI orchestration status..."
curl -s -w "Status: %{http_code}\n" "$BASE_URL/ai/orchestration/status" | head -10
echo

# Test 3: List All AI Systems
echo "📋 Testing AI systems list..."
curl -s -w "Status: %{http_code}\n" "$BASE_URL/ai/systems" | head -10
echo

# Test 4: Resource Utilization
echo "⚡ Testing resource utilization..."
curl -s -w "Status: %{http_code}\n" "$BASE_URL/ai/orchestration/resources" | head -10
echo

# Test 5: Batch Processing Status
echo "📦 Testing batch processing..."
curl -s -w "Status: %{http_code}\n" "$BASE_URL/ai/orchestration/batches" | head -10
echo

# Test 6: Production Performance
echo "📈 Testing production performance..."
curl -s -w "Status: %{http_code}\n" "$BASE_URL/ai/production/performance" | head -10
echo

# Test 7: AI Processing Endpoint (POST test)
echo "🎬 Testing AI processing endpoint..."
curl -s -X POST "$BASE_URL/ai/orchestration/process" \
  -H "Content-Type: application/json" \
  -d '{
    "video_id": "test_video_001",
    "video_path": "/tmp/test.mp4",
    "platform_target": "tiktok",
    "priority": "high",
    "systems_required": ["intake", "clip_selection", "viral_intelligence"]
  }' \
  -w "Status: %{http_code}\n" | head -10
echo

echo "✅ Endpoint tests completed!"
echo
echo "🔍 For comprehensive testing, run:"
echo "python3 test_ai_orchestration_deployment.py"