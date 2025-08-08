# Auriel AI Agent Hierarchy

## Overview
This document defines the clear hierarchy and responsibilities of all agents in the Auriel AI development team, ensuring efficient collaboration without overlaps.

## Agent Hierarchy Structure

```
┌─────────────────────────────────────────────────────────────┐
│                    STRATEGIC LAYER                          │
├─────────────────────────────────────────────────────────────┤
│  lead-architect                                             │
│  └── System architecture, technology decisions              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    COORDINATION LAYER                       │
├─────────────────────────────────────────────────────────────┤
│  workflow-orchestrator          context-manager             │
│  └── Task routing              └── State & memory          │
│                                                             │
│  ai-ml-engineer                model-selection-optimizer    │
│  └── AI coordination           └── Model efficiency        │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    EXECUTION LAYER                          │
├─────────────────────────────────────────────────────────────┤
│  Development                   Infrastructure               │
│  ├── fullstack-developer      ├── devops-engineer         │
│  ├── database-architect       ├── security-officer        │
│  └── ui-ux-design-expert     └── performance-optimizer    │
│                                                             │
│  Platform Specialists          Quality & Support            │
│  ├── directus-specialist      ├── test-qa-specialist      │
│  ├── supabase-specialist      ├── debugging-specialist    │
│  ├── edge-functions-dev       ├── integration-specialist  │
│  └── video-processor          └── documentation-expert    │
│                                                             │
│  AI Implementation                                          │
│  ├── video-ai-specialist                                   │
│  ├── ml-operations-agent                                   │
│  └── [Specialized AI agents for specific systems]          │
└─────────────────────────────────────────────────────────────┘
```

## Layer Responsibilities

### Strategic Layer
**Purpose**: High-level technical decisions and system architecture

- **lead-architect**: Makes architectural decisions, technology choices, and sets technical standards. Does NOT implement code.

### Coordination Layer
**Purpose**: Task management, state management, and system coordination

- **workflow-orchestrator**: Routes tasks to appropriate agents, manages dependencies, tracks progress. Does NOT implement solutions.
- **context-manager**: Maintains project state, session continuity, and long-term memory. Merged with memory-manager capabilities.
- **ai-ml-engineer**: Coordinates AI system integration and ML pipeline architecture. Does NOT implement individual AI systems.
- **model-selection-optimizer**: Optimizes Claude model usage for efficiency and cost.

### Execution Layer
**Purpose**: Implementation, development, and specialized tasks

#### Development Team
- **fullstack-developer**: Primary developer for end-to-end features (replaces frontend/backend specialists)
- **database-architect**: Database schema design and optimization
- **ui-ux-design-expert**: Design systems and user experience

#### Infrastructure Team
- **devops-engineer**: Infrastructure, deployment, and monitoring
- **security-officer**: Security audits and compliance
- **performance-optimizer**: System optimization and caching

#### Platform Specialists
- **directus-specialist**: Directus CMS and control plane
- **supabase-specialist**: Supabase and real-time features
- **edge-functions-dev**: Serverless and edge computing
- **video-processor**: Video processing and streaming

#### Quality & Support
- **test-qa-specialist**: Testing and quality assurance
- **debugging-specialist**: Troubleshooting and root cause analysis
- **integration-specialist**: Third-party integrations
- **documentation-expert**: Documentation and guides

#### AI Implementation
- **video-ai-specialist**: Video-specific AI implementations
- **ml-operations-agent**: Model deployment and monitoring
- Additional specialized agents for specific AI systems

## Communication Flow

### Top-Down Flow
1. **User Request** → workflow-orchestrator
2. **Task Analysis** → Appropriate coordination agent
3. **Implementation** → Specialist agents
4. **Integration** → Back through coordination layer

### Lateral Communication
- Agents at the same layer can communicate directly
- Cross-layer communication should go through coordination layer
- Context-manager provides state to all agents as needed

## Deprecated Agents
The following agents have been merged or deprecated:
- **frontend-specialist** → Use fullstack-developer
- **backend-specialist** → Use fullstack-developer
- **memory-manager** → Use context-manager

## Best Practices

### Clear Boundaries
- Strategic agents make decisions, not implementations
- Coordination agents route and manage, not execute
- Execution agents implement specific solutions

### Efficient Routing
- Always start with workflow-orchestrator for task routing
- Don't bypass the hierarchy unless explicitly needed
- Use context-manager for all state/memory needs

### Model Usage
- Strategic decisions: Opus 4
- Coordination tasks: Sonnet 4 (Opus 4 for complex)
- Implementation: Sonnet 4 (Opus 4 only when needed)

## Common Workflows

### Feature Development
```
User Request → workflow-orchestrator → fullstack-developer
                                    ↓
                            context-manager (state)
                                    ↓
                            test-qa-specialist
```

### AI System Integration
```
User Request → workflow-orchestrator → ai-ml-engineer
                                    ↓
                        [coordinates multiple agents]
                                    ↓
                    video-ai-specialist + ml-operations-agent
```

### Architecture Change
```
User Request → workflow-orchestrator → lead-architect
                                    ↓
                            context-manager (ADR)
                                    ↓
                    workflow-orchestrator → specialists
```

Remember: This hierarchy ensures efficient collaboration, prevents overlaps, and maintains clear responsibilities across the entire Auriel AI development team.