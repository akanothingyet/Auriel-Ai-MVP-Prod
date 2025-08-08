# Claude Code Memory System

This directory contains the persistent memory and learning system for the Auriel AI Claude Code agent team.

## Directory Structure

### `/architectural-decisions/`
Architectural Decision Records (ADRs) documenting key technical decisions and their rationale.

### `/learned-patterns/`
JSON files containing recognized patterns and successful solutions:
- `frontend-patterns.json` - React/Next.js patterns
- `backend-patterns.json` - API and server patterns
- `debugging-patterns.json` - Successful debugging approaches
- `optimization-patterns.json` - Performance optimization techniques

### `/project-context/`
Current project state and checkpoints:
- `current-state.json` - Live project state
- `/checkpoints/` - Saved context snapshots

### `/team-knowledge/`
Accumulated team knowledge and best practices:
- `technology-evaluations.md` - Technology assessment outcomes
- `best-practices.md` - Proven development practices
- `common-solutions.md` - Frequently used solutions

### `/model-performance/`
Model selection and performance metrics:
- `task-complexity-analysis.json` - Task complexity patterns
- `model-effectiveness.json` - Model performance tracking
- `routing-patterns.json` - Successful routing decisions

### `/workflow-metrics/`
Workflow performance and optimization data:
- `performance-stats.json` - Agent performance metrics
- `agent-efficiency.json` - Efficiency tracking
- `bottleneck-analysis.json` - Identified bottlenecks

## Usage

The memory system is managed primarily by:
- **memory-manager**: Overall memory operations
- **context-manager**: Project context and checkpoints
- **model-selection-optimizer**: Model performance tracking
- **workflow-orchestrator**: Workflow metrics

All agents can read from memory, but writes should be coordinated through the memory-manager to ensure consistency.