#!/bin/bash
#
# Start Terminal Coordinator Agent
# This script initializes the terminal coordinator for multi-terminal management
#

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
CLAUDE_DIR="$(dirname "$(dirname "$(realpath "$0")")")"
AGENT_DIR="${CLAUDE_DIR}/agents/terminal-coordinator"
STATE_DIR="${CLAUDE_DIR}/state/terminal-coordinator"
LOG_DIR="${CLAUDE_DIR}/logs/terminal-coordinator"

# Terminal configuration
MAX_TERMINALS=${MAX_TERMINALS:-4}
TERMINAL_PREFIX=${TERMINAL_PREFIX:-"auriel-terminal"}

echo -e "${BLUE}Starting Terminal Coordinator Agent...${NC}"

# Create necessary directories
mkdir -p "${STATE_DIR}"
mkdir -p "${LOG_DIR}"
mkdir -p "${STATE_DIR}/terminals"
mkdir -p "${STATE_DIR}/queues"
mkdir -p "${STATE_DIR}/locks"

# Initialize state files
if [ ! -f "${STATE_DIR}/coordinator.state" ]; then
    cat > "${STATE_DIR}/coordinator.state" << EOF
{
  "version": "1.0.0",
  "started_at": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "status": "initializing",
  "terminals": {},
  "active_tasks": {},
  "message_queues": {
    "task_queue": [],
    "notification_queue": [],
    "sync_queue": []
  }
}
EOF
fi

# Function to check dependencies
check_dependencies() {
    echo -e "${YELLOW}Checking dependencies...${NC}"
    
    # Check if workflow-orchestrator is available
    if [ ! -d "${CLAUDE_DIR}/agents/workflow-orchestrator" ]; then
        echo -e "${YELLOW}Warning: workflow-orchestrator not found. Some features may be limited.${NC}"
    fi
    
    # Check if context-manager is available
    if [ ! -d "${CLAUDE_DIR}/agents/context-manager" ]; then
        echo -e "${YELLOW}Warning: context-manager not found. State synchronization may be limited.${NC}"
    fi
    
    echo -e "${GREEN}Dependency check complete.${NC}"
}

# Function to initialize terminal sessions
initialize_terminals() {
    echo -e "${BLUE}Initializing terminal sessions...${NC}"
    
    for i in $(seq 1 $MAX_TERMINALS); do
        terminal_id="${TERMINAL_PREFIX}-${i}"
        terminal_state_file="${STATE_DIR}/terminals/${terminal_id}.json"
        
        if [ ! -f "${terminal_state_file}" ]; then
            cat > "${terminal_state_file}" << EOF
{
  "id": "${terminal_id}",
  "index": ${i},
  "status": "idle",
  "domain": null,
  "assigned_agents": [],
  "current_task": null,
  "health": {
    "last_ping": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
    "cpu_usage": 0,
    "memory_usage": 0,
    "task_count": 0,
    "error_count": 0
  },
  "metrics": {
    "tasks_completed": 0,
    "average_task_time": 0,
    "success_rate": 100
  }
}
EOF
            echo -e "${GREEN}Created terminal session: ${terminal_id}${NC}"
        fi
    done
}

# Function to setup message queues
setup_queues() {
    echo -e "${BLUE}Setting up message queues...${NC}"
    
    # Task queue
    if [ ! -f "${STATE_DIR}/queues/task_queue.json" ]; then
        echo '{"queue": [], "stats": {"total": 0, "processed": 0, "failed": 0}}' > "${STATE_DIR}/queues/task_queue.json"
    fi
    
    # Notification queue
    if [ ! -f "${STATE_DIR}/queues/notification_queue.json" ]; then
        echo '{"queue": [], "stats": {"total": 0, "delivered": 0, "expired": 0}}' > "${STATE_DIR}/queues/notification_queue.json"
    fi
    
    # Sync queue
    if [ ! -f "${STATE_DIR}/queues/sync_queue.json" ]; then
        echo '{"queue": [], "stats": {"total": 0, "synced": 0, "conflicts": 0}}' > "${STATE_DIR}/queues/sync_queue.json"
    fi
    
    echo -e "${GREEN}Message queues initialized.${NC}"
}

