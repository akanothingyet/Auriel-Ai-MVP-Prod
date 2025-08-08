#!/bin/bash

# Auriel AI - Directus Health Check Script
# Diagnoses Directus CMS health issues and fixes common problems

set -e

echo "🔍 Auriel AI - Directus Health Diagnostic"
echo "========================================"

# Load environment variables
if [ -f "../development/config/.env.docker" ]; then
    export $(grep -v '^#' ../development/config/.env.docker | xargs)
    echo "✅ Loaded environment variables"
else
    echo "❌ Environment file not found: ../development/config/.env.docker"
    exit 1
fi

# Check if Directus container is running
echo ""
echo "1. Checking Directus container status..."
if docker ps | grep -q "directus"; then
    echo "✅ Directus container is running"
    
    # Get container details
    CONTAINER_ID=$(docker ps | grep "directus" | awk '{print $1}')
    echo "   Container ID: $CONTAINER_ID"
    
    # Check container resource usage
    docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}" $CONTAINER_ID
else
    echo "❌ Directus container is not running"
    echo "   Starting services..."
    cd ../auriel-ai-platform
    docker-compose up -d postgres directus
    sleep 30
fi

# Test database connection
echo ""
echo "2. Testing database connection..."
if docker exec $CONTAINER_ID pg_isready -h postgres -p 5432 -U postgres; then
    echo "✅ Database connection successful"
else
    echo "❌ Database connection failed"
    echo "   Checking PostgreSQL status..."
    docker ps | grep postgres
fi

# Test Directus health endpoint
echo ""
echo "3. Testing Directus health endpoint..."
if curl -f -s http://localhost:8055/server/health > /dev/null; then
    echo "✅ Directus health endpoint responding"
    
    # Get health details
    HEALTH_RESPONSE=$(curl -s http://localhost:8055/server/health)
    echo "   Health response: $HEALTH_RESPONSE"
else
    echo "❌ Directus health endpoint not responding"
    
    # Check if service is accessible
    if curl -f -s http://localhost:8055 > /dev/null; then
        echo "   ℹ️ Directus web interface is accessible"
    else
        echo "   ❌ Directus web interface is not accessible"
    fi
fi

# Check Directus logs for errors
echo ""
echo "4. Checking Directus logs for errors..."
echo "   Recent logs:"
docker logs --tail 20 $CONTAINER_ID

# Test admin login
echo ""
echo "5. Testing admin user access..."
LOGIN_RESPONSE=$(curl -s -X POST \
  http://localhost:8055/auth/login \
  -H "Content-Type: application/json" \
  -d "{
    \"email\": \"$ADMIN_EMAIL\",
    \"password\": \"$ADMIN_PASSWORD\"
  }")

if echo "$LOGIN_RESPONSE" | grep -q "access_token"; then
    echo "✅ Admin login successful"
else
    echo "❌ Admin login failed"
    echo "   Response: $LOGIN_RESPONSE"
fi

# Check required environment variables
echo ""
echo "6. Checking environment variables..."
REQUIRED_VARS=("DIRECTUS_KEY" "DIRECTUS_SECRET" "ADMIN_EMAIL" "ADMIN_PASSWORD" "POSTGRES_PASSWORD")

for var in "${REQUIRED_VARS[@]}"; do
    if [ -n "${!var}" ]; then
        echo "✅ $var is set"
    else
        echo "❌ $var is not set"
    fi
done

# Test database schema
echo ""
echo "7. Testing database schema..."
SCHEMA_TEST=$(docker exec $CONTAINER_ID psql -h postgres -U postgres -d auriel_ai_db -c "\dt" 2>/dev/null | wc -l)
if [ "$SCHEMA_TEST" -gt 5 ]; then
    echo "✅ Database schema appears to be initialized"
else
    echo "❌ Database schema may not be initialized"
    echo "   Consider running: docker exec $CONTAINER_ID npm run bootstrap"
fi

# Check port availability
echo ""
echo "8. Checking port availability..."
if netstat -tuln | grep -q ":8055"; then
    echo "✅ Port 8055 is in use (Directus running)"
else
    echo "❌ Port 8055 is not in use"
fi

echo ""
echo "🔧 Diagnostic Summary"
echo "===================="
echo "If health checks are failing, try these steps:"
echo "1. Restart Directus: docker-compose restart directus"
echo "2. Check logs: docker logs [container-id]"
echo "3. Verify environment variables are correct"
echo "4. Ensure PostgreSQL is healthy and accessible"
echo "5. Check if Directus database schema is initialized"
echo ""
echo "Health check endpoint: http://localhost:8055/server/health"
echo "Admin interface: http://localhost:8055"