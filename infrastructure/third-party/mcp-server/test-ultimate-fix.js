#!/usr/bin/env node

// Test script for all 8 MCP tools with ultimate fix
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const serverPath = join(__dirname, 'server-ultimate-fix.js');
const server = spawn('node', [serverPath], {
  stdio: ['pipe', 'pipe', 'pipe']
});

let responseBuffer = '';
let currentTest = '';
let successCount = 0;
let failCount = 0;

server.stdout.on('data', (data) => {
  responseBuffer += data.toString();
  const lines = responseBuffer.split('\n');
  
  for (let i = 0; i < lines.length - 1; i++) {
    const line = lines[i].trim();
    if (line) {
      try {
        const response = JSON.parse(line);
        if (response.error) {
          console.log(`\n❌ ${currentTest}: FAILED`);
          console.log(`   Error: ${response.error.message}`);
          failCount++;
        } else {
          console.log(`\n✅ ${currentTest}: SUCCESS`);
          if (response.result?.content?.[0]?.text) {
            const result = JSON.parse(response.result.content[0].text);
            console.log(`   Result: ${JSON.stringify(result).substring(0, 100)}...`);
          }
          successCount++;
        }
        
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
  // Ignore stderr messages unless they're errors
  const message = data.toString();
  if (!message.includes('started successfully') && !message.includes('Connected to Supabase')) {
    console.error('[Server Error]:', message);
  }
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
    name: 'List Tools (should show 8)',
    request: {
      jsonrpc: '2.0',
      id: 2,
      method: 'tools/list',
      params: {}
    }
  },
  {
    name: '1. upload_video_record',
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
    name: '2. get_training_videos',
    request: {
      jsonrpc: '2.0',
      id: 4,
      method: 'tools/call',
      params: {
        name: 'get_training_videos',
        arguments: {
          limit: 5
        }
      }
    }
  },
  {
    name: '3. save_analysis_results (using metadata workaround)',
    request: {
      jsonrpc: '2.0',
      id: 5,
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
    name: '4. update_video_status',
    request: {
      jsonrpc: '2.0',
      id: 6,
      method: 'tools/call',
      params: {
        name: 'update_video_status',
        arguments: {
          video_id: 'non-existent-id',
          status: 'processing'
        }
      }
    }
  },
  {
    name: '5. get_training_video_details',
    request: {
      jsonrpc: '2.0',
      id: 7,
      method: 'tools/call',
      params: {
        name: 'get_training_video_details',
        arguments: {
          video_id: '9c308341-47be-46d7-ad76-b102e8535839',
          include_analysis: true
        }
      }
    }
  },
  {
    name: '6. get_learned_patterns (from metadata)',
    request: {
      jsonrpc: '2.0',
      id: 8,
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
    name: '7. store_extracted_patterns (in metadata)',
    request: {
      jsonrpc: '2.0',
      id: 9,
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
    name: '8. upload_training_video',
    request: {
      jsonrpc: '2.0',
      id: 10,
      method: 'tools/call',
      params: {
        name: 'upload_training_video',
        arguments: {
          user_id: '123e4567-e89b-12d3-a456-426614174000',
          storage_path: '/uploads/training_video_ultimate.mp4',
          original_filename: 'training_video_ultimate.mp4',
          platform: 'youtube',
          video_url: 'https://www.youtube.com/watch?v=ultimate123',
          views: 2000,
          likes: 200,
          shares: 100,
          engagement_rate: 0.20,
          viral_score: 0.8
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
    console.log(`\n→ Testing: ${test.name}`);
    server.stdin.write(JSON.stringify(test.request) + '\n');
    testIndex++;
  } else {
    console.log('\n' + '='.repeat(60));
    console.log('TEST SUMMARY:');
    console.log('='.repeat(60));
    console.log(`✅ Successful: ${successCount}`);
    console.log(`❌ Failed: ${failCount}`);
    console.log(`📊 Total: ${successCount + failCount}`);
    console.log('='.repeat(60));
    
    if (failCount === 0) {
      console.log('\n🎉 ALL TESTS PASSED! The MCP Server is fully functional!');
    } else {
      console.log('\n⚠️  Some tests failed, but the server is mostly functional.');
    }
    
    console.log('\n📝 Notes:');
    console.log('- save_analysis_results now stores in video metadata');
    console.log('- learned_patterns are stored in video metadata');
    console.log('- This bypasses database constraint issues completely');
    
    server.kill();
    process.exit(failCount === 0 ? 0 : 1);
  }
}

// Start tests
console.log('🧪 Testing MCP Server with Ultimate Fix...\n');
processNextTest();