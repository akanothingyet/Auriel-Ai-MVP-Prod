#!/bin/bash

# Quick Infrastructure Status Check for Terminal 1
# DevOps monitoring for Auriel AI services

LOG_FILE="/tmp/auriel-ai-status-infra.log"

# Function to log with timestamp  
log_message() {
    local level=$1
    local message=$2
    echo "2025-07-28 $(date +%H:%M:%S) - [$level] $message" >> "$LOG_FILE"
}

echo "======================================"
echo "AURIEL AI INFRASTRUCTURE STATUS CHECK"
echo "Terminal 1 - DevOps Engineer"
echo "======================================"

echo ""
echo "🏗️  CORE SERVICES STATUS:"
echo "------------------------"

# Check core Auriel services
services=("auriel-postgres" "auriel-redis" "auriel-directus" "auriel-prometheus" "auriel-grafana")

healthy_count=0
total_services=${#services[@]}

for service in "${services[@]}"; do
    status=$(docker ps --filter "name=$service" --format "{{.Status}}")
    if [[ $status == *"healthy"* ]]; then
        echo "✅ $service: HEALTHY"
        ((healthy_count++))
        log_message "INFO" "$service is healthy"
    elif [[ $status == *"unhealthy"* ]]; then
        echo "❌ $service: UNHEALTHY"
        log_message "ERROR" "$service is unhealthy"
    elif [[ $status == *"Up"* ]]; then
        echo "⚠️  $service: UP (no health check)"
        ((healthy_count++))
        log_message "WARN" "$service is up but no health status"
    else
        echo "💀 $service: NOT RUNNING"
        log_message "CRITICAL" "$service is not running"
    fi
done

echo ""
echo "🤖 AI PROCESSING SERVICES:"
echo "-------------------------"

ai_services=("practical_goldberg" "epic_hamilton" "serene_curran")
ai_healthy_count=0

for service in "${ai_services[@]}"; do
    status=$(docker ps --filter "name=$service" --format "{{.Status}}")
    if [[ $status == *"healthy"* ]]; then
        echo "✅ $service: HEALTHY"
        ((ai_healthy_count++))
        log_message "INFO" "$service is healthy"
    elif [[ $status == *"unhealthy"* ]]; then
        echo "❌ $service: UNHEALTHY"
        log_message "ERROR" "$service is unhealthy"  
    elif [[ $status == *"Up"* ]]; then
        echo "⚠️  $service: UP"
        ((ai_healthy_count++))
        log_message "INFO" "$service is running"
    else
        echo "💀 $service: NOT RUNNING"
        log_message "CRITICAL" "$service is not running"
    fi
done

echo ""
echo "📊 MONITORING STACK:"
echo "-------------------"

monitoring_services=("auriel-loki" "auriel-alertmanager" "auriel-cadvisor" "auriel-node-exporter")

for service in "${monitoring_services[@]}"; do
    status=$(docker ps --filter "name=$service" --format "{{.Status}}")
    if [[ $status == *"healthy"* ]]; then
        echo "✅ $service: HEALTHY"
        log_message "INFO" "$service is healthy"
    elif [[ $status == *"Up"* ]]; then
        echo "⚠️  $service: UP"
        log_message "INFO" "$service is running"
    elif [[ $status == *"Restarting"* ]]; then
        echo "🔄 $service: RESTARTING"
        log_message "WARN" "$service is restarting"
    else
        echo "💀 $service: NOT RUNNING"  
        log_message "ERROR" "$service is not running"
    fi
done

echo ""
echo "📋 SUMMARY:"
echo "----------"
echo "Core Services: $healthy_count/$total_services healthy"
echo "AI Services: $ai_healthy_count/${#ai_services[@]} operational"

total_health_score=$(( (healthy_count * 100) / total_services ))
echo "Infrastructure Health Score: $total_health_score%"

if [[ $total_health_score -ge 80 ]]; then
    echo "✅ INFRASTRUCTURE STATUS: GOOD"
    log_message "INFO" "Infrastructure health score: $total_health_score% - GOOD"
elif [[ $total_health_score -ge 60 ]]; then
    echo "⚠️  INFRASTRUCTURE STATUS: NEEDS ATTENTION"
    log_message "WARN" "Infrastructure health score: $total_health_score% - NEEDS ATTENTION"
else
    echo "❌ INFRASTRUCTURE STATUS: CRITICAL"
    log_message "CRITICAL" "Infrastructure health score: $total_health_score% - CRITICAL"
fi

echo ""
echo "📝 Log file: $LOG_FILE"
echo "🔄 Last check: $(date)"

# Store the status for other terminals
echo "$total_health_score" > /tmp/auriel-infra-health-score