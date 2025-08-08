#!/bin/bash

# PostgreSQL 4GB Optimization Validation Script
# ==============================================
# Comprehensive validation script to verify optimization success
# Run this after applying the 4GB optimization to validate improvements

set -e

# Configuration
DB_HOST=${POSTGRES_HOST:-localhost}
DB_PORT=${POSTGRES_PORT:-5432}
DB_NAME=${POSTGRES_DB:-auriel_ai_db}
DB_USER=${POSTGRES_USER:-postgres}
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
REPORT_FILE="optimization_validation_report_${TIMESTAMP}.txt"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Logging function
log() {
    echo -e "$1" | tee -a "$REPORT_FILE"
}

# Header
log "${BLUE}=== PostgreSQL 4GB Optimization Validation ===${NC}"
log "Validation started at: $(date)"
log "Database: $DB_NAME on $DB_HOST:$DB_PORT"
log ""

# =============================================================================
# PHASE 1: SYSTEM RESOURCE VALIDATION
# =============================================================================

log "${BLUE}PHASE 1: System Resource Validation${NC}"
log "======================================"

# Check available system memory
log "1. System Memory Analysis:"
total_mem=$(free -m | awk 'NR==2{print $2}')
available_mem=$(free -m | awk 'NR==2{print $7}')
log "   Total Memory: ${total_mem}MB"
log "   Available Memory: ${available_mem}MB"

if [ "$total_mem" -ge 4096 ]; then
    log "   ${GREEN}✓ Sufficient system memory for 4GB optimization${NC}"
else
    log "   ${RED}✗ Warning: System has less than 4GB RAM ($total_mem MB)${NC}"
fi

# Check disk space
log ""
log "2. Disk Space Analysis:"
disk_usage=$(df -h / | awk 'NR==2 {print $5}' | sed 's/%//')
disk_avail=$(df -h / | awk 'NR==2 {print $4}')
log "   Disk Usage: ${disk_usage}%"
log "   Available Space: ${disk_avail}"

if [ "$disk_usage" -lt 85 ]; then
    log "   ${GREEN}✓ Sufficient disk space${NC}"
else
    log "   ${YELLOW}⚠ Warning: Disk usage is high (${disk_usage}%)${NC}"
fi

log ""

# =============================================================================
# PHASE 2: POSTGRESQL CONFIGURATION VALIDATION
# =============================================================================

log "${BLUE}PHASE 2: PostgreSQL Configuration Validation${NC}"
log "=============================================="

# Function to check PostgreSQL setting
check_setting() {
    local setting_name=$1
    local expected_value=$2
    local unit=$3
    
    current_value=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "SELECT setting FROM pg_settings WHERE name = '$setting_name';" | xargs)
    
    if [ "$current_value" = "$expected_value" ]; then
        log "   ${GREEN}✓ $setting_name: $current_value$unit (target: $expected_value$unit)${NC}"
        return 0
    else
        log "   ${RED}✗ $setting_name: $current_value$unit (target: $expected_value$unit)${NC}"
        return 1
    fi
}

# Check core memory settings
log "1. Core Memory Settings:"
check_setting "shared_buffers" "131072" "kB"  # 1GB in 8kB pages
check_setting "work_mem" "131072" "kB"        # 128MB
check_setting "maintenance_work_mem" "524288" "kB"  # 512MB
check_setting "wal_buffers" "4096" "kB"       # 32MB

log ""
log "2. Connection Settings:"
check_setting "max_connections" "150" ""
check_setting "max_worker_processes" "12" ""

log ""
log "3. Performance Settings:"
current_stats_target=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "SELECT setting FROM pg_settings WHERE name = 'default_statistics_target';" | xargs)
if [ "$current_stats_target" -ge 100 ]; then
    log "   ${GREEN}✓ default_statistics_target: $current_stats_target (adequate)${NC}"
else
    log "   ${YELLOW}⚠ default_statistics_target: $current_stats_target (consider increasing)${NC}"
fi

log ""

# =============================================================================
# PHASE 3: PERFORMANCE METRICS VALIDATION
# =============================================================================

log "${BLUE}PHASE 3: Performance Metrics Validation${NC}"
log "========================================"

# Cache hit ratio
log "1. Cache Hit Ratio Analysis:"
cache_hit_ratio=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT ROUND(100.0 * sum(blks_hit) / (sum(blks_hit) + sum(blks_read)), 2) 
    FROM pg_stat_database 
    WHERE datname = '$DB_NAME';" | xargs)

log "   Cache Hit Ratio: ${cache_hit_ratio}%"
if (( $(echo "$cache_hit_ratio >= 95" | bc -l) )); then
    log "   ${GREEN}✓ Excellent cache performance (target: >95%)${NC}"
