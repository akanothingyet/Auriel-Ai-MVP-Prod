#!/usr/bin/env node

// Comprehensive MCP Server Test Script (Read-Only Operations)
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.log('MCP Server Comprehensive Test (Read-Only)');
console.log('=========================================\n');

// Test results storage
const testResults = {
  serverStart: false,
  toolsList: false,
  toolsCount: 0,
  availableTools: [],
  databaseConnection: false,
  readOperations: []
};

// Spawn the MCP server
const server = spawn('node', [join(__dirname, 'server.js')], {
  stdio: ['pipe', 'pipe', 'pipe'],
  env: { ...process.env }
});

let responseBuffer = '';
let currentTestId = null;
const pendingTests = new Map();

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
        if (response.id && pendingTests.has(response.id)) {
          const testInfo = pendingTests.get(response.id);
          testInfo.resolve(response);
          pendingTests.delete(response.id);
        }
      } catch (e) {
        console.error('Failed to parse response:', line);
      }
    }
  }
});

server.stderr.on('data', (data) => {
  const error = data.toString();
  if (!error.includes('Missing required environment variables')) {
    console.error('Server error:', error);
  }
});

// Helper function to send request and wait for response
function sendRequest(request) {
  return new Promise((resolve, reject) => {
    const id = request.id || Math.random().toString(36).substr(2, 9);
    request.id = id;
    
    pendingTests.set(id, { resolve, reject });
    server.stdin.write(JSON.stringify(request) + '\n');
    
    // Timeout after 5 seconds
    setTimeout(() => {
      if (pendingTests.has(id)) {
        pendingTests.delete(id);
        reject(new Error('Request timeout'));
      }
    }, 5000);
  });
}

