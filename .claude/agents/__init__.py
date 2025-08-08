"""
Claude Agents Module - 38 Specialized AI Agents
This module contains all agent definitions and the executive assistant system
"""

import os
from pathlib import Path
from typing import Dict, List, Optional

# Agent registry
AGENT_REGISTRY = {
    # Architecture & Planning
    "lead-architect": {
        "description": "System design and architecture expert",
        "capabilities": ["system_design", "architecture", "planning", "coordination"]
    },
    "workflow-orchestrator": {
        "description": "Task routing and multi-agent coordination",
        "capabilities": ["task_routing", "multi_agent", "optimization"]
    },
    
    # Development
    "frontend-specialist": {
        "description": "React and Next.js development expert",
        "capabilities": ["react", "nextjs", "ui_components", "state_management"]
    },
    "backend-specialist": {
        "description": "API and server-side development",
        "capabilities": ["api", "microservices", "database", "server_optimization"]
    },
    "fullstack-developer": {
        "description": "End-to-end feature implementation",
        "capabilities": ["end_to_end", "feature_implementation", "cross_stack"]
    },
    
    # AI/ML
    "ai-ml-engineer": {
        "description": "AI/ML model implementation and training",
        "capabilities": ["models", "training", "ai_systems", "gpu_optimization"]
    },
    "video-processor": {
        "description": "Video analysis and processing pipelines",
        "capabilities": ["video_analysis", "clip_selection", "processing_pipelines"]
    },
    "video-ai-specialist": {
        "description": "Advanced video intelligence systems",
        "capabilities": ["video_intelligence", "content_analysis", "automated_editing"]
    },
    "memory-manager": {
        "description": "Persistent memory and learning systems",
        "capabilities": ["persistence", "learning", "pattern_recognition"]
    },
    "ml-operations-agent": {
        "description": "MLOps and model deployment",
        "capabilities": ["mlops", "model_deployment", "monitoring", "versioning"]
    },
    
    # Infrastructure
    "devops-engineer": {
        "description": "Docker, deployment, and CI/CD",
        "capabilities": ["docker", "deployment", "monitoring", "ci_cd"]
    },
    "database-architect": {
        "description": "Database optimization and scaling",
        "capabilities": ["postgres", "optimization", "scaling", "queries"]
    },
    "performance-optimizer": {
        "description": "System performance and optimization",
        "capabilities": ["caching", "bottlenecks", "resource_utilization"]
    },
    "monitoring-specialist": {
        "description": "Observability and monitoring systems",
        "capabilities": ["observability", "alerts", "metrics", "logging"]
    },
    
    # Quality & Security
    "test-qa-specialist": {
        "description": "Testing and quality assurance",
        "capabilities": ["testing", "integration", "quality_assurance"]
    },
    "security-officer": {
        "description": "Security and compliance",
        "capabilities": ["security", "compliance", "audit", "vulnerability"]
    },
    "code-reviewer": {
        "description": "Code quality and best practices",
        "capabilities": ["code_quality", "best_practices", "standards"]
    },
    "debugging-specialist": {
        "description": "Expert debugging and troubleshooting",
        "capabilities": ["debugging", "error_analysis", "troubleshooting"]
    },
    "quality-assurance-specialist": {
        "description": "QA strategy and automation",
        "capabilities": ["qa_strategy", "test_planning", "automation"]
    },
    
    # Specialized Systems
    "directus-specialist": {
        "description": "Directus CMS and workflows",
        "capabilities": ["cms", "collections", "flows", "mcp_server"]
    },
    "supabase-specialist": {
        "description": "Supabase real-time and edge functions",
        "capabilities": ["realtime", "edge_functions", "rls_policies"]
    },
    "edge-functions-dev": {
        "description": "Serverless and edge computing",
        "capabilities": ["serverless", "webhooks", "real_time_features"]
    },
    "integration-specialist": {
        "description": "Service integration and APIs",
        "capabilities": ["service_integration", "api_connections", "protocols"]
    },
    "integration-engineering-agent": {
        "description": "System integration and middleware",
        "capabilities": ["system_integration", "middleware", "data_flow"]
    },
    
    # UI/UX & Design
    "ui-ux-design-expert": {
        "description": "Design systems and user experience",
        "capabilities": ["design_systems", "accessibility", "user_experience"]
    },
    "tailwind-css-expert": {
        "description": "Tailwind CSS and responsive design",
        "capabilities": ["styling", "responsive", "design_tokens"]
    },
    "shadcnui-builder": {
        "description": "Component libraries and design systems",
        "capabilities": ["components", "radix_ui", "design_systems"]
    },
    
    # Documentation & Communication
    "documentation-expert": {
        "description": "Technical documentation and guides",
        "capabilities": ["technical_docs", "api_reference", "guides"]
    },
    "documentation-specialist": {
        "description": "User documentation and tutorials",
        "capabilities": ["user_docs", "tutorials", "knowledge_base"]
    },
    "context-manager": {
        "description": "State management and continuity",
        "capabilities": ["state_management", "knowledge_graphs", "continuity"]
    },
    
    # Product & Strategy
    "product-strategy-agent": {
        "description": "Product vision and strategy",
        "capabilities": ["product_vision", "roadmap", "market_analysis"]
    },
    "prd-writer": {
        "description": "Requirements and specifications",
        "capabilities": ["requirements", "specifications", "user_stories"]
    },
    "project-manager": {
        "description": "Project planning and coordination",
        "capabilities": ["planning", "coordination", "timeline", "resources"]
    },
    "user-research-agent": {
        "description": "User feedback and research",
        "capabilities": ["user_feedback", "usability", "personas"]
    },
    "competitor-research-agent": {
        "description": "Market and competitive analysis",
        "capabilities": ["market_research", "competitive_analysis", "trends"]
    },
    "research-agent": {
        "description": "General research and analysis",
        "capabilities": ["investigation", "analysis", "synthesis", "reporting"]
    },
    
    # Model Optimization
    "model-selection-optimizer": {
        "description": "Model selection and optimization",
        "capabilities": ["model_selection", "cost_optimization", "performance_tuning"]
    }
}

def get_agent_info(agent_name: str) -> Optional[Dict]:
    """Get information about a specific agent"""
    return AGENT_REGISTRY.get(agent_name)

def list_all_agents() -> List[str]:
    """List all available agents"""
    return list(AGENT_REGISTRY.keys())

def get_agents_by_capability(capability: str) -> List[str]:
    """Find agents with a specific capability"""
    agents = []
    for agent_name, info in AGENT_REGISTRY.items():
        if capability in info.get("capabilities", []):
            agents.append(agent_name)
    return agents

def get_agent_count() -> int:
    """Get total number of agents"""
    return len(AGENT_REGISTRY)

# Export only core functions - executive assistant removed
__all__ = [
    'AGENT_REGISTRY',
    'get_agent_info',
    'list_all_agents',
    'get_agents_by_capability',
    'get_agent_count'
]