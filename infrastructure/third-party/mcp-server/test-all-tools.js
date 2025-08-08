#!/usr/bin/env node

// Comprehensive test for all 8 MCP Server tools
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.log('MCP Server Complete Tool Test');
console.log('=============================\n');

// Color codes for output
const colors = {
  green: '\x1b[32m',
  red: '\x1b[31m',
  yellow: '\x1b[33m',
  blue: '\x1b[34m',
  reset: '\x1b[0m'
};

// Test data
const TEST_USER_ID = 'test-user-' + Date.now();
const TEST_VIDEO_ID = 'test-video-' + Date.now();

// Spawn the MCP server
const server = spawn('node', [join(__dirname, 'server-final.js')], {
  stdio: ['pipe', 'pipe', 'pipe']
});

let currentTest = '';
let currentTool = '';
const results = {
  tools: [],
  tests: []
};

// Handle server output
server.stdout.on('data', (data) => {
  const lines = data.toString().trim().split('\n');
  lines.forEach(line => {
    if (line.trim()) {
      try {
        const parsed = JSON.parse(line);
        if (parsed.result) {
          if (parsed.result.tools) {
            // Store tool list
            results.tools = parsed.result.tools;
            console.log(`${colors.green}✓${colors.reset} Tools List Retrieved`);
            console.log(`  Found ${parsed.result.tools.length} tools\n`);
          } else {
            // Test result
            console.log(`${colors.green}✓${colors.reset} ${currentTest}`);
            if (parsed.result.content) {
              const content = JSON.parse(parsed.result.content[0].text);
              console.log(`  Response: ${JSON.stringify(content, null, 2).substring(0, 300)}...`);
            }
            results.tests.push({
              tool: currentTool,
              test: currentTest,
              status: 'passed',
              data: parsed.result
            });
          }
        } else if (parsed.error) {
          console.log(`${colors.red}✗${colors.reset} ${currentTest}`);
          console.log(`  Error: ${parsed.error.message}`);
          results.tests.push({
            tool: currentTool,
            test: currentTest,
            status: 'failed',
            error: parsed.error
          });
        }
        console.log('');
      } catch (e) {
        // Ignore non-JSON output
      }
    }
  });
});

