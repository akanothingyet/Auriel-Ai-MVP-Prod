#!/usr/bin/env node
/**
 * Auriel AI MCP Server - Minimal Test Version
 * Simplified version for debugging
 */

import dotenv from 'dotenv';
import * as readline from 'readline';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

dotenv.config({ path: join(__dirname, '.env'), silent: true });

// Create readline interface
const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout
});

// Simple tools list
const TOOLS = [
  {
    name: 'test_connection',
    description: 'Test basic MCP server functionality',
    inputSchema: {
      type: 'object',
      properties: {
        message: { type: 'string', description: 'Test message' }
      }
    }
  },
  {
    name: 'get_server_status',
    description: 'Get server status information',
    inputSchema: {
      type: 'object',
      properties: {}
    }
  }
];

// Handle requests
rl.on('line', async (line) => {
  let request;
  let id = null;
  
  try {
    request = JSON.parse(line);
    const { method, params } = request;
    id = request.id;

    let result;

    if (method === 'initialize') {
      result = {
        protocolVersion: '0.1.0',
        capabilities: {
          tools: {}
        },
        serverInfo: {
          name: 'auriel-ai-mcp-minimal',
          version: '1.0.0',
          description: 'Minimal Auriel AI MCP Server for testing'
        }
      };
    } else if (method === 'tools/list') {
      result = {
        tools: TOOLS
      };
    } else if (method === 'tools/call') {
      const { name, arguments: args } = params;

      if (name === 'test_connection') {
        const message = args?.message || 'Hello from MCP Server!';
        result = {
          content: [{
            type: 'text',
            text: JSON.stringify({
              success: true,
              message: message,
              timestamp: new Date().toISOString()
            })
          }]
        };
      } else if (name === 'get_server_status') {
        result = {
          content: [{
            type: 'text',
            text: JSON.stringify({
              success: true,
              status: 'operational',
              tools_available: TOOLS.length,
              database_connected: false,
              uptime: process.uptime()
            })
          }]
        };
      } else {
        throw new Error(`Unknown tool: ${name}`);
      }
    } else {
      throw new Error(`Unknown method: ${method}`);
    }

    // Send response
    const response = {
      jsonrpc: '2.0',
      result,
      id
    };
    
    console.log(JSON.stringify(response));
  } catch (error) {
    const errorResponse = {
      jsonrpc: '2.0',
      error: {
        code: -32603,
        message: error.message
      },
      id: id
    };
    console.log(JSON.stringify(errorResponse));
  }
});

// Log startup
console.error('🚀 Auriel AI MCP Server (Minimal) running on stdio');
console.error('🛠️  Tools available:', TOOLS.length);