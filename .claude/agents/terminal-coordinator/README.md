# Terminal Coordinator Agent

## Overview

The Terminal Coordinator is a critical orchestration agent designed to manage multi-terminal Claude workflows for the Auriel AI platform. It ensures efficient resource utilization, prevents conflicts, and maintains system coherence across parallel development sessions.

## Key Features

### 1. Multi-Terminal Management
- **Dynamic Terminal Assignment**: Intelligently assigns terminals to specific domains (frontend, backend, AI, infrastructure)
- **Load Balancing**: Distributes tasks based on terminal availability and specialization
- **Resource Isolation**: Prevents conflicts by managing file locks and resource allocation

### 2. Health Monitoring
- **Real-time Health Checks**: Monitors terminal responsiveness and performance
- **Automatic Recovery**: Detects and recovers from terminal failures
- **Performance Metrics**: Tracks CPU, memory, and task completion rates

### 3. Communication Hub
- **Message Routing**: Efficiently routes messages between terminals
- **Queue Management**: Handles asynchronous communication with priority queues
- **State Synchronization**: Maintains consistency across all terminals

### 4. Conflict Prevention
- **File Lock Management**: Prevents simultaneous edits to the same files
- **Change Coordination**: Announces changes before modifications
- **Deadlock Detection**: Identifies and resolves circular dependencies

## Architecture

### Terminal Domains

```yaml
frontend:
  agents: [ui-ux-design-expert, react-nextjs-specialist]
  focus: auriel-ai-dashboard-v0-ui-dev/

backend:
  agents: [directus-specialist, database-architect]
  focus: directus/, sql/

ai_systems:
  agents: [ai-ml-engineer, model-selection-optimizer]
  focus: src/agents/ai_ml/

infrastructure:
  agents: [devops-engineer, performance-optimizer]
  focus: docker/, infrastructure/
```

### Communication Flow

```
Terminal 1 ──┐
Terminal 2 ──┼── Terminal Coordinator ── Workflow Orchestrator
Terminal 3 ──┤         │
Terminal 4 ──┘         └── Context Manager
```

## Usage

### Starting the Coordinator

```bash
# Start with default settings (4 terminals)
./.claude/scripts/start-terminal-coordinator.sh

# Start with custom terminal count
MAX_TERMINALS=8 ./.claude/scripts/start-terminal-coordinator.sh
```

### Checking Health

```bash
# Check coordinator health
./.claude/agents/terminal-coordinator/health

# View coordinator status
cat ./.claude/state/terminal-coordinator/coordinator.state | jq
```

### Terminal Operations

#### Assigning a Task to a Terminal
```json
{
  "action": "assign_task",
  "task": {
    "id": "task-123",
    "type": "ui_update",
    "description": "Update dashboard components",
    "files": ["dashboard.tsx", "components/chart.tsx"]
  },
  "routing_strategy": "domain"
}
```

#### Checking Terminal Status
```json
{
  "action": "get_terminal_status",
  "terminal_id": "auriel-terminal-1"
}
```

#### Broadcasting a Message
```json
{
  "action": "broadcast",
  "message": {
    "type": "system_update",
    "content": "Database migration starting",
    "priority": "high"
  }
}
```

## Integration

### With Workflow Orchestrator
The Terminal Coordinator receives high-level tasks from the Workflow Orchestrator and breaks them down into terminal-specific assignments.

### With Context Manager
Synchronizes global state and context across all terminals to ensure consistency.

### With Memory Manager
Shares cached results and learned patterns across terminals for efficiency.

## Best Practices

### 1. Task Assignment
- Assign related tasks to the same terminal for efficiency
- Use domain-based routing for specialized tasks
- Fall back to load-balanced routing for general tasks

### 2. Resource Management
- Monitor terminal health regularly
- Redistribute tasks from overloaded terminals
- Keep at least one terminal idle for urgent tasks

### 3. Conflict Prevention
- Always acquire locks before modifying shared resources
- Announce major changes to all terminals
- Use atomic operations for critical updates

### 4. Performance Optimization
- Batch similar tasks together
- Share computed results across terminals
- Clean up completed tasks regularly

## Troubleshooting

### Terminal Not Responding
1. Check terminal health: `./.claude/agents/terminal-coordinator/health`
2. View terminal logs: `cat ./.claude/logs/terminal-coordinator/*.log`
3. Force restart terminal: Update status in state file

### Deadlock Detected
1. Identify locked resources: Check `./.claude/state/terminal-coordinator/locks/`
2. Force release locks: Remove lock files
3. Restart affected terminals

### Queue Overflow
1. Check queue sizes: `ls -la ./.claude/state/terminal-coordinator/queues/`
2. Process or clear old messages
3. Increase queue size limits in config.json

## Configuration

Key configuration options in `config.json`:

- `max_terminals`: Maximum number of concurrent terminals
- `health_check_interval`: How often to check terminal health (seconds)
- `sync_interval`: How often to synchronize state (seconds)
- `queue_size_limit`: Maximum messages in each queue
- `recovery_timeout`: Time to wait before declaring terminal dead (seconds)

## Monitoring

### Metrics Tracked
- Terminal response time
- Task completion rate
- Queue processing latency
- Resource utilization
- Error rates

### Log Locations
- Coordinator logs: `./.claude/logs/terminal-coordinator/`
- Terminal logs: `./.claude/logs/terminal-coordinator/terminals/`
- Queue logs: `./.claude/logs/terminal-coordinator/queues/`

## Development

### Extending the Coordinator

1. **Adding New Domains**: Update `domain_assignments` in config.json
2. **Custom Routing**: Implement new strategies in the routing logic
3. **New Health Metrics**: Add to the health monitoring configuration
4. **Integration Points**: Add new agent integrations in the config

### Testing

```bash
# Test health endpoint
./.claude/agents/terminal-coordinator/health

# Test message routing
echo '{"action": "test_routing"}' > ./.claude/state/terminal-coordinator/queues/task_queue.json

# Test terminal assignment
./.claude/scripts/test-terminal-assignment.sh
```

## Security Considerations

1. **Terminal Isolation**: Each terminal operates in its own context
2. **Resource Limits**: Enforced CPU and memory limits per terminal
3. **Access Control**: Restricted cross-terminal file access
4. **Audit Logging**: All terminal operations are logged

## Future Enhancements

1. **Auto-scaling**: Dynamic terminal creation based on workload
2. **ML-based Routing**: Learn optimal task assignments over time
3. **Distributed Coordination**: Support for remote terminals
4. **Visual Dashboard**: Real-time terminal status visualization