elif (( $(echo "$cache_hit_ratio >= 90" | bc -l) )); then
    log "   ${YELLOW}⚠ Good cache performance (target: >95%)${NC}"
else
    log "   ${RED}✗ Poor cache performance (target: >95%)${NC}"
fi

# Query performance analysis
log ""
log "2. Query Performance Analysis:"
# Check if pg_stat_statements is available
pg_stat_available=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT COUNT(*) FROM pg_extension WHERE extname = 'pg_stat_statements';" | xargs)

if [ "$pg_stat_available" -gt 0 ]; then
    slow_queries=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
        SELECT COUNT(*) FROM pg_stat_statements WHERE mean_time > 1000;" | xargs)
    
    avg_query_time=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
        SELECT ROUND(AVG(mean_time)::numeric, 2) FROM pg_stat_statements;" | xargs)
    
    log "   Slow queries (>1s): $slow_queries"
    log "   Average query time: ${avg_query_time}ms"
    
    if [ "$slow_queries" -lt 10 ]; then
        log "   ${GREEN}✓ Good query performance (few slow queries)${NC}"
    else
        log "   ${YELLOW}⚠ Consider optimizing slow queries${NC}"
    fi
else
    log "   ${YELLOW}⚠ pg_stat_statements not available - install for detailed analysis${NC}"
fi

# Connection utilization
log ""
log "3. Connection Utilization:"
current_connections=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT COUNT(*) FROM pg_stat_activity WHERE datname = '$DB_NAME';" | xargs)

max_connections=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT setting FROM pg_settings WHERE name = 'max_connections';" | xargs)

connection_percent=$(echo "scale=1; $current_connections * 100 / $max_connections" | bc)

log "   Current connections: $current_connections / $max_connections (${connection_percent}%)"
if (( $(echo "$connection_percent < 80" | bc -l) )); then
    log "   ${GREEN}✓ Healthy connection usage${NC}"
else
    log "   ${YELLOW}⚠ High connection usage - consider connection pooling${NC}"
fi

log ""

# =============================================================================
# PHASE 4: AI WORKLOAD VALIDATION
# =============================================================================

log "${BLUE}PHASE 4: AI Workload Validation${NC}"
log "================================"

# Check for AI-related tables
log "1. AI System Tables Analysis:"

# Check if AI analysis results table exists
ai_table_exists=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT COUNT(*) FROM information_schema.tables 
    WHERE table_name = 'ai_analysis_results' AND table_schema = 'public';" | xargs)

if [ "$ai_table_exists" -gt 0 ]; then
    ai_records=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
        SELECT COUNT(*) FROM ai_analysis_results;" | xargs)
    
    ai_recent=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
        SELECT COUNT(*) FROM ai_analysis_results 
        WHERE created_at >= NOW() - INTERVAL '1 hour';" | xargs)
    
    table_size=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
        SELECT pg_size_pretty(pg_total_relation_size('ai_analysis_results'));" | xargs)
    
    log "   AI Analysis Results:"
    log "     Total records: $ai_records"
    log "     Recent records (1h): $ai_recent"
    log "     Table size: $table_size"
    
    if [ "$ai_recent" -gt 0 ]; then
        log "   ${GREEN}✓ Active AI processing detected${NC}"
    else
        log "   ${YELLOW}⚠ No recent AI activity${NC}"
    fi
else
    log "   ${YELLOW}⚠ AI analysis results table not found${NC}"
fi

# Check video processing tables
video_table_exists=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT COUNT(*) FROM information_schema.tables 
    WHERE table_name = 'video_clips' AND table_schema = 'public';" | xargs)

if [ "$video_table_exists" -gt 0 ]; then
    video_records=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
        SELECT COUNT(*) FROM video_clips;" | xargs)
    
    processing_videos=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
        SELECT COUNT(*) FROM video_clips 
        WHERE processing_status IN ('processing', 'pending');" | xargs)
    
    log ""
    log "   Video Processing:"
    log "     Total videos: $video_records"
    log "     Currently processing: $processing_videos"
    
    if [ "$video_records" -gt 0 ]; then
        log "   ${GREEN}✓ Video processing system active${NC}"
    else
        log "   ${YELLOW}⚠ No video records found${NC}"
    fi
else
    log "   ${YELLOW}⚠ Video clips table not found${NC}"
fi

log ""

# =============================================================================
# PHASE 5: INDEX AND QUERY OPTIMIZATION VALIDATION
# =============================================================================

log "${BLUE}PHASE 5: Index and Query Optimization Validation${NC}"
log "================================================="

# Index usage analysis
log "1. Index Usage Analysis:"
unused_indexes=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT COUNT(*) FROM pg_stat_user_indexes 
    WHERE idx_scan = 0 AND schemaname = 'public';" | xargs)

total_indexes=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT COUNT(*) FROM pg_stat_user_indexes 
    WHERE schemaname = 'public';" | xargs)