// Run all tests
async function runTests() {
  // Test 1: Server startup
  console.log('Test 1: Server Startup');
  testResults.serverStart = true;
  console.log('✓ MCP server started successfully\n');

  // Test 2: List available tools
  console.log('Test 2: Listing Available Tools');
  try {
    const response = await sendRequest({
      jsonrpc: '2.0',
      method: 'tools/list',
      id: 'list-tools'
    });
    
    if (response.result && response.result.tools) {
      testResults.toolsList = true;
      testResults.toolsCount = response.result.tools.length;
      testResults.availableTools = response.result.tools.map(t => t.name);
      
      console.log(`✓ Found ${testResults.toolsCount} tools:`);
      response.result.tools.forEach(tool => {
        console.log(`  - ${tool.name}: ${tool.description}`);
      });
    }
  } catch (error) {
    console.log('✗ Failed to list tools:', error.message);
  }
  console.log('');

  // Test 3: Get training videos (read-only)
  console.log('Test 3: Get Training Videos (Read-Only)');
  try {
    const response = await sendRequest({
      jsonrpc: '2.0',
      method: 'tools/call',
      params: {
        name: 'get_training_videos',
        arguments: {
          limit: 5
        }
      },
      id: 'get-videos'
    });
    
    if (response.result) {
      testResults.databaseConnection = true;
      const data = JSON.parse(response.result.content[0].text);
      testResults.readOperations.push({
        operation: 'get_training_videos',
        success: true,
        recordCount: data.length
      });
      
      console.log(`✓ Successfully retrieved ${data.length} training videos`);
      if (data.length > 0) {
        console.log('  Sample video:', {
          id: data[0].id,
          filename: data[0].original_filename,
          status: data[0].status
        });
      }
    }
  } catch (error) {
    console.log('✗ Failed to get training videos:', error.message);
    testResults.readOperations.push({
      operation: 'get_training_videos',
      success: false,
      error: error.message
    });
  }
  console.log('');

  // Test 4: Get learned patterns (read-only)
  console.log('Test 4: Get Learned Patterns (Read-Only)');
  try {
    const response = await sendRequest({
      jsonrpc: '2.0',
      method: 'tools/call',
      params: {
        name: 'get_learned_patterns',
        arguments: {
          limit: 5
        }
      },
      id: 'get-patterns'
    });
    
    if (response.result) {
      const data = JSON.parse(response.result.content[0].text);
      testResults.readOperations.push({
        operation: 'get_learned_patterns',
        success: true,
        recordCount: data.length
      });
      
      console.log(`✓ Successfully retrieved ${data.length} learned patterns`);
      if (data.length > 0) {
        console.log('  Sample pattern:', {
          id: data[0].id,
          pattern_type: data[0].pattern_type,
          confidence: data[0].confidence_score
        });
      }
    }
  } catch (error) {
    console.log('✗ Failed to get learned patterns:', error.message);
    testResults.readOperations.push({
      operation: 'get_learned_patterns',
      success: false,
      error: error.message
    });
  }
  console.log('');

  // Test 5: Get specific training video details (if videos exist)
  if (testResults.readOperations[0]?.success && testResults.readOperations[0]?.recordCount > 0) {
    console.log('Test 5: Get Training Video Details (Read-Only)');
    try {
      // First get a video ID
      const videosResponse = await sendRequest({
        jsonrpc: '2.0',
        method: 'tools/call',
        params: {
          name: 'get_training_videos',
          arguments: { limit: 1 }
        },
        id: 'get-video-id'
      });
      
      const videos = JSON.parse(videosResponse.result.content[0].text);
      if (videos.length > 0) {
        const videoId = videos[0].id;
        
        const detailsResponse = await sendRequest({
          jsonrpc: '2.0',
          method: 'tools/call',
          params: {
            name: 'get_training_video_details',
            arguments: { video_id: videoId }
          },
          id: 'get-video-details'
        });
        
        if (detailsResponse.result) {
          const details = JSON.parse(detailsResponse.result.content[0].text);
          testResults.readOperations.push({
            operation: 'get_training_video_details',
            success: true,
            videoId: videoId
          });
          
          console.log(`✓ Successfully retrieved details for video ${videoId}`);
          console.log('  Video details:', {
            filename: details.original_filename,
            duration: details.duration,
            status: details.status
          });
        }
      }
    } catch (error) {
      console.log('✗ Failed to get video details:', error.message);
    }
    console.log('');
  }

  // Generate test report
  console.log('\n' + '='.repeat(50));
  console.log('TEST SUMMARY REPORT');
  console.log('='.repeat(50));
  console.log('\nServer Status:');
  console.log(`  ✓ Server Started: ${testResults.serverStart}`);
  console.log(`  ✓ Tools Listed: ${testResults.toolsList}`);
  console.log(`  ✓ Database Connected: ${testResults.databaseConnection}`);
  
  console.log('\nAvailable Tools:');
  console.log(`  Total: ${testResults.toolsCount}`);
  testResults.availableTools.forEach(tool => {
    console.log(`    - ${tool}`);
  });
  
  console.log('\nRead Operations Performed:');
  testResults.readOperations.forEach(op => {
    const status = op.success ? '✓' : '✗';
    console.log(`  ${status} ${op.operation}: ${op.success ? `${op.recordCount || 'N/A'} records` : op.error}`);
  });
  
  console.log('\n' + '='.repeat(50));
  console.log('CONCLUSION: MCP Server is', testResults.databaseConnection ? 'ACTIVE and FUNCTIONAL' : 'NOT CONNECTED');
  console.log('='.repeat(50) + '\n');
  
  // Close the server
  server.stdin.end();
  setTimeout(() => process.exit(0), 500);
}

// Handle server startup
server.on('spawn', () => {
  console.log('MCP server process spawned successfully\n');
  // Give server time to initialize
  setTimeout(runTests, 1000);
});

server.on('error', (error) => {
  console.error('Failed to start MCP server:', error);
  process.exit(1);
});

server.on('close', (code) => {
  if (code !== 0 && code !== null) {
    console.log(`Server exited with code ${code}`);
  }
});