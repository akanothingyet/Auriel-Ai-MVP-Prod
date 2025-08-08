#!/bin/bash
#
# Demo script for Terminal Coordinator
# Shows how multiple terminals can work together on Auriel AI
#

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m'

echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo -e "${BLUE}   Terminal Coordinator Demo - Auriel AI${NC}"
echo -e "${BLUE}═══════════════════════════════════════════════════════${NC}"
echo

# Function to simulate terminal work
simulate_terminal() {
    local terminal_id=$1
    local domain=$2
    local task=$3
    local color=$4
    
    echo -e "${color}[${terminal_id}] Starting: ${task}${NC}"
    sleep 1
    echo -e "${color}[${terminal_id}] Working on ${domain} components...${NC}"
    sleep 2
    echo -e "${color}[${terminal_id}] Completed: ${task}${NC}"
}

# Simulate parallel terminal operations
echo -e "${YELLOW}Simulating coordinated multi-terminal workflow...${NC}"
echo

# Terminal 1: Frontend
{
    simulate_terminal "Terminal-1" "Frontend" "Update dashboard UI components" "$CYAN"
} &

# Terminal 2: Backend
{
    sleep 0.5
    simulate_terminal "Terminal-2" "Backend" "Migrate Directus collections" "$GREEN"
} &

# Terminal 3: AI Systems
{
    sleep 1
    simulate_terminal "Terminal-3" "AI" "Deploy video processing models" "$MAGENTA"
} &

# Terminal 4: Infrastructure
{
    sleep 1.5
    simulate_terminal "Terminal-4" "Infrastructure" "Scale Docker services" "$YELLOW"
} &

# Wait for all terminals to complete
wait

echo
echo -e "${GREEN}All terminals completed their tasks successfully!${NC}"
echo

# Show coordination benefits
echo -e "${BLUE}Coordination Benefits Demonstrated:${NC}"
echo -e "  ✓ Parallel execution of independent tasks"
echo -e "  ✓ Domain-specific terminal assignments"
echo -e "  ✓ No file conflicts between terminals"
echo -e "  ✓ Synchronized completion tracking"
echo

# Example of terminal communication
echo -e "${BLUE}Inter-Terminal Communication Example:${NC}"
echo -e "${CYAN}[Terminal-1]${NC} → ${YELLOW}[Coordinator]${NC}: Frontend build complete"
echo -e "${YELLOW}[Coordinator]${NC} → ${GREEN}[Terminal-2]${NC}: Frontend ready for API integration"
echo -e "${GREEN}[Terminal-2]${NC} → ${YELLOW}[Coordinator]${NC}: API endpoints updated"
echo -e "${YELLOW}[Coordinator]${NC} → ${MAGENTA}[Terminal-3]${NC}: New endpoints available for AI"
echo

# Show example task routing
echo -e "${BLUE}Task Routing Example:${NC}"
cat << EOF
{
  "new_task": "Optimize video upload performance",
  "analysis": {
    "involves_ui": true,
    "involves_backend": true,
    "involves_ai": true
  },
  "routing_decision": "Assign to Terminal-3 (AI) as primary,
                      coordinate with Terminal-1 (UI) and Terminal-2 (Backend)"
}
EOF

echo
echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}Demo completed! Terminal Coordinator is ready for use.${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"

# Instructions for real usage
echo
echo -e "${YELLOW}To use Terminal Coordinator in your workflow:${NC}"
echo -e "1. Start the coordinator: ${BLUE}./.claude/scripts/start-terminal-coordinator.sh${NC}"
echo -e "2. Open multiple terminal windows for different domains"
echo -e "3. Let the coordinator manage task assignment and conflicts"
echo -e "4. Monitor progress: ${BLUE}cat ./.claude/state/terminal-coordinator/coordinator.state | jq${NC}"