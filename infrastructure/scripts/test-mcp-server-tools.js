#!/usr/bin/env node

/**
 * Auriel AI MCP Server Tools Validation Script
 * Tests all 8 specialized MCP server tools for production readiness
 */

import { spawn } from 'child_process';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Test configurations
const TEST_USER_ID = '550e8400-e29b-41d4-a716-446655440000';
const TEST_VIDEO_ID = '550e8400-e29b-41d4-a716-446655440001';

class MCPServerTester {
    constructor() {
        this.serverProcess = null;
        this.testResults = [];
    }

    async startServer() {
        return new Promise((resolve, reject) => {
            console.log('🚀 Starting MCP Server...');
            
            const serverPath = path.join(__dirname, 'mcp-server', 'server.js');
            this.serverProcess = spawn('node', [serverPath], {
                stdio: ['pipe', 'pipe', 'pipe'],
                cwd: path.join(__dirname, 'mcp-server')
            });

            let isReady = false;
            
            this.serverProcess.stderr.on('data', (data) => {
                const output = data.toString();
                console.log(`Server: ${output.trim()}`);
                
                if (output.includes('Auriel MCP Server running') && !isReady) {
                    isReady = true;
                    setTimeout(resolve, 1000); // Give server time to initialize
                }
            });

            this.serverProcess.on('error', reject);
            
            setTimeout(() => {
                if (!isReady) {
                    reject(new Error('Server failed to start within timeout'));
                }
            }, 10000);
        });
    }

    async sendRequest(method, params = {}) {
        return new Promise((resolve, reject) => {
            const request = {
                jsonrpc: '2.0',
                id: Math.random().toString(36).substr(2, 9),
                method,
                params
            };

            let responseData = '';
            
            const timeout = setTimeout(() => {
                reject(new Error(`Request timeout for ${method}`));
            }, 5000);

            const dataHandler = (data) => {
                responseData += data.toString();
                
                try {
                    const response = JSON.parse(responseData.trim());
                    clearTimeout(timeout);
                    this.serverProcess.stdout.removeListener('data', dataHandler);
                    
                    if (response.error) {
                        reject(new Error(`${method}: ${response.error.message}`));
                    } else {
                        resolve(response.result);
                    }
                } catch (e) {
                    // Wait for more data
                }
            };

            this.serverProcess.stdout.on('data', dataHandler);
            
            this.serverProcess.stdin.write(JSON.stringify(request) + '\n');
        });
    }

    async testToolsList() {
        console.log('\n📋 Testing tools/list...');
        
        try {
            const result = await this.sendRequest('tools/list');
            const toolCount = result.tools.length;
            
            console.log(`✅ Found ${toolCount} tools`);
            
            const expectedTools = [
                'upload_video_record',
                'get_training_videos',
                'save_analysis_results',
                'update_video_status',
                'get_training_video_details',
                'get_learned_patterns',
                'store_extracted_patterns',
                'upload_training_video'
            ];

            const foundTools = result.tools.map(tool => tool.name);
            const missingTools = expectedTools.filter(tool => !foundTools.includes(tool));
            
            if (missingTools.length === 0) {
                console.log('✅ All 8 expected tools found');
                this.testResults.push({ test: 'tools/list', status: 'PASS', details: `${toolCount} tools` });
            } else {
                console.log(`❌ Missing tools: ${missingTools.join(', ')}`);
                this.testResults.push({ test: 'tools/list', status: 'FAIL', details: `Missing: ${missingTools.join(', ')}` });
            }

            return result;
        } catch (error) {
            console.log(`❌ Error: ${error.message}`);
            this.testResults.push({ test: 'tools/list', status: 'ERROR', details: error.message });
            throw error;
        }
    }

    async testUploadVideoRecord() {
        console.log('\n📋 Testing upload_video_record...');
        
        try {
            const result = await this.sendRequest('tools/call', {
                name: 'upload_video_record',
                arguments: {
                    user_id: TEST_USER_ID,
                    original_filename: 'test_video.mp4',
                    storage_path: '/test/path/test_video.mp4',
                    file_size_mb: 150.5,
                    duration_seconds: 45,
                    platforms: ['tiktok', 'instagram']
                }
            });

            console.log('✅ Video record uploaded successfully');
            this.testResults.push({ test: 'upload_video_record', status: 'PASS', details: 'Video record created' });
            return result;
        } catch (error) {
            console.log(`❌ Error: ${error.message}`);
            this.testResults.push({ test: 'upload_video_record', status: 'ERROR', details: error.message });
        }
    }

    async testGetTrainingVideos() {
        console.log('\n📋 Testing get_training_videos...');
        
        try {
            const result = await this.sendRequest('tools/call', {
                name: 'get_training_videos',
                arguments: {
                    user_id: TEST_USER_ID
                }
            });

            console.log('✅ Training videos retrieved successfully');
            this.testResults.push({ test: 'get_training_videos', status: 'PASS', details: 'Training videos fetched' });
            return result;
        } catch (error) {
            console.log(`❌ Error: ${error.message}`);
            this.testResults.push({ test: 'get_training_videos', status: 'ERROR', details: error.message });
        }
    }

    async testSaveAnalysisResults() {
        console.log('\n📋 Testing save_analysis_results...');
        
        try {
            const result = await this.sendRequest('tools/call', {
                name: 'save_analysis_results',
                arguments: {
                    video_id: TEST_VIDEO_ID,
                    analyzer_type: 'viral_potential',
                    results: {
                        viral_score: 0.85,
                        hook_strength: 0.92,
                        engagement_prediction: 0.78
                    },
                    confidence: 0.87
                }
            });

            console.log('✅ Analysis results saved successfully');
            this.testResults.push({ test: 'save_analysis_results', status: 'PASS', details: 'Analysis results stored' });
            return result;
        } catch (error) {
            console.log(`❌ Error: ${error.message}`);
            this.testResults.push({ test: 'save_analysis_results', status: 'ERROR', details: error.message });
        }
    }

