# Intensive AI Systems Load Test Report

**Generated:** 2025-07-27 11:35:13
**Test Type:** intensive_100_users_25_jobs
**Session ID:** load_test_100u_25j_1753633925

## Test Configuration

- **Concurrent Users:** 100
- **Video Processing Jobs:** 25
- **Test Duration:** 187.29137516021729 seconds
- **Users with Jobs:** 25
- **Average Jobs per Active User:** 1.00

## Overall Performance Results

| Metric | Value | Status |
|--------|--------|--------|
| **Overall Result** | FAILED | ❌ FAILED |
| **Total Requests** | 120 | - |
| **Successful Requests** | 0 | - |
| **Failed Requests** | 120 | - |
| **Success Rate** | 0.00% | ⚠️ |
| **Throughput** | 0.6 RPS | ⚠️ |

## Response Time Analysis

| Metric | Value | Threshold | Status |
|--------|--------|-----------|--------|
| **Average Response Time** | 0ms | 3000ms | ✅ |
| **Median Response Time** | 0ms | - | - |
| **95th Percentile** | 1ms | 8000ms | ✅ |
| **99th Percentile** | 2ms | - | - |
| **Min Response Time** | 0ms | - | - |
| **Max Response Time** | 3ms | - | - |

## Resource Utilization

| Resource | Average | Peak | Status |
|----------|---------|------|--------|
| **CPU Usage** | 23.1% | 31.7% | ✅ |
| **Memory Usage** | 52.0% | 53.0% | ✅ |
| **GPU Usage** | 0.0% | 0.0% | ✅ |
| **Concurrent Requests** | 0.0 | 0 | - |
| **Active Connections** | - | 0 | - |

## Concurrency Analysis

- **Peak Concurrent Requests:** 0
- **Average Concurrent Requests:** 0.0
- **Concurrent Users:** 100

## User Distribution Analysis

- **Total Users:** 100
- **Users with Jobs:** 25
- **Idle Users:** 75
- **Utilization Rate:** 25.00%
- **Requests per Job:** 4.8
- **Requests per User:** 1.2

## AI Systems Performance

| System | Requests | Success Rate | Avg Response Time | P95 Response Time | Throughput | Peak Concurrent | Bottlenecks |
|--------|----------|--------------|-------------------|-------------------|------------|-----------------|-------------|
| **intelligent-intake** | 17 | 0.00% | 0ms | 0ms | 0.1 RPS | 1 | ⚠️ 2 |
| **clip-selection** | 9 | 0.00% | 0ms | 1ms | 0.1 RPS | 1 | ⚠️ 2 |
| **face-emotion** | 12 | 0.00% | 0ms | 0ms | 0.1 RPS | 1 | ⚠️ 2 |
| **viral-intelligence** | 12 | 0.00% | 0ms | 1ms | 0.1 RPS | 1 | ⚠️ 2 |
| **quality-prediction** | 12 | 0.00% | 0ms | 1ms | 0.1 RPS | 1 | ⚠️ 2 |
| **pattern-recognition** | 8 | 0.00% | 0ms | 1ms | 0.0 RPS | 1 | ⚠️ 2 |
| **transcription** | 4 | 0.00% | 0ms | 0ms | 0.0 RPS | 1 | ✅ 0 |
| **batch-processing** | 4 | 0.00% | 0ms | 0ms | 0.0 RPS | 1 | ✅ 0 |
| **real-time-learning** | 3 | 0.00% | 0ms | 0ms | 0.0 RPS | 1 | ✅ 0 |
| **platform-intelligence** | 8 | 0.00% | 0ms | 2ms | 0.1 RPS | 1 | ⚠️ 2 |
| **performance-optimization** | 5 | 0.00% | 0ms | 1ms | 0.0 RPS | 1 | ⚠️ 2 |
| **video-quality-assessment** | 5 | 0.00% | 0ms | 0ms | 0.0 RPS | 1 | ⚠️ 2 |
| **aesthetic-scorer** | 9 | 0.00% | 0ms | 1ms | 0.1 RPS | 1 | ⚠️ 2 |
| **trend-forecasting** | 8 | 0.00% | 0ms | 1ms | 0.1 RPS | 1 | ⚠️ 2 |
| **audio-intelligence** | 1 | 0.00% | 0ms | 0ms | 0.0 RPS | 1 | ✅ 0 |
| **adversarial-detector** | 3 | 0.00% | 0ms | 0ms | 0.0 RPS | 1 | ✅ 0 |

## Performance Evaluation

- **Avg Response Time:** 0.23 (Threshold: 3000) - ✅ PASSED
- **P95 Response Time:** 1.00 (Threshold: 8000) - ✅ PASSED
- **Success Rate:** 0.00 (Threshold: 0.95) - ❌ FAILED
- **Throughput:** 0.64 (Threshold: 15) - ❌ FAILED

## Bottlenecks Detected

1. 🟡 **intelligent-intake: Performance issues detected in intelligent-intake under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for intelligent-intake; Scale intelligent-intake horizontally to handle 100+ concurrent users

2. 🟡 **intelligent-intake: Performance issues detected in intelligent-intake under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for intelligent-intake; Scale intelligent-intake horizontally to handle 100+ concurrent users

3. 🟡 **intelligent-intake: Performance issues detected in intelligent-intake under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for intelligent-intake; Scale intelligent-intake horizontally to handle 100+ concurrent users

4. 🟡 **viral-intelligence: Performance issues detected in viral-intelligence under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for viral-intelligence; Scale viral-intelligence horizontally to handle 100+ concurrent users

5. 🟡 **trend-forecasting: Performance issues detected in trend-forecasting under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for trend-forecasting; Scale trend-forecasting horizontally to handle 100+ concurrent users

6. 🟡 **platform-intelligence: Performance issues detected in platform-intelligence under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for platform-intelligence; Scale platform-intelligence horizontally to handle 100+ concurrent users

7. 🟡 **intelligent-intake: Performance issues detected in intelligent-intake under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for intelligent-intake; Scale intelligent-intake horizontally to handle 100+ concurrent users

8. 🟡 **intelligent-intake: Performance issues detected in intelligent-intake under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for intelligent-intake; Scale intelligent-intake horizontally to handle 100+ concurrent users

9. 🟡 **trend-forecasting: Performance issues detected in trend-forecasting under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for trend-forecasting; Scale trend-forecasting horizontally to handle 100+ concurrent users

10. 🟡 **face-emotion: Performance issues detected in face-emotion under intensive load**
   - *Recommendation:* Implement robust error handling and circuit breakers for face-emotion; Scale face-emotion horizontally to handle 100+ concurrent users


## Optimization Recommendations

1. Consider better job distribution among users to maximize resource utilization
2. Implement connection pooling optimization for 100+ concurrent users
3. Consider implementing user session caching to reduce overhead
4. Optimize database connection pooling for high user concurrency
5. Implement intelligent request routing based on current system load
6. Consider implementing user request prioritization based on job complexity
7. Optimize AI model serving for batch inference with high user load
8. Implement circuit breakers to prevent cascade failures under load
9. Consider implementing adaptive rate limiting per user
10. Optimize resource allocation for mixed user activity patterns

## Test Execution Summary

- **Test Duration:** 187.29137516021729 seconds
- **Database Location:** `/Users/hudsonmolthan/Documents/GitHub/Auriel AI - Repositories/auriel-ai-mvp-mvp/tests/load_testing/intensive_load_test_results.db`
- **Total AI Systems Tested:** 16
- **Total Bottlenecks Identified:** 10

⚠️ **Some performance criteria not met. Review bottlenecks and apply recommendations.**
