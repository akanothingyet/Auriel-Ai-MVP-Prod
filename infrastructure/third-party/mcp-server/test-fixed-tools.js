#!/usr/bin/env node

// Test script for all 8 MCP tools after fixes
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const serverPath = join(__dirname, 'server-fixed.js');
const server = spawn('node', [serverPath], {
  stdio: ['pipe', 'pipe', 'pipe']
});

let responseBuffer = '';
let currentTest = '';

server.stdout.on('data', (data) => {
  responseBuffer += data.toString();
  const lines = responseBuffer.split('\n');
  
  for (let i = 0; i < lines.length - 1; i++) {
    const line = lines[i].trim();
    if (line) {
      try {
        const response = JSON.parse(line);
        console.log(`\n✓ ${currentTest}:`);
        console.log(JSON.stringify(response, null, 2));
        
        // Process next test after response
        processNextTest();
      } catch (e) {
        console.error('Failed to parse response:', line);
      }
    }
  }
  responseBuffer = lines[lines.length - 1];
});

server.stderr.on('data', (data) => {
  console.error('[Server Error]:', data.toString());
});

const tests = [
  {
    name: 'Initialize',
    request: {
      jsonrpc: '2.0',
      id: 1,
      method: 'initialize',
      params: {}
    }
  },
  {
    name: 'List Tools',
    request: {
      jsonrpc: '2.0',
      id: 2,
      method: 'tools/list',
      params: {}
    }
  },
  {
    name: 'Test 1: Upload Video Record (with auto user creation)',
    request: {
      jsonrpc: '2.0',
      id: 3,
      method: 'tools/call',
      params: {
        name: 'upload_video_record',
        arguments: {
          user_id: '123e4567-e89b-12d3-a456-426614174000',
          original_filename: 'test_video.mp4',
          storage_path: '/uploads/test_video.mp4',
          file_size_mb: 10.5,
          duration_seconds: 120,
          platforms: ['youtube', 'tiktok']
        }
      }
    }
  },
  {
    name: 'Test 2: Save Analysis Results (with valid analyzer type)',
    request: {
      jsonrpc: '2.0',
      id: 4,
      method: 'tools/call',
      params: {
        name: 'save_analysis_results',
        arguments: {
          video_id: '9c308341-47be-46d7-ad76-b102e8535839',
          analyzer_type: 'motion_analysis',
          results: { movements: ['jump', 'spin'], confidence: 0.95 },
          confidence: 0.95
        }
      }
    }
  },
  {
    name: 'Test 3: Update Video Status (with graceful handling)',
    request: {
      jsonrpc: '2.0',
      id: 5,
      method: 'tools/call',
      params: {
        name: 'update_video_status',
        arguments: {
          video_id: 'non-existent-video-id',
          status: 'processing'
        }
      }
    }
  },
  {
    name: 'Test 4: Get Learned Patterns (without created_at)',
    request: {
      jsonrpc: '2.0',
      id: 6,
      method: 'tools/call',
      params: {
        name: 'get_learned_patterns',
        arguments: {
          user_id: '123e4567-e89b-12d3-a456-426614174000',
          pattern_type: 'movement',
          limit: 10
        }
      }
    }
  },
  {
    name: 'Test 5: Store Extracted Patterns (with correct column)',
    request: {
      jsonrpc: '2.0',
      id: 7,
      method: 'tools/call',
      params: {
        name: 'store_extracted_patterns',
        arguments: {
          video_id: '9c308341-47be-46d7-ad76-b102e8535839',
          patterns: [
            {
              user_id: '123e4567-e89b-12d3-a456-426614174000',
              embedding: [0.1, 0.2, 0.3, 0.4],
              metrics: { accuracy: 0.9 },
              success_rate: 0.85
            }
          ],
          pattern_type: 'movement'
        }
      }
    }
  },
  {
    name: 'Test 6: Upload Training Video (with video_url)',
    request: {
      jsonrpc: '2.0',
      id: 8,
      method: 'tools/call',
      params: {
        name: 'upload_training_video',
        arguments: {
          user_id: '123e4567-e89b-12d3-a456-426614174000',
          storage_path: '/uploads/training_video.mp4',
          original_filename: 'training_video.mp4',
          platform: 'youtube',
          video_url: 'https://www.youtube.com/watch?v=test123',
          views: 1000,
          likes: 100,
          shares: 50,
          engagement_rate: 0.15,
          viral_score: 0.7
        }
      }
    }
  }
];

let testIndex = 0;

function processNextTest() {
  if (testIndex < tests.length) {
    const test = tests[testIndex];
    currentTest = test.name;
    console.log(`\n→ Running: ${test.name}`);
    server.stdin.write(JSON.stringify(test.request) + '\n');
    testIndex++;
  } else {
    console.log('\n✅ All tests completed!');
    server.kill();
    process.exit(0);
  }
}

// Start tests
processNextTest();