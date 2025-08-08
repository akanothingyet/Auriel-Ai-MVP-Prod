#!/bin/bash
# Terminal 5 - Database Operations Launcher
# ==========================================
# 
# Launches Terminal 5 specialized for database operations monitoring
# with coordination protocols for the main orchestration terminal.
#
# Key components:
# - PostgreSQL memory optimization
# - Redis cluster monitoring  
# - Directus health monitoring
# - Database schema validation
# - Performance monitoring integration

set -e

# Terminal 5 Configuration
TERMINAL_ID="Terminal-5"
FOCUS_AREA="Database Operations"
STATUS_LOG="/tmp/auriel-ai-status-db.log"
COORDINATION_FILE="/tmp/auriel-ai-terminal-coordination.json"
PID_FILE="/tmp/terminal-5.pid"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Function to print colored output
print_header() {
    echo -e "${CYAN}========================================${NC}"
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}========================================${NC}"
}

print_status() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

# Function to check if Terminal 5 is already running
check_running() {
    if [ -f "$PID_FILE" ]; then
        local pid=$(cat "$PID_FILE")
        if ps -p "$pid" > /dev/null 2>&1; then
            return 0  # Running
        else
            rm -f "$PID_FILE"
            return 1  # Not running
        fi
    fi
    return 1  # Not running
}

# Function to stop Terminal 5
stop_terminal() {
    print_header "Stopping Terminal 5 - Database Operations"
    
    if [ -f "$PID_FILE" ]; then
        local pid=$(cat "$PID_FILE")
        if ps -p "$pid" > /dev/null 2>&1; then
            print_info "Stopping Terminal 5 (PID: $pid)..."
            kill "$pid"
            
            # Wait for graceful shutdown
            local count=0
            while ps -p "$pid" > /dev/null 2>&1 && [ $count -lt 10 ]; do
                sleep 1
                ((count++))
            done
            
            if ps -p "$pid" > /dev/null 2>&1; then
                print_warning "Force killing Terminal 5..."
                kill -9 "$pid" 2>/dev/null || true
            fi
            
            rm -f "$PID_FILE"
            print_status "Terminal 5 stopped"
        else
            print_warning "Terminal 5 PID file exists but process not running"
            rm -f "$PID_FILE"
        fi
    else
        print_warning "Terminal 5 not running (no PID file)"
    fi
}

