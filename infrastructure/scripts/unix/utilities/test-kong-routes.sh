#!/bin/bash

echo "Testing Kong Gateway Routes"
echo "==========================="

# Function to test a route
test_route() {
    local path=$1
    local description=$2
    echo -n "Testing $path ($description): "
    
    response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:8000$path)
    
    if [ "$response" == "404" ]; then
        # Check if it's a Kong 404 or upstream 404
        detailed_response=$(curl -s http://localhost:8000$path)
        if [[ "$detailed_response" == *"no Route matched"* ]]; then
            echo "❌ Route not configured in Kong"
        else
            echo "✅ Route configured (upstream returned 404)"
        fi
    elif [ "$response" == "503" ]; then
        echo "❌ Service unavailable"
    elif [ "$response" == "502" ]; then
        echo "❌ Bad gateway"
    else
        echo "✅ Route working (HTTP $response)"
    fi
}

# Test Supabase routes
echo -e "\nSupabase Routes:"
test_route "/auth/v1/health" "Auth service"
test_route "/rest/v1/" "PostgREST API"
test_route "/realtime/v1/" "Realtime service"
test_route "/storage/v1/health" "Storage service"

# Test Auriel AI routes
echo -e "\nAuriel AI Routes:"
test_route "/api/status" "Main API status"
test_route "/api/videos" "Videos endpoint"
test_route "/api/clips" "Clips endpoint"
test_route "/api/export" "Export endpoint"

# Test Directus routes
echo -e "\nDirectus Routes:"
test_route "/directus" "Directus admin"
test_route "/server/health" "Directus health"
test_route "/admin" "Admin panel"

# Test AI services
echo -e "\nAI Services Routes:"
test_route "/ai/" "AI orchestration"
test_route "/ai/health" "AI health check"

# Test other services
echo -e "\nOther Services:"
test_route "/ws/" "WebSocket server"
test_route "/mcp/" "MCP server"

echo -e "\nDone!"