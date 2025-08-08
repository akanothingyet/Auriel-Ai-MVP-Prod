# AI Edge Functions Load Testing Framework
**Checkpoint 15.1.2: Load testing for concurrent AI processing**

## Overview

This comprehensive load testing framework provides advanced testing capabilities for AI Edge Functions with realistic user behavior simulation, performance bottleneck identification, and CI/CD integration.

## Architecture

The framework consists of four main components:

1. **AI Load Testing Framework** (`ai_load_testing_framework.py`)
   - Core load testing engine with scenario management
   - System metrics collection and analysis
   - Performance benchmarking and validation

2. **Concurrent User Simulator** (`concurrent_user_simulator.py`)
   - Realistic user behavior patterns (power user, casual, explorer, etc.)
   - User workflow simulation with session management
   - Platform preference modeling and dynamic think time

3. **Performance Bottleneck Analyzer** (`performance_bottleneck_analyzer.py`)
   - Multi-dimensional bottleneck detection
   - AI-specific performance analysis
   - Root cause analysis and optimization recommendations

4. **CI/CD Integration** (`ci_cd_integration.py`)
   - GitHub Actions workflow generation
   - Automated performance threshold checking
   - Notification and reporting systems

## Features

### 🚀 Load Testing Capabilities
- **13 AI Edge Functions** tested across all scenarios
- **Concurrent user simulation** with up to 200 simultaneous users
- **Realistic behavior patterns** including think time and session management
- **Platform-specific testing** (YouTube, TikTok, Instagram, Twitter)
- **Configurable scenarios** from light load to stress testing

### 📊 Performance Analysis
- **Real-time system monitoring** (CPU, memory, I/O, network)
- **Response time analysis** with percentile calculations
- **Bottleneck identification** across multiple dimensions
- **AI-specific performance metrics** and optimization recommendations
- **Health scoring** with trend analysis

### 🔄 CI/CD Integration
- **GitHub Actions workflows** for automated testing
- **Performance threshold gates** for deployment validation
- **Automated reporting** with HTML dashboards
- **Slack/Email notifications** for test results
- **Performance trend analysis** over time

## Quick Start

### 1. Setup

```bash
# Install dependencies
pip install -r tests/load_testing/requirements.txt

# Setup CI/CD integration
python tests/load_testing/ci_cd_integration.py setup --environment staging

# Configure performance thresholds (optional)
cp tests/load_testing/performance_thresholds.json.example tests/load_testing/performance_thresholds.json
```

### 2. Run Load Tests

```bash
# Run all scenarios
python tests/load_testing/ai_load_testing_framework.py \
  --base-url http://localhost:54321 \
  --config tests/load_testing/load_test_config.yaml

# Run specific scenario
python tests/load_testing/ai_load_testing_framework.py \
  --base-url http://localhost:54321 \
  --scenario predict_viral_score_medium \
  --output results.json

# Run concurrent user simulation
python tests/load_testing/concurrent_user_simulator.py \
  --base-url http://localhost:54321 \
  --users 50 \
  --duration 300 \
  --output user_simulation_results.json
```

### 3. Analyze Performance

```bash
# Run bottleneck analysis
python tests/load_testing/performance_bottleneck_analyzer.py \
  --monitor-duration 300 \
  --load-test-results results.json \
  --output bottleneck_report.json

# Analyze performance trends
python tests/load_testing/ci_cd_integration.py analyze-trends \
  --environment staging \
  --days 30
```

## Test Scenarios

### Core AI Functions
- **Viral Score Prediction** (`predict-viral-score`)
  - Light: 5 users, 20 requests each, 2min duration
  - Medium: 25 users, 50 requests each, 5min duration
  - Heavy: 100 users, 100 requests each, 10min duration
  - Stress: 200 users, 200 requests each, 15min duration

- **Pattern Recognition** (`recognize-patterns`)
  - Light: 8 users, 15 requests each, 2.5min duration
  - Medium: 20 users, 40 requests each, 5min duration
  - Stress: 150 users, 150 requests each, 15min duration

- **Content Moderation** (`moderate-content`)
  - Light: 10 users, 30 requests each, 3min duration
  - Medium: 50 users, 60 requests each, 5min duration

- **Video Processing** (`process-video`)
  - Light: 3 users, 10 requests each, 3.3min duration
  - Medium: 10 users, 20 requests each, 6.7min duration

### Advanced AI Functions
- **ML Inference** (`ml-inference`)
- **AI Analytics** (`ai-analytics`)
- **Batch Processing** (`batch-process`)
- **Mixed Workload** (random endpoint selection)

## User Behavior Patterns

The framework simulates realistic user behavior with different patterns:

- **Power User** (20%): High activity, long sessions, fast interactions
- **Casual User** (40%): Moderate activity, medium sessions
- **Content Creator** (15%): Heavy AI feature usage, quality-focused
- **Explorer** (10%): Tries different features, slower interactions
- **Mobile User** (8%): Quick interactions, short sessions
- **Analyst** (5%): Analytics-focused, careful analysis
- **Batch Processor** (2%): Bulk operations, long wait times

## Performance Thresholds

Default performance criteria for CI/CD gates:

```json
{
  "max_avg_response_time_ms": 2000,
  "min_success_rate": 0.95,
  "max_p95_response_time_ms": 5000,
  "min_throughput_rps": 10,
  "max_error_rate": 0.05,
  "max_cpu_utilization": 80.0,
  "max_memory_utilization": 85.0
}
```

