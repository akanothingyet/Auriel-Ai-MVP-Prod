#!/bin/bash

# Terminal 1 Infrastructure Monitoring Script
# Monitors Docker services health, agent coordination, and infrastructure status

echo "=== AURIEL AI TERMINAL 1 INFRASTRUCTURE MONITOR ==="
echo "Timestamp: $(date)"
echo "Role: Infrastructure & DevOps coordination"
echo "Status Log: /tmp/auriel-ai-status-infra.log"
echo ""

# Check Docker services status
echo "🐳 DOCKER SERVICES STATUS:"
docker-compose ps 2>/dev/null || echo "❌ Docker compose not running or not found"
echo ""

# Check PostgreSQL health
echo "🗄️  POSTGRESQL HEALTH CHECK:"
if docker exec auriel-postgres pg_isready -U postgres -d auriel_ai_db 2>/dev/null; then
    echo "✅ PostgreSQL responsive"
    # Check memory configuration
    POSTGRES_MEMORY=$(docker exec auriel-postgres psql -U postgres -d auriel_ai_db -tAc "SHOW shared_buffers;" 2>/dev/null || echo "unknown")
    echo "📊 Current shared_buffers: $POSTGRES_MEMORY"
else
    echo "❌ PostgreSQL not accessible"
fi
echo ""

# Check Redis availability (if implemented)
echo "🔴 REDIS CLUSTER STATUS:"
if docker exec auriel-redis redis-cli ping 2>/dev/null; then
    echo "✅ Redis operational"
else
    echo "❌ Redis not found or not operational (Expected - being implemented)"
fi
echo ""

# Check Directus health
echo "🎛️  DIRECTUS CONTROL PLANE:"
if curl -s http://localhost:8055/server/health >/dev/null 2>&1; then
    echo "✅ Directus healthy"
else
    echo "❌ Directus not accessible"
fi
echo ""

# Check monitoring stack
echo "📊 MONITORING STACK:"
if curl -s http://localhost:9090/-/healthy >/dev/null 2>&1; then
    echo "✅ Prometheus operational"
else
    echo "❌ Prometheus not found (Expected - being implemented)"
fi

if curl -s http://localhost:3000/api/health >/dev/null 2>&1; then
    echo "✅ Grafana operational"
else
    echo "❌ Grafana not found (Expected - being implemented)"
fi
echo ""

# Show recent infrastructure log entries
echo "📝 RECENT INFRASTRUCTURE LOG:"
tail -n 10 /tmp/auriel-ai-status-infra.log 2>/dev/null || echo "Log not found"
echo ""

# Agent coordination status
echo "🤖 AGENT COORDINATION STATUS:"
echo "• devops-engineer: Infrastructure hardening (Redis, Monitoring, Docker)"
echo "• database-architect: PostgreSQL optimization (Memory, Performance)"
echo "• performance-optimizer: System-wide performance optimization"
echo ""

echo "Next check in 30 seconds..."
echo "Press Ctrl+C to stop monitoring"