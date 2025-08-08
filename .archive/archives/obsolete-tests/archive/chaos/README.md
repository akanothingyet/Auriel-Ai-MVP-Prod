# Chaos Engineering Framework
**Phase 9.3 Implementation - Claude #4**

Comprehensive chaos engineering framework for testing system resilience and validating disaster recovery procedures.

## Overview

This chaos engineering framework implements the following capabilities:

- **Failure Injection Tests**: Controlled failure scenarios to test system resilience
- **Recovery Procedures**: Automated recovery testing and validation
- **Disaster Recovery Drills**: Complete disaster scenarios with full recovery validation
- **Failover Testing**: Component failover testing with performance validation

## Framework Components

### 1. Failure Injection Tests (`test_failure_injection.py`)
Tests various failure scenarios:
- Database connectivity failures
- Redis cluster node failures
- Network partitions and timeouts
- Resource exhaustion scenarios
- Service degradation testing

### 2. Recovery Procedures (`test_recovery_procedures.py`)
Tests system recovery mechanisms:
- Automatic service recovery testing
- Database failover and recovery validation
- Cache rebuild and warming procedures
- Circuit breaker reset testing
- Health check and monitoring recovery

### 3. Disaster Recovery Drills (`test_disaster_recovery_drills.py`)
Comprehensive disaster scenarios:
- Data center outage simulation
- Complete infrastructure failure scenarios
- Backup and restore validation
- Business continuity testing
- RTO/RPO validation

### 4. Failover Testing (`test_failover_testing.py`)
Component failover validation:
- Database primary/replica failover
- Redis cluster failover
- Load balancer failover scenarios
- Service mesh failover testing
- Multi-region failover testing

### 5. Chaos Test Runner (`chaos_runner.py`)
Orchestrates and manages chaos tests:
- Test scheduling and execution
- Environment safety validation
- Results reporting and analysis
- Automated chaos schedules

## Test Severity Levels

### Low Severity (Production Safe)
- Minimal system impact
- Safe for production environments
- Quick recovery expected
- Examples: Network timeout injection, basic health checks

### Medium Severity (Staging Recommended)
- Moderate system impact
- Safe for staging environments
- Recovery within minutes
- Examples: Database connection failures, Redis node failures

### High Severity (Development Only)
- High system impact
- Development/testing environments only
- Extended recovery time possible
- Examples: Memory exhaustion, cascade failures

### Critical Severity (Controlled Environments)
- System-wide impact
- Requires controlled environment
- May cause extended downtime
- Examples: Complete datacenter outage, full disaster recovery

## Usage

### Quick Start

```bash
# List available chaos tests
python tests/chaos/chaos_runner.py --list

# Run low-severity tests only (production safe)
python tests/chaos/chaos_runner.py --severity low --environment production

# Run all tests appropriate for staging
python tests/chaos/chaos_runner.py --environment staging

# Run specific test type
python tests/chaos/chaos_runner.py --type failure_injection --environment development

# Dry run to see what would execute
python tests/chaos/chaos_runner.py --type all --dry-run
```

### Individual Test Suites

```bash
# Run failure injection tests
pytest tests/chaos/test_failure_injection.py -v -m chaos

# Run recovery procedure tests
pytest tests/chaos/test_recovery_procedures.py -v -m recovery

# Run disaster recovery drills
pytest tests/chaos/test_disaster_recovery_drills.py -v -m disaster_recovery

# Run failover tests
pytest tests/chaos/test_failover_testing.py -v -m failover
```

### Advanced Usage

```bash
# Run with specific markers
pytest tests/chaos/ -v -m "chaos and database"
pytest tests/chaos/ -v -m "recovery and not slow"

# Run with custom timeout
pytest tests/chaos/ -v --timeout=300

# Generate detailed report
python tests/chaos/chaos_runner.py --type all --output chaos_report.json

# Run with parallel execution (experimental)
python tests/chaos/chaos_runner.py --parallel
```

## Test Categories and Markers

### Primary Markers
- `chaos`: Failure injection tests
- `recovery`: Recovery procedure tests
- `disaster_recovery`: Disaster recovery drills
- `failover`: Failover testing

### Component Markers
- `database`: PostgreSQL/database tests
- `redis`: Redis cluster tests
- `network`: Network-related tests
- `services`: Service-level tests
- `monitoring`: Monitoring and observability tests

### Special Markers
- `slow`: Tests that take longer than 2 minutes
- `integration`: Cross-component integration tests
- `performance`: Performance-focused tests
- `backup`: Backup and restore tests
- `security`: Security-related chaos tests

## Environment Configuration

### Test Environment Variables

```bash
# Database Configuration
export TEST_POSTGRES_HOST=localhost
export TEST_POSTGRES_PORT=5432
export TEST_POSTGRES_DB=auriel_ai_test_db
export TEST_POSTGRES_USER=postgres
export TEST_POSTGRES_PASSWORD=${APP_SECRET}

# Redis Configuration
export TEST_REDIS_HOST=localhost
export TEST_REDIS_PORT=6379
export TEST_REDIS_DB=1

# Service Configuration
export TEST_DIRECTUS_URL=http://localhost:8055
export TEST_SUPABASE_URL=http://localhost:54321
```