# Function to initialize Terminal 5 environment
initialize_environment() {
    print_header "Initializing Terminal 5 Environment"
    
    # Create log directory if needed
    mkdir -p "$(dirname "$STATUS_LOG")"
    
    # Initialize status log
    echo "$(date '+%Y-%m-%d %H:%M:%S') - Terminal 5 initialization started" > "$STATUS_LOG"
    
    # Check Python environment
    if ! command -v python3 &> /dev/null; then
        print_error "Python3 not found. Please install Python 3.7+"
        exit 1
    fi
    
    print_status "Python3 available: $(python3 --version)"
    
    # Check required Python packages
    local required_packages=("psycopg2-binary" "redis" "requests" "psutil")
    local missing_packages=()
    
    for package in "${required_packages[@]}"; do
        if ! python3 -c "import ${package//-/_}" 2>/dev/null; then
            missing_packages+=("$package")
        fi
    done
    
    if [ ${#missing_packages[@]} -gt 0 ]; then
        print_warning "Missing Python packages: ${missing_packages[*]}"
        print_info "Install with: pip3 install ${missing_packages[*]}"
    else
        print_status "All required Python packages available"
    fi
    
    # Initialize coordination file
    local coord_data='{
  "terminal_5": {
    "status": "initializing",
    "focus": "Database Operations",
    "pid": null,
    "start_time": "'$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)'",
    "specialists": {
      "directus_specialist": {"status": "pending", "health": 0},
      "supabase_specialist": {"status": "pending", "health": 0},
      "database_architect": {"status": "pending", "health": 0},
      "performance_optimizer": {"status": "pending", "health": 0}
    }
  }
}'
    
    echo "$coord_data" > "$COORDINATION_FILE"
    print_status "Coordination file initialized"
}

# Function to run database optimizations
run_optimizations() {
    print_header "Running Database Optimizations"
    
    local script_dir="$(dirname "$0")"
    
    # PostgreSQL Memory Optimization
    print_info "Running PostgreSQL memory optimization..."
    if python3 "$script_dir/postgres-memory-optimizer.py"; then
        print_status "PostgreSQL optimization completed"
    else
        print_warning "PostgreSQL optimization had issues (check logs)"
    fi
    
    # Redis Cluster Check
    print_info "Checking Redis cluster status..."
    if python3 "$script_dir/redis-cluster-monitor.py"; then
        print_status "Redis cluster check completed"
    else
        print_warning "Redis cluster check had issues (check logs)"
    fi
    
    # Directus Health Check
    print_info "Checking Directus health..."
    if python3 "$script_dir/directus-health-monitor.py"; then
        print_status "Directus health check completed"
    else
        print_warning "Directus health check had issues (check logs)"
    fi
    
    # Database Schema Validation
    print_info "Validating database schema..."
    if python3 "$script_dir/database-schema-validator.py"; then
        print_status "Database schema validation completed"
    else
        print_warning "Database schema validation had issues (check logs)"
    fi
}

# Function to start Terminal 5 monitoring
start_monitoring() {
    print_header "Starting Terminal 5 - Database Operations Monitor"
    
    local script_dir="$(dirname "$0")"
    
    # Start the main monitoring process in background
    nohup python3 "$script_dir/terminal-5-database-monitor.py" >> "$STATUS_LOG" 2>&1 &
    local monitor_pid=$!
    
    # Save PID
    echo "$monitor_pid" > "$PID_FILE"
    
    # Update coordination file with PID
    python3 -c "
import json
with open('$COORDINATION_FILE', 'r') as f:
    data = json.load(f)
data['terminal_5']['pid'] = $monitor_pid
data['terminal_5']['status'] = 'active'
with open('$COORDINATION_FILE', 'w') as f:
    json.dump(data, f, indent=2)
"
    
    print_status "Terminal 5 monitoring started (PID: $monitor_pid)"
    print_info "Status log: $STATUS_LOG"
    print_info "Coordination file: $COORDINATION_FILE"
    
    # Wait a moment to check if it started successfully
    sleep 2
    
    if ps -p "$monitor_pid" > /dev/null 2>&1; then
        print_status "Terminal 5 is running successfully"
        return 0
    else
        print_error "Terminal 5 failed to start (check logs)"
        rm -f "$PID_FILE"
        return 1
    fi
}

# Function to show Terminal 5 status
show_status() {
    print_header "Terminal 5 Status"
    
    if check_running; then
        local pid=$(cat "$PID_FILE")
        print_status "Terminal 5 is running (PID: $pid)"
        
        # Show recent log entries
        if [ -f "$STATUS_LOG" ]; then
            print_info "Recent log entries:"
            tail -10 "$STATUS_LOG" | while read -r line; do
                echo "  $line"
            done
        fi
        
        # Show coordination status if available
        if [ -f "$COORDINATION_FILE" ]; then
            print_info "Coordination status:"
            python3 -c "
import json
try:
    with open('$COORDINATION_FILE', 'r') as f:
        data = json.load(f)
    t5_data = data.get('terminal_5', {})
    print(f'  Status: {t5_data.get(\"status\", \"unknown\")}')
    print(f'  Health Score: {t5_data.get(\"health_score\", \"unknown\")}')
    specialists = t5_data.get('specialists', {})
    active_specialists = sum(1 for s in specialists.values() if s.get('status') == 'active')
    print(f'  Active Specialists: {active_specialists}/{len(specialists)}')
except Exception as e:
    print(f'  Error reading coordination file: {e}')
"
        fi
    else
        print_warning "Terminal 5 is not running"
    fi
}

# Function to show logs
show_logs() {
    print_header "Terminal 5 Logs"
    
    if [ -f "$STATUS_LOG" ]; then
        if [ "$1" = "--follow" ] || [ "$1" = "-f" ]; then
            print_info "Following Terminal 5 logs (Ctrl+C to stop)..."
            tail -f "$STATUS_LOG"
        else
            print_info "Last 50 log entries:"
            tail -50 "$STATUS_LOG"
        fi
    else
        print_warning "No log file found at $STATUS_LOG"
    fi
}

# Function to run interactive mode
run_interactive() {
    print_header "Terminal 5 - Interactive Mode"
    
    while true; do
        echo
        echo "Terminal 5 - Database Operations"
        echo "1) Start Terminal 5"
        echo "2) Stop Terminal 5"
        echo "3) Show Status"
        echo "4) Show Logs"
        echo "5) Run Optimizations"
        echo "6) Follow Logs"
        echo "7) Exit"
        echo
        read -p "Select option (1-7): " choice
        
        case $choice in
            1)
                if check_running; then
                    print_warning "Terminal 5 is already running"
                else
                    initialize_environment
                    run_optimizations
                    start_monitoring
                fi
                ;;
            2)
                stop_terminal
                ;;
            3)
                show_status
                ;;
            4)
                show_logs
                ;;
            5)
                run_optimizations
                ;;
            6)
                show_logs --follow
                ;;
            7)
                print_info "Exiting Terminal 5 launcher"
                exit 0
                ;;
            *)
                print_error "Invalid option. Please select 1-7."
                ;;
        esac
        
        if [ "$choice" != "6" ]; then
            read -p "Press Enter to continue..."
        fi
    done
}

