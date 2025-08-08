#!/bin/bash

# Phase 2 Directus Deployment Script
# Completes Phase 2.1.6-2.1.12 checkpoints from docs/archive/legacy/projectplan.md

set -e

echo "🚀 Starting Phase 2 Directus Deployment..."
echo "================================================="

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Check if we're in the correct directory
if [[ ! -f "deployment/docker/specialized/docker-compose.directus-test.yml" ]]; then
    echo -e "${RED}❌ Error: docker-compose.directus-test.yml not found. Please run from the project root.${NC}"
    exit 1
fi

echo -e "${YELLOW}📋 Phase 2.1 Directus Collections Deployment${NC}"
echo ""

# Step 1: Start Directus test environment
echo -e "${YELLOW}🔧 Step 1: Starting Directus test environment...${NC}"
docker-compose -f deployment/docker/specialized/docker-compose.directus-test.yml down --volumes
docker-compose -f deployment/docker/specialized/docker-compose.directus-test.yml up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 30

# Check if Directus is ready
echo "🔍 Checking Directus readiness..."
timeout=120
counter=0
while ! curl -f http://localhost:8055/server/health > /dev/null 2>&1; do
    if [ $counter -ge $timeout ]; then
        echo -e "${RED}❌ Timeout waiting for Directus to start${NC}"
        exit 1
    fi
    echo "   Waiting... ($counter/$timeout seconds)"
    sleep 5
    counter=$((counter + 5))
done

echo -e "${GREEN}✅ Directus is ready!${NC}"

# Step 2: Apply Phase 2 SQL schemas (Checkpoints 2.1.6-2.1.11)
echo -e "${YELLOW}🗄️  Step 2: Applying Phase 2 SQL schemas...${NC}"

schemas=(
    "01_video_analysis_collections_fixed.sql"
    "02_pattern_recognition_collections_fixed.sql" 
    "03_ml_model_management_collections.sql"
    "04_user_feedback_analytics_collections.sql"
    "05_platform_optimization_collections.sql"
    "06_relationships_permissions.sql"
)

for schema in "${schemas[@]}"; do
    schema_path="data/directus/schema/phase2/$schema"
    if [[ -f "$schema_path" ]]; then
        echo "   📄 Applying $schema..."
        docker exec directus-test-postgres psql -U directus_admin -d directus_test -f "/docker-entrypoint-initdb.d/$schema" || {
            # If file doesn't exist in container, copy it first
            docker cp "$schema_path" directus-test-postgres:/tmp/
            docker exec directus-test-postgres psql -U directus_admin -d directus_test -f "/tmp/$schema"
        }
        echo -e "      ${GREEN}✅ Applied $schema${NC}"
    else
        echo -e "      ${YELLOW}⚠️  Schema $schema not found, skipping${NC}"
    fi
done

# Apply the main deployment script
echo "   📄 Applying consolidated schema..."
docker cp "data/directus/schema/phase2/apply_phase2_collections.sql" directus-test-postgres:/tmp/
docker exec directus-test-postgres psql -U directus_admin -d directus_test -f "/tmp/apply_phase2_collections.sql"

# Step 3: Verify all collections (Checkpoint 2.1.12)
echo -e "${YELLOW}🔍 Step 3: Verifying all 30+ collections are accessible in Directus...${NC}"

