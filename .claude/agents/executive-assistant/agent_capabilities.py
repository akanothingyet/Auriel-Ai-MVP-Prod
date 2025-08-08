#!/usr/bin/env python3
"""
Agent Capabilities - Centralized agent capability management
"""

from typing import Dict, List, Optional


class AgentCapabilities:
    """Centralized agent capability management - UPDATED with all 38 agents"""
    
    CAPABILITIES = {
        # Architecture & Planning
        "lead-architect": ["system_design", "architecture", "planning", "coordination"],
        "workflow-orchestrator": ["task_routing", "multi_agent", "optimization"],
        "executive-assistant": ["orchestration", "multi_agent", "workflow_management"],
        
        # Development
        "frontend-specialist": ["react", "nextjs", "ui_components", "state_management"],
        "backend-specialist": ["api", "microservices", "database", "server_optimization"],
        "fullstack-developer": ["end_to_end", "feature_implementation", "cross_stack"],
        
        # AI/ML
        "ai-ml-engineer": ["models", "training", "ai_systems", "gpu_optimization"],
        "video-processor": ["video_analysis", "clip_selection", "processing_pipelines"],
        "video-ai-specialist": ["video_intelligence", "content_analysis", "automated_editing"],
        "memory-manager": ["persistence", "learning", "pattern_recognition"],
        "ml-operations-agent": ["mlops", "model_deployment", "monitoring", "versioning"],
        
        # Infrastructure
        "devops-engineer": ["docker", "deployment", "monitoring", "ci_cd"],
        "database-architect": ["postgres", "optimization", "scaling", "queries"],
        "performance-optimizer": ["caching", "bottlenecks", "resource_utilization"],
        "monitoring-specialist": ["observability", "alerts", "metrics", "logging"],
        
        # Quality & Security
        "test-qa-specialist": ["testing", "integration", "quality_assurance"],
        "security-officer": ["security", "compliance", "audit", "vulnerability"],
        "code-reviewer": ["code_quality", "best_practices", "standards"],
        "debugging-specialist": ["debugging", "error_analysis", "troubleshooting"],
        "quality-assurance-specialist": ["qa_strategy", "test_planning", "automation"],
        
        # Specialized Systems
        "directus-specialist": ["cms", "collections", "flows", "mcp_server"],
        "supabase-specialist": ["realtime", "edge_functions", "rls_policies"],
        "edge-functions-dev": ["serverless", "webhooks", "real_time_features"],
        "integration-specialist": ["service_integration", "api_connections", "protocols"],
        "integration-engineering-agent": ["system_integration", "middleware", "data_flow"],
        
        # UI/UX & Design
        "ui-ux-design-expert": ["design_systems", "accessibility", "user_experience"],
        "tailwind-css-expert": ["styling", "responsive", "design_tokens"],
        "shadcnui-builder": ["components", "radix_ui", "design_systems"],
        
        # Documentation & Communication
        "documentation-expert": ["technical_docs", "api_reference", "guides"],
        "documentation-specialist": ["user_docs", "tutorials", "knowledge_base"],
        "context-manager": ["state_management", "knowledge_graphs", "continuity"],
        
        # Product & Strategy
        "product-strategy-agent": ["product_vision", "roadmap", "market_analysis"],
        "prd-writer": ["requirements", "specifications", "user_stories"],
        "project-manager": ["planning", "coordination", "timeline", "resources"],
        "user-research-agent": ["user_feedback", "usability", "personas"],
        "competitor-research-agent": ["market_research", "competitive_analysis", "trends"],
        "research-agent": ["investigation", "analysis", "synthesis", "reporting"],
        
        # Model Optimization
        "model-selection-optimizer": ["model_selection", "cost_optimization", "performance_tuning"]
    }
    
    TERMINAL_ASSIGNMENTS = {
        "T1": ["devops-engineer", "database-architect", "performance-optimizer", "backend-specialist"],
        "T2": ["ai-ml-engineer", "video-processor", "memory-manager", "video-ai-specialist"],
        "T3": ["test-qa-specialist", "code-reviewer", "security-officer", "debugging-specialist"],
        "T4": ["frontend-specialist", "ui-ux-design-expert", "edge-functions-dev", "tailwind-css-expert"],
        "T5": ["directus-specialist", "supabase-specialist", "database-architect", "integration-specialist"],
        "T6": ["documentation-expert", "context-manager", "documentation-specialist", "prd-writer"],
        "T7": ["ui-ux-design-expert", "tailwind-css-expert", "shadcnui-builder"],
        "T8": ["workflow-orchestrator", "lead-architect", "executive-assistant", "project-manager"],
        "T9": ["fullstack-developer", "integration-specialist", "integration-engineering-agent"],
        "T10": ["memory-manager", "performance-optimizer", "monitoring-specialist", "ml-operations-agent"]
    }
    
    @classmethod
    def find_best_agent(cls, requirements: List[str]) -> Optional[str]:
        """Find the best agent for given requirements"""
        best_agent = None
        best_score = 0
        
        for agent, capabilities in cls.CAPABILITIES.items():
            score = sum(1 for req in requirements if req in capabilities)
            if score > best_score:
                best_score = score
                best_agent = agent
        
        return best_agent
    
    @classmethod
    def get_terminal_for_agent(cls, agent: str) -> Optional[str]:
        """Get optimal terminal for an agent"""
        for terminal, agents in cls.TERMINAL_ASSIGNMENTS.items():
            if agent in agents:
                return terminal
        return "T1"  # Default to infrastructure terminal