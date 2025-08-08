#!/usr/bin/env python3
"""
Initialize Auriel AI Multi-Terminal Coordination System
Sets up logging, starts coordination, and reports system health
"""

import sys
import logging
import subprocess
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from coordination_sync import TerminalCoordinator
from agent_handoff_coordinator import AgentHandoffCoordinator
from memory_pattern_system import MemoryPatternSystem
from performance_monitor import PerformanceMonitor

def setup_logging():
    """Setup logging to coordination log file"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('/tmp/auriel-ai-status-coordination.log'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

def main():
    """Initialize the complete coordination system"""
    logger = setup_logging()
    
    print("🚀 Initializing Auriel AI Multi-Terminal Coordination System")
    print("=" * 60)
    
    try:
        # Initialize Terminal Coordinator
        print("1. Initializing Terminal Coordinator...")
        coordinator = TerminalCoordinator()
        coordinator.register_terminal("main_terminal", {
            "type": "coordination_center",
            "agents": ["context-manager", "workflow-orchestrator", "lead-architect"]
        })
        print("   ✅ Terminal coordination established")
        
        # Initialize Agent Handoff Coordinator
        print("2. Initializing Agent Handoff System...")
        handoff_coordinator = AgentHandoffCoordinator()
        print("   ✅ Agent handoff coordination ready")
        
        # Initialize Memory Pattern System
        print("3. Initializing Memory & Pattern Recognition...")
        memory_system = MemoryPatternSystem()
        
        # Store initial system context
        memory_system.store_memory(
            "system_initialization",
            "Multi-terminal coordination system initialized successfully",
            "system",
            "context-manager"
        )
        print("   ✅ Memory system and pattern recognition active")
        
        # Initialize Performance Monitor
        print("4. Initializing Performance Monitor...")
        performance_monitor = PerformanceMonitor()
        performance_monitor.start_monitoring(interval_seconds=60)
        print("   ✅ Performance monitoring started")
        
        # Report initial system health
        print("5. Checking System Health...")
        health = coordinator.get_system_health()
        perf_summary = performance_monitor.get_performance_summary()
        
        print(f"   📊 Coordination Health: {health['coordination_health']}")
        print(f"   📈 Active Terminals: {health['active_terminals']}")
        print(f"   🔄 Pending Handoffs: {health['pending_handoffs']}")
        
        if perf_summary.get("status") != "no_data":
            print(f"   💾 System Health Score: {perf_summary.get('health_score', 0)}/100")
            print(f"   ⚡ System Status: {perf_summary.get('status', 'unknown')}")
        
        # Log coordination initialization event
        coordinator.log_coordination_event("full_system_initialized", {
            "components": ["terminal_coordinator", "handoff_coordinator", "memory_system", "performance_monitor"],
            "health_status": health,
            "performance_summary": perf_summary
        })
        
        print("\n🎉 Coordination System Successfully Initialized!")
        print("=" * 60)
        print("📋 System Status:")
        print(f"   📝 Logging: /tmp/auriel-ai-status-coordination.log")
        print(f"   🔄 State Sync: Active")
        print(f"   🤝 Agent Handoffs: Ready")
        print(f"   🧠 Memory System: Active")
        print(f"   📊 Performance Monitor: Running")
        print("=" * 60)
        
        # Test handoff prediction
        print("\n📍Test Agent Handoff Prediction:")
        success_rate, recommendations = handoff_coordinator.predict_handoff_success(
            "frontend-specialist", 
            "ai-ml-engineer", 
            "video_integration"
        )
        print(f"   Frontend → AI/ML: {success_rate:.1%} success rate")
        print(f"   Expected Duration: {recommendations.get('expected_time_minutes', 30)} minutes")
        
        # Show memory recall test
        print("\n🧠 Test Memory Recall:")
        memories = memory_system.recall_memory("system initialization", "system")
        print(f"   Retrieved {len(memories)} relevant memories")
        
        return {
            "coordinator": coordinator,
            "handoff_coordinator": handoff_coordinator,
            "memory_system": memory_system,
            "performance_monitor": performance_monitor,
            "health": health,
            "performance": perf_summary
        }
        
    except Exception as e:
        logger.error(f"Failed to initialize coordination system: {e}")
        print(f"❌ Initialization failed: {e}")
        return None

if __name__ == "__main__":
    result = main()
    if result:
        print("\n✨ Multi-terminal coordination is now active!")
        print("   Use 'tail -f /tmp/auriel-ai-status-coordination.log' to monitor")
    else:
        print("\n❌ Coordination system failed to initialize")
        sys.exit(1)