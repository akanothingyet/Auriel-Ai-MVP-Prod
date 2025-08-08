#!/bin/bash
clear
echo "======================================"
echo "    AURIEL AI HEALTH DASHBOARD"
echo "======================================"
echo ""

# System overview
running_containers=$(docker ps --format "{{.Names}}" | wc -l)
total_containers=$(docker-compose config --services | wc -l)
echo "📊 SYSTEM OVERVIEW:"
echo "   Running Containers: $running_containers/$total_containers"
echo "   Deployment Progress: $((running_containers * 100 / total_containers))%"
echo ""

# Quick health check
echo "🏥 QUICK HEALTH CHECK:"
curl -s http://localhost:3002/health > /dev/null && echo "   ✅ Core Services Ready" || echo "   ❌ Core Services Down"
curl -s http://localhost:8000/ > /dev/null && echo "   ✅ Supabase Stack Ready" || echo "   ❌ Supabase Stack Down"  
curl -s http://localhost:8002/health > /dev/null && echo "   ✅ AI Systems Ready" || echo "   ❌ AI Systems Down"
docker ps | grep postgres | grep -q healthy && echo "   ✅ Database Ready" || echo "   ❌ Database Down"

echo ""
echo "🔗 QUICK ACCESS URLS:"
echo "   Frontend: http://localhost:3000"
echo "   Admin Panel: http://localhost:8055"
echo "   API Gateway: http://localhost:8000"
echo "   MinIO Console: http://localhost:9011"

echo ""
echo "📈 PERFORMANCE STATUS:" 
ai_time=$(curl -w '%{time_total}' -s http://localhost:8002/health -o /dev/null 2>/dev/null | awk '{print $1*1000}' || echo "999")
echo "   AI Response Time: ${ai_time}ms (target: <100ms)"

echo ""
echo "======================================"
echo "Last Updated: $(date)"
echo "======================================"