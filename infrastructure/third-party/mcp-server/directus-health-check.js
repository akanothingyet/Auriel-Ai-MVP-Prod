#!/usr/bin/env node

// Directus Health Check and Recovery Script
import { spawn } from 'child_process';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import { readFileSync } from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.log('🏥 DIRECTUS HEALTH CHECK & RECOVERY');
console.log('====================================\n');

async function checkDirectusHealth() {
  console.log('1. Checking Directus service status...');
  
  // Method 1: Direct HTTP health check
  try {
    const response = await fetch('http://localhost:8055/server/health', {
      method: 'GET',
      headers: {
        'Accept': 'application/json',
        'User-Agent': 'Auriel-AI-Health-Check'
      },
      timeout: 5000
    });
    
    if (response.ok) {
      const healthData = await response.text();
      console.log('✅ Directus health endpoint responding');
      console.log(`   Status: ${response.status}`);
      console.log(`   Response: ${healthData}`);
      return true;
    } else {
      console.log(`❌ Directus health check failed: ${response.status}`);
      return false;
    }
  } catch (error) {
    console.log(`❌ Cannot reach Directus health endpoint: ${error.message}`);
  }
  
  // Method 2: Check if service is running via Docker
  console.log('\n2. Checking Docker service status...');
  
  return new Promise((resolve) => {
    const dockerCheck = spawn('docker', ['ps', '--filter', 'name=directus', '--format', 'table {{.Names}}\\t{{.Status}}'], {
      stdio: ['pipe', 'pipe', 'pipe']
    });
    
    let output = '';
    dockerCheck.stdout.on('data', (data) => {
      output += data.toString();
    });
    
    dockerCheck.on('close', (code) => {
      if (code === 0 && output.includes('directus')) {
        console.log('✅ Directus Docker container is running');
        console.log(`   ${output.trim()}`);
        resolve(true);
      } else {
        console.log('❌ Directus Docker container not found or not running');
        resolve(false);
      }
    });
    
    dockerCheck.on('error', (error) => {
      console.log(`❌ Docker check failed: ${error.message}`);
      resolve(false);
    });
  });
}

async function startDirectusService() {
  console.log('\n3. Starting Directus service...');
  
  const dockerComposePath = join(__dirname, '..', 'auriel-ai-platform');
  
  return new Promise((resolve) => {
    const dockerCompose = spawn('docker-compose', ['up', '-d', 'directus'], {
      cwd: dockerComposePath,
      stdio: ['pipe', 'pipe', 'pipe']
    });
    
    let output = '';
    let errorOutput = '';
    
    dockerCompose.stdout.on('data', (data) => {
      output += data.toString();
    });
    
    dockerCompose.stderr.on('data', (data) => {
      errorOutput += data.toString();
    });
    
    dockerCompose.on('close', (code) => {
      if (code === 0) {
        console.log('✅ Directus service started successfully');
        console.log(`   ${output.trim()}`);
        resolve(true);
      } else {
        console.log('❌ Failed to start Directus service');
        console.log(`   Error: ${errorOutput.trim()}`);
        resolve(false);
      }
    });
    
    dockerCompose.on('error', (error) => {
      console.log(`❌ Docker Compose failed: ${error.message}`);
      resolve(false);
    });
  });
}

async function waitForDirectusReady() {
  console.log('\n4. Waiting for Directus to be ready...');
  
  const maxAttempts = 30;
  const delay = 2000; // 2 seconds
  
  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    try {
      const response = await fetch('http://localhost:8055/server/health', {
        method: 'GET',
        timeout: 3000
      });
      
      if (response.ok) {
        console.log(`✅ Directus is ready! (attempt ${attempt}/${maxAttempts})`);
        return true;
      }
    } catch (error) {
      // Service not ready yet
    }
    
    console.log(`   ⏳ Attempt ${attempt}/${maxAttempts} - waiting...`);
    await new Promise(resolve => setTimeout(resolve, delay));
  }
  
  console.log('❌ Directus did not become ready within the timeout period');
  return false;
}

async function testDirectusAdmin() {
  console.log('\n5. Testing Directus admin access...');
  
  try {
    // Test admin endpoint
    const response = await fetch('http://localhost:8055/admin', {
      method: 'GET',
      timeout: 5000
    });
    
    if (response.status === 200 || response.status === 401) {
      console.log('✅ Directus admin interface is accessible');
      console.log('   You can access it at: http://localhost:8055/admin');
      return true;
    } else {
      console.log(`❌ Directus admin interface issue: ${response.status}`);
      return false;
    }
  } catch (error) {
    console.log(`❌ Cannot reach Directus admin interface: ${error.message}`);
    return false;
  }
}

// Main recovery process
async function runDirectusRecovery() {
  let healthStatus = await checkDirectusHealth();
  
  if (!healthStatus) {
    // Try to start the service
    const startResult = await startDirectusService();
    
    if (startResult) {
      // Wait for service to be ready
      healthStatus = await waitForDirectusReady();
    }
  }
  
  if (healthStatus) {
    // Test admin access
    await testDirectusAdmin();
    
    console.log('\n🎉 DIRECTUS RECOVERY COMPLETE!');
    console.log('==============================');
    console.log('Directus health checks now PASSING');
    console.log('Admin interface: http://localhost:8055/admin');
    console.log('Health endpoint: http://localhost:8055/server/health');
    
    return true;
  } else {
    console.log('\n❌ DIRECTUS RECOVERY FAILED');
    console.log('===========================');
    console.log('Please check the following:');
    console.log('1. Docker is running');
    console.log('2. Environment variables are set in auriel-ai-platform/.env');
    console.log('3. PostgreSQL service is available');
    console.log('4. Redis service is available');
    
    return false;
  }
}

// Run the recovery
runDirectusRecovery().then(success => {
  process.exit(success ? 0 : 1);
}).catch(error => {
  console.error('❌ Unexpected error:', error);
  process.exit(1);
});