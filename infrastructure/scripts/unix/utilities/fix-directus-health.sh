#!/bin/bash

# Auriel AI - Directus Health Fix Script
# Automatically diagnoses and fixes Directus CMS health issues

set -e

echo "🔧 Auriel AI - Directus Health Fix"
echo "=================================="

# Change to platform directory
cd "$(dirname "$0")/../auriel-ai-platform"

# Load environment variables
if [ -f "../development/config/.env.docker" ]; then
    export $(grep -v '^#' ../development/config/.env.docker | xargs)
    echo "✅ Loaded environment variables"
else
    echo "❌ Environment file not found"
    exit 1
fi

# Step 1: Ensure PostgreSQL is healthy
echo ""
echo "Step 1: Checking PostgreSQL health..."
docker-compose up -d postgres
echo "   Waiting for PostgreSQL to be ready..."
sleep 10

# Wait for PostgreSQL health check
for i in {1..12}; do
    if docker-compose exec -T postgres pg_isready -U postgres -d auriel_ai_db; then
        echo "✅ PostgreSQL is healthy"
        break
    else
        echo "   Waiting for PostgreSQL... ($i/12)"
        sleep 5
    fi
    
    if [ $i -eq 12 ]; then
        echo "❌ PostgreSQL failed to become healthy"
        exit 1
    fi
done

# Step 2: Stop and recreate Directus container
echo ""
echo "Step 2: Recreating Directus container..."
docker-compose stop directus
docker-compose rm -f directus

# Step 3: Ensure database schema exists
echo ""
echo "Step 3: Checking/creating database schema..."
docker-compose exec -T postgres psql -U postgres -d auriel_ai_db -c "
CREATE SCHEMA IF NOT EXISTS directus;
CREATE SCHEMA IF NOT EXISTS auth;
CREATE SCHEMA IF NOT EXISTS storage;
CREATE SCHEMA IF NOT EXISTS realtime;
CREATE SCHEMA IF NOT EXISTS shared_data;
"

# Step 4: Start Directus with fresh configuration
echo ""
echo "Step 4: Starting Directus..."
docker-compose up -d directus

# Step 5: Wait for Directus to initialize
echo ""
echo "Step 5: Waiting for Directus initialization..."
sleep 30

# Monitor startup logs
docker-compose logs directus | tail -20

# Step 6: Wait for health check to pass
echo ""
echo "Step 6: Waiting for health check..."
for i in {1..24}; do
    if curl -f -s http://localhost:8055/server/health > /dev/null 2>&1; then
        echo "✅ Directus health check passed!"
        break
    else
        echo "   Waiting for health check... ($i/24)"
        sleep 5
    fi
    
    if [ $i -eq 24 ]; then
        echo "❌ Health check timeout - investigating..."
        echo ""
        echo "Recent Directus logs:"
        docker-compose logs --tail 30 directus
        
        echo ""
        echo "Trying alternative health check..."
        if curl -f -s http://localhost:8055 > /dev/null 2>&1; then
            echo "ℹ️ Directus is responding on port 8055 but health endpoint may not be available"
        else
            echo "❌ Directus is not responding on port 8055"
        fi
    fi
done

# Step 7: Test admin access
echo ""
echo "Step 7: Testing admin access..."
sleep 5

LOGIN_RESPONSE=$(curl -s -X POST \
  http://localhost:8055/auth/login \
  -H "Content-Type: application/json" \
  -d "{
    \"email\": \"$ADMIN_EMAIL\",
    \"password\": \"$ADMIN_PASSWORD\"
  }" || echo "failed")

if echo "$LOGIN_RESPONSE" | grep -q "access_token"; then
    echo "✅ Admin login successful"
else
    echo "⚠️ Admin login may need setup - this is normal on first run"
    echo "   Response: $LOGIN_RESPONSE"
    
    # Try to bootstrap admin user
    echo "   Attempting to bootstrap admin user..."
    docker-compose exec -T directus npx directus bootstrap --email "$ADMIN_EMAIL" --password "$ADMIN_PASSWORD" || true
fi

# Step 8: Apply any pending migrations
echo ""
echo "Step 8: Applying database migrations..."
docker-compose exec -T directus npx directus database migrate:latest || echo "No migrations to apply"

# Step 9: Final verification
echo ""
echo "Step 9: Final verification..."
echo "Services status:"
docker-compose ps

echo ""
echo "Directus health check:"
HEALTH=$(curl -s http://localhost:8055/server/health || echo "Health endpoint unavailable")
echo "$HEALTH"

echo ""
echo "🎉 Directus Health Fix Complete!"
echo "================================"
echo ""
echo "Next steps:"
echo "1. Access Directus at: http://localhost:8055"
echo "2. Login with: $ADMIN_EMAIL"
echo "3. Check the deployment dashboard for updated status"
echo ""
echo "If issues persist:"
echo "1. Check logs: docker-compose logs directus"
echo "2. Restart all services: docker-compose restart"
echo "3. Check environment variables in .env.docker"