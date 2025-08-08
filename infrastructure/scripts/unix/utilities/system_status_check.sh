#!/bin/bash
echo "=== AURIEL AI SYSTEM STATUS ===" 
echo "Timestamp: $(date)"
echo ""

# Core Services
echo "CORE SERVICES:"
curl -s http://localhost:3002/health > /dev/null && echo "✅ Upload Handler (3002)" || echo "❌ Upload Handler (3002)"
curl -s http://localhost:3003/health > /dev/null && echo "✅ Queue Manager (3003)" || echo "❌ Queue Manager (3003)"
curl -s http://localhost:3004/health > /dev/null && echo "✅ WebSocket Server (3004)" || echo "❌ WebSocket Server (3004)"

# Supabase Stack
echo ""
echo "SUPABASE STACK:"
curl -s http://localhost:8000/ > /dev/null && echo "✅ Kong Gateway (8000)" || echo "❌ Kong Gateway (8000)"
curl -s http://localhost:9999/health > /dev/null && echo "✅ Auth Service (9999)" || echo "❌ Auth Service (9999)"
curl -s http://localhost:4000/api/health > /dev/null && echo "✅ Realtime (4000)" || echo "❌ Realtime (4000)"
curl -s http://localhost:5002/status > /dev/null && echo "✅ Storage (5002)" || echo "❌ Storage (5002)"
curl -s http://localhost:3000/ > /dev/null && echo "✅ PostgREST (3000)" || echo "❌ PostgREST (3000)"

# AI & Processing
echo ""
echo "AI SYSTEMS:"
curl -s http://localhost:8002/health > /dev/null && echo "✅ AI Orchestrator (8002)" || echo "❌ AI Orchestrator (8002)"

# Infrastructure
echo ""
echo "INFRASTRUCTURE:"
curl -s http://localhost:8055/ > /dev/null && echo "✅ Directus (8055)" || echo "❌ Directus (8055)"
docker ps | grep postgres | grep -q healthy && echo "✅ PostgreSQL (5432)" || echo "❌ PostgreSQL (5432)"
docker ps | grep redis-video-master | grep -q healthy && echo "✅ Redis Cluster" || echo "❌ Redis Cluster"

# Additional Services
echo ""
echo "ADDITIONAL SERVICES:"
timeout 3 bash -c '</dev/tcp/localhost/80' 2>/dev/null && echo "✅ NGINX (80)" || echo "❌ NGINX (80)"
curl -s http://localhost:9010/ > /dev/null && echo "✅ MinIO API (9010)" || echo "❌ MinIO API (9010)"
timeout 5 bash -c '</dev/tcp/localhost/6432' 2>/dev/null && echo "✅ pgBouncer (6432)" || echo "❌ pgBouncer (6432)"

echo ""
echo "=== END STATUS REPORT ==="