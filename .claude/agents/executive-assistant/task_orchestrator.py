#!/usr/bin/env python3
"""
Task Orchestrator - Advanced task generation and PRP queue management
Integrated with Executive Assistant for optimal task routing
"""

import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

# Import from shared models to avoid circular imports
from models import Task, Priority, TaskStatus, BusinessValue, PRPTask
from agent_capabilities import AgentCapabilities

class TaskOrchestrator:
    """Advanced task orchestration with PRP queue and intelligent routing"""
    
    def __init__(self, base_path: Optional[Path] = None):
        self.base_path = base_path or Path("/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
        self.prp_queue: List[PRPTask] = []
        self.task_templates = self._load_task_templates()
        self.deployment_checklist = self._load_deployment_checklist()
        
    def _load_task_templates(self) -> Dict[str, Dict]:
        """Load predefined task templates for common operations"""
        return {
            "fix_integration": {
                "description": "Fix {component} integration issues",
                "requirements": ["integration", "debugging", "testing"],
                "complexity": 0.6,
                "estimated_hours": 4,
                "business_value": BusinessValue.TECHNICAL_FOUNDATION
            },
            "implement_feature": {
                "description": "Implement {feature} functionality",
                "requirements": ["feature_implementation", "testing", "documentation"],
                "complexity": 0.7,
                "estimated_hours": 8,
                "business_value": BusinessValue.USER_EXPERIENCE
            },
            "performance_optimization": {
                "description": "Optimize {system} performance",
                "requirements": ["performance", "profiling", "optimization"],
                "complexity": 0.8,
                "estimated_hours": 6,
                "business_value": BusinessValue.OPERATIONAL_EFFICIENCY
            },
            "security_audit": {
                "description": "Security audit for {component}",
                "requirements": ["security", "audit", "compliance"],
                "complexity": 0.9,
                "estimated_hours": 10,
                "business_value": BusinessValue.COMPLIANCE_SECURITY
            },
            "ai_system_implementation": {
                "description": "Implement {system_name} AI intelligence",
                "requirements": ["ai_systems", "models", "training"],
                "complexity": 0.9,
                "estimated_hours": 16,
                "business_value": BusinessValue.REVENUE_GENERATING
            },
            "video_processing": {
                "description": "Implement {feature} video processing",
                "requirements": ["video_analysis", "clip_selection", "processing_pipelines"],
                "complexity": 0.8,
                "estimated_hours": 12,
                "business_value": BusinessValue.REVENUE_GENERATING
            },
            "ui_component": {
                "description": "Build {component} UI component",
                "requirements": ["react", "ui_components", "styling"],
                "complexity": 0.5,
                "estimated_hours": 6,
                "business_value": BusinessValue.USER_EXPERIENCE
            },
            "database_optimization": {
                "description": "Optimize {database} queries and indexes",
                "requirements": ["postgres", "optimization", "queries"],
                "complexity": 0.7,
                "estimated_hours": 8,
                "business_value": BusinessValue.OPERATIONAL_EFFICIENCY
            },
            "documentation": {
                "description": "Document {system} architecture and usage",
                "requirements": ["technical_docs", "guides", "api_reference"],
                "complexity": 0.4,
                "estimated_hours": 4,
                "business_value": BusinessValue.OPERATIONAL_EFFICIENCY
            }
        }
    
    def _load_deployment_checklist(self) -> Dict[str, Dict]:
        """Load deployment readiness checklist"""
        return {
            "infrastructure": {
                "docker_healthy": False,
                "ssl_configured": False,
                "monitoring_active": False,
                "backups_configured": False
            },
            "ai_systems": {
                "models_loaded": False,
                "gpu_configured": False,
                "batch_processing": False,
                "error_tracking": False
            },
            "integration": {
                "directus_connected": False,
                "supabase_realtime": False,
                "redis_caching": False,
                "mcp_server": False
            },
            "quality": {
                "unit_tests_passing": False,
                "integration_tests_passing": False,
                "security_audit_passed": False,
                "performance_benchmarks": False
            },
            "production": {
                "deployment_scripts": False,
                "rollback_plan": False,
                "documentation_complete": False,
                "team_trained": False
            }
        }
    
    def create_task_from_template(self, template_name: str, **kwargs) -> Task:
        """Create a task from a predefined template"""
        template = self.task_templates.get(template_name)
        if not template:
            raise ValueError(f"Unknown template: {template_name}")
        
        # Format description with provided parameters
        description = template["description"].format(**kwargs)
        
        # Create task
        task = Task(
            id=f"template_{template_name}_{int(datetime.now().timestamp()*1000)}",
            description=description,
            requirements=template["requirements"],
            complexity=template["complexity"],
            priority=Priority.MEDIUM
        )
        
        # Create PRP task
        prp_task = PRPTask(
            task=task,
            business_value=template["business_value"],
            estimated_hours=template["estimated_hours"]
        )
        
        return task
    
    def generate_deployment_tasks(self) -> List[Task]:
        """Generate all tasks needed for deployment"""
        tasks = []
        
        # Infrastructure tasks
        if not self.deployment_checklist["infrastructure"]["docker_healthy"]:
            tasks.append(Task(
                id="deploy_infra_docker",
                description="Fix Docker services health checks",
                requirements=["docker", "health_check", "monitoring"],
                priority=Priority.CRITICAL,
                complexity=0.7
            ))
        
        if not self.deployment_checklist["infrastructure"]["ssl_configured"]:
            tasks.append(Task(
                id="deploy_infra_ssl",
                description="Configure SSL certificates for production",
                requirements=["security", "ssl", "deployment"],
                priority=Priority.HIGH,
                complexity=0.6
            ))
        
        # AI Systems tasks
        if not self.deployment_checklist["ai_systems"]["models_loaded"]:
            tasks.append(Task(
                id="deploy_ai_models",
                description="Load and validate all 52 AI models",
                requirements=["ai_systems", "models", "gpu_optimization"],
                priority=Priority.CRITICAL,
                complexity=0.9
            ))
        
        # Integration tasks
        if not self.deployment_checklist["integration"]["directus_connected"]:
            tasks.append(Task(
                id="deploy_int_directus",
                description="Fix Directus integration and health checks",
                requirements=["directus", "cms", "integration"],
                priority=Priority.HIGH,
                complexity=0.6
            ))
        
        # Quality tasks
        if not self.deployment_checklist["quality"]["security_audit_passed"]:
            tasks.append(Task(
                id="deploy_qa_security",
                description="Complete security audit and fix vulnerabilities",
                requirements=["security", "audit", "compliance"],
                priority=Priority.CRITICAL,
                complexity=0.8
            ))
        
        # Production tasks
        if not self.deployment_checklist["production"]["documentation_complete"]:
            tasks.append(Task(
                id="deploy_prod_docs",
                description="Complete deployment and operational documentation",
                requirements=["technical_docs", "guides", "deployment"],
                priority=Priority.MEDIUM,
                complexity=0.5
            ))
        
        return tasks
    
    def generate_sprint_plan(self, hours_available: int = 80) -> List[Task]:
        """Generate optimal sprint plan based on available hours"""
        # Sort PRP queue by value score
        sorted_tasks = sorted(
            self.prp_queue,
            key=lambda t: t.calculate_value_score(),
            reverse=True
        )
        
        sprint_tasks = []
        hours_allocated = 0
        
        for prp_task in sorted_tasks:
            if hours_allocated + prp_task.estimated_hours <= hours_available:
                # Check if blockers are resolved
                if len(prp_task.blockers) == 0:
                    sprint_tasks.append(prp_task.task)
                    hours_allocated += prp_task.estimated_hours
        
        return sprint_tasks
    
    def analyze_dependencies(self, tasks: List[Task]) -> Dict[str, Set[str]]:
        """Analyze task dependencies and create dependency graph"""
        dependency_graph = {}
        
        for task in tasks:
            dependency_graph[task.id] = task.dependencies
        
        # Find circular dependencies
        circular = self._find_circular_dependencies(dependency_graph)
        if circular:
            raise ValueError(f"Circular dependencies detected: {circular}")
        
        return dependency_graph
    
    def _find_circular_dependencies(self, graph: Dict[str, Set[str]]) -> Optional[List[str]]:
        """Find circular dependencies using DFS"""
        visited = set()
        rec_stack = set()
        
        def has_cycle(node: str, path: List[str]) -> Optional[List[str]]:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            for neighbor in graph.get(node, set()):
                if neighbor not in visited:
                    result = has_cycle(neighbor, path.copy())
                    if result:
                        return result
                elif neighbor in rec_stack:
                    # Found cycle
                    cycle_start = path.index(neighbor)
                    return path[cycle_start:]
            
            rec_stack.remove(node)
            return None
        
        for node in graph:
            if node not in visited:
                result = has_cycle(node, [])
                if result:
                    return result
        
        return None
    
    def get_prp_queue_status(self) -> Dict:
        """Get current PRP queue status and metrics"""
        total_hours = sum(task.estimated_hours for task in self.prp_queue)
        
        # Group by business value
        by_value = {}
        for task in self.prp_queue:
            value_name = task.business_value.name
            if value_name not in by_value:
                by_value[value_name] = {"count": 0, "hours": 0}
            by_value[value_name]["count"] += 1
            by_value[value_name]["hours"] += task.estimated_hours
        
        # Get top priority tasks
        top_tasks = sorted(
            self.prp_queue,
            key=lambda t: t.calculate_value_score(),
            reverse=True
        )[:10]
        
        return {
            "total_tasks": len(self.prp_queue),
            "total_hours": total_hours,
            "estimated_completion_days": total_hours / 8,  # Assuming 8 hour days
            "by_business_value": by_value,
            "top_priority_tasks": [
                {
                    "description": t.task.description,
                    "value_score": t.value_score,
                    "hours": t.estimated_hours
                }
                for t in top_tasks
            ]
        }
    
    def add_deployment_blocker(self, task_id: str, blocker_id: str):
        """Add a blocker to a task"""
        for prp_task in self.prp_queue:
            if prp_task.task.id == task_id:
                prp_task.blockers.add(blocker_id)
                break
    
    def remove_deployment_blocker(self, task_id: str, blocker_id: str):
        """Remove a blocker from a task"""
        for prp_task in self.prp_queue:
            if prp_task.task.id == task_id:
                prp_task.blockers.discard(blocker_id)
                break
    
    def export_sprint_plan(self, sprint_tasks: List[Task], filename: str = "sprint_plan.json"):
        """Export sprint plan to JSON file"""
        sprint_data = {
            "generated_at": datetime.now().isoformat(),
            "total_tasks": len(sprint_tasks),
            "tasks": [
                {
                    "id": task.id,
                    "description": task.description,
                    "agent": task.agent or AgentCapabilities.find_best_agent(task.requirements),
                    "priority": task.priority.name,
                    "complexity": task.complexity,
                    "requirements": task.requirements
                }
                for task in sprint_tasks
            ]
        }
        
        output_path = self.base_path / ".claude" / "agents" / "executive-assistant" / "sprints"
        output_path.mkdir(exist_ok=True, parents=True)
        
        with open(output_path / filename, 'w') as f:
            json.dump(sprint_data, f, indent=2)
        
        return output_path / filename

# Example usage
if __name__ == "__main__":
    orchestrator = TaskOrchestrator()
    
    # Generate deployment tasks
    deployment_tasks = orchestrator.generate_deployment_tasks()
    print(f"Generated {len(deployment_tasks)} deployment tasks")
    
    # Get PRP queue status
    status = orchestrator.get_prp_queue_status()
    print(f"PRP Queue: {status['total_tasks']} tasks, {status['estimated_completion_days']:.1f} days")
    
    # Generate sprint plan
    sprint_tasks = orchestrator.generate_sprint_plan(hours_available=80)
    print(f"Sprint plan: {len(sprint_tasks)} tasks for 2-week sprint")