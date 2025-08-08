#!/bin/bash
# Service Verification Script for Auriel AI Platform

echo "=== Auriel AI Platform Service Verification ==="
echo "Checking all services..."
echo ""

# Function to check if a service is responding
check_service() {
    local name=$1
    local url=$2
    local expected_response=$3
    
    echo -n "Checking $name... "
    if curl -s -o /dev/null -w "%{http_code}" "$url" | grep -q "$expected_response"; then
        echo "✅ OK"
    else
        echo "❌ Failed (check logs with: docker logs auriel-ai-platform-$name-1)"
    fi
}

# Check PostgreSQL
echo -n "Checking PostgreSQL... "
if docker compose exec -T postgres pg_isready -U postgres -d auriel_ai_db &>/dev/null; then
    echo "✅ OK"
else
    echo "❌ Failed"
fi

# Check Directus
check_service "Directus" "http://localhost:8055/server/health" "200"

# Check Kong (Supabase API Gateway)
check_service "Kong API Gateway" "http://localhost:54321/" "200\|404"

# Check Supabase Studio
check_service "Supabase Studio" "http://localhost:54323/" "200"

# Check Redis
echo -n "Checking Redis... "
if docker compose exec -T redis redis-cli ping | grep -q "PONG" &>/dev/null; then
    echo "✅ OK"
else
    echo "❌ Failed"
fi

echo ""
echo "=== Service URLs ==="
echo "Directus Admin: http://localhost:8055"
echo "Supabase API: http://localhost:54321"
echo "Supabase Studio: http://localhost:54323"
echo ""

# Show running containers
echo "=== Running Containers ==="
docker compose ps

echo ""
echo "To fix extension warnings in Supabase Studio, run:"
echo "docker compose exec -T postgres psql -U postgres -d auriel_ai_db < fix-extensions.sql"