### Docker Requirements

The chaos tests require Docker for container manipulation:

```bash
# Ensure Docker is running
docker info

# Required containers (created by docker-compose)
# - auriel_postgres_primary
# - auriel_postgres_replica
# - auriel_redis_node_1
# - auriel_redis_node_2
# - auriel_redis_node_3
# - auriel_directus
# - auriel_supabase
```

## Safety Measures

### Environment Validation
- Production environments limited to low-severity tests only
- Staging environments allow low and medium severity
- Development environments allow all severity levels
- Explicit confirmation required for critical tests

### Prerequisites Checking
- Service availability validation
- Database connectivity verification
- Container status checking
- Resource availability confirmation

### Cleanup Procedures
- Automatic cleanup after each test
- Container restart procedures
- Data consistency restoration
- Service health validation

## Report Generation

### Test Reports Include
- Overall success/failure status
- Individual test results with timing
- Performance metrics and SLA compliance
- Error details and debugging information
- Recovery time measurements
- Recommendations for improvements

### Sample Report Structure
```json
{
  "chaos_test_report": {
    "timestamp": "2024-01-15T10:30:00Z",
    "environment": "staging",
    "summary": {
      "overall_success": true,
      "total_tests": 15,
      "successful_tests": 14,
      "failed_tests": 1,
      "success_rate_percentage": 93.3,
      "total_duration_seconds": 1847
    },
    "detailed_results": [...],
    "recommendations": [...]
  }
}
```

## Integration with CI/CD

### GitHub Actions Example
```yaml
- name: Run Chaos Engineering Tests
  run: |
    python tests/chaos/chaos_runner.py \
      --type failure_injection \
      --severity medium \
      --environment staging \
      --output chaos_results.json
      
- name: Upload Chaos Test Results
  uses: actions/upload-artifact@v3
  with:
    name: chaos-test-results
    path: chaos_results.json
```

### Scheduled Chaos Testing
```bash
# Daily low-impact chaos tests
0 2 * * * cd /app && python tests/chaos/chaos_runner.py --severity low --environment production

# Weekly comprehensive chaos testing
0 1 * * 0 cd /app && python tests/chaos/chaos_runner.py --type all --environment staging
```

## Performance Benchmarks

### SLA Requirements
- **Database Failover**: < 30 seconds
- **Redis Failover**: < 15 seconds
- **Service Recovery**: < 60 seconds
- **Health Check Recovery**: < 10 seconds
- **API Gateway Failover**: < 5 seconds

### Recovery Time Objectives (RTO)
- **Database Services**: 5 minutes
- **Cache Services**: 2 minutes
- **Application Services**: 3 minutes
- **Monitoring Services**: 1 minute

### Recovery Point Objectives (RPO)
- **Critical Data**: 1 minute
- **User Data**: 5 minutes
- **Analytics Data**: 15 minutes
- **Logs and Metrics**: 30 minutes

## Troubleshooting

### Common Issues

#### Docker Connection Failed
```bash
# Check Docker daemon
sudo systemctl status docker

# Check Docker permissions
sudo usermod -aG docker $USER
newgrp docker
```

#### Database Connection Errors
```bash
# Check PostgreSQL status
docker ps | grep postgres

# Verify connection settings
psql -h localhost -p 5432 -U postgres -d auriel_ai_test_db
```

#### Redis Cluster Issues
```bash
# Check Redis cluster status
docker exec auriel_redis_node_1 redis-cli cluster nodes

# Reset cluster if needed
docker exec auriel_redis_node_1 redis-cli cluster reset
```

#### Permission Errors for iptables
```bash
# Add user to sudoers for iptables (for network failure injection)
echo "$USER ALL=(ALL) NOPASSWD: /sbin/iptables" | sudo tee -a /etc/sudoers
```

### Debug Mode
```bash
# Run tests with verbose output
pytest tests/chaos/ -v -s --tb=long

# Run specific test with debugging
pytest tests/chaos/test_failure_injection.py::test_database_connection_failure_resilience -v -s --pdb
```

## Contributing

### Adding New Chaos Tests

1. **Create Test File**: Add tests to appropriate file or create new one
2. **Add Configuration**: Update `chaos_runner.py` with test configuration
3. **Add Markers**: Use appropriate pytest markers
4. **Document**: Update README with test descriptions
5. **Test**: Validate in development environment first

### Test Development Guidelines

1. **Safety First**: Always implement proper cleanup
2. **Environment Awareness**: Respect environment restrictions
3. **Timeout Handling**: Include appropriate timeouts
4. **Error Handling**: Graceful failure and recovery
5. **Documentation**: Clear test descriptions and expected behavior

## Best Practices

### Test Design
- Start with low-severity tests and gradually increase
- Test one failure mode at a time initially
- Combine failures only after individual validation
- Always include recovery validation

### Environment Management
- Use separate test databases and services
- Implement proper isolation between test runs
- Clean up resources after each test
- Monitor resource usage during tests

### Continuous Improvement
- Regularly review and update tests
- Analyze failure patterns for systemic issues
- Update recovery procedures based on findings
- Incorporate lessons learned into system design

---

For questions or issues with the chaos engineering framework, please refer to the project documentation or create an issue in the repository.