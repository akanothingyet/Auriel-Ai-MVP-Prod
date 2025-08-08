# Observability System Configuration

This project is configured to use the Claude Agents Mastery observability dashboard.

## Dashboard Access

- **Main Dashboard**: http://localhost:3555
- **Backend API**: http://localhost:8080

## Configuration

The auriel-ai-mvp project hooks are configured to send telemetry data to the main observability system running on port 3555.

### Key Files:

1. **Hooks** (in `.claude/hooks/`):
   - `session_start.py` - Tracks session initialization
   - `pre_tool_use.py` - Security checks before tool execution
   - `post_tool_use.py` - Logs tool usage

2. **Utils** (in `.claude/hooks/utils/`):
   - `base_logger.py` - Base logging functionality
   - `observability_client.py` - Client for sending telemetry
   - `telemetry.py` - Telemetry collection utilities

3. **Configuration** (`.claude/.env`):
   - `OBSERVABILITY_ENABLED=true`
   - `OBSERVABILITY_HOST=http://localhost:8080`
   - `ENGINEER_NAME=Tony`

## Starting the Observability System

The observability system should already be running. If not:

```bash
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\CLAUDE_AGENTS_MASTERY-observability"
start_observability.bat
```

## Testing

To test the integration:

```bash
cd "C:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp"
claude "show me the README file"
```

Then check the dashboard at http://localhost:3555 to see:
- Real-time events
- Tool usage metrics
- Session information
- Security events

## Features

The dashboard provides:
- **Real-time monitoring** of Claude Code activities
- **Security checks** blocking dangerous commands
- **Tool usage analytics**
- **Session tracking**
- **Performance metrics**
- **Error tracking**

## Notes

- The duplicate observability frontend that was on port 3558 has been removed
- All telemetry data is now sent to the main dashboard on port 3555
- The hooks include security features that block dangerous operations
