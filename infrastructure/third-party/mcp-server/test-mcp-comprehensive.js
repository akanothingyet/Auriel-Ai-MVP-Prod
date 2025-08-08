#!/usr/bin/env node

// Comprehensive test script for MCP Server tools
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.log('MCP Server Comprehensive Test');
console.log('============================\n');

// Spawn the MCP server
const server = spawn('node', [join(__dirname, 'server.js')], {
  stdio: ['pipe', 'pipe', 'pipe']
});

let currentTest = '';
const results = [];

// Handle server output
server.stdout.on('data', (data) => {
  const lines = data.toString().trim().split('\n');
  lines.forEach(line => {
    if (line.trim()) {
      try {
        const parsed = JSON.parse(line);
        if (parsed.result) {
          console.log(`✓ ${currentTest}: Success`);
          if (parsed.result.tools) {
            console.log(`  Found ${parsed.result.tools.length} tools:`);
            parsed.result.tools.forEach(tool => {
              console.log(`    - ${tool.name}: ${tool.description}`);
            });
          } else if (parsed.result.content) {
            const content = JSON.parse(parsed.result.content[0].text);
            console.log(`  Result: ${JSON.stringify(content, null, 2).substring(0, 200)}...`);
          }
          results.push({ test: currentTest, status: 'passed', data: parsed.result });
        } else if (parsed.error) {
          console.log(`✗ ${currentTest}: Failed`);
          console.log(`  Error: ${parsed.error.message}`);
          results.push({ test: currentTest, status: 'failed', error: parsed.error });
        }
      } catch (e) {
        // Ignore non-JSON output
      }
    }
  });
});

server.stderr.on('data', (data) => {
  // Server logs go to stderr, only show if it's an actual error
  const msg = data.toString();
  if (!msg.includes('started successfully') && !msg.includes('Connected to Supabase')) {
    console.error('Server error:', msg);
  }
});

// Helper function to send request
function sendRequest(method, params, id) {
  const request = {
    jsonrpc: '2.0',
    method,
    params,
    id
  };
  server.stdin.write(JSON.stringify(request) + '\n');
}

// Run comprehensive tests
async function runTests() {
  console.log('Running comprehensive MCP server tests...\n');

  // Test 1: Initialize
  currentTest = 'Initialize';
  sendRequest('initialize', {
    protocolVersion: '2025-06-18',
    capabilities: {}
  }, 1);
  await new Promise(resolve => setTimeout(resolve, 500));

  // Test 2: List available tools
  currentTest = 'List Tools';
  sendRequest('tools/list', {}, 2);
  await new Promise(resolve => setTimeout(resolve, 500));

  // Test 3: Get training videos (no user_id)
  currentTest = 'Get Training Videos (All Users)';
  sendRequest('tools/call', {
    name: 'get_training_videos',
    arguments: { limit: 3 }
  }, 3);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 4: Upload a training video
  currentTest = 'Upload Training Video';
  const testUserId = 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11'; // Example UUID
  sendRequest('tools/call', {
    name: 'upload_training_video',
    arguments: {
      user_id: testUserId,
      storage_path: '/test/videos/sample.mp4',
      original_filename: 'sample_viral_video.mp4',
      platform: 'tiktok',
      views: 150000,
      likes: 25000,
      shares: 5000,
      engagement_rate: 0.85,
      viral_score: 0.92
    }
  }, 4);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 5: Get training videos for specific user
  currentTest = 'Get Training Videos (Specific User)';
  sendRequest('tools/call', {
    name: 'get_training_videos',
    arguments: {
      user_id: testUserId,
      limit: 5
    }
  }, 5);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 6: Get learned patterns
  currentTest = 'Get Learned Patterns';
  sendRequest('tools/call', {
    name: 'get_learned_patterns',
    arguments: {
      pattern_type: 'visual',
      limit: 10
    }
  }, 6);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 7: List resources
  currentTest = 'List Resources';
  sendRequest('resources/list', {}, 7);
  await new Promise(resolve => setTimeout(resolve, 500));

  // Test 8: List prompts
  currentTest = 'List Prompts';
  sendRequest('prompts/list', {}, 8);
  await new Promise(resolve => setTimeout(resolve, 500));

  // Close the server
  server.stdin.end();
  
  setTimeout(() => {
    console.log('\n\nTest Summary:');
    console.log('=============');
    const passed = results.filter(r => r.status === 'passed').length;
    const failed = results.filter(r => r.status === 'failed').length;
    console.log(`Total tests: ${results.length}`);
    console.log(`Passed: ${passed}`);
    console.log(`Failed: ${failed}`);
    
    if (failed > 0) {
      console.log('\nFailed tests:');
      results.filter(r => r.status === 'failed').forEach(r => {
        console.log(`  - ${r.test}: ${r.error.message}`);
      });
    }
    
    console.log('\nMCP Server Capabilities:');
    console.log('- Protocol Version: 2025-06-18');
    console.log('- Server Name: auriel-ai-mcp');
    console.log('- Available Tools: 8');
    console.log('- Database: Supabase');
    console.log('- Tables: training_videos, learned_patterns, analysis_results, videos');
    
    process.exit(failed > 0 ? 1 : 0);
  }, 2000);
}

// Handle server close
server.on('close', (code) => {
  if (code !== 0 && code !== null) {
    console.log(`\nServer exited unexpectedly with code ${code}`);
  }
});

// Start tests after server initializes
setTimeout(runTests, 1000);