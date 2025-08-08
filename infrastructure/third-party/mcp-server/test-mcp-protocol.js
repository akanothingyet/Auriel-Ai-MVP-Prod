#!/usr/bin/env node

// Test MCP Protocol Communication
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.log('Testing MCP Protocol Communication');
console.log('==================================\n');

// Spawn the MCP server
const server = spawn('node', [join(__dirname, 'mcp-server.js')], {
  stdio: ['pipe', 'pipe', 'pipe'],
  env: { ...process.env }
});

let responseBuffer = '';

// Handle server output
server.stdout.on('data', (data) => {
  responseBuffer += data.toString();
  
  // Try to parse complete JSON messages
  const lines = responseBuffer.split('\n');
  responseBuffer = lines.pop() || '';
  
  for (const line of lines) {
    if (line.trim()) {
      try {
        const response = JSON.parse(line);
        console.log('Response received:', JSON.stringify(response, null, 2));
      } catch (e) {
        console.error('Failed to parse response:', line);
      }
    }
  }
});

server.stderr.on('data', (data) => {
  console.error('Server log:', data.toString().trim());
});

// Test sequence
async function runTests() {
  console.log('1. Sending initialize request...');
  server.stdin.write(JSON.stringify({
    jsonrpc: '2.0',
    method: 'initialize',
    params: {
      protocolVersion: '0.1.0',
      capabilities: {},
      clientInfo: {
        name: 'test-client',
        version: '1.0.0'
      }
    },
    id: 1
  }) + '\n');
  
  await new Promise(resolve => setTimeout(resolve, 500));
  
  console.log('\n2. Listing available tools...');
  server.stdin.write(JSON.stringify({
    jsonrpc: '2.0',
    method: 'tools/list',
    id: 2
  }) + '\n');
  
  await new Promise(resolve => setTimeout(resolve, 500));
  
  console.log('\n3. Testing get_training_videos tool...');
  server.stdin.write(JSON.stringify({
    jsonrpc: '2.0',
    method: 'tools/call',
    params: {
      name: 'get_training_videos',
      arguments: {
        limit: 2
      }
    },
    id: 3
  }) + '\n');
  
  await new Promise(resolve => setTimeout(resolve, 1000));
  
  console.log('\n4. Closing connection...');
  server.stdin.end();
}

// Handle server events
server.on('spawn', () => {
  console.log('MCP server spawned successfully\n');
  setTimeout(runTests, 500);
});

server.on('error', (error) => {
  console.error('Failed to start MCP server:', error);
});

server.on('close', (code) => {
  console.log(`\nServer exited with code ${code}`);
  process.exit(code || 0);
});