#!/usr/bin/env node
/**
 * Test MCP Integration - Validates all MCP server connections
 */

import { spawn } from 'child_process';

console.log('🧪 Testing MCP Server Integration\n');

// Test configurations
const tests = [
  {
    name: 'Local Unified Server',
    command: 'node',
    args: ['server-unified.js'],
    cwd: process.cwd()
  },
  {
    name: 'Docker Container Server',
    command: 'docker',
    args: ['exec', '-i', 'auriel-mcp-server', 'node', '/app/server-unified.js']
  }
];

async function testMCPServer(config) {
  console.log(`\n📋 Testing: ${config.name}`);
  console.log('─'.repeat(40));

  return new Promise((resolve) => {
    const proc = spawn(config.command, config.args, {
      cwd: config.cwd,
      stdio: ['pipe', 'pipe', 'pipe']
    });

    let output = '';
    let errors = '';
    let testPassed = false;

    proc.stdout.on('data', (data) => {
      output += data.toString();
      try {
        const lines = data.toString().split('\n').filter(l => l.trim());
        for (const line of lines) {
          const response = JSON.parse(line);
          if (response.result && response.result.serverInfo) {
            console.log(`✅ Server Info: ${response.result.serverInfo.name} v${response.result.serverInfo.version}`);
            console.log(`✅ Protocol: ${response.result.protocolVersion}`);
            console.log(`✅ Tools Available: ${response.result.capabilities.tools ? 'Yes' : 'No'}`);
            testPassed = true;
          }
        }
      } catch (e) {
        // Not JSON, ignore
      }
    });

    proc.stderr.on('data', (data) => {
      errors += data.toString();
    });

    // Send initialize request
    const initRequest = {
      jsonrpc: '2.0',
      id: 1,
      method: 'initialize',
      params: {
        protocolVersion: '2025-06-18',
        capabilities: {},
        clientInfo: {
          name: 'test-client',
          version: '1.0.0'
        }
      }
    };

    proc.stdin.write(JSON.stringify(initRequest) + '\n');

    // Send tools/list request
    setTimeout(() => {
      const toolsRequest = {
        jsonrpc: '2.0',
        id: 2,
        method: 'tools/list',
        params: {}
      };
      proc.stdin.write(JSON.stringify(toolsRequest) + '\n');
    }, 100);

    // Check results after delay
    setTimeout(() => {
      proc.kill();
      
      if (testPassed) {
        console.log(`✅ ${config.name}: PASSED`);
      } else {
        console.log(`❌ ${config.name}: FAILED`);
        if (errors) {
          console.log('Errors:', errors.substring(0, 200));
        }
      }
      resolve(testPassed);
    }, 1000);
  });
}

async function testHTTPBridge() {
  console.log('\n📋 Testing: HTTP Bridge');
  console.log('─'.repeat(40));

  try {
    const response = await fetch('http://localhost:8765/health');
    if (response.ok) {
      const data = await response.json();
      console.log(`✅ HTTP Bridge: ACTIVE`);
      console.log(`✅ Service: ${data.service}`);
      console.log(`✅ Active Sessions: ${data.activeSessions}`);
      return true;
    }
  } catch (error) {
    console.log(`❌ HTTP Bridge: FAILED - ${error.message}`);
    return false;
  }
  return false;
}

// Run all tests
async function runTests() {
  const results = [];

  // Test each MCP server
  for (const test of tests) {
    results.push(await testMCPServer(test));
  }

  // Test HTTP bridge
  results.push(await testHTTPBridge());

  // Summary
  console.log('\n' + '='.repeat(50));
  console.log('📊 TEST SUMMARY');
  console.log('='.repeat(50));
  
  const passed = results.filter(r => r).length;
  const total = results.length;
  
  console.log(`Total Tests: ${total}`);
  console.log(`Passed: ${passed}`);
  console.log(`Failed: ${total - passed}`);
  
  if (passed === total) {
    console.log('\n✅ ALL TESTS PASSED! MCP Integration is working correctly.');
  } else {
    console.log('\n⚠️  Some tests failed. Please check the configuration.');
  }

  process.exit(passed === total ? 0 : 1);
}

runTests().catch(console.error);