## Bottleneck Detection

The framework identifies bottlenecks across multiple dimensions:

### System-Level Bottlenecks
- **CPU Bound**: High CPU utilization affecting AI processing
- **Memory Bound**: Memory pressure from AI models
- **I/O Bound**: Disk I/O limitations for model loading
- **Network Bound**: Bandwidth limitations for large responses
- **Concurrency Bound**: Connection handling limitations

### AI-Specific Bottlenecks
- **AI Model Bound**: Slow inference times
- **Model Loading**: Cold start delays
- **GPU Utilization**: Inefficient GPU usage
- **Batch Processing**: Inefficient batching strategies

## CI/CD Integration

### GitHub Actions Workflow

The framework automatically generates GitHub Actions workflows:

```yaml
name: AI Load Testing - Staging
on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]
  schedule:
    - cron: '0 2 * * *'  # Daily at 2 AM
  workflow_dispatch:
    inputs:
      test_scenarios:
        description: 'Test scenarios to run'
        default: 'light_load,medium_load'
      duration_minutes:
        description: 'Test duration in minutes'
        default: '10'
```

### Performance Gates

Tests must pass performance thresholds to proceed:
- Average response time < 2000ms
- Success rate ≥ 95%
- P95 response time < 5000ms
- Throughput ≥ 10 RPS
- No critical bottlenecks detected

### Notifications

Automated notifications via:
- **Slack**: Test results with performance metrics
- **Email**: Detailed reports for failures
- **GitHub**: Pull request status checks

## Configuration

### Environment Variables

```bash
# Supabase configuration
export SUPABASE_URL="https://your-project.supabase.co"
export SUPABASE_KEY="your-anon-key"

# Notification configuration
export SLACK_WEBHOOK_URL="https://hooks.slack.com/services/..."
export SMTP_SERVER="smtp.gmail.com"
export SMTP_USERNAME="your-email@gmail.com"
export SMTP_PASSWORD="your-app-password"
```

### Custom Scenarios

Create custom test scenarios in `load_test_config.yaml`:

```yaml
scenarios:
  - name: "custom_ai_test"
    endpoint: "/functions/v1/your-endpoint"
    concurrent_users: 10
    requests_per_user: 20
    test_duration: 120
    expected_response_time_ms: 1500
    payload_template:
      your_parameter: "test_value"
```

## Monitoring & Observability

### Real-Time Metrics
- CPU, memory, disk I/O, network utilization
- Request/response metrics per endpoint
- Error rates and response time percentiles
- Active connection counts

### Performance Dashboards
- HTML reports with interactive charts
- Performance trend analysis
- Bottleneck identification with recommendations
- Health score trending over time

### Database Storage
All test results are stored in SQLite databases:
- `load_test_results.db`: Load test execution results
- `bottleneck_analysis.db`: Performance analysis data
- `ci_load_test_results.db`: CI/CD test history

## Advanced Features

### Chaos Engineering
- Network partition simulation
- Resource exhaustion testing
- Service failure injection
- Recovery time validation

### Performance Regression Detection
- Automated comparison with baseline performance
- Statistical significance testing
- Performance degradation alerting
- Root cause analysis for regressions

### Scalability Testing
- Auto-scaling validation
- Resource utilization optimization
- Capacity planning recommendations
- Load balancing effectiveness

## Troubleshooting

### Common Issues

1. **High Response Times**
   ```bash
   # Check system resources
   python tests/load_testing/performance_bottleneck_analyzer.py --monitor-duration 60
   
   # Analyze specific endpoint
   python tests/load_testing/ai_load_testing_framework.py --scenario predict_viral_score_light
   ```

2. **Low Success Rates**
   ```bash
   # Check error patterns
   grep "error" load_test_results/*.json
   
   # Verify endpoint availability
   curl -X POST http://localhost:54321/functions/v1/predict-viral-score
   ```

3. **CI/CD Pipeline Failures**
   ```bash
   # Check thresholds
   python tests/load_testing/ci_cd_integration.py check-thresholds \
     --results-file results.json \
     --thresholds-file performance_thresholds.json
   ```

### Performance Optimization Tips

1. **AI Model Optimization**
   - Implement model quantization
   - Use GPU acceleration
   - Optimize batch processing
   - Implement result caching

2. **System Optimization**
   - Scale horizontally for CPU-bound operations
   - Increase memory for memory-bound operations
   - Use SSD storage for I/O-bound operations
   - Implement connection pooling

3. **Architecture Optimization**
   - Implement async processing
   - Use load balancing
   - Implement circuit breakers
   - Add request queuing

## Contributing

To add new test scenarios or improve the framework:

1. **Add New Scenarios**: Update `load_test_config.yaml`
2. **Extend User Patterns**: Modify `concurrent_user_simulator.py`
3. **Add Bottleneck Detection**: Extend `performance_bottleneck_analyzer.py`
4. **Improve CI/CD**: Update `ci_cd_integration.py`

## Support

For issues or questions:
- Check the troubleshooting section above
- Review logs in `load_test_results/` directory
- Analyze bottleneck reports for optimization recommendations
- Consult performance trend analysis for historical context

---

**Created for Checkpoint 15.1.2: Load testing for concurrent AI processing**  
**Author**: Claude 4 - Integration Testing & Production Optimization Specialist  
**Date**: 2025-01-26