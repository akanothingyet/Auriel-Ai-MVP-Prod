#!/usr/bin/env node

/**
 * Test script to verify Edge Functions can connect to Python AI server
 * Run this script to test the connection between Supabase Edge Functions and the AI server
 */

const https = require('https');
const http = require('http');

// Configuration
const EDGE_FUNCTIONS_URL = process.env.SUPABASE_URL || 'https://ryaslcbcnlufyrrszusg.supabase.co';
const ANON_KEY = process.env.SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJ5YXNsY2Jjbmx1ZnlycnN6dXNnIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NTMwOTA3OTQsImV4cCI6MjA2ODY2Njc5NH0.E0LRFvYVF2FFqpFiDRs1ZZjSnfxTRrGk34wH2j6Czkg';
const AI_SERVER_URL = 'http://vcom-tunnel:8001';

// Test functions
const tests = [
  {
    name: 'Test AI Server Direct Connection',
    test: async () => {
      console.log('Testing direct connection to AI server...');
      return new Promise((resolve, reject) => {
        const url = new URL(`${AI_SERVER_URL}/health`);
        const client = url.protocol === 'https:' ? https : http;
        
        const req = client.get(url.href, (res) => {
          let data = '';
          res.on('data', chunk => data += chunk);
          res.on('end', () => {
            if (res.statusCode === 200) {
              console.log('✅ AI Server is reachable');
              console.log('Response:', data);
              resolve(true);
            } else {
              console.log(`❌ AI Server returned status ${res.statusCode}`);
              console.log('Response:', data);
              resolve(false);
            }
          });
        });
        
        req.on('error', (err) => {
          console.log('❌ Failed to connect to AI Server');
          console.log('Error:', err.message);
          resolve(false);
        });
        
        req.setTimeout(5000, () => {
          req.destroy();
          console.log('❌ Connection to AI Server timed out');
          resolve(false);
        });
      });
    }
  },
  {
    name: 'Test AI Bridge Edge Function',
    test: async () => {
      console.log('\\nTesting AI Bridge Edge Function...');
      return new Promise((resolve, reject) => {
        const data = JSON.stringify({
          action: 'get_system_health'
        });
        
        const url = new URL(`${EDGE_FUNCTIONS_URL}/functions/v1/ai-bridge`);
        const client = url.protocol === 'https:' ? https : http;
        
        const options = {
          hostname: url.hostname,
          port: url.port,
          path: url.pathname,
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Content-Length': data.length,
            'Authorization': `Bearer ${ANON_KEY}`,
            'apikey': ANON_KEY
          }
        };
        
        const req = client.request(options, (res) => {
          let responseData = '';
          res.on('data', chunk => responseData += chunk);
          res.on('end', () => {
            if (res.statusCode === 200) {
              console.log('✅ AI Bridge Edge Function is working');
              console.log('Response:', responseData.substring(0, 200) + '...');
              resolve(true);
            } else {
              console.log(`❌ AI Bridge returned status ${res.statusCode}`);
              console.log('Response:', responseData);
              resolve(false);
            }
          });
        });
        
        req.on('error', (err) => {
          console.log('❌ Failed to connect to AI Bridge Edge Function');
          console.log('Error:', err.message);
          resolve(false);
        });
        
        req.write(data);
        req.end();
      });
    }
  },
  {
    name: 'Test Process Video Edge Function',
    test: async () => {
      console.log('\\nTesting Process Video Edge Function...');
      return new Promise((resolve, reject) => {
        const data = JSON.stringify({
          video_id: 'test-video-123',
          video_path: '/test/sample.mp4',
          processing_type: 'test',
          systems_required: ['intake']
        });
        
        const url = new URL(`${EDGE_FUNCTIONS_URL}/functions/v1/process-video`);
        const client = url.protocol === 'https:' ? https : http;
        
        const options = {
          hostname: url.hostname,
          port: url.port,
          path: url.pathname,
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Content-Length': data.length,
            'Authorization': `Bearer ${ANON_KEY}`,
            'apikey': ANON_KEY
          }
        };
        
        const req = client.request(options, (res) => {
          let responseData = '';
          res.on('data', chunk => responseData += chunk);
          res.on('end', () => {
            if (res.statusCode === 200 || res.statusCode === 206) {
              console.log('✅ Process Video Edge Function is working');
              console.log('Response:', responseData.substring(0, 200) + '...');
              resolve(true);
            } else {
              console.log(`❌ Process Video returned status ${res.statusCode}`);
              console.log('Response:', responseData);
              resolve(false);
            }
          });
        });
        
        req.on('error', (err) => {
          console.log('❌ Failed to connect to Process Video Edge Function');
          console.log('Error:', err.message);
          resolve(false);
        });
        
        req.write(data);
        req.end();
      });
    }
  }
];

// Run all tests
async function runTests() {
  console.log('🧪 Testing AI Server Connection from Edge Functions\\n');
  console.log('Configuration:');
  console.log(`- Edge Functions URL: ${EDGE_FUNCTIONS_URL}`);
  console.log(`- AI Server URL: ${AI_SERVER_URL}`);
  console.log(`- Using Anon Key: ${ANON_KEY.substring(0, 20)}...`);
  console.log('\\n' + '='.repeat(60) + '\\n');
  
  let passed = 0;
  let failed = 0;
  
  for (const test of tests) {
    console.log(`Running: ${test.name}`);
    console.log('-'.repeat(40));
    
    try {
      const result = await test.test();
      if (result) {
        passed++;
      } else {
        failed++;
      }
    } catch (error) {
      console.log(`❌ Test failed with error: ${error.message}`);
      failed++;
    }
    
    console.log('\\n');
  }
  
  console.log('='.repeat(60));
  console.log(`\\n📊 Test Results: ${passed} passed, ${failed} failed\\n`);
  
  if (failed > 0) {
    console.log('⚠️  Some tests failed. Please check:');
    console.log('1. The Python AI server is running on port 8001');
    console.log('2. The vcom-tunnel hostname is correctly configured');
    console.log('3. Edge Functions have the correct environment variables');
    console.log('4. CORS is properly configured on the AI server');
  } else {
    console.log('✅ All tests passed! Edge Functions can successfully connect to the AI server.');
  }
}

// Run the tests
runTests().catch(console.error);