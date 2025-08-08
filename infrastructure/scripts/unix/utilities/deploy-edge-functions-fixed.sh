#!/bin/bash

# Deploy Edge Functions with AI Server Configuration
# This script deploys all Edge Functions with proper environment variables

echo "🚀 Deploying Auriel AI Edge Functions..."
echo "================================================"

# Check if .env file exists
if [ ! -f "supabase/functions/.env" ]; then
    echo "❌ Error: supabase/functions/.env file not found!"
    echo "Please create it from .env.example and configure your values."
    exit 1
fi

# Load environment variables
export $(grep -v '^#' supabase/functions/.env | xargs)

# Verify AI server connectivity
echo "🔍 Verifying AI server connectivity..."
if curl -f -s http://localhost:8001/health > /dev/null 2>&1; then
    echo "✅ AI server is accessible on port 8001"
elif curl -f -s http://vcom-tunnel:8001/health > /dev/null 2>&1; then
    echo "✅ AI server is accessible via vcom-tunnel:8001"
else
    echo "⚠️  Warning: Cannot reach AI server. Edge Functions may not work properly."
    echo "   Make sure the Python AI server is running on port 8001"
fi

# Deploy critical Edge Functions first
echo ""
echo "📦 Deploying critical Edge Functions..."

critical_functions=(
    "ai-bridge"
    "process-video"
    "ai-health-check"
)

for func in "${critical_functions[@]}"; do
    echo "  → Deploying $func..."
    cd supabase/functions/$func
    
    # Deploy with environment variables
    supabase functions deploy $func \
        --no-verify-jwt \
        --project-ref ${SUPABASE_PROJECT_REF} \
        --access-token ${SUPABASE_ACCESS_TOKEN}
    
    if [ $? -eq 0 ]; then
        echo "  ✅ $func deployed successfully"
    else
        echo "  ❌ Failed to deploy $func"
    fi
    
    cd ../../..
done

# Deploy remaining Edge Functions
echo ""
echo "📦 Deploying remaining Edge Functions..."

other_functions=(
    "predict-viral-score"
    "moderate-content"
    "recognize-patterns"
    "ml-inference"
    "batch-process"
    "export-manager"
    "storage-manager"
    "analytics-collector"
    "realtime-notifications"
)

for func in "${other_functions[@]}"; do
    if [ -d "supabase/functions/$func" ]; then
        echo "  → Deploying $func..."
        cd supabase/functions/$func
        
        supabase functions deploy $func \
            --no-verify-jwt \
            --project-ref ${SUPABASE_PROJECT_REF} \
            --access-token ${SUPABASE_ACCESS_TOKEN}
        
        if [ $? -eq 0 ]; then
            echo "  ✅ $func deployed successfully"
        else
            echo "  ⚠️  Warning: Failed to deploy $func (non-critical)"
        fi
        
        cd ../../..
    fi
done

# Set environment secrets in Supabase
echo ""
echo "🔐 Setting environment secrets in Supabase..."

supabase secrets set \
    AI_SERVICE_URL=${AI_SERVICE_URL} \
    AI_ORCHESTRATOR_URL=${AI_ORCHESTRATOR_URL} \
    AI_BRIDGE_URL=${AI_BRIDGE_URL} \
    OPENAI_API_KEY=${OPENAI_API_KEY} \
    --project-ref ${SUPABASE_PROJECT_REF} \
    --access-token ${SUPABASE_ACCESS_TOKEN}

if [ $? -eq 0 ]; then
    echo "✅ Environment secrets set successfully"
else
    echo "❌ Failed to set environment secrets"
fi

# Test the deployment
echo ""
echo "🧪 Testing Edge Functions deployment..."

# Test AI health check
echo "  → Testing AI health check..."
response=$(curl -s -X POST \
    https://${SUPABASE_PROJECT_REF}.supabase.co/functions/v1/ai-health-check \
    -H "Authorization: Bearer ${SUPABASE_ANON_KEY}" \
    -H "Content-Type: application/json")

if [[ $response == *"\"status\":\"healthy\""* ]]; then
    echo "  ✅ AI health check passed"
else
    echo "  ❌ AI health check failed"
    echo "     Response: $response"
fi

echo ""
echo "================================================"
echo "✅ Edge Functions deployment completed!"
echo ""
echo "📊 Deployment Summary:"
echo "  - Critical functions deployed: ${#critical_functions[@]}"
echo "  - Other functions deployed: ${#other_functions[@]}"
echo "  - AI server URL: ${AI_SERVICE_URL}"
echo ""
echo "🔧 Next steps:"
echo "  1. Verify all functions are working: supabase functions list"
echo "  2. Check function logs: supabase functions logs <function-name>"
echo "  3. Test video processing: Use the web UI to upload a video"
echo ""