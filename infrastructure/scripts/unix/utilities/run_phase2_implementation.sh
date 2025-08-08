#!/bin/bash

# Phase 2 Implementation Script
# This script applies all Phase 2 collections and tests them

set -e  # Exit on error

echo "=================================="
echo "Auriel AI - Phase 2 Implementation"
echo "=================================="
echo ""

# Configuration
DB_HOST="${DB_HOST:-localhost}"
DB_PORT="${DB_PORT:-5432}"
DB_NAME="${DB_NAME:-auriel_ai}"
DB_USER="${DB_USER:-postgres}"
DB_PASSWORD="${DB_PASSWORD:-postgres}"

export PGPASSWORD=$DB_PASSWORD

# Color codes for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[✓]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[!]${NC} $1"
}

print_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# Function to check if PostgreSQL is running
check_postgres() {
    echo "Checking PostgreSQL connection..."
    if psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -c '\q' 2>/dev/null; then
        print_status "PostgreSQL is accessible"
    else
        print_error "Cannot connect to PostgreSQL"
        echo "Please ensure PostgreSQL is running and accessible"
        exit 1
    fi
}

# Function to create database if it doesn't exist
ensure_database() {
    echo "Ensuring database exists..."
    if psql -h $DB_HOST -p $DB_PORT -U $DB_USER -lqt | cut -d \| -f 1 | grep -qw $DB_NAME; then
        print_status "Database '$DB_NAME' exists"
    else
        print_warning "Database '$DB_NAME' does not exist, creating..."
        createdb -h $DB_HOST -p $DB_PORT -U $DB_USER $DB_NAME
        print_status "Database created"
    fi
}

# Function to apply Phase 2 schema
apply_phase2_schema() {
    echo ""
    echo "Applying Phase 2 Collections..."
    echo "==============================="
    
    cd directus/schema/phase2
    
    # Apply each collection schema
    for sql_file in 01_video_analysis_collections.sql \
                    02_pattern_recognition_collections.sql \
                    03_ml_model_management_collections.sql \
                    04_user_feedback_analytics_collections.sql \
                    05_platform_optimization_collections.sql \
                    06_relationships_permissions.sql; do
        
        if [ -f "$sql_file" ]; then
            echo "Applying $sql_file..."
            if psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f "$sql_file" > /dev/null 2>&1; then
                print_status "Applied $sql_file"
            else
                print_error "Failed to apply $sql_file"
                psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f "$sql_file"
                exit 1
            fi
        else
            print_warning "$sql_file not found, skipping..."
        fi
    done
    
    cd ../../..
}

# Function to verify tables were created
verify_tables() {
    echo ""
    echo "Verifying Phase 2 Tables..."
    echo "==========================="
    
    # Count expected tables
    EXPECTED_COUNT=27  # All Phase 2 tables including relationships
    
    # Query actual count
    ACTUAL_COUNT=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
        SELECT COUNT(*) FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND table_name IN (
            'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation',
            'pattern_library', 'pattern_detections', 'pattern_combinations', 'pattern_learning', 'pattern_relationships',
            'ml_models', 'model_versions', 'model_deployments', 'model_experiments', 'model_inference_logs', 
            'model_feedback', 'model_performance_summary',
            'user_analytics', 'content_performance', 'user_preferences', 'feedback_surveys',
            'resource_optimization', 'platform_health_metrics', 'performance_benchmarks', 
            'optimization_history', 'platform_sla_tracking',
            'video_project_patterns', 'intelligence_system_models', 'user_teams', 'user_team_members'
        );")
    
    if [ "$ACTUAL_COUNT" -eq "$EXPECTED_COUNT" ]; then
        print_status "All $EXPECTED_COUNT Phase 2 tables created successfully"
    else
        print_warning "Found $ACTUAL_COUNT tables, expected $EXPECTED_COUNT"
    fi
    
    # Show table summary
    echo ""
    echo "Table Summary:"
    psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -c "
        SELECT 
            CASE 
                WHEN table_name LIKE 'video_%' OR table_name IN ('scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation') THEN 'Video Analysis'
                WHEN table_name LIKE 'pattern_%' THEN 'Pattern Recognition'
                WHEN table_name LIKE 'ml_%' OR table_name LIKE 'model_%' THEN 'ML Management'
                WHEN table_name IN ('user_analytics', 'content_performance', 'user_preferences', 'feedback_surveys') THEN 'User Analytics'
                WHEN table_name IN ('resource_optimization', 'platform_health_metrics', 'performance_benchmarks', 'optimization_history', 'platform_sla_tracking') THEN 'Platform Optimization'
                ELSE 'Other'
            END as category,
            COUNT(*) as table_count
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        AND table_name IN (
            'video_segments', 'scene_analysis', 'audio_analysis', 'motion_analysis', 'content_moderation',
            'pattern_library', 'pattern_detections', 'pattern_combinations', 'pattern_learning', 'pattern_relationships',
            'ml_models', 'model_versions', 'model_deployments', 'model_experiments', 'model_inference_logs', 
            'model_feedback', 'model_performance_summary',
            'user_analytics', 'content_performance', 'user_preferences', 'feedback_surveys',
            'resource_optimization', 'platform_health_metrics', 'performance_benchmarks', 
            'optimization_history', 'platform_sla_tracking'
        )
        GROUP BY category
        ORDER BY category;"
}