server.stderr.on('data', (data) => {
  const msg = data.toString();
  if (msg.includes('started successfully')) {
    console.log(`${colors.blue}Server Status:${colors.reset} Started successfully`);
  } else if (msg.includes('Connected to Supabase')) {
    console.log(`${colors.blue}Database:${colors.reset} Connected to Supabase\n`);
  } else if (!msg.includes('Shutting down')) {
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

// Test individual tools
async function testAllTools() {
  console.log(`${colors.yellow}Starting comprehensive tool testing...${colors.reset}\n`);

  let testId = 1;

  // Initialize
  currentTest = 'Server Initialization';
  sendRequest('initialize', {
    protocolVersion: '2025-06-18',
    capabilities: {}
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 500));

  // Get tool list
  currentTest = 'Retrieve Tool List';
  sendRequest('tools/list', {}, testId++);
  await new Promise(resolve => setTimeout(resolve, 500));

  console.log(`${colors.yellow}Testing Individual Tools:${colors.reset}\n`);

  // Tool 1: upload_video_record
  currentTool = 'upload_video_record';
  console.log(`${colors.blue}=== Testing Tool: ${currentTool} ===${colors.reset}`);
  currentTest = 'Create new video record';
  sendRequest('tools/call', {
    name: 'upload_video_record',
    arguments: {
      user_id: TEST_USER_ID,
      original_filename: 'test_video.mp4',
      storage_path: '/storage/videos/test_video.mp4',
      file_size_mb: 25.5,
      duration_seconds: 60,
      platforms: ['tiktok', 'instagram']
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Tool 2: get_training_videos
  currentTool = 'get_training_videos';
  console.log(`${colors.blue}=== Testing Tool: ${currentTool} ===${colors.reset}`);
  
  currentTest = 'Get all training videos (no filters)';
  sendRequest('tools/call', {
    name: 'get_training_videos',
    arguments: {}
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  currentTest = 'Get training videos for specific user';
  sendRequest('tools/call', {
    name: 'get_training_videos',
    arguments: {
      user_id: TEST_USER_ID,
      limit: 5
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Tool 3: save_analysis_results
  currentTool = 'save_analysis_results';
  console.log(`${colors.blue}=== Testing Tool: ${currentTool} ===${colors.reset}`);
  currentTest = 'Save AI analysis results';
  sendRequest('tools/call', {
    name: 'save_analysis_results',
    arguments: {
      video_id: TEST_VIDEO_ID,
      analyzer_type: 'visual_patterns',
      results: {
        detected_objects: ['person', 'product'],
        scene_changes: 5,
        color_palette: ['#FF0000', '#00FF00', '#0000FF']
      },
      confidence: 0.95
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Tool 4: update_video_status
  currentTool = 'update_video_status';
  console.log(`${colors.blue}=== Testing Tool: ${currentTool} ===${colors.reset}`);
  currentTest = 'Update video to processing status';
  sendRequest('tools/call', {
    name: 'update_video_status',
    arguments: {
      video_id: TEST_VIDEO_ID,
      status: 'processing',
      metadata: {
        processor: 'ai-analyzer-v2',
        stage: 'feature_extraction'
      }
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Tool 5: get_training_video_details
  currentTool = 'get_training_video_details';
  console.log(`${colors.blue}=== Testing Tool: ${currentTool} ===${colors.reset}`);
  currentTest = 'Get video details without analysis';
  sendRequest('tools/call', {
    name: 'get_training_video_details',
    arguments: {
      video_id: TEST_VIDEO_ID,
      include_analysis: false
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  currentTest = 'Get video details with analysis';
  sendRequest('tools/call', {
    name: 'get_training_video_details',
    arguments: {
      video_id: TEST_VIDEO_ID,
      include_analysis: true
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Tool 6: get_learned_patterns
  currentTool = 'get_learned_patterns';
  console.log(`${colors.blue}=== Testing Tool: ${currentTool} ===${colors.reset}`);
  
  currentTest = 'Get all learned patterns';
  sendRequest('tools/call', {
    name: 'get_learned_patterns',
    arguments: {}
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  currentTest = 'Get visual patterns for user';
  sendRequest('tools/call', {
    name: 'get_learned_patterns',
    arguments: {
      user_id: TEST_USER_ID,
      pattern_type: 'visual',
      limit: 10
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Tool 7: store_extracted_patterns
  currentTool = 'store_extracted_patterns';
  console.log(`${colors.blue}=== Testing Tool: ${currentTool} ===${colors.reset}`);
  currentTest = 'Store extracted visual patterns';
  sendRequest('tools/call', {
    name: 'store_extracted_patterns',
    arguments: {
      video_id: TEST_VIDEO_ID,
      patterns: [
        {
          user_id: TEST_USER_ID,
          embedding: [0.1, 0.2, 0.3, 0.4, 0.5],
          metrics: {
            engagement_score: 0.85,
            viral_potential: 0.72
          },
          metadata: {
            dominant_colors: ['red', 'blue'],
            object_count: 3
          },
          success_rate: 0.89
        }
      ],
      pattern_type: 'visual'
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Tool 8: upload_training_video
  currentTool = 'upload_training_video';
  console.log(`${colors.blue}=== Testing Tool: ${currentTool} ===${colors.reset}`);
  currentTest = 'Upload training video with full metrics';
  sendRequest('tools/call', {
    name: 'upload_training_video',
    arguments: {
      user_id: TEST_USER_ID,
      storage_path: '/training/videos/viral_sample.mp4',
      original_filename: 'viral_sample.mp4',
      platform: 'tiktok',
      views: 1500000,
      likes: 250000,
      shares: 50000,
      engagement_rate: 0.92,
      viral_score: 0.95
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 1000));

  // Test edge cases
  console.log(`${colors.yellow}Testing Edge Cases:${colors.reset}\n`);

  currentTool = 'edge_cases';
  currentTest = 'Invalid tool name';
  sendRequest('tools/call', {
    name: 'invalid_tool_name',
    arguments: {}
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 500));

  currentTest = 'Missing required parameters';
  sendRequest('tools/call', {
    name: 'save_analysis_results',
    arguments: {
      // Missing required video_id
      analyzer_type: 'test'
    }
  }, testId++);
  await new Promise(resolve => setTimeout(resolve, 500));

  // Close server and generate report
  setTimeout(() => {
    server.stdin.end();
    generateReport();
  }, 2000);
}

// Generate comprehensive report
function generateReport() {
  console.log(`\n${colors.yellow}=== MCP Server Test Report ===${colors.reset}\n`);

  // Tool inventory
  console.log(`${colors.blue}Tool Inventory:${colors.reset}`);
  console.log(`Total tools available: ${results.tools.length}`);
  results.tools.forEach((tool, index) => {
    console.log(`\n${index + 1}. ${colors.green}${tool.name}${colors.reset}`);
    console.log(`   Description: ${tool.description}`);
    console.log(`   Required params: ${JSON.stringify(tool.inputSchema.required || [])}`);
    
    // List all parameters
    if (tool.inputSchema.properties) {
      console.log(`   All parameters:`);
      Object.entries(tool.inputSchema.properties).forEach(([param, schema]) => {
        const required = (tool.inputSchema.required || []).includes(param);
        console.log(`     - ${param} (${schema.type})${required ? ' [REQUIRED]' : ' [OPTIONAL]'}`);
      });
    }
  });

  // Test results summary
  console.log(`\n${colors.blue}Test Results Summary:${colors.reset}`);
  const passed = results.tests.filter(t => t.status === 'passed').length;
  const failed = results.tests.filter(t => t.status === 'failed').length;
  console.log(`Total tests run: ${results.tests.length}`);
  console.log(`${colors.green}Passed: ${passed}${colors.reset}`);
  console.log(`${colors.red}Failed: ${failed}${colors.reset}`);

  // Tool-by-tool results
  console.log(`\n${colors.blue}Tool-by-Tool Results:${colors.reset}`);
  const toolGroups = results.tests.reduce((acc, test) => {
    if (!acc[test.tool]) acc[test.tool] = [];
    acc[test.tool].push(test);
    return acc;
  }, {});

  Object.entries(toolGroups).forEach(([tool, tests]) => {
    const toolPassed = tests.filter(t => t.status === 'passed').length;
    const toolFailed = tests.filter(t => t.status === 'failed').length;
    console.log(`\n${tool}:`);
    console.log(`  Tests: ${tests.length} (${colors.green}${toolPassed} passed${colors.reset}, ${colors.red}${toolFailed} failed${colors.reset})`);
    
    tests.forEach(test => {
      const icon = test.status === 'passed' ? `${colors.green}✓${colors.reset}` : `${colors.red}✗${colors.reset}`;
      console.log(`  ${icon} ${test.test}`);
      if (test.status === 'failed') {
        console.log(`     Error: ${test.error.message}`);
      }
    });
  });

  // Server capabilities
  console.log(`\n${colors.blue}Server Capabilities:${colors.reset}`);
  console.log(`- Protocol Version: 2025-06-18`);
  console.log(`- Server Name: auriel-ai-mcp`);
  console.log(`- Server Version: 1.0.0`);
  console.log(`- Database: Supabase`);
  console.log(`- Tables Accessed: videos, training_videos, analysis_results, learned_patterns`);

  // Final status
  console.log(`\n${colors.yellow}Final Status:${colors.reset} ${failed > 0 ? colors.red + 'FAILED' : colors.green + 'PASSED'}${colors.reset}`);
  
  process.exit(failed > 0 ? 1 : 0);
}

// Handle server errors
server.on('error', (error) => {
  console.error(`${colors.red}Failed to start server:${colors.reset}`, error.message);
  process.exit(1);
});

server.on('close', (code) => {
  if (code !== 0 && code !== null) {
    console.log(`${colors.red}Server exited unexpectedly with code ${code}${colors.reset}`);
  }
});

// Start tests after server initializes
setTimeout(testAllTools, 1000);