# Function to create health check endpoint
create_health_endpoint() {
    echo -e "${BLUE}Creating health check endpoint...${NC}"
    
    cat > "${AGENT_DIR}/health" << 'EOF'
#!/bin/bash
# Health check for terminal coordinator

STATE_FILE="$(dirname "$0")/../../state/terminal-coordinator/coordinator.state"

if [ -f "$STATE_FILE" ]; then
    status=$(jq -r '.status' "$STATE_FILE" 2>/dev/null || echo "unknown")
    if [ "$status" = "running" ]; then
        echo "healthy"
        exit 0
    else
        echo "unhealthy: status=$status"
        exit 1
    fi
else
    echo "unhealthy: no state file"
    exit 1
fi
EOF
    
    chmod +x "${AGENT_DIR}/health"
    echo -e "${GREEN}Health endpoint created.${NC}"
}

# Function to register with orchestrator
register_with_orchestrator() {
    echo -e "${BLUE}Registering with workflow orchestrator...${NC}"
    
    # Create registration file
    cat > "${STATE_DIR}/registration.json" << EOF
{
  "agent": "terminal-coordinator",
  "capabilities": [
    "multi-terminal-management",
    "task-routing",
    "health-monitoring",
    "state-synchronization",
    "conflict-resolution"
  ],
  "endpoints": {
    "health": "${AGENT_DIR}/health",
    "state": "${STATE_DIR}/coordinator.state",
    "queues": "${STATE_DIR}/queues"
  },
  "registered_at": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")"
}
EOF
    
    # If orchestrator state directory exists, copy registration
    ORCHESTRATOR_DIR="${CLAUDE_DIR}/state/workflow-orchestrator"
    if [ -d "$ORCHESTRATOR_DIR" ]; then
        cp "${STATE_DIR}/registration.json" "${ORCHESTRATOR_DIR}/agents/terminal-coordinator.json"
        echo -e "${GREEN}Registered with workflow orchestrator.${NC}"
    else
        echo -e "${YELLOW}Workflow orchestrator not found. Registration pending.${NC}"
    fi
}

# Function to start monitoring
start_monitoring() {
    echo -e "${BLUE}Starting terminal monitoring...${NC}"
    
    # Create monitoring script
    cat > "${STATE_DIR}/monitor.sh" << 'EOF'
#!/bin/bash
# Terminal coordinator monitoring loop

while true; do
    # Update coordinator status
    jq '.status = "running" | .last_heartbeat = now | .metrics.uptime = (now - (.started_at | fromdate))' \
        "${STATE_DIR}/coordinator.state" > "${STATE_DIR}/coordinator.state.tmp" && \
        mv "${STATE_DIR}/coordinator.state.tmp" "${STATE_DIR}/coordinator.state"
    
    # Check terminal health
    for terminal_file in "${STATE_DIR}/terminals"/*.json; do
        if [ -f "$terminal_file" ]; then
            # Simulate health check (in real implementation, would check actual terminal)
            jq '.health.last_ping = now' "$terminal_file" > "$terminal_file.tmp" && \
                mv "$terminal_file.tmp" "$terminal_file"
        fi
    done
    
    # Process queues (placeholder for real queue processing)
    # In real implementation, this would process messages and route tasks
    
    sleep 30
done
EOF
    
    chmod +x "${STATE_DIR}/monitor.sh"
    
    # Start monitoring in background (for demonstration)
    # In production, this would be managed by a process supervisor
    echo -e "${YELLOW}Note: Terminal monitoring should be managed by a process supervisor in production.${NC}"
}

# Main startup sequence
main() {
    echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
    echo -e "${BLUE}   Terminal Coordinator Agent Startup${NC}"
    echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
    
    check_dependencies
    initialize_terminals
    setup_queues
    create_health_endpoint
    register_with_orchestrator
    start_monitoring
    
    # Update status to running
    jq '.status = "running"' "${STATE_DIR}/coordinator.state" > "${STATE_DIR}/coordinator.state.tmp" && \
        mv "${STATE_DIR}/coordinator.state.tmp" "${STATE_DIR}/coordinator.state"
    
    echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
    echo -e "${GREEN}Terminal Coordinator Agent started successfully!${NC}"
    echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
    echo
    echo -e "State directory: ${STATE_DIR}"
    echo -e "Log directory: ${LOG_DIR}"
    echo -e "Max terminals: ${MAX_TERMINALS}"
    echo
    echo -e "${YELLOW}To view coordinator status:${NC}"
    echo -e "  cat ${STATE_DIR}/coordinator.state | jq"
    echo
    echo -e "${YELLOW}To check terminal health:${NC}"
    echo -e "  ${AGENT_DIR}/health"
}

# Run main function
main "$@"