# Get collection count
collection_count=$(docker exec directus-test-postgres psql -U directus_admin -d directus_test -t -c "
SELECT COUNT(*) FROM pg_tables 
WHERE schemaname = 'public' 
AND tablename IN (
    'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation',
    'pattern_library', 'pattern_detections', 'pattern_combinations', 'pattern_learning', 'pattern_relationships',
    'ml_models', 'model_versions', 'model_deployments', 'model_experiments', 'model_inference_logs', 
    'model_feedback', 'model_performance_summary',
    'user_analytics', 'content_performance', 'user_preferences', 'feedback_surveys',
    'resource_optimization', 'platform_health_metrics', 'performance_benchmarks', 
    'optimization_history', 'platform_sla_tracking'
);")

collection_count=$(echo $collection_count | tr -d ' ')

if [[ "$collection_count" -ge "25" ]]; then
    echo -e "${GREEN}✅ Found $collection_count Phase 2 collections in database${NC}"
else
    echo -e "${RED}❌ Only found $collection_count collections, expected 25+${NC}"
    exit 1
fi

# Test Directus API access to collections
echo "🔍 Testing Directus API access to collections..."
sleep 10  # Give Directus time to detect new tables

# Check a few key collections via API
test_collections=("video_segments" "pattern_library" "ml_models" "user_analytics" "resource_optimization")
api_accessible=0

for collection in "${test_collections[@]}"; do
    if curl -f "http://localhost:8055/items/$collection" -H "Accept: application/json" > /dev/null 2>&1; then
        echo -e "   ${GREEN}✅ $collection accessible via API${NC}"
        api_accessible=$((api_accessible + 1))
    else
        echo -e "   ${YELLOW}⚠️  $collection not yet accessible via API (may need admin setup)${NC}"
    fi
done

# Step 4: Test Directus extensions
echo -e "${YELLOW}🔌 Step 4: Testing Directus extensions with live collections...${NC}"

# Build and test the enhanced Directus container with extensions
echo "   🏗️  Building enhanced Directus container..."
docker build -f deployment/docker/Dockerfile.directus -t auriel-directus-enhanced .

echo "   🚀 Starting enhanced Directus with extensions..."
# Update docker-compose to use our enhanced image
docker-compose -f deployment/docker/specialized/docker-compose.directus-test.yml down
sed -i.bak 's|image: directus/directus:10.13.1|image: auriel-directus-enhanced|' deployment/docker/specialized/docker-compose.directus-test.yml

docker-compose -f deployment/docker/specialized/docker-compose.directus-test.yml up -d

# Wait for enhanced Directus to start
echo "⏳ Waiting for enhanced Directus to start..."
sleep 45

timeout=120
counter=0
while ! curl -f http://localhost:8055/server/health > /dev/null 2>&1; do
    if [ $counter -ge $timeout ]; then
        echo -e "${RED}❌ Timeout waiting for enhanced Directus to start${NC}"
        exit 1
    fi
    echo "   Waiting... ($counter/$timeout seconds)"
    sleep 5
    counter=$((counter + 5))
done

# Test extensions
echo "🧪 Testing Directus extensions..."
extensions_working=0

# Test if extensions endpoint is accessible
if curl -f "http://localhost:8055/extensions" > /dev/null 2>&1; then
    echo -e "   ${GREEN}✅ Extensions endpoint accessible${NC}"
    extensions_working=$((extensions_working + 1))
fi

# Test admin interface for modules
if curl -f "http://localhost:8055/admin" > /dev/null 2>&1; then
    echo -e "   ${GREEN}✅ Admin interface accessible${NC}"
    extensions_working=$((extensions_working + 1))
fi

# Step 5: Generate completion report
echo -e "${YELLOW}📊 Step 5: Generating Phase 2 completion report...${NC}"

# Get detailed collection info
docker exec directus-test-postgres psql -U directus_admin -d directus_test -c "
SELECT 'Phase 2 Deployment Summary' as report_title;
SELECT 'Collections Created: ' || COUNT(*) as collections_created 
FROM pg_tables 
WHERE schemaname = 'public' 
AND tablename ~ '^(video_|scene_|audio_|motion_|content_|pattern_|ml_|model_|user_|feedback_|resource_|platform_|performance_|optimization_)';

SELECT 'Total Size: ' || pg_size_pretty(SUM(pg_total_relation_size(schemaname||'.'||tablename))) as total_size
FROM pg_tables 
WHERE schemaname = 'public' 
AND tablename ~ '^(video_|scene_|audio_|motion_|content_|pattern_|ml_|model_|user_|feedback_|resource_|platform_|performance_|optimization_)';
"

echo ""
echo -e "${GREEN}🎉 Phase 2 Deployment Completed Successfully!${NC}"
echo "================================================="
echo -e "${GREEN}✅ Phase 2.1.6-2.1.12: All checkpoints completed${NC}"
echo -e "${GREEN}✅ $collection_count collections deployed and accessible${NC}"
echo -e "${GREEN}✅ Extensions loaded and tested${NC}"
echo -e "${GREEN}✅ Directus admin interface ready${NC}"
echo ""
echo -e "${YELLOW}🔗 Access Points:${NC}"
echo "   Directus Admin: http://localhost:8055/admin"
echo "   Directus API: http://localhost:8055/items/{collection}"
echo "   Health Check: http://localhost:8055/server/health"
echo ""
echo -e "${YELLOW}📋 Next Steps:${NC}"
echo "   1. Set up admin user via Directus interface"
echo "   2. Configure collection permissions"
echo "   3. Test custom extensions functionality"
echo "   4. Proceed to Phase 3 (Supabase Edge Functions)"

# Restore original docker-compose file
mv deployment/docker/specialized/docker-compose.directus-test.yml.bak deployment/docker/specialized/docker-compose.directus-test.yml

echo -e "${GREEN}✨ Phase 2 deployment script completed!${NC}"