    async testUpdateVideoStatus() {
        console.log('\n📋 Testing update_video_status...');
        
        try {
            const result = await this.sendRequest('tools/call', {
                name: 'update_video_status',
                arguments: {
                    video_id: TEST_VIDEO_ID,
                    status: 'processing',
                    metadata: {
                        current_stage: 'ai_analysis',
                        progress: 45
                    }
                }
            });

            console.log('✅ Video status updated successfully');
            this.testResults.push({ test: 'update_video_status', status: 'PASS', details: 'Video status updated' });
            return result;
        } catch (error) {
            console.log(`❌ Error: ${error.message}`);
            this.testResults.push({ test: 'update_video_status', status: 'ERROR', details: error.message });
        }
    }

    async testGetLearnedPatterns() {
        console.log('\n📋 Testing get_learned_patterns...');
        
        try {
            const result = await this.sendRequest('tools/call', {
                name: 'get_learned_patterns',
                arguments: {
                    user_id: TEST_USER_ID,
                    pattern_type: 'all',
                    limit: 10
                }
            });

            console.log('✅ Learned patterns retrieved successfully');
            this.testResults.push({ test: 'get_learned_patterns', status: 'PASS', details: 'Patterns retrieved' });
            return result;
        } catch (error) {
            console.log(`❌ Error: ${error.message}`);
            this.testResults.push({ test: 'get_learned_patterns', status: 'ERROR', details: error.message });
        }
    }

    async testStoreExtractedPatterns() {
        console.log('\n📋 Testing store_extracted_patterns...');
        
        try {
            const result = await this.sendRequest('tools/call', {
                name: 'store_extracted_patterns',
                arguments: {
                    video_id: TEST_VIDEO_ID,
                    patterns: [
                        {
                            user_id: TEST_USER_ID,
                            embedding: [0.1, 0.2, 0.3, 0.4],
                            metrics: { viral_score: 0.85 },
                            success_rate: 0.78
                        }
                    ],
                    pattern_type: 'hook_pattern'
                }
            });

            console.log('✅ Extracted patterns stored successfully');
            this.testResults.push({ test: 'store_extracted_patterns', status: 'PASS', details: 'Patterns stored' });
            return result;
        } catch (error) {
            console.log(`❌ Error: ${error.message}`);
            this.testResults.push({ test: 'store_extracted_patterns', status: 'ERROR', details: error.message });
        }
    }

    async testUploadTrainingVideo() {
        console.log('\n📋 Testing upload_training_video...');
        
        try {
            const result = await this.sendRequest('tools/call', {
                name: 'upload_training_video',
                arguments: {
                    user_id: TEST_USER_ID,
                    storage_path: '/training/viral_example.mp4',
                    original_filename: 'viral_example.mp4',
                    platform: 'tiktok',
                    views: 1000000,
                    likes: 85000,
                    shares: 12000,
                    engagement_rate: 0.097,
                    viral_score: 0.92
                }
            });

            console.log('✅ Training video uploaded successfully');
            this.testResults.push({ test: 'upload_training_video', status: 'PASS', details: 'Training video uploaded' });
            return result;
        } catch (error) {
            console.log(`❌ Error: ${error.message}`);
            this.testResults.push({ test: 'upload_training_video', status: 'ERROR', details: error.message });
        }
    }

    async runAllTests() {
        console.log('🧪 AURIEL AI MCP SERVER TOOLS VALIDATION');
        console.log('=========================================');
        
        try {
            await this.startServer();
            
            // Test all tools
            await this.testToolsList();
            await this.testUploadVideoRecord();
            await this.testGetTrainingVideos();
            await this.testSaveAnalysisResults();
            await this.testUpdateVideoStatus();
            await this.testGetLearnedPatterns();
            await this.testStoreExtractedPatterns();
            await this.testUploadTrainingVideo();
            
            this.printSummary();
            
        } catch (error) {
            console.error('\n❌ Test suite failed:', error.message);
        } finally {
            if (this.serverProcess) {
                this.serverProcess.kill();
            }
        }
    }

    printSummary() {
        console.log('\n📊 TEST RESULTS SUMMARY');
        console.log('========================');
        
        const passed = this.testResults.filter(r => r.status === 'PASS').length;
        const failed = this.testResults.filter(r => r.status === 'FAIL').length;
        const errors = this.testResults.filter(r => r.status === 'ERROR').length;
        
        console.log(`✅ PASSED: ${passed}`);
        console.log(`❌ FAILED: ${failed}`);
        console.log(`🚫 ERRORS: ${errors}`);
        console.log(`📊 TOTAL:  ${this.testResults.length}`);
        
        if (failed > 0 || errors > 0) {
            console.log('\n📋 Failed/Error Details:');
            this.testResults
                .filter(r => r.status !== 'PASS')
                .forEach(result => {
                    console.log(`   ${result.status}: ${result.test} - ${result.details}`);
                });
        }
        
        const successRate = (passed / this.testResults.length * 100).toFixed(1);
        console.log(`\n🎯 SUCCESS RATE: ${successRate}%`);
        
        if (successRate >= 100) {
            console.log('\n🚀 ALL MCP SERVER TOOLS ARE OPERATIONAL!');
        } else if (successRate >= 80) {
            console.log('\n⚠️  Most tools working, minor issues detected');
        } else {
            console.log('\n❌ CRITICAL: Multiple tool failures detected');
        }
    }
}

// Run the test suite
const tester = new MCPServerTester();
tester.runAllTests().catch(console.error);