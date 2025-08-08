#!/bin/bash
echo "Starting automated monitoring..."

while true; do
  echo "$(date): Running system status check..."
  ./system_status_check.sh > "status_$(date +%Y%m%d_%H%M%S).log"
  
  echo "$(date): Running performance check..."
  ./performance_check.sh > "performance_$(date +%Y%m%d_%H%M%S).log"
  
  echo "$(date): Monitoring cycle complete, waiting 5 minutes..."
  sleep 300  # Wait 5 minutes
done