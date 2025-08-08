#!/bin/bash

# Auriel AI Edge Functions Deployment Script
# Deploys all Supabase Edge Functions for the AI processing pipeline

set -e

echo "🚀 Deploying Auriel AI Supabase Edge Functions..."
echo "=================================================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check if Supabase CLI is available
if ! command -v supabase &> /dev/null; then
    echo -e "${RED}❌ Supabase CLI not found. Please install it first:${NC}"
    echo "npm install -g supabase"
    echo "or"
    echo "brew install supabase/tap/supabase"
    exit 1
fi

# Check if we're in the correct directory
if [[ ! -d "supabase/functions" ]]; then
    echo -e "${RED}❌ Error: supabase/functions directory not found. Please run from the project root.${NC}"
    exit 1
fi

# Verify Supabase project is linked
echo -e "${YELLOW}🔍 Checking Supabase project status...${NC}"
if ! supabase status &> /dev/null; then
    echo -e "${YELLOW}⚠️  Supabase project not started locally. Starting...${NC}"
    supabase start || {
        echo -e "${RED}❌ Failed to start Supabase locally${NC}"
        exit 1
    }
fi

# Edge Functions to deploy
EDGE_FUNCTIONS=(
    "process-video"
    "video-upload-handler" 
    "realtime-video-processing"
    "export-workflow-handler"
    "ai-bridge"
    "storage-manager"
    "webhook-handler"
    "predict-viral-score"
    "recognize-patterns"
    "moderate-content"
    "ml-inference"
    "batch-process"
    "scheduled-jobs"
    "ai-analytics"
    "adaptive-learning"
    "collaboration-manager"
    "platform-webhooks"
)

# Function to deploy an edge function
deploy_function() {
    local func_name=$1
    local func_path="supabase/functions/$func_name"
    
    if [[ ! -f "$func_path/index.ts" ]]; then
        echo -e "${YELLOW}⚠️  Function $func_name not found at $func_path/index.ts, skipping...${NC}"
        return 1
    fi
    
    echo -e "${BLUE}📦 Deploying function: $func_name${NC}"
    
    # Deploy the function
    if supabase functions deploy "$func_name" --project-ref "${SUPABASE_PROJECT_REF:-local}"; then
        echo -e "${GREEN}✅ Successfully deployed: $func_name${NC}"
        return 0
    else
        echo -e "${RED}❌ Failed to deploy: $func_name${NC}"
        return 1
    fi
}

# Function to test an edge function
test_function() {
    local func_name=$1
    local test_payload='{"action": "health_check", "timestamp": "'$(date -u +%Y-%m-%dT%H:%M:%SZ)'"}'
    
    echo -e "${BLUE}🧪 Testing function: $func_name${NC}"
    
    # Test with curl if available
    if command -v curl &> /dev/null; then
        local supabase_url="${SUPABASE_URL:-http://localhost:54321}"
        local response=$(curl -s -X POST \
            "$supabase_url/functions/v1/$func_name" \
            -H "Authorization: Bearer ${SUPABASE_ANON_KEY:-eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZS1kZW1vIiwicm9sZSI6ImFub24iLCJleHAiOjE5ODM4MTI5OTZ9.CRXP1A7WOeoJeXxjNni43kdQwgnWNReilDMblYTn_I0}" \
            -H "Content-Type: application/json" \
            -d "$test_payload" \
            --max-time 10 \
            2>/dev/null)
        
        if [[ $? -eq 0 && -n "$response" ]]; then
            echo -e "${GREEN}✅ Function $func_name is responding${NC}"
            return 0
        else
            echo -e "${YELLOW}⚠️  Function $func_name test failed or timed out${NC}"
            return 1
        fi
    else
        echo -e "${YELLOW}⚠️  curl not available, skipping test for $func_name${NC}"
        return 0
    fi
}

# Main deployment process
echo -e "${YELLOW}📋 Starting deployment of ${#EDGE_FUNCTIONS[@]} edge functions...${NC}"
echo ""

successful_deployments=0
failed_deployments=0
successful_tests=0

# Deploy each function
for func in "${EDGE_FUNCTIONS[@]}"; do
    echo "----------------------------------------"
    if deploy_function "$func"; then
        ((successful_deployments++))
        
        # Test the deployed function
        sleep 2  # Brief pause to allow function to initialize
        if test_function "$func"; then
            ((successful_tests++))
        fi
    else
        ((failed_deployments++))
    fi
    echo ""
done

echo "========================================================"
echo -e "${GREEN}🎉 Edge Functions Deployment Summary${NC}"
echo "========================================================"
echo -e "${GREEN}✅ Successful deployments: $successful_deployments${NC}"
echo -e "${RED}❌ Failed deployments: $failed_deployments${NC}"
echo -e "${BLUE}🧪 Functions responding to tests: $successful_tests${NC}"
echo ""

# Show function URLs if successful deployments
if [[ $successful_deployments -gt 0 ]]; then
    echo -e "${YELLOW}🔗 Function URLs:${NC}"
    local supabase_url="${SUPABASE_URL:-http://localhost:54321}"
    for func in "${EDGE_FUNCTIONS[@]}"; do
        if [[ -f "supabase/functions/$func/index.ts" ]]; then
            echo "   📄 $func: $supabase_url/functions/v1/$func"
        fi
    done
    echo ""
fi

# Configuration recommendations
echo -e "${YELLOW}⚙️  Configuration Recommendations:${NC}"
echo ""
echo "1. Environment Variables:"
echo "   Set these in your Supabase project settings:"
echo "   - AI_SERVICE_URL: URL of your AI processing service"
echo "   - AI_SERVICE_TOKEN: Authentication token for AI service"
echo "   - AI_BRIDGE_URL: URL for AI orchestration bridge"
echo ""
echo "2. Database Setup:"
echo "   Run the migration to setup required tables:"
echo "   supabase db push"
echo ""
echo "3. Storage Buckets:"
echo "   Create storage buckets: videos, clips, thumbnails, exports, temp"
echo ""
echo "4. Real-time Setup:"
echo "   Enable realtime for tables: video_processing_status, ai_systems_status, upload_tracking"
echo ""

# Create a summary file
cat > edge_functions_deployment_summary.json << EOF
{
  "deployment_date": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "total_functions": ${#EDGE_FUNCTIONS[@]},
  "successful_deployments": $successful_deployments,
  "failed_deployments": $failed_deployments,
  "functions_tested": $successful_tests,
  "deployed_functions": [
$(for func in "${EDGE_FUNCTIONS[@]}"; do
    if [[ -f "supabase/functions/$func/index.ts" ]]; then
        echo "    \"$func\","
    fi
done | sed '$ s/,$//')
  ],
  "function_urls": {
$(for func in "${EDGE_FUNCTIONS[@]}"; do
    if [[ -f "supabase/functions/$func/index.ts" ]]; then
        echo "    \"$func\": \"${SUPABASE_URL:-http://localhost:54321}/functions/v1/$func\","
    fi
done | sed '$ s/,$//')
  }
}
EOF

echo -e "${GREEN}📄 Deployment summary saved to: edge_functions_deployment_summary.json${NC}"

# Final status
if [[ $failed_deployments -eq 0 ]]; then
    echo -e "${GREEN}🎉 All edge functions deployed successfully!${NC}"
    exit 0
else
    echo -e "${YELLOW}⚠️  Some functions failed to deploy. Check the logs above.${NC}"
    exit 1
fi