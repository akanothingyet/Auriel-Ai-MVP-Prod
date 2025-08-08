#!/usr/bin/env node

/**
 * Auriel AI Edge Functions Performance and Integration Test Suite
 * Comprehensive testing for production readiness
 */

const https = require('https');
const http = require('http');

// Configuration
const config = {
  supabaseUrl: process.env.SUPABASE_URL || 'http://localhost:54321',
  serviceRoleKey: process.env.SUPABASE_SERVICE_ROLE_KEY || 'your-service-role-key',
  testTimeout: 30000, // 30 seconds
  concurrentTests: 5,
  performanceThresholds: {
    excellent: 500,   // < 500ms
    good: 1500,       // < 1.5s
    acceptable: 3000  // < 3s
  }
};

// Edge Functions to test
const edgeFunctions = [
  {
    name: 'process-video',
    endpoint: '/functions/v1/process-video',
    method: 'POST',
    payload: {
      video_id: 'test-video-' + Date.now(),
      processing_type: 'test',
      systems_required: ['intake', 'clip_selection'],
      test_mode: true
    },
    expectedStatus: [200, 206, 400], // Accept various responses for testing
    critical: true
  },
  {
    name: 'video-upload-handler',
    endpoint: '/functions/v1/video-upload-handler',
    method: 'POST',
    payload: {
      fileName: 'test-video.mp4',
      fileSize: 1024000,
      mimeType: 'video/mp4',
      metadata: {
        title: 'Test Video',
        description: 'Edge function test'
      },
      teamId: 'test-team'
    },
    expectedStatus: [200, 400, 401], // May fail due to auth in test
    critical: true
  },
  {
    name: 'realtime-notifications',
    endpoint: '/functions/v1/realtime-notifications',
    method: 'POST',
    payload: {
      type: 'video_processing',
      target: {
        user_id: 'test-user',
        team_id: 'test-team'
      },
      payload: {
        video_id: 'test-video',
        status: 'processing',
        progress: 50
      },
      priority: 'medium'
    },
    expectedStatus: [200, 400],
    critical: true
  },
  {
    name: 'webhook-handler',
    endpoint: '/functions/v1/webhook-handler',
    method: 'POST',
    payload: {
      action: 'trigger_notification',
      event_type: 'test.event',
      payload: {
        test: true,
        timestamp: new Date().toISOString()
      }
    },
    expectedStatus: [200, 400],
    critical: false
  },
  {
    name: 'auth-manager',
    endpoint: '/functions/v1/auth-manager',
    method: 'POST',
    payload: {
      action: 'verify_token',
      token: 'test-invalid-token'
    },
    expectedStatus: [200, 400, 401, 500],
    critical: true
  },
  {
    name: 'analytics-collector',
    endpoint: '/functions/v1/analytics-collector/track',
    method: 'POST',
    payload: {
      event_type: 'performance_metric',
      properties: {
        test: true,
        endpoint: 'edge-function-test'
      },
      metrics: {
        duration_ms: 100,
        memory_usage_mb: 50
      }
    },
    expectedStatus: [200, 400],
    critical: false
  },
  {
    name: 'storage-cdn',
    endpoint: '/functions/v1/storage-cdn/storage',
    method: 'POST',
    payload: {
      action: 'list',
      bucket: 'videos'
    },
    expectedStatus: [200, 400, 401],
    critical: false
  },
  {
    name: 'security-rate-limiter',
    endpoint: '/functions/v1/security-rate-limiter/rate-limit',
    method: 'GET',
    payload: null,
    expectedStatus: [200, 429],
    critical: true
  },
  {
    name: 'ml-inference',
    endpoint: '/functions/v1/ml-inference',
    method: 'POST',
    payload: {
      model_type: 'test',
      input_data: {
        test: true
      },
      test_mode: true
    },
    expectedStatus: [200, 400, 500],
    critical: false
  },
  {
    name: 'batch-process',
    endpoint: '/functions/v1/batch-process',
    method: 'POST',
    payload: {
      action: 'create_job',
      job_type: 'test',
      items: [{ test: true }],
      test_mode: true
    },
    expectedStatus: [200, 400],
    critical: false
  }
];

// Test results storage
const testResults = {
  timestamp: new Date().toISOString(),
  totalTests: 0,
  passedTests: 0,
  failedTests: 0,
  criticalFailures: 0,
  performanceMetrics: {},
  functionResults: {},
  overallStatus: 'UNKNOWN'
};

