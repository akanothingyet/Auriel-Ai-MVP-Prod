#!/bin/bash
# Auriel AI - Start Monitoring Stack
# Launches Prometheus, Grafana, and related monitoring services

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Starting Auriel AI Monitoring Stack...${NC}"

# Check if Docker is running
if ! docker info >/dev/null 2>&1; then
    echo -e "${RED}Docker is not running. Please start Docker first.${NC}"
    exit 1
fi

# Create network if it doesn't exist
echo -e "${YELLOW}Creating auriel-network if not exists...${NC}"
docker network create auriel-network 2>/dev/null || true

# Stop any existing monitoring containers
echo -e "${YELLOW}Stopping any existing monitoring containers...${NC}"
docker-compose -f docker-compose.monitoring.yml --env-file .env.monitoring down 2>/dev/null || true

# Start monitoring stack
echo -e "${GREEN}Starting monitoring services...${NC}"
docker-compose -f docker-compose.monitoring.yml --env-file .env.monitoring up -d

# Wait for services to be healthy
echo -e "${YELLOW}Waiting for services to be healthy...${NC}"
sleep 10

# Check service status
echo -e "${GREEN}Monitoring Stack Status:${NC}"
docker ps --filter "name=auriel-prometheus" \
         --filter "name=auriel-grafana" \
         --filter "name=auriel-alertmanager" \
         --filter "name=auriel-cadvisor" \
         --filter "name=auriel-node-exporter" \
         --filter "name=auriel-blackbox-exporter" \
         --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo -e "${GREEN}Monitoring Stack Started Successfully!${NC}"
echo -e "${GREEN}Access Points:${NC}"
echo -e "  - Grafana: http://localhost:3001 (admin/auriel-monitor-2025)"
echo -e "  - Prometheus: http://localhost:9090"
echo -e "  - AlertManager: http://localhost:9093"
echo -e "  - cAdvisor: http://localhost:8080"
echo -e "  - Node Exporter: http://localhost:9100/metrics"