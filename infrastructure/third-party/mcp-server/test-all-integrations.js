#!/usr/bin/env node
/**
 * Test All MCP Integrations Including Directus
 */

import { spawn } from 'child_process';

console.log('🧪 Testing All MCP Integrations\n');

// Test configurations
const tests = [
  {
    name: 'Local Unified Server (Basic)',
    command: 'node',
    args: ['server-unified.js'],
    expectedTools: 8
  },
  {
    name: 'Local Unified Server with Directus',
    command: 'node',
    args: ['server-unified-directus.js'],
    expectedTools: 13
  },
  {
    name: 'Docker Container with Directus',
    command: 'docker',
    args: ['exec', '-i', 'auriel-mcp-server', 'node', '/app/server-unified-directus.js'],
    expectedTools: 13
  }
];

async function testMCPServer(config) {
  console.log(`\n📋 Testing: ${config.name}`);
  console.log('─'.repeat(50));

  return new Promise((resolve) => {
    const proc = spawn(config.command, config.args, {
      stdio: ['pipe', 'pipe', 'pipe']
    });

    let testPassed = false;
    let toolCount = 0;
    let connections = {};

    proc.stdout.on('data', (data) => {
      try {
        const lines = data.toString().split('\n').filter(l => l.trim());
        for (const line of lines) {
          const response = JSON.parse(line);
          
          // Check server info
          if (response.result && response.result.serverInfo) {
            console.log(`✅ Server: ${response.result.serverInfo.name}`);
            testPassed = true;
          }
          
          // Check tools
          if (response.result && response.result.tools) {
            toolCount = response.result.tools.length;
            console.log(`✅ Tools available: ${toolCount}`);
            
            // List Directus tools if present
            const directusTools = response.result.tools.filter(t => t.name.startsWith('directus_'));
            if (directusTools.length > 0) {
              console.log(`✅ Directus tools: ${directusTools.length}`);
            }
          }
          
          // Check system status
          if (response.result && response.result.content) {
            try {
              const content = JSON.parse(response.result.content[0].text);
              if (content.connections) {
                connections = content.connections;
                console.log('✅ Connections:');
                Object.entries(connections).forEach(([service, status]) => {
                  const icon = status === 'connected' ? '✅' : '❌';
                  console.log(`   ${icon} ${service}: ${status}`);
                });
              }
            } catch (e) {
              // Not system status
            }
          }
        }
      } catch (e) {
        // Not JSON
      }
    });

    proc.stderr.on('data', (data) => {
      // Log stderr for debugging
    });

    // Send test requests
    setTimeout(() => {
      proc.stdin.write(JSON.stringify({
        jsonrpc: '2.0',
        id: 1,
        method: 'initialize',
        params: {
          protocolVersion: '2025-06-18',
          capabilities: {},
          clientInfo: { name: 'test-client', version: '1.0.0' }
        }
      }) + '\n');
    }, 100);

    setTimeout(() => {
      proc.stdin.write(JSON.stringify({
        jsonrpc: '2.0',
        id: 2,
        method: 'tools/list',
        params: {}
      }) + '\n');
    }, 300);

    setTimeout(() => {
      proc.stdin.write(JSON.stringify({
        jsonrpc: '2.0',
        id: 3,
        method: 'tools/call',
        params: {
          name: 'get_system_status',
          arguments: {}
        }
      }) + '\n');
    }, 500);

    // Check results
    setTimeout(() => {
      proc.kill();
      
      const result = {
        name: config.name,
        passed: testPassed && toolCount === config.expectedTools,
        toolCount,
        connections
      };
      
      if (result.passed) {
        console.log(`\n✅ ${config.name}: PASSED`);
      } else {
        console.log(`\n❌ ${config.name}: FAILED (expected ${config.expectedTools} tools, got ${toolCount})`);
      }
      
      resolve(result);
    }, 1000);
  });
}

async function testHTTPBridge() {
  console.log('\n📋 Testing: HTTP Bridge');
  console.log('─'.repeat(50));

  try {
    const response = await fetch('http://localhost:8765/health');
    if (response.ok) {
      const data = await response.json();
      console.log(`✅ HTTP Bridge: ACTIVE`);
      console.log(`✅ Port: 8765`);
      return { name: 'HTTP Bridge', passed: true };
    }
  } catch (error) {
    console.log(`❌ HTTP Bridge: FAILED - ${error.message}`);
    return { name: 'HTTP Bridge', passed: false };
  }
}

// Run all tests
async function runAllTests() {
  const results = [];

  // Test each MCP server
  for (const test of tests) {
    results.push(await testMCPServer(test));
  }

  // Test HTTP bridge
  results.push(await testHTTPBridge());

  // Summary
  console.log('\n' + '='.repeat(60));
  console.log('📊 INTEGRATION TEST SUMMARY');
  console.log('='.repeat(60));
  
  const passed = results.filter(r => r.passed).length;
  const total = results.length;
  
  results.forEach(result => {
    const icon = result.passed ? '✅' : '❌';
    console.log(`${icon} ${result.name}`);
    if (result.connections) {
      Object.entries(result.connections).forEach(([service, status]) => {
        const serviceIcon = status === 'connected' ? '✅' : '❌';
        console.log(`   ${serviceIcon} ${service}`);
      });
    }
  });
  
  console.log('\n' + '─'.repeat(60));
  console.log(`Total Tests: ${total}`);
  console.log(`Passed: ${passed}`);
  console.log(`Failed: ${total - passed}`);
  
  if (passed === total) {
    console.log('\n🎉 ALL INTEGRATIONS WORKING PERFECTLY!');
    console.log('\nAvailable in Claude Desktop:');
    console.log('- auriel-ai-local (8 tools)');
    console.log('- auriel-ai-directus (13 tools with Directus)');
    console.log('- auriel-ai-docker (13 tools in Docker)');
  } else {
    console.log('\n⚠️  Some integrations need attention.');
  }

  process.exit(passed === total ? 0 : 1);
}

runAllTests().catch(console.error);