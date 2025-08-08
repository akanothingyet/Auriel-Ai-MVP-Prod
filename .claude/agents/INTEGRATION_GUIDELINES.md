# Agent Integration Guidelines

## Overview
This document provides guidelines for integrating agents within the Auriel AI ecosystem, ensuring smooth collaboration between simple and advanced agent systems.

## Agent Types

### 1. Simple Agents
- **Structure**: Single `.md` file
- **Location**: `.claude/agents/[agent-name].md`
- **Use Case**: Focused, single-purpose tasks
- **Example**: `debugging-specialist.md`, `code-reviewer.md`

### 2. Advanced Agent Systems
- **Structure**: Directory with multiple components
- **Location**: `.claude/agents/[agent-name]/`
- **Use Case**: Complex orchestration, multi-component systems
- **Example**: `executive-assistant/`

## Integration Patterns

### 1. Agent Communication
```python
# Direct agent invocation (via Task tool)
Task(
    description="Review code changes",
    prompt="Please review the recent changes in src/",
    subagent_type="code-reviewer"
)

# Orchestrated execution (via Executive Assistant)
from executive_assistant import ExecutiveAssistant
assistant = ExecutiveAssistant()
task = assistant.decompose_task(
    "Implement new feature with testing",
    ["frontend", "backend", "testing"]
)
```

### 2. Capability Declaration
Every agent must declare its capabilities in the agent definition:
```yaml
---
name: agent-name
description: Clear description of agent purpose
tools: List, Of, Required, Tools
---
```

### 3. Advanced Agent Requirements
For directory-based agents:
```
agent-name/
├── README.md              # Required: Usage and integration guide
├── agent-name.md          # Required: Standard agent definition
├── __init__.py           # Recommended: Python package marker
├── core_module.py        # Core implementation
└── tests/                # Recommended: Agent-specific tests
```

## Best Practices

### 1. Dependency Management
- Minimize external dependencies
- Document all required packages in agent README
- Use standard library when possible
- Check parent requirements.txt before adding new dependencies

### 2. Error Handling
```python
# Good: Specific error handling with context
try:
    result = process_task(task)
except SpecificError as e:
    logger.error(f"Failed to process task {task.id}: {e}")
    return {"status": "failed", "error": str(e), "task_id": task.id}

# Bad: Generic catch-all
try:
    result = process_task(task)
except:
    return None
```

### 3. State Management
- Use executive assistant for cross-agent state
- Keep agent-specific state isolated
- Implement proper cleanup on failure
- Don't rely on /tmp for persistent storage

### 4. Performance Considerations
- Implement timeouts for long-running operations
- Use async operations where appropriate
- Cache expensive computations
- Monitor resource usage

## Integration Checklist

### For Simple Agents
- [ ] Agent definition file created (`.md`)
- [ ] Tools listed match actual usage
- [ ] Description clearly states capabilities
- [ ] No hardcoded paths or credentials

### For Advanced Agents
- [ ] Directory structure follows guidelines
- [ ] README.md includes integration examples
- [ ] Python imports work correctly
- [ ] Unit tests provided
- [ ] No conflicts with existing agents
- [ ] Executive Assistant can route to agent

## Common Pitfalls to Avoid

1. **Circular Dependencies**: Don't have agents depend on each other directly
2. **Resource Hogging**: Implement proper resource limits
3. **State Pollution**: Keep agent state isolated
4. **Tool Misuse**: Only request tools actually needed
5. **Poor Error Messages**: Provide context in error reporting

## Testing Integration

### 1. Unit Testing
```python
def test_agent_routing():
    """Test that agent can be routed to by executive assistant"""
    from executive_assistant import AgentCapabilities
    
    agent = AgentCapabilities.find_best_agent(["debugging", "testing"])
    assert agent == "debugging-specialist"
```

### 2. Integration Testing
```python
def test_multi_agent_workflow():
    """Test complex workflow across multiple agents"""
    # Test that agents can work together
    pass
```

## Monitoring and Observability

1. **Logging**: Use structured logging with agent context
2. **Metrics**: Track execution time, success rate, resource usage
3. **Tracing**: Implement request tracing for multi-agent workflows
4. **Health Checks**: Provide health endpoints for advanced agents

## Version Compatibility

- Maintain backward compatibility when updating agents
- Use semantic versioning for advanced agents
- Document breaking changes in CHANGELOG
- Test against other dependent agents

## Security Considerations

1. Never hardcode credentials
2. Validate all inputs
3. Implement rate limiting for resource-intensive operations
4. Follow principle of least privilege for tool access
5. Audit agent actions in production

## Support and Maintenance

- Document known issues in agent README
- Provide troubleshooting guide
- Include contact information for agent maintainer
- Regular review and updates

Remember: The goal is seamless collaboration. Each agent should enhance the team's capabilities without introducing complexity or conflicts.