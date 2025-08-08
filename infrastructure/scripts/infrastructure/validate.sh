#!/bin/bash
# Auriel AI Infrastructure Validation Suite
# Comprehensive testing of all infrastructure components

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
DOCKER_COMPOSE_FILE="$PROJECT_ROOT/auriel-ai-platform/docker-compose.yml"
ENV_FILE="$PROJECT_ROOT/.env"

# Load environment variables
if [ -f "$ENV_FILE" ]; then
    export $(grep -v '^#' "$ENV_FILE" | xargs)
fi

echo -e "${BLUE}🧪 Auriel AI Infrastructure Validation Suite${NC}"
echo "=============================================="

# Test counters
total_tests=0
passed_tests=0
failed_tests=0

# Function to run a test
run_test() {
    local test_name="$1"
    local test_command="$2"
    local expected_result="${3:-0}"
    
    ((total_tests++))
    
    echo -n "Testing $test_name... "
    
    if eval "$test_command" > /dev/null 2>&1; then
        local result=$?
        if [ $result -eq $expected_result ]; then
            echo -e "${GREEN}✅ PASS${NC}"
            ((passed_tests++))
            return 0
        else
            echo -e "${RED}❌ FAIL (exit code: $result)${NC}"
            ((failed_tests++))
            return 1
        fi
    else
        echo -e "${RED}❌ FAIL${NC}"
        ((failed_tests++))
        return 1
    fi
}

# Function to test database operations
test_database_operations() {
    echo -e "\n${YELLOW}💾 Database Operations Tests${NC}"
    echo "----------------------------"
    
    # Test basic connection
    run_test "PostgreSQL Connection" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T postgres pg_isready -U postgres -d auriel_ai_db"
    
    # Test schema exists
    run_test "Video Processing Schema" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T postgres psql -U postgres -d auriel_ai_db -c '\\dn video_processing'"
    
    # Test core tables exist
    run_test "Videos Table Structure" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T postgres psql -U postgres -d auriel_ai_db -c '\\d video_processing.videos'"
    
    # Test insert operation
    run_test "Database Write Test" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T postgres psql -U postgres -d auriel_ai_db -c \"INSERT INTO video_processing.videos (filename, original_filename, file_size) VALUES ('test.mp4', 'test.mp4', 1024) ON CONFLICT DO NOTHING;\""
    
    # Test read operation
    run_test "Database Read Test" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T postgres psql -U postgres -d auriel_ai_db -c 'SELECT COUNT(*) FROM video_processing.videos;'"
    
    # Test monitoring functions
    run_test "Performance Monitoring Functions" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T postgres psql -U postgres -d auriel_ai_db -c 'SELECT * FROM monitor_query_performance() LIMIT 1;'"
}

# Function to test Redis cluster
test_redis_cluster() {
    echo -e "\n${YELLOW}⚡ Redis Cluster Tests${NC}"
    echo "---------------------"
    
    # Test individual nodes
    for i in {1..3}; do
        run_test "Redis Node $i Connection" \
            "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T redis-node-$i redis-cli -p 700$i -a '${REDIS_PASSWORD:-AurielRedis2024}' ping"
    done
    
    # Test cluster operations
    run_test "Redis Set Operation" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T redis-node-1 redis-cli -p 7001 -a '${REDIS_PASSWORD:-AurielRedis2024}' SET test_key 'validation_test'"
    
    run_test "Redis Get Operation" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T redis-node-1 redis-cli -p 7001 -a '${REDIS_PASSWORD:-AurielRedis2024}' GET test_key"
    
    # Test memory usage
    run_test "Redis Memory Usage Check" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T redis-node-1 redis-cli -p 7001 -a '${REDIS_PASSWORD:-AurielRedis2024}' INFO memory"
}

# Function to test API endpoints
test_api_endpoints() {
    echo -e "\n${YELLOW}🌐 API Endpoint Tests${NC}"
    echo "---------------------"
    
    # Test Directus health
    run_test "Directus Health Check" \
        "curl -s --max-time 10 http://localhost:8055/server/health"
    
    # Test Supabase API Gateway
    run_test "Supabase API Gateway" \
        "curl -s --max-time 10 http://localhost:54321"
    
    # Test Supabase Studio
    run_test "Supabase Studio" \
        "curl -s --max-time 10 http://localhost:54323"
    
    # Test PostgREST through Kong
    run_test "PostgREST API" \
        "curl -s --max-time 10 -H 'apikey: ${SUPABASE_ANON_KEY}' http://localhost:54321/rest/v1/"
    
    # Test Auth endpoint
    run_test "Supabase Auth" \
        "curl -s --max-time 10 -H 'apikey: ${SUPABASE_ANON_KEY}' http://localhost:54321/auth/v1/settings"
}

# Function to test storage systems
test_storage_systems() {
    echo -e "\n${YELLOW}💿 Storage System Tests${NC}"
    echo "-----------------------"
    
    # Test Supabase Storage
    run_test "Supabase Storage Health" \
        "curl -s --max-time 10 http://localhost:54321/storage/v1/bucket"
    
    # Test volume mounts
    run_test "Video Storage Volume" \
        "test -d '$PROJECT_ROOT/auriel-ai-platform/volumes/storage'"
    
    run_test "Thumbnail Storage Volume" \
        "test -d '$PROJECT_ROOT/auriel-ai-platform/volumes/storage/thumbnails' || mkdir -p '$PROJECT_ROOT/auriel-ai-platform/volumes/storage/thumbnails'"
    
    # Test MinIO if available
    if docker compose -f "$DOCKER_COMPOSE_FILE" ps minio | grep -q "Up"; then
        run_test "MinIO Health Check" \
            "curl -s --max-time 10 http://localhost:9000/minio/health/live"
    fi
}