if [ "$total_indexes" -gt 0 ]; then
    unused_percent=$(echo "scale=1; $unused_indexes * 100 / $total_indexes" | bc)
    log "   Total indexes: $total_indexes"
    log "   Unused indexes: $unused_indexes (${unused_percent}%)"
    
    if [ "$unused_indexes" -eq 0 ]; then
        log "   ${GREEN}✓ All indexes are being used${NC}"
    elif (( $(echo "$unused_percent < 20" | bc -l) )); then
        log "   ${GREEN}✓ Most indexes are active${NC}"
    else
        log "   ${YELLOW}⚠ Consider reviewing unused indexes${NC}"
    fi
else
    log "   ${YELLOW}⚠ No user indexes found${NC}"
fi

log ""

# =============================================================================
# PHASE 6: BACKGROUND PROCESS VALIDATION
# =============================================================================

log "${BLUE}PHASE 6: Background Process Validation${NC}"
log "======================================"

# Autovacuum analysis
log "1. Autovacuum Configuration:"
autovacuum_workers=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT setting FROM pg_settings WHERE name = 'autovacuum_max_workers';" | xargs)

autovacuum_naptime=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT setting FROM pg_settings WHERE name = 'autovacuum_naptime';" | xargs)

log "   Max autovacuum workers: $autovacuum_workers"
log "   Autovacuum naptime: ${autovacuum_naptime}s"

if [ "$autovacuum_workers" -ge 3 ]; then
    log "   ${GREEN}✓ Adequate autovacuum workers${NC}"
else
    log "   ${YELLOW}⚠ Consider increasing autovacuum workers${NC}"
fi

# Background writer analysis
log ""
log "2. Background Writer Performance:"
bgwriter_stats=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT 
        checkpoints_timed, 
        checkpoints_req,
        ROUND(100.0 * checkpoints_req / (checkpoints_timed + checkpoints_req), 1)
    FROM pg_stat_bgwriter;" | tr '|' ' ')

read checkpoints_timed checkpoints_req forced_checkpoint_percent <<< "$bgwriter_stats"

log "   Scheduled checkpoints: $checkpoints_timed"
log "   Forced checkpoints: $checkpoints_req (${forced_checkpoint_percent}%)"

if (( $(echo "$forced_checkpoint_percent < 10" | bc -l) )); then
    log "   ${GREEN}✓ Good checkpoint performance${NC}"
else
    log "   ${YELLOW}⚠ Consider increasing checkpoint_segments or checkpoint_timeout${NC}"
fi

log ""

# =============================================================================
# PHASE 7: OVERALL OPTIMIZATION SUCCESS VALIDATION
# =============================================================================

log "${BLUE}PHASE 7: Overall Optimization Success Validation${NC}"
log "================================================="

# Calculate optimization score
score=0
max_score=10