# Main execution
main() {
    case "${1:-interactive}" in
        "start")
            if check_running; then
                print_warning "Terminal 5 is already running"
                show_status
                exit 1
            else
                initialize_environment
                run_optimizations
                start_monitoring
            fi
            ;;
        "stop")
            stop_terminal
            ;;
        "status")
            show_status
            ;;
        "logs")
            show_logs "${2:-}"
            ;;
        "restart")
            stop_terminal
            sleep 2
            initialize_environment
            run_optimizations
            start_monitoring
            ;;
        "optimize")
            run_optimizations
            ;;
        "interactive"|"")
            run_interactive
            ;;
        "help"|"-h"|"--help")
            echo "Terminal 5 - Database Operations Launcher"
            echo
            echo "Usage: $0 [command]"
            echo
            echo "Commands:"
            echo "  start       - Start Terminal 5 monitoring"
            echo "  stop        - Stop Terminal 5 monitoring"
            echo "  restart     - Restart Terminal 5 monitoring"
            echo "  status      - Show Terminal 5 status"
            echo "  logs        - Show Terminal 5 logs"
            echo "  logs -f     - Follow Terminal 5 logs"
            echo "  optimize    - Run database optimizations"
            echo "  interactive - Run in interactive mode (default)"
            echo "  help        - Show this help"
            echo
            echo "Specialist Agents:"
            echo "  • directus-specialist: Control plane management"
            echo "  • supabase-specialist: Real-time features & edge functions"
            echo "  • database-architect: Schema design & optimization"
            echo "  • performance-optimizer: PostgreSQL & Redis optimization"
            ;;
        *)
            print_error "Unknown command: $1"
            print_info "Use '$0 help' for usage information"
            exit 1
            ;;
    esac
}

# Cleanup on exit
cleanup() {
    if [ -f "$COORDINATION_FILE" ]; then
        python3 -c "
import json
try:
    with open('$COORDINATION_FILE', 'r') as f:
        data = json.load(f)
    data['terminal_5']['status'] = 'stopped'
    data['terminal_5']['stop_time'] = '$(date -u +%Y-%m-%dT%H:%M:%S.%3NZ)'
    with open('$COORDINATION_FILE', 'w') as f:
        json.dump(data, f, indent=2)
except:
    pass
"
    fi
}

# Set up signal handling
trap cleanup EXIT INT TERM

# Run main function
main "$@"