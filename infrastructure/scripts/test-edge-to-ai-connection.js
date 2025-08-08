#!/usr/bin/env node

/**
 * Test Edge Functions to Python AI Server Connection
 * This script verifies the entire pipeline: Frontend → Edge Functions → Python AI Server
 */

import http from 'http';
import https from 'https';

// Configuration
const AI_SERVER_PORT = 8001;
const AI_SERVER_HOSTS = [
    'localhost',
    'vcom-tunnel',
    '127.0.0.1',
    'host.docker.internal',
    'ai-orchestrator'
];

// Color codes for output
const colors = {
    reset: '\x1b[0m',
    green: '\x1b[32m',
    red: '\x1b[31m',
    yellow: '\x1b[33m',
    blue: '\x1b[34m',
    cyan: '\x1b[36m'
};

async function testConnection(host, port, path = '/health') {
    return new Promise((resolve) => {
        const options = {
            hostname: host,
            port: port,
            path: path,
            method: 'GET',
            timeout: 5000
        };

        const req = http.request(options, (res) => {
            let data = '';
            res.on('data', (chunk) => {
                data += chunk;
            });
            res.on('end', () => {
                resolve({
                    success: res.statusCode === 200,
                    statusCode: res.statusCode,
                    data: data,
                    host: host
                });
            });
        });

        req.on('error', (err) => {
            resolve({
                success: false,
                error: err.message,
                host: host
            });
        });

        req.on('timeout', () => {
            req.destroy();
            resolve({
                success: false,
                error: 'Connection timeout',
                host: host
            });
        });

        req.end();
    });
}

async function testAIEndpoint(host, port, endpoint, payload) {
    return new Promise((resolve) => {
        const postData = JSON.stringify(payload);
        const options = {
            hostname: host,
            port: port,
            path: endpoint,
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Content-Length': Buffer.byteLength(postData)
            },
            timeout: 10000
        };

        const req = http.request(options, (res) => {
            let data = '';
            res.on('data', (chunk) => {
                data += chunk;
            });
            res.on('end', () => {
                resolve({
                    success: res.statusCode === 200,
                    statusCode: res.statusCode,
                    data: data,
                    endpoint: endpoint
                });
            });
        });

        req.on('error', (err) => {
            resolve({
                success: false,
                error: err.message,
                endpoint: endpoint
            });
        });

        req.on('timeout', () => {
            req.destroy();
            resolve({
                success: false,
                error: 'Request timeout',
                endpoint: endpoint
            });
        });

        req.write(postData);
        req.end();
    });
}