# Memory configuration (2 points)
shared_buffers_mb=$(psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -t -c "
    SELECT ROUND(setting::numeric * 8 / 1024) FROM pg_settings WHERE name = 'shared_buffers';" | xargs)

if [ "$shared_buffers_mb" -ge 1000 ]; then
    score=$((score + 2))
    log "   ${GREEN}✓ Memory optimization applied correctly (+2 points)${NC}"
else
    log "   ${RED}✗ Memory optimization not fully applied (0 points)${NC}"
fi

# Cache performance (2 points)
if (( $(echo "$cache_hit_ratio >= 95" | bc -l) )); then
    score=$((score + 2))
    log "   ${GREEN}✓ Excellent cache hit ratio (+2 points)${NC}"
elif (( $(echo "$cache_hit_ratio >= 90" | bc -l) )); then
    score=$((score + 1))
    log "   ${YELLOW}⚠ Good cache hit ratio (+1 point)${NC}"
else
    log "   ${RED}✗ Poor cache hit ratio (0 points)${NC}"
fi

# Connection management (2 points)
if [ "$max_connections" -le 150 ] && (( $(echo "$connection_percent < 80" | bc -l) )); then
    score=$((score + 2))
    log "   ${GREEN}✓ Optimal connection management (+2 points)${NC}"
elif (( $(echo "$connection_percent < 90" | bc -l) )); then
    score=$((score + 1))
    log "   ${YELLOW}⚠ Acceptable connection usage (+1 point)${NC}"
else
    log "   ${RED}✗ High connection usage (0 points)${NC}"
fi

# Query performance (2 points)
if [ "$pg_stat_available" -gt 0 ] && [ "$slow_queries" -lt 5 ]; then
    score=$((score + 2))
    log "   ${GREEN}✓ Excellent query performance (+2 points)${NC}"
elif [ "$pg_stat_available" -gt 0 ] && [ "$slow_queries" -lt 15 ]; then
    score=$((score + 1))
    log "   ${YELLOW}⚠ Good query performance (+1 point)${NC}"
elif [ "$pg_stat_available" -eq 0 ]; then
    score=$((score + 1))
    log "   ${YELLOW}⚠ Cannot assess query performance - pg_stat_statements needed (+1 point)${NC}"
else
    log "   ${RED}✗ Poor query performance (0 points)${NC}"
fi

# Background processes (2 points)
if [ "$autovacuum_workers" -ge 4 ] && (( $(echo "$forced_checkpoint_percent < 10" | bc -l) )); then
    score=$((score + 2))
    log "   ${GREEN}✓ Optimal background process configuration (+2 points)${NC}"
elif [ "$autovacuum_workers" -ge 3 ] && (( $(echo "$forced_checkpoint_percent < 20" | bc -l) )); then
    score=$((score + 1))
    log "   ${YELLOW}⚠ Good background process configuration (+1 point)${NC}"
else
    log "   ${RED}✗ Suboptimal background process configuration (0 points)${NC}"
fi

# Calculate final score
final_score_percent=$(echo "scale=0; $score * 100 / $max_score" | bc)

log ""
log "${BLUE}OPTIMIZATION SCORE: $score/$max_score ($final_score_percent%)${NC}"

if [ "$final_score_percent" -ge 90 ]; then
    log "${GREEN}🎉 EXCELLENT: 4GB optimization highly successful!${NC}"
elif [ "$final_score_percent" -ge 75 ]; then
    log "${GREEN}✓ GOOD: 4GB optimization successful with minor issues${NC}"
elif [ "$final_score_percent" -ge 50 ]; then
    log "${YELLOW}⚠ FAIR: 4GB optimization partially successful - review issues${NC}"
else
    log "${RED}✗ POOR: 4GB optimization needs attention - review all issues${NC}"
fi

log ""

# =============================================================================
# PHASE 8: RECOMMENDATIONS AND NEXT STEPS
# =============================================================================

log "${BLUE}PHASE 8: Recommendations and Next Steps${NC}"
log "========================================"

log "1. Immediate Actions:"

# Generate recommendations based on findings
if (( $(echo "$cache_hit_ratio < 95" | bc -l) )); then
    log "   • Investigate low cache hit ratio - consider increasing shared_buffers"
fi

if [ "$slow_queries" -gt 10 ] && [ "$pg_stat_available" -gt 0 ]; then
    log "   • Optimize slow queries identified in pg_stat_statements"
fi

if (( $(echo "$connection_percent > 80" | bc -l) )); then
    log "   • Implement connection pooling (PgBouncer recommended)"
fi

if [ "$unused_indexes" -gt 5 ]; then
    log "   • Review and consider dropping unused indexes"
fi

if (( $(echo "$forced_checkpoint_percent > 20" | bc -l) )); then
    log "   • Adjust checkpoint_timeout or max_wal_size to reduce forced checkpoints"
fi

log ""
log "2. Monitoring Schedule:"
log "   • Daily: Run cache hit ratio and connection monitoring"
log "   • Weekly: Analyze slow queries and index usage"
log "   • Monthly: Review autovacuum performance and table statistics"

log ""
log "3. Performance Validation:"
log "   • Benchmark AI processing throughput before/after optimization"
log "   • Monitor video processing pipeline performance"
log "   • Track user interface response times"

log ""

# =============================================================================
# VALIDATION SUMMARY
# =============================================================================

log "${BLUE}=== VALIDATION SUMMARY ===${NC}"
log "Validation completed at: $(date)"
log "Overall optimization success: $final_score_percent%"
log ""
log "Key Metrics:"
log "  • Cache Hit Ratio: ${cache_hit_ratio}%"
log "  • Connection Usage: ${connection_percent}%"
log "  • Shared Buffers: ${shared_buffers_mb}MB"
log "  • Max Connections: $max_connections"
if [ "$pg_stat_available" -gt 0 ]; then
    log "  • Slow Queries: $slow_queries"
    log "  • Average Query Time: ${avg_query_time}ms"
fi
log ""

# Save summary to CSV for tracking
cat > "optimization_summary_${TIMESTAMP}.csv" << EOF
timestamp,cache_hit_ratio,connection_usage_percent,shared_buffers_mb,max_connections,slow_queries,avg_query_time_ms,optimization_score_percent
$(date -Iseconds),$cache_hit_ratio,$connection_percent,$shared_buffers_mb,$max_connections,$slow_queries,$avg_query_time,$final_score_percent
EOF

log "Detailed report saved to: $REPORT_FILE"
log "Summary metrics saved to: optimization_summary_${TIMESTAMP}.csv"
log ""
log "${GREEN}Validation complete!${NC}"

# Exit with appropriate code
if [ "$final_score_percent" -ge 75 ]; then
    exit 0
else
    exit 1
fi