#!/bin/bash

# Auriel AI - Service Health Monitor
# Provides real-time health status for all services

echo "🏥 Auriel AI - Service Health Monitor"
echo "===================================="
echo "$(date)"
echo ""

# Change to platform directory  
cd "$(dirname "$0")/../auriel-ai-platform"

# Load environment
if [ -f "../development/config/.env.docker" ]; then
    export $(grep -v '^#' ../development/config/.env.docker | xargs)
fi

# Function to check service health
check_service() {
    local service_name=$1
    local port=$2
    local health_endpoint=$3
    local expected_response=$4
    
    printf "%-20s" "$service_name:"
    
    # Check if container is running
    if ! docker-compose ps | grep -q "$service_name.*Up"; then
        echo "🔴 Container Down"
        return 1
    fi
    
    # Check port accessibility
    if ! nc -z localhost $port 2>/dev/null; then
        echo "🟡 Port $port Not Accessible"
        return 1
    fi
    
    # Check health endpoint if provided
    if [ -n "$health_endpoint" ]; then
        if curl -f -s "$health_endpoint" | grep -q "$expected_response" 2>/dev/null; then
            echo "🟢 Healthy"
            return 0
        else
            echo "🔴 Health Check Failed"
            return 1
        fi
    else
        echo "🟢 Running"
        return 0
    fi
}

# Check individual services
echo "Core Services:"
echo "============="
check_service "postgres" 5432 "" ""
check_service "directus" 8055 "http://localhost:8055/server/health" "OK"

echo ""
echo "Supabase Services:"
echo "=================="
check_service "kong" 54321 "" ""
check_service "auth" 9999 "" ""
check_service "realtime" 4000 "" ""
check_service "storage" 5000 "" ""
check_service "rest" 3000 "" ""
check_service "meta" 8080 "" ""
check_service "studio" 54323 "" ""

# Overall system health
echo ""
echo "System Overview:"
echo "==============="

# Container resource usage
echo "Resource Usage:"
docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}\t{{.NetIO}}" | head -10

echo ""
echo "Container Status:"
docker-compose ps

# Database connections
echo ""
echo "Database Health:"
if docker-compose exec -T postgres pg_isready -U postgres -d auriel_ai_db; then
    echo "✅ PostgreSQL accepting connections"
    
    # Check table count
    TABLE_COUNT=$(docker-compose exec -T postgres psql -U postgres -d auriel_ai_db -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';" | tr -d ' ')
    echo "   Tables in database: $TABLE_COUNT"
else
    echo "❌ PostgreSQL connection failed"
fi

# Service endpoints
echo ""
echo "Service Endpoints:"
echo "=================="
echo "Directus Admin:      http://localhost:8055"
echo "Supabase Studio:     http://localhost:54323"
echo "Supabase API:        http://localhost:54321"
echo "Kong Gateway:        http://localhost:54322"

# Recent logs summary
echo ""
echo "Recent Issues (Last 5 minutes):"
echo "==============================="
docker-compose logs --since=5m | grep -i "error\|failed\|exception" | tail -5 || echo "No recent errors found"

echo ""
echo "Health Check Complete - $(date)"