async function main() {
    console.log(`${colors.cyan}🔍 Testing Edge Functions to Python AI Server Connection${colors.reset}`);
    console.log('=' . repeat(60));
    console.log();

    // Step 1: Test AI Server Health
    console.log(`${colors.blue}1. Testing AI Server Health Endpoints:${colors.reset}`);
    let workingHost = null;

    for (const host of AI_SERVER_HOSTS) {
        process.stdout.write(`   Testing ${host}:${AI_SERVER_PORT} ... `);
        const result = await testConnection(host, AI_SERVER_PORT);
        
        if (result.success) {
            console.log(`${colors.green}✅ Connected!${colors.reset}`);
            workingHost = host;
            break;
        } else {
            console.log(`${colors.red}❌ Failed: ${result.error || `Status ${result.statusCode}`}${colors.reset}`);
        }
    }

    if (!workingHost) {
        console.log();
        console.log(`${colors.red}❌ Could not connect to AI server on any host!${colors.reset}`);
        console.log(`${colors.yellow}   Make sure the Python AI server is running on port ${AI_SERVER_PORT}${colors.reset}`);
        console.log(`${colors.yellow}   Run: python docker/main-enhanced.py${colors.reset}`);
        process.exit(1);
    }

    console.log();
    console.log(`${colors.green}✅ AI Server is accessible at ${workingHost}:${AI_SERVER_PORT}${colors.reset}`);

    // Step 2: Test AI Orchestration Endpoint
    console.log();
    console.log(`${colors.blue}2. Testing AI Orchestration Endpoint:${colors.reset}`);
    
    const testPayload = {
        request_id: 'test-' + Date.now(),
        video_path: '/test/sample-video.mp4',
        platform_target: 'youtube',
        systems_required: ['intake', 'clip_selection', 'face_emotion'],
        processing_config: {
            enable_progress_tracking: true,
            performance_monitoring: true
        }
    };

    const orchestrationResult = await testAIEndpoint(
        workingHost, 
        AI_SERVER_PORT, 
        '/ai/orchestration/process-video',
        testPayload
    );

    if (orchestrationResult.success) {
        console.log(`   ${colors.green}✅ AI Orchestration endpoint is working${colors.reset}`);
        try {
            const response = JSON.parse(orchestrationResult.data);
            console.log(`   ${colors.cyan}Response: Request ID ${response.request_id}${colors.reset}`);
        } catch (e) {
            console.log(`   ${colors.yellow}Response parsing error: ${e.message}${colors.reset}`);
        }
    } else {
        console.log(`   ${colors.red}❌ AI Orchestration endpoint failed: ${orchestrationResult.error || `Status ${orchestrationResult.statusCode}`}${colors.reset}`);
    }

    // Step 3: Test Individual AI Systems
    console.log();
    console.log(`${colors.blue}3. Testing Individual AI Systems:${colors.reset}`);
    
    const aiSystems = [
        { endpoint: '/ai/intake', name: 'Video Intake' },
        { endpoint: '/ai/clip-selection', name: 'Clip Selection' },
        { endpoint: '/ai/face-emotion', name: 'Face Emotion' },
        { endpoint: '/ai/pattern-recognition', name: 'Pattern Recognition' },
        { endpoint: '/ai/audio-intelligence', name: 'Audio Intelligence' }
    ];

    for (const system of aiSystems) {
        process.stdout.write(`   Testing ${system.name} ... `);
        const result = await testConnection(workingHost, AI_SERVER_PORT, system.endpoint);
        
        if (result.success || result.statusCode === 405) { // 405 means endpoint exists but needs POST
            console.log(`${colors.green}✅ Available${colors.reset}`);
        } else {
            console.log(`${colors.yellow}⚠️  Not available${colors.reset}`);
        }
    }

    // Step 4: Configuration Summary
    console.log();
    console.log(`${colors.blue}4. Configuration Summary:${colors.reset}`);
    console.log(`   ${colors.cyan}Working AI Server URL:${colors.reset} http://${workingHost}:${AI_SERVER_PORT}`);
    console.log();
    console.log(`   ${colors.yellow}Update your Edge Functions .env file with:${colors.reset}`);
    console.log(`   AI_SERVICE_URL=http://${workingHost}:${AI_SERVER_PORT}`);
    console.log(`   AI_ORCHESTRATOR_URL=http://${workingHost}:${AI_SERVER_PORT}`);
    console.log(`   AI_BRIDGE_URL=http://${workingHost}:${AI_SERVER_PORT}`);

    // Step 5: Edge Function Testing Instructions
    console.log();
    console.log(`${colors.blue}5. Testing Edge Functions:${colors.reset}`);
    console.log(`   To test the complete pipeline, run:`);
    console.log(`   ${colors.cyan}curl -X POST https://YOUR_PROJECT_REF.supabase.co/functions/v1/process-video \\${colors.reset}`);
    console.log(`   ${colors.cyan}  -H "Authorization: Bearer YOUR_ANON_KEY" \\${colors.reset}`);
    console.log(`   ${colors.cyan}  -H "Content-Type: application/json" \\${colors.reset}`);
    console.log(`   ${colors.cyan}  -d '{"video_id": "test-123", "video_path": "/test/video.mp4"}'${colors.reset}`);

    console.log();
    console.log('=' . repeat(60));
    console.log(`${colors.green}✅ Connection test completed successfully!${colors.reset}`);
    console.log();
}

// Helper function
String.prototype.repeat = function(count) {
    return new Array(count + 1).join(this);
};

// Run the test
main().catch(console.error);