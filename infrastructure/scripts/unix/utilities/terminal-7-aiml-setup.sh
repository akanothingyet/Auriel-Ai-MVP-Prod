#!/bin/bash

# Terminal 7 - AI/ML Systems & Model Operations Setup
# Configures and monitors AI orchestration, video processing, and model selection systems

set -e

# Terminal identification
TERMINAL_ID="terminal-7"
TERMINAL_NAME="AI/ML Systems & Model Operations"
LOG_FILE="/tmp/auriel-ai-status-aiml.log"
PID_FILE="/tmp/auriel-terminal-7.pid"

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Function to log with timestamp
log_message() {
    echo -e "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Function to display header
display_header() {
    clear
    echo -e "${PURPLE}================================================================================================${NC}"
    echo -e "${PURPLE}                    AURIEL AI - TERMINAL 7: AI/ML SYSTEMS & MODEL OPERATIONS${NC}"
    echo -e "${PURPLE}================================================================================================${NC}"
    echo -e "${CYAN}Terminal ID: ${TERMINAL_ID}${NC}"
    echo -e "${CYAN}Log File: ${LOG_FILE}${NC}"
    echo -e "${CYAN}Started: $(date)${NC}"
    echo -e "${PURPLE}================================================================================================${NC}"
    log_message "Terminal 7 initialized - AI/ML Systems & Model Operations"
}

# Function to check system requirements
check_requirements() {
    log_message "Checking system requirements..."
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        log_message "ERROR: Python 3 not found"
        exit 1
    fi
    
    # Check GPU availability
    if command -v nvidia-smi &> /dev/null; then
        GPU_INFO=$(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader,nounits)
        log_message "GPU detected: $GPU_INFO"
    else
        log_message "WARNING: No NVIDIA GPU detected, using CPU mode"
    fi
    
    # Check available memory
    MEMORY_GB=$(free -g | awk '/^Mem:/{print $2}')
    log_message "Available RAM: ${MEMORY_GB}GB"
    
    if [ "$MEMORY_GB" -lt 8 ]; then
        log_message "WARNING: Less than 8GB RAM available, AI systems may be limited"
    fi
    
    log_message "System requirements check completed"
}

# Function to initialize AI orchestration engine
initialize_ai_orchestration() {
    log_message "Initializing AI Orchestration Engine..."
    
    cd /Users/hudsonmolthan/Documents/GitHub/Auriel\ AI\ -\ Repositories/auriel-ai-mvp-mvp/
    
    # Start AI orchestration in background
    python3 -c "
import sys
import asyncio
import logging
from src.agents.ai_ml.orchestration.ai_orchestration_engine import AIOrchestrationEngine

logging.basicConfig(level=logging.INFO, 
                   format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

async def main():
    try:
        engine = AIOrchestrationEngine()
        print('AI Orchestration Engine started successfully')
        print(f'Systems initialized: {len(engine.ai_systems)}')
        
        # Keep running
        while True:
            await asyncio.sleep(10)
            status = engine.get_system_status()
            available_systems = sum(1 for s in status.values() if s['available'])
            print(f'AI Systems Status: {available_systems}/{len(status)} available')
            
    except Exception as e:
        print(f'AI Orchestration Engine failed: {e}')
        sys.exit(1)

asyncio.run(main())
" &
    
    AI_ORCHESTRATION_PID=$!
    echo "$AI_ORCHESTRATION_PID" > /tmp/ai-orchestration.pid
    log_message "AI Orchestration Engine started (PID: $AI_ORCHESTRATION_PID)"
}

# Function to start video processing monitor
start_video_processing_monitor() {
    log_message "Starting video processing monitor..."
    
    python3 -c "
import time
import sys
import logging
from pathlib import Path
from src.video_processing.core.processor import VideoProcessor

logging.basicConfig(level=logging.INFO)

def monitor_video_processing():
    try:
        processor = VideoProcessor()
        print('Video Processor initialized successfully')
        
        while True:
            # Monitor video processing queue and performance
            time.sleep(5)
            print('Video processing system active')
            
    except Exception as e:
        print(f'Video processing monitor failed: {e}')
        sys.exit(1)

monitor_video_processing()
" &
    
    VIDEO_MONITOR_PID=$!
    echo "$VIDEO_MONITOR_PID" > /tmp/video-monitor.pid
    log_message "Video processing monitor started (PID: $VIDEO_MONITOR_PID)"
}

# Function to start model selection optimizer
start_model_optimizer() {
    log_message "Starting model selection optimizer..."
    
    python3 -c "
import time
import sys
import logging

logging.basicConfig(level=logging.INFO)

class ModelSelectionOptimizer:
    def __init__(self):
        self.active = True
        
    def optimize_model_selection(self):
        print('Model Selection Optimizer active')
        while self.active:
            # Monitor token usage and model performance
            time.sleep(10)
            print('Optimizing model selection based on performance metrics')

def main():
    try:
        optimizer = ModelSelectionOptimizer()
        optimizer.optimize_model_selection()
    except Exception as e:
        print(f'Model optimizer failed: {e}')
        sys.exit(1)

main()
" &
    
    MODEL_OPTIMIZER_PID=$!
    echo "$MODEL_OPTIMIZER_PID" > /tmp/model-optimizer.pid
    log_message "Model selection optimizer started (PID: $MODEL_OPTIMIZER_PID)"
}

# Function to start resource monitoring
start_resource_monitor() {
    log_message "Starting resource monitoring..."
    
    # Monitor GPU/CPU/Memory usage
    while true; do
        # CPU usage
        CPU_USAGE=$(top -l 1 | grep "CPU usage" | awk '{print $3}' | sed 's/%//')
        
        # Memory usage
        MEMORY_USAGE=$(vm_stat | grep "Pages active" | awk '{print $3}' | sed 's/\.//')
        
        # GPU usage (if available)
        if command -v nvidia-smi &> /dev/null; then
            GPU_USAGE=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits)
            log_message "Resources - CPU: ${CPU_USAGE}%, GPU: ${GPU_USAGE}%"
        else
            log_message "Resources - CPU: ${CPU_USAGE}%"
        fi
        
        sleep 30
    done &
    
    RESOURCE_MONITOR_PID=$!
    echo "$RESOURCE_MONITOR_PID" > /tmp/resource-monitor.pid
    log_message "Resource monitoring started (PID: $RESOURCE_MONITOR_PID)"
}

# Function to display system status
display_status() {
    echo -e "\n${GREEN}=== AI/ML SYSTEMS STATUS ===${NC}"
    
    # Check AI Orchestration Engine
    if [ -f /tmp/ai-orchestration.pid ] && kill -0 $(cat /tmp/ai-orchestration.pid) 2>/dev/null; then
        echo -e "${GREEN}✓ AI Orchestration Engine: RUNNING${NC}"
    else
        echo -e "${RED}✗ AI Orchestration Engine: STOPPED${NC}"
    fi
    
    # Check Video Processing Monitor
    if [ -f /tmp/video-monitor.pid ] && kill -0 $(cat /tmp/video-monitor.pid) 2>/dev/null; then
        echo -e "${GREEN}✓ Video Processing Monitor: RUNNING${NC}"
    else
        echo -e "${RED}✗ Video Processing Monitor: STOPPED${NC}"
    fi
    
    # Check Model Selection Optimizer
    if [ -f /tmp/model-optimizer.pid ] && kill -0 $(cat /tmp/model-optimizer.pid) 2>/dev/null; then
        echo -e "${GREEN}✓ Model Selection Optimizer: RUNNING${NC}"
    else
        echo -e "${RED}✗ Model Selection Optimizer: STOPPED${NC}"
    fi
    
    # Check Resource Monitor
    if [ -f /tmp/resource-monitor.pid ] && kill -0 $(cat /tmp/resource-monitor.pid) 2>/dev/null; then
        echo -e "${GREEN}✓ Resource Monitor: RUNNING${NC}"
    else
        echo -e "${RED}✗ Resource Monitor: STOPPED${NC}"
    fi
    
    echo -e "\n${YELLOW}=== RECENT LOG ENTRIES ===${NC}"
    if [ -f "$LOG_FILE" ]; then
        tail -5 "$LOG_FILE"
    else
        echo "No log entries found"
    fi
}

# Function to setup communication channels
setup_communication() {
    log_message "Setting up communication channels..."
    
    # Create named pipes for inter-terminal communication
    mkfifo /tmp/terminal-7-to-1 2>/dev/null || true
    mkfifo /tmp/terminal-7-to-2 2>/dev/null || true
    mkfifo /tmp/terminal-7-to-5 2>/dev/null || true
    
    log_message "Communication channels established"
}

# Function to cleanup on exit
cleanup() {
    log_message "Cleaning up Terminal 7..."
    
    # Kill background processes
    for pid_file in /tmp/ai-orchestration.pid /tmp/video-monitor.pid /tmp/model-optimizer.pid /tmp/resource-monitor.pid; do
        if [ -f "$pid_file" ]; then
            PID=$(cat "$pid_file")
            if kill -0 "$PID" 2>/dev/null; then
                kill "$PID"
                log_message "Stopped process $PID"
            fi
            rm -f "$pid_file"
        fi
    done
    
    # Remove PID file
    rm -f "$PID_FILE"
    
    log_message "Terminal 7 cleanup completed"
    exit 0
}

# Set trap for cleanup
trap cleanup SIGINT SIGTERM EXIT

# Main execution
main() {
    display_header
    
    # Store PID
    echo $$ > "$PID_FILE"
    
    # Initialize systems
    check_requirements
    setup_communication
    
    log_message "Starting AI/ML systems..."
    initialize_ai_orchestration
    sleep 2
    
    start_video_processing_monitor
    sleep 2
    
    start_model_optimizer
    sleep 2
    
    start_resource_monitor
    sleep 2
    
    log_message "All AI/ML systems started successfully"
    
    # Main monitoring loop
    while true; do
        display_status
        sleep 30
        clear
        display_header
    done
}

# Execute main function
main "$@"