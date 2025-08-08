// Apply pgrep fix before any other imports
import './.pgrep-fix.js';

import express from 'express';
import cors from 'cors';
import bodyParser from 'body-parser';
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { terminateProcess } from './utils/process-manager.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const app = express();
const PORT = process.env.HTTP_PORT || 8765;

// Enable CORS for all origins (configure as needed)
app.use(cors());
app.use(bodyParser.json());

// Store active MCP processes
const mcpProcesses = new Map();

// Create MCP process
function createMCPProcess(sessionId) {
  const mcpPath = process.env.MCP_SERVER_PATH || join(__dirname, 'server-unified-directus.js');
  const proc = spawn('node', [mcpPath], {
    stdio: ['pipe', 'pipe', 'pipe'],
    env: process.env
  });

  const session = {
    process: proc,
    responses: new Map(),
    requestId: 0
  };

  // Handle stdout (responses)
  proc.stdout.on('data', (data) => {
    try {
      const lines = data.toString().split('\n').filter(line => line.trim());
      for (const line of lines) {
        const response = JSON.parse(line);
        if (response.id !== undefined) {
          const resolver = session.responses.get(response.id);
          if (resolver) {
            resolver(response);
            session.responses.delete(response.id);
          }
        }
      }
    } catch (error) {
      console.error('Error parsing MCP response:', error);
    }
  });

  // Handle stderr (logs)
  proc.stderr.on('data', (data) => {
    console.error(`MCP[${sessionId}]:`, data.toString());
  });

  mcpProcesses.set(sessionId, session);
  return session;
}

// Send request to MCP process
async function sendMCPRequest(session, method, params = {}) {
  const requestId = ++session.requestId;
  const request = {
    jsonrpc: '2.0',
    id: requestId,
    method,
    params
  };

  return new Promise((resolve, reject) => {
    session.responses.set(requestId, resolve);
    session.process.stdin.write(JSON.stringify(request) + '\n');

    // Timeout after 30 seconds
    setTimeout(() => {
      if (session.responses.has(requestId)) {
        session.responses.delete(requestId);
        reject(new Error('Request timeout'));
      }
    }, 30000);
  });
}

// API Routes
app.get('/health', (req, res) => {
  res.json({ 
    status: 'healthy', 
    activeSessions: mcpProcesses.size,
    service: 'auriel-mcp-http-bridge' 
  });
});

// Initialize session
app.post('/session/start', async (req, res) => {
  const sessionId = Date.now().toString();
  const session = createMCPProcess(sessionId);

  try {
    // Initialize MCP
    const initResponse = await sendMCPRequest(session, 'initialize');
    res.json({ 
      sessionId, 
      initialized: true,
      serverInfo: initResponse.result.serverInfo 
    });
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// End session
app.post('/session/:sessionId/end', async (req, res) => {
  const { sessionId } = req.params;
  const session = mcpProcesses.get(sessionId);
  
  if (session) {
    await terminateProcess(session.process);
    mcpProcesses.delete(sessionId);
    res.json({ success: true });
  } else {
    res.status(404).json({ error: 'Session not found' });
  }
});

// List tools
app.get('/session/:sessionId/tools', async (req, res) => {
  const { sessionId } = req.params;
  const session = mcpProcesses.get(sessionId);
  
  if (!session) {
    return res.status(404).json({ error: 'Session not found' });
  }

  try {
    const response = await sendMCPRequest(session, 'tools/list');
    res.json(response.result);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Call tool
app.post('/session/:sessionId/tools/call', async (req, res) => {
  const { sessionId } = req.params;
  const { name, arguments: args } = req.body;
  const session = mcpProcesses.get(sessionId);
  
  if (!session) {
    return res.status(404).json({ error: 'Session not found' });
  }

  try {
    const response = await sendMCPRequest(session, 'tools/call', {
      name,
      arguments: args
    });
    res.json(response.result);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
});

// Start server
app.listen(PORT, () => {
  console.log(`MCP HTTP Bridge running on port ${PORT}`);
  console.log(`CORS enabled: ${process.env.ENABLE_CORS || 'true'}`);
});

// Cleanup on exit
process.on('SIGINT', async () => {
  console.log('Shutting down HTTP bridge...');
  for (const [sessionId, session] of mcpProcesses) {
    await terminateProcess(session.process);
  }
  process.exit(0);
});