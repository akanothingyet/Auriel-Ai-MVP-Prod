"""
Claude Agent System Configuration
Central configuration for all agents and the executive assistant
"""

import os
from pathlib import Path
from typing import Dict, Any

# Base paths
PROJECT_ROOT = Path("/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp")
CLAUDE_ROOT = PROJECT_ROOT / ".claude"
AGENTS_ROOT = CLAUDE_ROOT / "agents"
# EXECUTIVE_ASSISTANT_ROOT removed - executive-assistant deprecated

# System configuration
SYSTEM_CONFIG = {
    "version": "1.0.0",
    "max_agents": 38,
    "max_terminals": 10,
    "max_tasks_per_terminal": 3,
    "terminal_idle_timeout": 300,  # 5 minutes
    "task_retry_limit": 3,
    "task_retry_backoff": 2.0,  # Exponential backoff factor
    "default_task_timeout": 600,  # 10 minutes
    "enable_metrics": True,
    "enable_logging": True,
    "log_level": "INFO"
}

# Agent terminal assignments
TERMINAL_ASSIGNMENTS = {
    "T1": {
        "name": "Infrastructure & DevOps",
        "agents": ["devops-engineer", "database-architect", "performance-optimizer", "backend-specialist"],
        "priority": "core"
    },
    "T2": {
        "name": "AI Systems",
        "agents": ["ai-ml-engineer", "video-processor", "memory-manager", "video-ai-specialist"],
        "priority": "core"
    },
    "T3": {
        "name": "Testing & QA",
        "agents": ["test-qa-specialist", "code-reviewer", "security-officer", "debugging-specialist"],
        "priority": "core"
    },
    "T4": {
        "name": "Frontend & UI",
        "agents": ["frontend-specialist", "ui-ux-design-expert", "edge-functions-dev", "tailwind-css-expert"],
        "priority": "high"
    },
    "T5": {
        "name": "Database & Integration",
        "agents": ["directus-specialist", "supabase-specialist", "database-architect", "integration-specialist"],
        "priority": "high"
    },
    "T6": {
        "name": "Documentation",
        "agents": ["documentation-expert", "context-manager", "documentation-specialist", "prd-writer"],
        "priority": "medium"
    },
    "T7": {
        "name": "Design Systems",
        "agents": ["ui-ux-design-expert", "tailwind-css-expert", "shadcnui-builder"],
        "priority": "medium"
    },
    "T8": {
        "name": "Architecture & Planning",
        "agents": ["workflow-orchestrator", "lead-architect", "project-manager"],
        "priority": "core"
    },
    "T9": {
        "name": "Full-Stack Development",
        "agents": ["fullstack-developer", "integration-specialist", "integration-engineering-agent"],
        "priority": "high"
    },
    "T10": {
        "name": "Performance & Monitoring",
        "agents": ["memory-manager", "performance-optimizer", "monitoring-specialist", "ml-operations-agent"],
        "priority": "medium"
    }
}

# Agent-specific configurations
AGENT_CONFIGS = {
    "ai-ml-engineer": {
        "gpu_required": True,
        "memory_limit_mb": 8192,
        "timeout": 1200
    },
    "video-processor": {
        "gpu_required": True,
        "memory_limit_mb": 4096,
        "timeout": 900
    },
    "test-qa-specialist": {
        "parallel_tests": True,
        "timeout": 600
    },
    "frontend-specialist": {
        "node_required": True,
        "timeout": 300
    },
    "database-architect": {
        "connection_pool": True,
        "timeout": 600
    },
    "devops-engineer": {
        "docker_required": True,
        "timeout": 900
    }
}

# Workflow patterns configuration
WORKFLOW_PATTERNS = {
    "sequential": {
        "description": "Execute tasks one after another",
        "max_workers": 1,
        "continue_on_failure": False
    },
    "parallel": {
        "description": "Execute independent tasks simultaneously",
        "max_workers": 5,
        "continue_on_failure": True
    },
    "hub_spoke": {
        "description": "Central coordination with distributed execution",
        "max_workers": 10,
        "continue_on_failure": True
    },
    "dynamic": {
        "description": "Adaptive execution based on system state",
        "max_workers": 5,
        "continue_on_failure": True
    }
}

# Task priority configuration
TASK_PRIORITIES = {
    "CRITICAL": {
        "value": 0,
        "description": "Security issues, system failures",
        "sla_hours": 1
    },
    "HIGH": {
        "value": 1,
        "description": "Feature blockers, important bugs",
        "sla_hours": 4
    },
    "MEDIUM": {
        "value": 2,
        "description": "Standard features and improvements",
        "sla_hours": 24
    },
    "LOW": {
        "value": 3,
        "description": "Nice-to-have features",
        "sla_hours": 72
    },
    "BACKGROUND": {
        "value": 4,
        "description": "Maintenance and optimization",
        "sla_hours": 168
    }
}

# Communication protocols
COMMUNICATION_PROTOCOLS = {
    "inter_agent": {
        "method": "task_queue",
        "format": "json",
        "timeout": 30
    },
    "agent_to_terminal": {
        "method": "file_based",
        "format": "json",
        "timeout": 10
    },
    "status_reporting": {
        "method": "log_file",
        "format": "json_lines",
        "interval": 5
    }
}

def get_config() -> Dict[str, Any]:
    """Get complete configuration"""
    return {
        "system": SYSTEM_CONFIG,
        "terminals": TERMINAL_ASSIGNMENTS,
        "agents": AGENT_CONFIGS,
        "workflows": WORKFLOW_PATTERNS,
        "priorities": TASK_PRIORITIES,
        "communication": COMMUNICATION_PROTOCOLS,
        "paths": {
            "project_root": str(PROJECT_ROOT),
            "claude_root": str(CLAUDE_ROOT),
            "agents_root": str(AGENTS_ROOT),
            # "executive_assistant" removed - deprecated
        }
    }

def get_agent_terminal(agent_name: str) -> str:
    """Get terminal assignment for an agent"""
    for terminal_id, config in TERMINAL_ASSIGNMENTS.items():
        if agent_name in config["agents"]:
            return terminal_id
    return "T1"  # Default to infrastructure terminal

def get_terminal_agents(terminal_id: str) -> list:
    """Get all agents assigned to a terminal"""
    config = TERMINAL_ASSIGNMENTS.get(terminal_id, {})
    return config.get("agents", [])

def validate_config() -> bool:
    """Validate configuration consistency"""
    # Check all paths exist
    for path in [PROJECT_ROOT, CLAUDE_ROOT, AGENTS_ROOT]:
        if not path.exists():
            return False
    
    # Check terminal assignments cover all agents
    try:
        from agents import list_all_agents
    except ImportError:
        # If we can't import, just check paths
        return True
        
    all_agents = set(list_all_agents())
    assigned_agents = set()
    
    for terminal_config in TERMINAL_ASSIGNMENTS.values():
        assigned_agents.update(terminal_config["agents"])
    
    # Check for unassigned agents
    unassigned = all_agents - assigned_agents
    if unassigned:
        print(f"Warning: Unassigned agents: {unassigned}")
    
    return True