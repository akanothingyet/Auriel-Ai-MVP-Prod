#!/bin/bash
echo "=== AURIEL AI PERFORMANCE CHECK ==="
echo "Timestamp: $(date)"
echo ""

# Response time tests
echo "RESPONSE TIMES:"
ai_time=$(curl -w '%{time_total}' -s http://localhost:8002/health -o /dev/null 2>/dev/null | awk '{print $1*1000}' || echo "0")
upload_time=$(curl -w '%{time_total}' -s http://localhost:3002/health -o /dev/null 2>/dev/null | awk '{print $1*1000}' || echo "0")
queue_time=$(curl -w '%{time_total}' -s http://localhost:3003/health -o /dev/null 2>/dev/null | awk '{print $1*1000}' || echo "0")

echo "AI Orchestrator: ${ai_time}ms"
echo "Upload Handler: ${upload_time}ms" 
echo "Queue Manager: ${queue_time}ms"

# Database performance
echo ""
echo "DATABASE PERFORMANCE:"
db_test_start=$(date +%s%3N)
docker exec auriel-ai-platform-postgres-1 psql -U postgres -d auriel_ai_db -c "SELECT 1;" > /dev/null 2>&1
db_test_end=$(date +%s%3N)
db_time=$((db_test_end - db_test_start))
echo "PostgreSQL query: ${db_time}ms"

# Redis performance
redis_test_start=$(date +%s%3N)
docker exec auriel-ai-platform-redis-video-master-1 redis-cli -a ")=fRl&_i3_FEzB$-Yz-z@^Nc" ping > /dev/null 2>&1
redis_test_end=$(date +%s%3N)
redis_time=$((redis_test_end - redis_test_start))
echo "Redis ping: ${redis_time}ms"

echo ""
echo "PERFORMANCE TARGETS:"
echo "Target: <100ms for all operations"
echo "AI Orchestrator: $([ ${ai_time%.*} -lt 100 ] && echo "✅ PASS" || echo "❌ FAIL")"
echo "Upload Handler: $([ ${upload_time%.*} -lt 100 ] && echo "✅ PASS" || echo "❌ FAIL")"
echo "Database: $([ $db_time -lt 100 ] && echo "✅ PASS" || echo "❌ FAIL")"
echo "Redis: $([ $redis_time -lt 100 ] && echo "✅ PASS" || echo "❌ FAIL")"

echo ""
echo "=== END PERFORMANCE CHECK ==="