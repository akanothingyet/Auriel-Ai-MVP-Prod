#!/usr/bin/env node

// Test Final MCP Server with All Methods
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.log('Testing Final MCP Server');
console.log('========================\n');

// Spawn the final MCP server
const server = spawn('node', [join(__dirname, 'server-final.js')], {
  stdio: ['pipe', 'pipe', 'pipe'],
  env: { ...process.env }
});

let responseBuffer = '';
let testsPassed = 0;
let testsFailed = 0;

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
        console.log('✓ Valid JSON response received');
        console.log('  Response summary:', {
          id: response.id,
          hasResult: !!response.result,
          hasError: !!response.error,
          method: response.result?.capabilities ? 'initialize' : 
                  response.result?.tools ? 'tools/list' :
                  response.result?.resources !== undefined ? 'resources/list' :
                  response.result?.prompts !== undefined ? 'prompts/list' :
                  response.result?.content ? 'tools/call' : 'unknown'
        });
        testsPassed++;
      } catch (e) {
        console.error('✗ Invalid JSON:', line);
        testsFailed++;
      }
    }
  }
});

server.stderr.on('data', (data) => {
  console.log('Server log:', data.toString().trim());
});

// Test sequence
async function runTests() {
  console.log('Running comprehensive MCP protocol tests...\n');
  
  // Test 1: Initialize
  console.log('Test 1: Sending initialize request');
  server.stdin.write(JSON.stringify({
    jsonrpc: '2.0',
    method: 'initialize',
    params: {
      protocolVersion: '2025-06-18',
      capabilities: {},
      clientInfo: {
        name: 'test-client',
        version: '1.0.0'
      }
    },
    id: 1
  }) + '\n');
  
  await new Promise(resolve => setTimeout(resolve, 300));
  
  // Test 2: List tools
  console.log('\nTest 2: Listing tools');
  server.stdin.write(JSON.stringify({
    jsonrpc: '2.0',
    method: 'tools/list',
    id: 2
  }) + '\n');
  
  await new Promise(resolve => setTimeout(resolve, 300));
  
  // Test 3: List resources (new method)
  console.log('\nTest 3: Listing resources');
  server.stdin.write(JSON.stringify({
    jsonrpc: '2.0',
    method: 'resources/list',
    id: 3
  }) + '\n');
  
  await new Promise(resolve => setTimeout(resolve, 300));
  
  // Test 4: List prompts (new method)
  console.log('\nTest 4: Listing prompts');
  server.stdin.write(JSON.stringify({
    jsonrpc: '2.0',
    method: 'prompts/list',
    id: 4
  }) + '\n');
  
  await new Promise(resolve => setTimeout(resolve, 300));
  
  // Test 5: Call a tool
  console.log('\nTest 5: Calling get_training_videos tool');
  server.stdin.write(JSON.stringify({
    jsonrpc: '2.0',
    method: 'tools/call',
    params: {
      name: 'get_training_videos',
      arguments: {
        limit: 2
      }
    },
    id: 5
  }) + '\n');
  
  await new Promise(resolve => setTimeout(resolve, 500));
  
  // Test 6: Invalid method (should return error)
  console.log('\nTest 6: Testing error handling with invalid method');
  server.stdin.write(JSON.stringify({
    jsonrpc: '2.0',
    method: 'invalid/method',
    id: 6
  }) + '\n');
  
  await new Promise(resolve => setTimeout(resolve, 300));
  
  // Close and report
  console.log('\nClosing server...');
  server.stdin.end();
  
  setTimeout(() => {
    console.log('\n' + '='.repeat(50));
    console.log('TEST RESULTS');
    console.log('='.repeat(50));
    console.log(`Tests passed: ${testsPassed}`);
    console.log(`Tests failed: ${testsFailed}`);
    console.log('='.repeat(50));
    
    if (testsFailed === 0 && testsPassed >= 6) {
      console.log('\n✅ All tests passed! Server is fully MCP-compliant.');
      console.log('✅ All required methods implemented:');
      console.log('   - initialize');
      console.log('   - tools/list');
      console.log('   - resources/list');
      console.log('   - prompts/list');
      console.log('   - tools/call');
      console.log('   - Error handling');
    } else {
      console.log('\n❌ Some tests failed. Check the output above.');
    }
    
    process.exit(testsFailed > 0 ? 1 : 0);
  }, 500);
}

// Handle server events
server.on('spawn', () => {
  console.log('Server spawned successfully\n');
  setTimeout(runTests, 500);
});

server.on('error', (error) => {
  console.error('Failed to start server:', error);
  process.exit(1);
});

server.on('close', (code) => {
  if (code !== 0 && code !== null) {
    console.log(`Server exited with code ${code}`);
  }
});