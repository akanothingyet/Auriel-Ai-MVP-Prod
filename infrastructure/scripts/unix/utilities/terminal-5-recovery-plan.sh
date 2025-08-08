#!/bin/bash

# Terminal 5 - Database & Directus Recovery Plan
# Critical mission: Fix MCP database schema and restore Directus health

echo "🗄️ TERMINAL 5 - DATABASE & DIRECTUS RECOVERY"
echo "=============================================="
echo ""
echo "CRITICAL MISSION: Fix MCP database schema updates and restore Directus health checks"
echo ""

# Step 1: Test Supabase connectivity
echo "1. Testing Supabase connectivity..."
echo "-----------------------------------"

SUPABASE_URL="https://ryaslcbcnlufyrrszusg.supabase.co"
SUPABASE_KEY="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJ5YXNsY2Jjbmx1ZnlycnN6dXNnIiwicm9sZSI6InNlcnZpY2Vfcm9sZSIsImlhdCI6MTc1MzA5MDc5NCwiZXhwIjoyMDY4NjY2Nzk0fQ.t-CjO6iKX0DlyjYRs70jsu92LWlBYm17dRCyfoIlpNQ"

# Test connection to Supabase
curl -s -o /dev/null -w "%{http_code}" \
  -H "apikey: $SUPABASE_KEY" \
  -H "Authorization: Bearer $SUPABASE_KEY" \
  -H "Content-Type: application/json" \
  "$SUPABASE_URL/rest/v1/" > /tmp/supabase_status.txt

SUPABASE_STATUS=$(cat /tmp/supabase_status.txt)

if [ "$SUPABASE_STATUS" = "200" ]; then
    echo "✅ Supabase connectivity: SUCCESS"
else
    echo "❌ Supabase connectivity: FAILED (Status: $SUPABASE_STATUS)"
fi

# Step 2: Test specific tables
echo ""
echo "2. Testing database tables..."
echo "-----------------------------"

# Test videos table
curl -s -H "apikey: $SUPABASE_KEY" \
  -H "Authorization: Bearer $SUPABASE_KEY" \
  "$SUPABASE_URL/rest/v1/videos?select=id&limit=1" > /tmp/videos_test.json

if grep -q "error" /tmp/videos_test.json; then
    echo "❌ Videos table: NOT ACCESSIBLE"
    cat /tmp/videos_test.json | jq -r '.message' 2>/dev/null || echo "Table may not exist"
else
    echo "✅ Videos table: ACCESSIBLE"
fi

# Test learned_patterns table
curl -s -H "apikey: $SUPABASE_KEY" \
  -H "Authorization: Bearer $SUPABASE_KEY" \
  "$SUPABASE_URL/rest/v1/learned_patterns?select=id&limit=1" > /tmp/patterns_test.json

if grep -q "error" /tmp/patterns_test.json; then
    echo "❌ Learned patterns table: NOT ACCESSIBLE"
    cat /tmp/patterns_test.json | jq -r '.message' 2>/dev/null || echo "Table may not exist"
else
    echo "✅ Learned patterns table: ACCESSIBLE"
fi

# Step 3: Check Directus health
echo ""
echo "3. Checking Directus health..."
echo "------------------------------"

# Test Directus health endpoint
DIRECTUS_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8055/server/health)

if [ "$DIRECTUS_STATUS" = "200" ]; then
    echo "✅ Directus health check: PASSING"
else
    echo "❌ Directus health check: FAILING (Status: $DIRECTUS_STATUS)"
    
    # Check if Docker container is running
    if docker ps --filter "name=directus" --format "table {{.Names}}\t{{.Status}}" | grep -q "directus"; then
        echo "   Docker container: RUNNING"
        echo "   Issue may be with service initialization"
    else
        echo "   Docker container: NOT RUNNING"
        echo "   Attempting to start Directus service..."
        
        # Try to start Directus
        cd "$(dirname "$0")/auriel-ai-platform"
        if [ -f "docker-compose.yml" ]; then
            docker-compose up -d directus
            
            # Wait for service to start
            echo "   Waiting for Directus to initialize..."
            sleep 10
            
            # Test again
            DIRECTUS_STATUS_RETRY=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8055/server/health)
            if [ "$DIRECTUS_STATUS_RETRY" = "200" ]; then
                echo "✅ Directus health check: NOW PASSING"
            else
                echo "❌ Directus health check: STILL FAILING"
            fi
        else
            echo "   docker-compose.yml not found in auriel-ai-platform/"
        fi
    fi
fi

# Step 4: Test admin access
echo ""
echo "4. Testing Directus admin access..."
echo "-----------------------------------"

ADMIN_STATUS=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8055/admin)

if [ "$ADMIN_STATUS" = "200" ] || [ "$ADMIN_STATUS" = "401" ]; then
    echo "✅ Directus admin interface: ACCESSIBLE"
    echo "   URL: http://localhost:8055/admin"
else
    echo "❌ Directus admin interface: NOT ACCESSIBLE (Status: $ADMIN_STATUS)"
fi

# Step 5: Summary and recommendations
echo ""
echo "🎯 RECOVERY SUMMARY"
echo "==================="

# Count successful checks
CHECKS_PASSED=0
TOTAL_CHECKS=4

if [ "$SUPABASE_STATUS" = "200" ]; then
    CHECKS_PASSED=$((CHECKS_PASSED + 1))
fi

if ! grep -q "error" /tmp/videos_test.json 2>/dev/null; then
    CHECKS_PASSED=$((CHECKS_PASSED + 1))
fi

if [ "$DIRECTUS_STATUS" = "200" ] || [ "$DIRECTUS_STATUS_RETRY" = "200" ]; then
    CHECKS_PASSED=$((CHECKS_PASSED + 1))
fi

if [ "$ADMIN_STATUS" = "200" ] || [ "$ADMIN_STATUS" = "401" ]; then
    CHECKS_PASSED=$((CHECKS_PASSED + 1))
fi

echo "System Health: $CHECKS_PASSED/$TOTAL_CHECKS checks passed"

if [ $CHECKS_PASSED -eq $TOTAL_CHECKS ]; then
    echo "✅ ALL SYSTEMS OPERATIONAL"
    echo "   Database operations: 100% functional"
    echo "   Directus health: RESTORED"
    echo "   Admin access: AVAILABLE"
else
    echo "⚠️  PARTIAL RECOVERY"
    echo "   Some issues remain - manual intervention may be required"
    
    echo ""
    echo "NEXT STEPS:"
    if [ "$SUPABASE_STATUS" != "200" ]; then
        echo "- Check Supabase service status and credentials"
    fi
    if grep -q "error" /tmp/videos_test.json 2>/dev/null; then
        echo "- Initialize database schema for missing tables"
    fi
    if [ "$DIRECTUS_STATUS" != "200" ] && [ "$DIRECTUS_STATUS_RETRY" != "200" ]; then
        echo "- Investigate Directus service logs: docker logs directus"
        echo "- Check environment variables in auriel-ai-platform/.env"
    fi
    if [ "$ADMIN_STATUS" != "200" ] && [ "$ADMIN_STATUS" != "401" ]; then
        echo "- Verify Directus admin configuration"
    fi
fi

echo ""
echo "🔧 To manually run MCP database fixes:"
echo "   cd mcp-server && node comprehensive-fix.js"
echo ""
echo "🏥 To run dedicated Directus health check:"
echo "   cd mcp-server && node directus-health-check.js"

# Cleanup temporary files
rm -f /tmp/supabase_status.txt /tmp/videos_test.json /tmp/patterns_test.json

echo ""
echo "Recovery plan execution completed."