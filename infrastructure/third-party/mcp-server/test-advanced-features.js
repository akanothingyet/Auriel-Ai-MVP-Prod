#!/usr/bin/env node
/**
 * Test script for Phase 5.2 Advanced MCP Features
 */

import { spawn } from 'child_process';

// Test cases for advanced MCP features
const testCases = [
  {
    name: 'Batch Operations Test',
    request: {
      jsonrpc: '2.0',
      id: 1,
      method: 'tools/call',
      params: {
        name: 'execute_batch_operations',
        arguments: {
          operations: [
            { tool: 'get_system_status', args: { detailed: false } },
            { tool: 'test_database_connection', args: { run_diagnostics: false } }
          ],
          transaction: false
        }
      }
    }
  },
  {
    name: 'Transaction Management Test',
    request: {
      jsonrpc: '2.0',
      id: 2,
      method: 'tools/call',
      params: {
        name: 'execute_transaction',
        arguments: {
          operations: [
            { query: 'SELECT COUNT(*) FROM pg_stat_activity', params: [] },
            { query: 'SELECT version()', params: [] }
          ]
        }
      }
    }
  },
  {
    name: 'Streaming Response Test',
    request: {
      jsonrpc: '2.0',
      id: 3,
      method: 'tools/call',
      params: {
        name: 'start_streaming_response',
        arguments: {
          stream_type: 'analytics',
          filters: { category: 'performance' },
          interval: 2
        }
      }
    }
  },
  {
    name: 'Error Recovery Test',
    request: {
      jsonrpc: '2.0',
      id: 4,
      method: 'tools/call',
      params: {
        name: 'execute_with_retry',
        arguments: {
          tool: 'get_system_status',
          args: { detailed: true },
          max_retries: 2
        }
      }
    }
  }
];

async function runTest(testCase) {
  return new Promise((resolve, reject) => {
    console.log(`\n🧪 Running: ${testCase.name}`);
    
    const mcpServer = spawn('node', ['server-final.js'], {
      stdio: ['pipe', 'pipe', 'pipe']
    });
    
    let output = '';
    let hasResponse = false;
    
    mcpServer.stdout.on('data', (data) => {
      output += data.toString();
      
      // Look for JSON response
      const lines = output.split('\n');
      for (const line of lines) {
        if (line.trim().startsWith('{') && !hasResponse) {
          try {
            const response = JSON.parse(line.trim());
            if (response.jsonrpc && response.id === testCase.request.id) {
              hasResponse = true;
              console.log(`✅ ${testCase.name} - Success`);
              console.log(`📊 Response: ${JSON.stringify(response.result, null, 2)}`);
              mcpServer.kill();
              resolve(response);
              return;
            }
          } catch (e) {
            // Ignore JSON parse errors for non-JSON lines
          }
        }
      }
    });
    
    mcpServer.stderr.on('data', (data) => {
      // Ignore stderr output (server startup messages)
    });
    
    mcpServer.on('close', (code) => {
      if (!hasResponse) {
        console.log(`❌ ${testCase.name} - No response received`);
        resolve(null);
      }
    });
    
    // Send test request
    setTimeout(() => {
      mcpServer.stdin.write(JSON.stringify(testCase.request) + '\n');
    }, 1000);
    
    // Timeout after 8 seconds
    setTimeout(() => {
      if (!hasResponse) {
        mcpServer.kill();
        console.log(`⏰ ${testCase.name} - Timeout`);
        resolve(null);
      }
    }, 8000);
  });
}

async function runAllTests() {
  console.log('🚀 Testing Phase 5.2 Advanced MCP Features\n');
  
  const results = [];
  for (const testCase of testCases) {
    const result = await runTest(testCase);
    results.push({ name: testCase.name, success: result !== null });
  }
  
  console.log('\n📈 Test Results Summary:');
  let passedTests = 0;
  for (const result of results) {
    console.log(`${result.success ? '✅' : '❌'} ${result.name}`);
    if (result.success) passedTests++;
  }
  
  console.log(`\n🎯 Overall: ${passedTests}/${results.length} tests passed`);
  
  if (passedTests === results.length) {
    console.log('🎉 All Phase 5.2 Advanced MCP Features are working correctly!');
  } else {
    console.log('⚠️  Some tests failed. Please check the implementation.');
  }
}

runAllTests().catch(console.error);