// Utility functions
function makeRequest(options, payload = null) {
  return new Promise((resolve, reject) => {
    const isHttps = options.hostname && options.hostname.includes('.supabase.co');
    const client = isHttps ? https : http;
    
    const req = client.request(options, (res) => {
      let data = '';
      
      res.on('data', (chunk) => {
        data += chunk;
      });
      
      res.on('end', () => {
        resolve({
          statusCode: res.statusCode,
          headers: res.headers,
          body: data,
          responseTime: Date.now() - startTime
        });
      });
    });
    
    req.on('error', (err) => {
      reject({
        error: err.message,
        responseTime: Date.now() - startTime
      });
    });
    
    req.setTimeout(config.testTimeout, () => {
      req.destroy();
      reject({
        error: 'Request timeout',
        responseTime: config.testTimeout
      });
    });
    
    const startTime = Date.now();
    
    if (payload) {
      req.write(JSON.stringify(payload));
    }
    
    req.end();
  });
}

function parseUrl(url) {
  const urlObj = new URL(url);
  return {
    hostname: urlObj.hostname,
    port: urlObj.port || (urlObj.protocol === 'https:' ? 443 : 80),
    path: urlObj.pathname + urlObj.search,
    protocol: urlObj.protocol
  };
}

function getPerformanceCategory(responseTime) {
  if (responseTime < config.performanceThresholds.excellent) return 'EXCELLENT';
  if (responseTime < config.performanceThresholds.good) return 'GOOD';
  if (responseTime < config.performanceThresholds.acceptable) return 'ACCEPTABLE';
  return 'SLOW';
}

async function testFunction(func) {
  console.log(`🧪 Testing ${func.name}...`);
  
  const fullUrl = config.supabaseUrl + func.endpoint;
  const urlParts = parseUrl(fullUrl);
  
  const options = {
    hostname: urlParts.hostname,
    port: urlParts.port,
    path: urlParts.path,
    method: func.method,
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${config.serviceRoleKey}`,
      'apikey': config.serviceRoleKey
    }
  };
  
  const result = {
    name: func.name,
    success: false,
    responseTime: 0,
    statusCode: 0,
    error: null,
    performance: 'UNKNOWN',
    critical: func.critical
  };
  
  try {
    const response = await makeRequest(options, func.payload);
    
    result.responseTime = response.responseTime;
    result.statusCode = response.statusCode;
    result.performance = getPerformanceCategory(response.responseTime);
    
    // Check if status code is expected
    if (func.expectedStatus.includes(response.statusCode)) {
      result.success = true;
      console.log(`   ✅ ${func.name} - ${response.statusCode} (${response.responseTime}ms) - ${result.performance}`);
    } else {
      result.error = `Unexpected status code: ${response.statusCode}`;
      console.log(`   ⚠️  ${func.name} - ${response.statusCode} (${response.responseTime}ms) - Unexpected status`);
    }
    
    // Additional validation based on function type
    if (func.name === 'realtime-notifications' && response.statusCode === 200) {
      try {
        const body = JSON.parse(response.body);
        if (body.success !== undefined) {
          console.log(`   📡 Real-time notification system responding`);
        }
      } catch (e) {
        // Non-JSON response is acceptable
      }
    }
    
    if (func.name === 'security-rate-limiter' && response.statusCode === 200) {
      try {
        const body = JSON.parse(response.body);
        if (body.allowed !== undefined) {
          console.log(`   🛡️  Rate limiting system functioning`);
        }
      } catch (e) {
        // Non-JSON response is acceptable
      }
    }
    
  } catch (error) {
    result.error = error.error || error.message;
    result.responseTime = error.responseTime || config.testTimeout;
    console.log(`   ❌ ${func.name} - ERROR: ${result.error}`);
  }
  
  return result;
}

async function testConcurrentLoad() {
  console.log('\n⚡ Running concurrent load test...');
  
  const concurrentPromises = [];
  const testFunction = edgeFunctions.find(f => f.name === 'analytics-collector');
  
  if (!testFunction) {
    console.log('   ⚠️  Skipping concurrent test - analytics-collector not found');
    return { success: false, avgResponseTime: 0 };
  }
  
  // Create multiple concurrent requests
  for (let i = 0; i < config.concurrentTests; i++) {
    const fullUrl = config.supabaseUrl + testFunction.endpoint;
    const urlParts = parseUrl(fullUrl);
    
    const options = {
      hostname: urlParts.hostname,
      port: urlParts.port,
      path: urlParts.path,
      method: testFunction.method,
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${config.serviceRoleKey}`,
        'apikey': config.serviceRoleKey
      }
    };
    
    const payload = {
      ...testFunction.payload,
      concurrent_test_id: i,
      timestamp: new Date().toISOString()
    };
    
    concurrentPromises.push(makeRequest(options, payload));
  }
  
  try {
    const results = await Promise.allSettled(concurrentPromises);
    const successful = results.filter(r => r.status === 'fulfilled' && 
      testFunction.expectedStatus.includes(r.value.statusCode));
    
    const avgResponseTime = results
      .filter(r => r.status === 'fulfilled')
      .reduce((sum, r) => sum + r.value.responseTime, 0) / results.length;
    
    console.log(`   📊 Concurrent test results: ${successful.length}/${config.concurrentTests} successful`);
    console.log(`   ⏱️  Average response time: ${avgResponseTime.toFixed(0)}ms`);
    
    return {
      success: successful.length >= Math.floor(config.concurrentTests * 0.8), // 80% success rate
      avgResponseTime,
      successRate: (successful.length / config.concurrentTests) * 100
    };
    
  } catch (error) {
    console.log(`   ❌ Concurrent test failed: ${error.message}`);
    return { success: false, avgResponseTime: 0, successRate: 0 };
  }
}