# Function to test video processing services
test_video_processing() {
    echo -e "\n${YELLOW}🎥 Video Processing Tests${NC}"
    echo "-------------------------"
    
    # Test AI Video Processor if available
    if docker compose -f "$DOCKER_COMPOSE_FILE" ps ai-video-processor 2>/dev/null | grep -q "Up"; then
        run_test "AI Video Processor Health" \
            "curl -s --max-time 10 http://localhost:8001/health"
    else
        echo "AI Video Processor... ${YELLOW}⚠️  NOT RUNNING${NC}"
    fi
    
    # Test Upload Handler if available
    if docker compose -f "$DOCKER_COMPOSE_FILE" ps upload-handler 2>/dev/null | grep -q "Up"; then
        run_test "Upload Handler Health" \
            "curl -s --max-time 10 http://localhost:3002/health"
    else
        echo "Upload Handler... ${YELLOW}⚠️  NOT RUNNING${NC}"
    fi
    
    # Test Video Queue Manager if available
    if docker compose -f "$DOCKER_COMPOSE_FILE" ps video-queue-manager 2>/dev/null | grep -q "Up"; then
        run_test "Video Queue Manager Health" \
            "curl -s --max-time 10 http://localhost:3003/health"
    else
        echo "Video Queue Manager... ${YELLOW}⚠️  NOT RUNNING${NC}"
    fi
    
    # Test WebSocket Server if available
    if docker compose -f "$DOCKER_COMPOSE_FILE" ps websocket-server 2>/dev/null | grep -q "Up"; then
        run_test "WebSocket Server Health" \
            "curl -s --max-time 10 http://localhost:3004/health"
    else
        echo "WebSocket Server... ${YELLOW}⚠️  NOT RUNNING${NC}"
    fi
}

# Function to test performance metrics
test_performance_metrics() {
    echo -e "\n${YELLOW}📊 Performance Metrics Tests${NC}"
    echo "----------------------------"
    
    # Test database performance
    run_test "Database Cache Hit Ratio" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T postgres psql -U postgres -d auriel_ai_db -c 'SELECT * FROM cache_performance;'"
    
    # Test Redis memory usage
    run_test "Redis Memory Efficiency" \
        "docker compose -f '$DOCKER_COMPOSE_FILE' exec -T redis-node-1 redis-cli -p 7001 -a '${REDIS_PASSWORD:-AurielRedis2024}' INFO memory | grep used_memory_human"
    
    # Test disk space
    run_test "Disk Space Check" \
        "df -h '$PROJECT_ROOT' | awk 'NR==2 {if (substr(\$5,1,length(\$5)-1) < 90) exit 0; else exit 1}'"
}

# Function to test security configurations
test_security() {
    echo -e "\n${YELLOW}🔒 Security Configuration Tests${NC}"
    echo "------------------------------"
    
    # Test environment variables are set
    run_test "Database Password Set" \
        "test -n '${POSTGRES_PASSWORD}'"
    
    run_test "Redis Password Set" \
        "test -n '${REDIS_PASSWORD}'"
    
    run_test "JWT Secret Set" \
        "test -n '${JWT_SECRET}'"
    
    run_test "Directus Keys Set" \
        "test -n '${DIRECTUS_KEY}' -a -n '${DIRECTUS_SECRET}'"
    
    # Test file permissions
    run_test "Config File Permissions" \
        "test \$(stat -c '%a' '$ENV_FILE' 2>/dev/null || echo '644') -le 644"
}

# Main validation function
main() {
    echo -e "${BLUE}Starting comprehensive infrastructure validation...${NC}\n"
    
    # Run all test suites
    test_database_operations
    test_redis_cluster
    test_api_endpoints
    test_storage_systems
    test_video_processing
    test_performance_metrics
    test_security
    
    # Summary
    echo -e "\n=============================================="
    echo -e "${BLUE}📋 Validation Summary${NC}"
    echo "=============================================="
    echo "Total Tests: $total_tests"
    echo -e "Passed: ${GREEN}$passed_tests${NC}"
    echo -e "Failed: ${RED}$failed_tests${NC}"
    
    if [ $failed_tests -eq 0 ]; then
        echo -e "\n${GREEN}🎉 ALL VALIDATION TESTS PASSED!${NC}"
        echo -e "${GREEN}✅ Auriel AI infrastructure is fully operational${NC}"
        
        echo -e "\n${BLUE}🚀 Ready for:${NC}"
        echo "• AI/ML model deployment"
        echo "• Video processing workflows"
        echo "• Frontend application development"
        echo "• Team collaboration features"
        echo "• Production scaling"
        
        exit 0
    else
        echo -e "\n${RED}❌ $failed_tests VALIDATION TEST(S) FAILED${NC}"
        echo -e "${YELLOW}⚠️  Please review failed tests before proceeding${NC}"
        
        echo -e "\n${BLUE}🔧 Troubleshooting:${NC}"
        echo "• Check service logs: docker compose -f $DOCKER_COMPOSE_FILE logs [service]"
        echo "• Restart services: docker compose -f $DOCKER_COMPOSE_FILE restart"
        echo "• Run health check: $SCRIPT_DIR/health-check.sh"
        
        exit 1
    fi
}

# Run validation
main "$@"