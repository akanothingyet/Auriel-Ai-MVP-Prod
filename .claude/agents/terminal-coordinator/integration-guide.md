# Terminal Coordinator Integration Guide

## Quick Start Integration

### 1. Update Workflow Orchestrator

Add to workflow orchestrator's agent registry:

```python
def initialize_agents(self):
    self.agents['terminal-coordinator'] = {
        'name': 'Terminal Coordinator',
        'priority': 'critical',
        'capabilities': [
            'multi-terminal-management',
            'task-routing',
            'conflict-resolution'
        ],
        'invoke': self.invoke_terminal_coordinator
    }
```

### 2. Task Routing Integration

When workflow orchestrator receives a task:

```python
def route_task(self, task):
    # For multi-component tasks, use terminal coordinator
    if task.requires_multiple_domains():
        return self.delegate_to('terminal-coordinator', {
            'task': task,
            'strategy': 'domain-based'
        })
    # For single-domain tasks, direct assignment
    else:
        return self.assign_to_specialist(task)
```

### 3. Context Manager Integration

Share state between terminals:

```python
class ContextManager:
    def sync_with_terminal_coordinator(self):
        # Get terminal states
        terminal_states = self.read_terminal_states()
        
        # Merge contexts
        global_context = self.merge_contexts(terminal_states)
        
        # Broadcast updates
        self.broadcast_context_update(global_context)
```

### 4. Memory Manager Integration

Enable cross-terminal knowledge sharing:

```python
class MemoryManager:
    def share_terminal_knowledge(self, terminal_id, knowledge):
        # Store in shared memory
        self.shared_memory[terminal_id] = knowledge
        
        # Notify coordinator
        self.notify_coordinator({
            'type': 'knowledge_update',
            'terminal': terminal_id,
            'knowledge': knowledge
        })
```

## Communication Protocols

### 1. Task Assignment Protocol

```json
{
  "protocol": "task_assignment",
  "from": "workflow-orchestrator",
  "to": "terminal-coordinator",
  "payload": {
    "task_id": "task-123",
    "type": "feature_implementation",
    "components": ["frontend", "backend", "ai"],
    "priority": "high",
    "deadline": "2024-01-28T18:00:00Z"
  }
}
```

### 2. Status Update Protocol

```json
{
  "protocol": "status_update",
  "from": "terminal-coordinator",
  "to": "workflow-orchestrator",
  "payload": {
    "terminal_id": "auriel-terminal-1",
    "status": "in_progress",
    "task_id": "task-123",
    "progress": 65,
    "eta": "2024-01-28T17:30:00Z"
  }
}
```

### 3. Conflict Resolution Protocol

```json
{
  "protocol": "conflict_detected",
  "from": "terminal-coordinator",
  "to": "workflow-orchestrator",
  "payload": {
    "type": "file_conflict",
    "terminals": ["terminal-1", "terminal-3"],
    "resource": "src/components/Dashboard.tsx",
    "resolution": "terminal-1-priority"
  }
}
```

## File Structure Integration

### State Management
```
.claude/
├── state/
│   ├── workflow-orchestrator/
│   │   └── agents/
│   │       └── terminal-coordinator.json  # Registration
│   ├── terminal-coordinator/
│   │   ├── coordinator.state             # Main state
│   │   ├── terminals/                    # Terminal states
│   │   ├── queues/                       # Message queues
│   │   └── locks/                        # Resource locks
│   └── context-manager/
│       └── global-context.json           # Shared context
```

### Log Integration
```
.claude/logs/
├── workflow-orchestrator/
│   └── terminal-coordination.log
├── terminal-coordinator/
│   ├── main.log
│   ├── terminals/
│   └── queues/
└── integrated-workflow.log              # Combined logs
```

## Best Practices for Integration

### 1. Task Decomposition
When sending tasks to terminal coordinator:
- Break complex tasks into domain-specific subtasks
- Include dependencies between subtasks
- Specify preferred routing strategy

### 2. State Synchronization
- Use event-driven updates for real-time sync
- Implement eventual consistency for non-critical state
- Handle network partitions gracefully

### 3. Error Handling
```python
try:
    result = terminal_coordinator.assign_task(task)
except TerminalOverloadError:
    # Fall back to queue
    task_queue.add(task)
except CoordinatorUnavailableError:
    # Direct assignment bypass
    self.emergency_assignment(task)
```

### 4. Performance Optimization
- Batch similar tasks for the same terminal
- Use terminal affinity for related work
- Monitor and rebalance load periodically

## Testing Integration

### 1. Unit Tests
```bash
# Test coordinator registration
./.claude/tests/test-coordinator-registration.sh

# Test task routing
./.claude/tests/test-task-routing.sh

# Test conflict resolution
./.claude/tests/test-conflict-resolution.sh
```

### 2. Integration Tests
```bash
# Full workflow test
./.claude/tests/test-integrated-workflow.sh

# Multi-terminal simulation
./.claude/tests/test-multi-terminal-coordination.sh
```

### 3. Load Tests
```bash
# Stress test with many tasks
./.claude/tests/load-test-coordinator.sh

# Terminal failure simulation
./.claude/tests/chaos-test-terminals.sh
```

## Monitoring Integration

### Metrics to Track
1. **Task Distribution**: Balance across terminals
2. **Queue Depths**: Monitor for bottlenecks
3. **Conflict Rate**: Frequency of resource conflicts
4. **Terminal Health**: Uptime and performance
5. **Communication Latency**: Inter-agent messaging

### Dashboards
Create monitoring dashboards showing:
- Terminal utilization heatmap
- Task flow visualization
- Queue status indicators
- Error rate trends
- System health overview

## Troubleshooting Common Issues

### 1. Terminal Not Receiving Tasks
- Check registration with orchestrator
- Verify terminal health status
- Review routing configuration

### 2. Deadlocks Between Terminals
- Enable deadlock detection
- Implement timeout mechanisms
- Use hierarchical locking

### 3. State Inconsistency
- Verify sync protocols
- Check network connectivity
- Review conflict resolution logs

### 4. Performance Degradation
- Monitor queue sizes
- Check terminal resource usage
- Review task distribution patterns