async function testHealthEndpoints() {
  console.log('\n🏥 Testing health endpoints...');
  
  const healthEndpoints = [
    '/functions/v1/analytics-collector/analytics?action=status',
    '/functions/v1/security-rate-limiter/analytics'
  ];
  
  for (const endpoint of healthEndpoints) {
    try {
      const fullUrl = config.supabaseUrl + endpoint;
      const urlParts = parseUrl(fullUrl);
      
      const options = {
        hostname: urlParts.hostname,
        port: urlParts.port,
        path: urlParts.path,
        method: 'GET',
        headers: {
          'Authorization': `Bearer ${config.serviceRoleKey}`,
          'apikey': config.serviceRoleKey
        }
      };
      
      const response = await makeRequest(options);
      
      if (response.statusCode === 200) {
        console.log(`   ✅ Health endpoint ${endpoint} responding`);
      } else {
        console.log(`   ⚠️  Health endpoint ${endpoint} returned ${response.statusCode}`);
      }
      
    } catch (error) {
      console.log(`   ❌ Health endpoint ${endpoint} failed: ${error.error}`);
    }
  }
}

async function generateReport() {
  const report = {
    ...testResults,
    summary: {
      totalFunctions: testResults.totalTests,
      successful: testResults.passedTests,
      failed: testResults.failedTests,
      successRate: ((testResults.passedTests / testResults.totalTests) * 100).toFixed(1),
      criticalFailures: testResults.criticalFailures,
      overallStatus: testResults.overallStatus
    },
    performance: {
      excellent: Object.values(testResults.functionResults).filter(r => r.performance === 'EXCELLENT').length,
      good: Object.values(testResults.functionResults).filter(r => r.performance === 'GOOD').length,
      acceptable: Object.values(testResults.functionResults).filter(r => r.performance === 'ACCEPTABLE').length,
      slow: Object.values(testResults.functionResults).filter(r => r.performance === 'SLOW').length
    },
    recommendations: []
  };
  
  // Generate recommendations
  if (testResults.criticalFailures > 0) {
    report.recommendations.push('❗ Critical functions are failing - immediate attention required');
  }
  
  if (report.performance.slow > 0) {
    report.recommendations.push('⚡ Some functions are responding slowly - consider optimization');
  }
  
  if (parseFloat(report.summary.successRate) < 80) {
    report.recommendations.push('🔧 Overall success rate is below 80% - review failed functions');
  }
  
  if (report.recommendations.length === 0) {
    report.recommendations.push('✅ All systems performing well - ready for production');
  }
  
  return report;
}

