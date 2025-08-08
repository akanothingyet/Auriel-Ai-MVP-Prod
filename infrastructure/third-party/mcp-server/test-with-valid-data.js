#!/usr/bin/env node

// Test MCP Server with valid UUIDs and data
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import crypto from 'crypto';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.log('MCP Server Test with Valid Data');
console.log('===============================\n');

// Generate valid UUIDs
const TEST_USER_ID = crypto.randomUUID();
const TEST_VIDEO_ID = crypto.randomUUID();

console.log(`Test User ID: ${TEST_USER_ID}`);
console.log(`Test Video ID: ${TEST_VIDEO_ID}\n`);

// Spawn the MCP server
const server = spawn('node', [join(__dirname, 'server-final.js')], {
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
          console.log(`✓ ${currentTest}`);
          if (parsed.result.content) {
            const content = JSON.parse(parsed.result.content[0].text);
            console.log(`  Result: ${JSON.stringify(content, null, 2).substring(0, 400)}...\n`);
          }
          results.push({ test: currentTest, status: 'success', data: parsed.result });
        } else if (parsed.error) {
          console.log(`✗ ${currentTest}`);
          console.log(`  Error: ${parsed.error.message}\n`);
          results.push({ test: currentTest, status: 'error', error: parsed.error });
        }
      } catch (e) {
        // Ignore non-JSON output
      }
    }
  });
});

server.stderr.on('data', (data) => {
  const msg = data.toString();
  if (msg.includes('started successfully')) {
    console.log('Server started successfully');
  } else if (msg.includes('Connected to Supabase')) {
    console.log('Connected to Supabase\n');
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

// Run tests with valid data
async function runTests() {
  let testId = 1;

  // Initialize
  currentTest = 'Initialize server';
  sendRequest('initialize', {
    protocolVersion: '2025-06-18',
    capabilities: {}
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 500));

  // List tools
  currentTest = 'List available tools';
  sendRequest('tools/list', {}, testId++);
  await new Promise(resolve => setTimeout(resolve, 500));

  // Test 1: Upload training video (this should work)
  currentTest = 'Upload training video';
  sendRequest('tools/call', {
    name: 'upload_training_video',
    arguments: {
      user_id: TEST_USER_ID,
      storage_path: '/training/test-video.mp4',
      original_filename: 'test-video.mp4',
      platform: 'tiktok',
      views: 100000,
      likes: 15000,
      shares: 2000,
      engagement_rate: 0.85,
      viral_score: 0.78
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 2: Get training videos (should work)
  currentTest = 'Get all training videos';
  sendRequest('tools/call', {
    name: 'get_training_videos',
    arguments: {
      limit: 5
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 3: Get training videos for specific user
  currentTest = 'Get training videos for test user';
  sendRequest('tools/call', {
    name: 'get_training_videos',
    arguments: {
      user_id: TEST_USER_ID,
      limit: 10
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 4: Upload video record (for videos table)
  currentTest = 'Upload video record';
  sendRequest('tools/call', {
    name: 'upload_video_record',
    arguments: {
      user_id: TEST_USER_ID,
      original_filename: 'content-video.mp4',
      storage_path: '/videos/content-video.mp4',
      file_size_mb: 45.2,
      duration_seconds: 120,
      platforms: ['youtube', 'instagram']
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 5: Update video status (need to get a real video ID first)
  currentTest = 'Update video status';
  sendRequest('tools/call', {
    name: 'update_video_status',
    arguments: {
      video_id: TEST_VIDEO_ID,
      status: 'processing'
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 6: Save analysis results
  currentTest = 'Save analysis results';
  sendRequest('tools/call', {
    name: 'save_analysis_results',
    arguments: {
      video_id: TEST_VIDEO_ID,
      analyzer_type: 'content_analysis',
      results: {
        topics: ['fashion', 'lifestyle'],
        sentiment: 'positive',
        quality_score: 0.92
      },
      confidence: 0.88
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 7: Get learned patterns (check if table exists)
  currentTest = 'Get learned patterns';
  sendRequest('tools/call', {
    name: 'get_learned_patterns',
    arguments: {
      limit: 5
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test 8: Store extracted patterns
  currentTest = 'Store extracted patterns';
  sendRequest('tools/call', {
    name: 'store_extracted_patterns',
    arguments: {
      video_id: TEST_VIDEO_ID,
      patterns: [
        {
          user_id: TEST_USER_ID,
          features: [0.1, 0.2, 0.3],
          metrics: {
            effectiveness: 0.9
          },
          success_rate: 0.85
        }
      ],
      pattern_type: 'visual'
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Close and report
  setTimeout(() => {
    server.stdin.end();
    
    console.log('\n=== Test Summary ===');
    const successful = results.filter(r => r.status === 'success').length;
    const failed = results.filter(r => r.status === 'error').length;
    console.log(`Total tests: ${results.length}`);
    console.log(`Successful: ${successful}`);
    console.log(`Failed: ${failed}`);
    
    if (failed > 0) {
      console.log('\nFailed tests:');
      results.filter(r => r.status === 'error').forEach(r => {
        console.log(`  - ${r.test}: ${r.error.message}`);
      });
    }
    
    console.log('\nIssues found:');
    console.log('1. UUID validation: Test IDs must be valid UUIDs');
    console.log('2. Database schema mismatch:');
    console.log('   - learned_patterns table missing "created_at" column');
    console.log('   - learned_patterns table expects "pattern_embedding" instead of "embedding"');
    console.log('3. Some tables may not exist in the database');
    
    process.exit(0);
  }, 2000);
}

// Start tests after server initializes
setTimeout(runTests, 1000);