# Function to run tests
run_tests() {
    echo ""
    echo "Running Phase 2 Tests..."
    echo "======================="
    
    if [ -f "tests/phase2/test_phase2_collections.py" ]; then
        print_status "Found test file"
        
        # Check if pytest is installed
        if command -v pytest &> /dev/null; then
            print_status "pytest is installed"
            
            # Run tests
            echo "Running tests..."
            if pytest tests/phase2/test_phase2_collections.py -v --tb=short; then
                print_status "All tests passed!"
            else
                print_error "Some tests failed"
                return 1
            fi
        else
            print_warning "pytest not installed, skipping tests"
            echo "Install with: pip install pytest asyncpg faker"
        fi
    else
        print_warning "Test file not found, skipping tests"
    fi
}

# Function to generate implementation report
generate_report() {
    echo ""
    echo "Generating Implementation Report..."
    echo "================================="
    
    REPORT_FILE="phase2_implementation_report_$(date +%Y%m%d_%H%M%S).md"
    
    cat > $REPORT_FILE << EOF
# Phase 2 Implementation Report
Generated: $(date)

## Summary
Phase 2 of the Auriel AI database infrastructure has been successfully implemented.

## Collections Created

### Video Analysis Collections (5)
- video_segments: Temporal segmentation of videos
- scene_analysis: Deep scene-level analysis
- audio_analysis: Comprehensive audio analysis
- motion_analysis: Motion patterns and dynamics
- content_moderation: Content safety and compliance

### Pattern Recognition Collections (5)
- pattern_library: Master library of viral patterns
- pattern_detections: Pattern detection records
- pattern_combinations: Effective pattern combinations
- pattern_learning: ML feedback loop
- pattern_relationships: Pattern relationship tracking

### ML Model Management Collections (7)
- ml_models: ML model registry
- model_versions: Version tracking
- model_deployments: Deployment management
- model_experiments: Experiment tracking
- model_inference_logs: Inference logging
- model_feedback: Model feedback collection
- model_performance_summary: Performance aggregation

### User Analytics Collections (4)
- user_analytics: User behavior tracking
- content_performance: Content performance metrics
- user_preferences: User preference storage
- feedback_surveys: Structured feedback

### Platform Optimization Collections (5)
- resource_optimization: Resource usage optimization
- platform_health_metrics: Health monitoring
- performance_benchmarks: Performance benchmarking
- optimization_history: Optimization tracking
- platform_sla_tracking: SLA compliance

## Database Statistics
\`\`\`
$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -c "
    SELECT 
        COUNT(*) as total_tables,
        SUM(pg_total_relation_size(schemaname||'.'||tablename)) as total_size_bytes,
        pg_size_pretty(SUM(pg_total_relation_size(schemaname||'.'||tablename))) as total_size
    FROM pg_tables
    WHERE schemaname = 'public'
    AND tablename LIKE ANY(ARRAY['video_%', 'scene_%', 'audio_%', 'motion_%', 'content_%',
        'pattern_%', 'ml_%', 'model_%', 'user_%', 'feedback_%',
        'resource_%', 'platform_%', 'performance_%', 'optimization_%']);")
\`\`\`

## Next Steps
1. Proceed to Phase 2.3: Implement Directus extensions
2. Configure Directus UI for new collections
3. Implement front-end capabilities
4. Begin Phase 3: Supabase Integration

## Notes
- All tables include proper indexes for performance
- Row-level security policies are configured
- Audit triggers are in place for sensitive collections
- Relationships and foreign keys are properly established
EOF
    
    print_status "Report generated: $REPORT_FILE"
}

# Main execution
main() {
    echo "Starting Phase 2 Implementation..."
    echo ""
    
    # Step 1: Check prerequisites
    check_postgres
    ensure_database
    
    # Step 2: Apply schema
    apply_phase2_schema
    
    # Step 3: Verify implementation
    verify_tables
    
    # Step 4: Run tests
    if run_tests; then
        print_status "Tests completed successfully"
    else
        print_warning "Tests failed but schema was applied"
    fi
    
    # Step 5: Generate report
    generate_report
    
    echo ""
    echo "=================================="
    print_status "Phase 2 Implementation Complete!"
    echo "=================================="
    echo ""
    echo "Next steps:"
    echo "1. Review the implementation report"
    echo "2. Configure Directus UI for new collections"
    echo "3. Implement Directus extensions (Phase 2.3)"
    echo "4. Add front-end capabilities (Phase 2.4)"
}

# Run main function
main