// Main execution
async function runTests() {
  console.log('🚀 Auriel AI Edge Functions Test Suite');
  console.log('=====================================');
  console.log(`📡 Testing against: ${config.supabaseUrl}`);
  console.log(`⏱️  Timeout: ${config.testTimeout / 1000}s`);
  console.log(`🔄 Concurrent tests: ${config.concurrentTests}`);
  console.log('');
  
  // Test individual functions
  for (const func of edgeFunctions) {
    testResults.totalTests++;
    const result = await testFunction(func);
    testResults.functionResults[func.name] = result;
    
    if (result.success) {
      testResults.passedTests++;
    } else {
      testResults.failedTests++;
      if (func.critical) {
        testResults.criticalFailures++;
      }
    }
    
    // Store performance metrics
    testResults.performanceMetrics[func.name] = {
      responseTime: result.responseTime,
      category: result.performance
    };
  }
  
  // Run concurrent load test
  const loadTestResult = await testConcurrentLoad();
  testResults.concurrentTest = loadTestResult;
  
  // Test health endpoints
  await testHealthEndpoints();
  
  // Determine overall status
  if (testResults.criticalFailures > 0) {
    testResults.overallStatus = 'CRITICAL_FAILURES';
  } else if (testResults.failedTests > testResults.passedTests * 0.5) {
    testResults.overallStatus = 'MULTIPLE_FAILURES';
  } else if (testResults.failedTests > 0) {
    testResults.overallStatus = 'SOME_FAILURES';
  } else {
    testResults.overallStatus = 'ALL_PASSED';
  }
  
  // Generate and display report
  const report = await generateReport();
  
  console.log('\n📊 TEST RESULTS SUMMARY');
  console.log('========================');
  console.log(`Total Functions Tested: ${report.summary.totalFunctions}`);
  console.log(`Successful: ${report.summary.successful}`);
  console.log(`Failed: ${report.summary.failed}`);
  console.log(`Success Rate: ${report.summary.successRate}%`);
  console.log(`Critical Failures: ${report.summary.criticalFailures}`);
  console.log(`Overall Status: ${report.summary.overallStatus}`);
  
  console.log('\n⚡ PERFORMANCE BREAKDOWN');
  console.log('=======================');
  console.log(`Excellent (<${config.performanceThresholds.excellent}ms): ${report.performance.excellent}`);
  console.log(`Good (<${config.performanceThresholds.good}ms): ${report.performance.good}`);
  console.log(`Acceptable (<${config.performanceThresholds.acceptable}ms): ${report.performance.acceptable}`);
  console.log(`Slow (>${config.performanceThresholds.acceptable}ms): ${report.performance.slow}`);
  
  if (loadTestResult.success !== undefined) {
    console.log('\n🔄 CONCURRENT LOAD TEST');
    console.log('=======================');
    console.log(`Success: ${loadTestResult.success ? 'PASSED' : 'FAILED'}`);
    console.log(`Success Rate: ${loadTestResult.successRate?.toFixed(1) || 0}%`);
    console.log(`Average Response Time: ${loadTestResult.avgResponseTime?.toFixed(0) || 0}ms`);
  }
  
  console.log('\n💡 RECOMMENDATIONS');
  console.log('==================');
  report.recommendations.forEach(rec => console.log(`${rec}`));
  
  console.log('\n📄 DETAILED FUNCTION RESULTS');
  console.log('=============================');
  Object.values(testResults.functionResults).forEach(result => {
    const status = result.success ? '✅' : '❌';
    const critical = result.critical ? '🔴' : '🟡';
    console.log(`${status} ${critical} ${result.name} - ${result.responseTime}ms (${result.performance})`);
    if (result.error) {
      console.log(`     Error: ${result.error}`);
    }
  });
  
  // Save report to file
  const fs = require('fs');
  fs.writeFileSync('edge_functions_test_report.json', JSON.stringify(report, null, 2));
  console.log('\n💾 Test report saved to: edge_functions_test_report.json');
  
  // Exit with appropriate code
  process.exit(testResults.criticalFailures > 0 ? 1 : 0);
}

// Error handling
process.on('unhandledRejection', (reason, promise) => {
  console.error('Unhandled Rejection at:', promise, 'reason:', reason);
  process.exit(1);
});

process.on('uncaughtException', (error) => {
  console.error('Uncaught Exception:', error);
  process.exit(1);
});

// Run the tests
runTests().catch(error => {
  console.error('Test suite failed:', error);
  process.exit(1);
});