#!/usr/bin/env node
/**
 * Test Directus MCP Integration
 */

import { spawn } from 'child_process';

console.log('🧪 Testing Directus MCP Integration\n');

const serverPath = './server-unified-directus.js';

async function testDirectusServer() {
  console.log('📋 Testing Directus MCP Server');
  console.log('─'.repeat(40));

  return new Promise((resolve) => {
    const proc = spawn('node', [serverPath], {
      stdio: ['pipe', 'pipe', 'pipe']
    });

    let output = '';
    let errors = '';
    let testResults = {
      initialized: false,
      hasDirectusTools: false,
      statusChecked: false,
      collectionsListed: false
    };

    proc.stdout.on('data', (data) => {
      output += data.toString();
      try {
        const lines = data.toString().split('\n').filter(l => l.trim());
        for (const line of lines) {
          const response = JSON.parse(line);
          
          // Check initialization
          if (response.result && response.result.serverInfo) {
            console.log(`✅ Server: ${response.result.serverInfo.name}`);
            console.log(`✅ Version: ${response.result.serverInfo.version}`);
            testResults.initialized = true;
          }
          
          // Check tools list
          if (response.result && response.result.tools) {
            const directusTools = response.result.tools.filter(t => t.name.startsWith('directus_'));
            if (directusTools.length > 0) {
              console.log(`✅ Directus tools found: ${directusTools.length}`);
              directusTools.forEach(tool => {
                console.log(`   - ${tool.name}: ${tool.description}`);
              });
              testResults.hasDirectusTools = true;
            }
          }
          
          // Check system status response
          if (response.result && response.result.content) {
            const content = JSON.parse(response.result.content[0].text);
            if (content.connections) {
              console.log(`✅ System Status:`);
              console.log(`   - PostgreSQL: ${content.connections.postgresql}`);
              console.log(`   - Supabase: ${content.connections.supabase}`);
              console.log(`   - Directus: ${content.connections.directus}`);
              testResults.statusChecked = true;
            }
            if (Array.isArray(content) && content[0] && content[0].collection) {
              console.log(`✅ Directus collections retrieved: ${content.length} collections`);
              testResults.collectionsListed = true;
            }
          }
        }
      } catch (e) {
        // Not JSON, ignore
      }
    });

    proc.stderr.on('data', (data) => {
      errors += data.toString();
    });

    // Test sequence
    setTimeout(() => {
      // 1. Initialize
      const initRequest = {
        jsonrpc: '2.0',
        id: 1,
        method: 'initialize',
        params: {
          protocolVersion: '2025-06-18',
          capabilities: {},
          clientInfo: { name: 'test-client', version: '1.0.0' }
        }
      };
      proc.stdin.write(JSON.stringify(initRequest) + '\n');
    }, 100);

    setTimeout(() => {
      // 2. List tools
      const toolsRequest = {
        jsonrpc: '2.0',
        id: 2,
        method: 'tools/list',
        params: {}
      };
      proc.stdin.write(JSON.stringify(toolsRequest) + '\n');
    }, 300);

    setTimeout(() => {
      // 3. Get system status
      const statusRequest = {
        jsonrpc: '2.0',
        id: 3,
        method: 'tools/call',
        params: {
          name: 'get_system_status',
          arguments: {}
        }
      };
      proc.stdin.write(JSON.stringify(statusRequest) + '\n');
    }, 500);

    setTimeout(() => {
      // 4. List Directus collections
      const collectionsRequest = {
        jsonrpc: '2.0',
        id: 4,
        method: 'tools/call',
        params: {
          name: 'directus_list_collections',
          arguments: {}
        }
      };
      proc.stdin.write(JSON.stringify(collectionsRequest) + '\n');
    }, 700);

    // Check results
    setTimeout(() => {
      proc.kill();
      
      console.log('\n' + '='.repeat(50));
      console.log('📊 TEST RESULTS');
      console.log('='.repeat(50));
      
      console.log(`Server Initialized: ${testResults.initialized ? '✅' : '❌'}`);
      console.log(`Directus Tools Available: ${testResults.hasDirectusTools ? '✅' : '❌'}`);
      console.log(`System Status Retrieved: ${testResults.statusChecked ? '✅' : '❌'}`);
      console.log(`Directus Collections Listed: ${testResults.collectionsListed ? '✅' : '❌'}`);
      
      const allPassed = Object.values(testResults).every(r => r);
      
      if (allPassed) {
        console.log('\n✅ ALL TESTS PASSED! Directus integration is working.');
      } else {
        console.log('\n⚠️  Some tests failed. Check the configuration.');
        if (errors) {
          console.log('\nServer errors:', errors.substring(0, 500));
        }
      }
      
      resolve(allPassed);
    }, 1500);
  });
}

testDirectusServer().catch(console.error);