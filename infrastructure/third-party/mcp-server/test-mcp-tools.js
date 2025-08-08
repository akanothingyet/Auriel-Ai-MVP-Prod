#!/usr/bin/env node

// Test script for MCP Server tools
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.log('MCP Server Test Script');
console.log('=====================\n');

// Spawn the MCP server
const server = spawn('node', [join(__dirname, 'server.js')], {
  stdio: ['pipe', 'pipe', 'pipe']
});

let testsPassed = 0;
let testsFailed = 0;

// Handle server output
server.stdout.on('data', (data) => {
  const response = data.toString().trim();
  if (response) {
    try {
      const parsed = JSON.parse(response);
      console.log('✓ Received response:', parsed.result ? 'Success' : 'Error');
      if (parsed.result) {
        testsPassed++;
      } else {
        testsFailed++;
        console.log('  Error:', parsed.error);
      }
    } catch (e) {
      console.log('Raw output:', response);
    }
  }
});

server.stderr.on('data', (data) => {
  console.error('Server error:', data.toString());
});

// Run tests
async function runTests() {
  console.log('Testing MCP server tools...\n');

  // Test 1: List available tools
  console.log('Test 1: Listing available tools');
  const listRequest = {
    jsonrpc: '2.0',
    method: 'tools/list',
    id: 1
  };
  server.stdin.write(JSON.stringify(listRequest) + '\n');

  // Wait a bit for response
  await new Promise(resolve => setTimeout(resolve, 500));

  // Test 2: Call a tool (get_training_videos)
  console.log('\nTest 2: Getting training videos');
  const toolRequest = {
    jsonrpc: '2.0',
    method: 'tools/call',
    params: {
      name: 'get_training_videos',
      arguments: {
        limit: 5
      }
    },
    id: 2
  };
  server.stdin.write(JSON.stringify(toolRequest) + '\n');

  // Wait for responses
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Close the server
  server.stdin.end();
  
  setTimeout(() => {
    console.log('\nTest Summary:');
    console.log(`Tests passed: ${testsPassed}`);
    console.log(`Tests failed: ${testsFailed}`);
    
    if (testsFailed > 0) {
      console.log('\nNote: Some tests may fail if Supabase credentials are not configured.');
      console.log('Please update the .env file with your actual Supabase service role key.');
    }
    
    process.exit(testsFailed > 0 ? 1 : 0);
  }, 1500);
}

// Handle server close
server.on('close', (code) => {
  if (code !== 0 && code !== null) {
    console.log(`\nServer exited with code ${code}`);
    console.log('This usually means the Supabase credentials need to be configured.');
    console.log('Please update mcp-server/.env with your actual service role key.');
  }
});

runTests();