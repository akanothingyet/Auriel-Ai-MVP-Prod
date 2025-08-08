#!/usr/bin/env python3
"""
Executive Assistant Launcher
Unified entry point for the Executive Assistant multi-agent orchestration system
"""

import sys
import os
import asyncio
import argparse
import json
import time
from pathlib import Path
from typing import Optional, List, Dict, Any

# Fix the path to ensure imports work correctly
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir))
sys.path.insert(0, str(current_dir.parent.parent.parent))  # Add project root to path

# Now import from the executive assistant modules
try:
    from executive_assistant import ExecutiveAssistant, Task, Priority
    from task_orchestrator import TaskOrchestrator
    from workflow_patterns import WorkflowFactory, WorkflowContext
except ImportError as e:
    print(f"Error importing modules: {e}")
    print(f"Current directory: {current_dir}")
    print(f"Python path: {sys.path}")
    sys.exit(1)


class ExecutiveAssistantLauncher:
    """Main launcher for the Executive Assistant system"""
    
    def __init__(self, config_file: Optional[Path] = None):
        # Fix the path construction - use proper path joining
        self.base_path = Path("/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
        self.config = self._load_config(config_file)
        
        # Initialize components
        self.assistant = ExecutiveAssistant()
        self.orchestrator = TaskOrchestrator(self.base_path)
        
    def _load_config(self, config_file: Optional[Path]) -> Dict[str, Any]:
        """Load configuration from file or use defaults"""
        default_config = {
            "max_workers": 5,
            "terminal_count": 5,
            "auto_start_terminals": True,
            "enable_metrics": True,
            "log_level": "INFO"
        }
        
        if config_file and config_file.exists():
            with open(config_file, 'r') as f:
                loaded_config = json.load(f)
                default_config.update(loaded_config)
        
        return default_config
    
    async def launch(self, mode: str = "auto"):
        """Launch the Executive Assistant in specified mode"""
        print(f"🚀 Launching Executive Assistant in {mode} mode...")
        
        if mode == "auto":
            await self._auto_mode()
        elif mode == "interactive":
            await self._interactive_mode()
        elif mode == "deployment":
            await self._deployment_mode()
        else:
            print(f"Unknown mode: {mode}")
            sys.exit(1)
    
    async def _auto_mode(self):
        """Automatic mode - process all pending tasks"""
        print("📋 Generating deployment tasks...")
        
        # Generate deployment tasks
        deployment_tasks = self.orchestrator.generate_deployment_tasks()
        print(f"Generated {len(deployment_tasks)} deployment tasks")
        
        # Get PRP queue status
        prp_status = self.orchestrator.get_prp_queue_status()
        print(f"\n📊 PRP Queue Status:")
        print(f"  Total tasks: {prp_status['total_tasks']}")
        print(f"  Estimated days: {prp_status['estimated_completion_days']:.1f}")
        
        # Route all tasks
        print("\n🔄 Routing tasks to agents...")
        for task in deployment_tasks:
            self.assistant.route_task(task)
        
        # Start assistant
        print("\n✅ Starting execution...")
        self.assistant.start()
    
    async def _interactive_mode(self):
        """Interactive mode - user can add tasks dynamically"""
        print("🎮 Interactive mode - type 'help' for commands")
        
        # Start assistant in background
        import threading
        assistant_thread = threading.Thread(target=self.assistant.start, daemon=True)
        assistant_thread.start()
        
        while True:
            try:
                command = input("\n> ").strip()
                
                if command == "help":
                    self._show_help()
                elif command == "status":
                    self._show_status()
                elif command == "queue":
                    self._show_queue()
                elif command.startswith("add "):
                    self._add_task(command[4:])
                elif command == "sprint":
                    self._generate_sprint()
                elif command == "exit":
                    print("Shutting down...")
                    self.assistant.stop()
                    break
                else:
                    print(f"Unknown command: {command}")
                    
            except KeyboardInterrupt:
                print("\nShutting down...")
                self.assistant.stop()
                break
    
    async def _deployment_mode(self):
        """Deployment mode - focused on getting to production"""
        print("🚀 Deployment mode - targeting production readiness")
        
        # Generate critical path to deployment
        critical_tasks = self._get_critical_deployment_tasks()
        
        print(f"\n🎯 Critical deployment tasks: {len(critical_tasks)}")
        for i, task in enumerate(critical_tasks[:5]):
            print(f"  {i+1}. {task.description}")
        
        # Route critical tasks with high priority
        for task in critical_tasks:
            task.priority = Priority.CRITICAL
            self.assistant.route_task(task)
        
        # Start execution
        print("\n✅ Executing critical path to deployment...")
        self.assistant.start()
    
    def _get_critical_deployment_tasks(self) -> List[Task]:
        """Get critical tasks for deployment"""
        # Focus on blockers and high-value items
        critical_patterns = [
            ("docker_services_healthy", "Fix Docker services health"),
            ("all_models_loaded", "Load all AI models"),
            ("security_audit_passed", "Pass security audit"),
            ("integration_tests_passing", "Fix integration tests"),
            ("ssl_certificates", "Configure SSL certificates")
        ]
        
        tasks = []
        for pattern, description in critical_patterns:
            task = Task(
                id=f"critical_{pattern}",
                description=description,
                requirements=self._get_requirements_for_pattern(pattern),
                priority=Priority.CRITICAL,
                complexity=0.8
            )
            tasks.append(task)
        
        return tasks
    
    def _get_requirements_for_pattern(self, pattern: str) -> List[str]:
        """Get requirements based on pattern"""
        requirement_map = {
            "docker_services_healthy": ["docker", "health_check", "monitoring"],
            "all_models_loaded": ["ai_systems", "models", "gpu_optimization"],
            "security_audit_passed": ["security", "audit", "compliance"],
            "integration_tests_passing": ["testing", "integration", "debugging"],
            "ssl_certificates": ["security", "ssl", "deployment"]
        }
        return requirement_map.get(pattern, ["general"])
    
    def _show_help(self):
        """Show help information"""
        print("""
Executive Assistant Commands:
  help     - Show this help message
  status   - Show system status
  queue    - Show PRP queue status
  add <description> - Add a new task
  sprint   - Generate sprint plan
  exit     - Shutdown system
        """)
    
    def _show_status(self):
        """Show current system status"""
        status = self.assistant.get_status()
        print(f"\n📊 System Status:")
        print(f"  Queued tasks: {status['queued_tasks']}")
        print(f"  Active tasks: {status['active_tasks']}")
        print(f"  Completed tasks: {status['completed_tasks']}")
        print(f"  Blocked tasks: {status['blocked_tasks']}")
        
        print(f"\n🖥️  Terminal Status:")
        for tid, tstatus in status['terminals'].items():
            print(f"  {tid}: {tstatus['status']} (load: {tstatus['load']})")
    
    def _show_queue(self):
        """Show PRP queue status"""
        prp_status = self.orchestrator.get_prp_queue_status()
        print(f"\n📋 PRP Queue:")
        print(f"  Total tasks: {prp_status['total_tasks']}")
        print(f"  Est. days: {prp_status['estimated_completion_days']:.1f}")
        print(f"\n  Top priority tasks:")
        for task in prp_status['top_priority_tasks'][:5]:
            print(f"    - {task['description']} (score: {task['value_score']})")
    
    def _add_task(self, description: str):
        """Add a new task"""
        # Simple task creation
        task = Task(
            id=f"user_{int(time.time()*1000)}",
            description=description,
            requirements=["general"],  # Would parse from description in real system
            priority=Priority.MEDIUM
        )
        
        task_id = self.assistant.route_task(task)
        print(f"✅ Added task: {task_id}")
    
    def _generate_sprint(self):
        """Generate sprint plan"""
        sprint_tasks = self.orchestrator.generate_sprint_plan(hours_available=80)
        print(f"\n🏃 Sprint Plan ({len(sprint_tasks)} tasks):")
        for i, task in enumerate(sprint_tasks[:10]):
            print(f"  {i+1}. {task.description}")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="Executive Assistant Launcher")
    parser.add_argument(
        "--mode",
        choices=["auto", "interactive", "deployment"],
        default="auto",
        help="Execution mode"
    )
    parser.add_argument(
        "--config",
        type=Path,
        help="Configuration file path"
    )
    parser.add_argument(
        "--terminals",
        action="store_true",
        help="Launch terminal workers"
    )
    parser.add_argument(
        "--max-terminals",
        action="store_true",
        help="Use maximum 10 terminals instead of default 8"
    )
    
    args = parser.parse_args()
    
    # Launch terminal workers if requested
    if args.terminals:
        print("🖥️  Launching terminal workers...")
        import subprocess
        
        # Fix path - use proper string without space issues
        base_path = Path("/Users/hudsonmolthan/Documents/GitHub") / "Auriel AI - Repositories" / "auriel-ai-mvp-mvp"
        
        # Launch only core terminals initially (3 terminals)
        # Additional terminals will be spawned dynamically based on workload
        core_terminals = {
            "T1": str(base_path),  # Infrastructure
            "T2": str(base_path),  # AI Systems
            "T3": str(base_path)   # Testing & QA
        }
        
        for terminal_id, workspace in core_terminals.items():
            
            cmd = [
                sys.executable,
                str(Path(__file__).parent / "terminal_worker.py"),
                terminal_id,
                workspace
            ]
            
            subprocess.Popen(cmd, start_new_session=True)
            print(f"  ✓ Started worker for {terminal_id}")
        
        print("\n")
    
    # Launch Executive Assistant
    launcher = ExecutiveAssistantLauncher(args.config)
    
    # Handle asyncio event loop
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    
    asyncio.run(launcher.launch(args.mode))


if __name__ == "__main__":
    # Ensure we're using the correct Python environment
    required_version = (3, 7)
    if sys.version_info < required_version:
        print(f"Python {required_version[0]}.{required_version[1]}+ required")
        sys.exit(1)
    
    main()