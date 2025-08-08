# Auriel AI Comprehensive Testing Framework

## Overview
This testing framework provides comprehensive test coverage for all Auriel AI components, implementing Phase 9.1 requirements for testing and quality assurance.

## Test Structure

```
tests/
├── conftest.py                    # Central pytest configuration
├── framework/
│   └── test_runner.py            # Comprehensive test runner
├── unit/
│   ├── models/                   # Database model tests
│   ├── services/                 # Service layer tests
│   └── utils/                    # Utility function tests
├── integration/
│   ├── api/                      # API integration tests
│   ├── services/                 # Service integration tests
│   └── workflows/                # End-to-end workflow tests
├── performance/
│   ├── benchmarks/               # Performance benchmarks
│   └── load/                     # Load testing scenarios
├── security/                     # Security validation tests
└── fixtures/                     # Test data and fixtures
```

## Test Categories

### 1. Unit Tests (`@pytest.mark.unit`)
- **Database Models**: Test all database schemas, constraints, and relationships
- **Service Logic**: Test individual service components in isolation
- **Utility Functions**: Test helper functions and utilities
- **Fast execution**: < 50ms per test

### 2. Integration Tests (`@pytest.mark.integration`)
- **API Endpoints**: Test complete API workflows
- **Service Integration**: Test service-to-service communication
- **Database Integration**: Test database operations in context
- **Moderate execution**: < 5s per test

### 3. Performance Tests (`@pytest.mark.performance`)
- **Response Time Benchmarks**: Sub-100ms database queries, sub-500ms API responses
- **Throughput Testing**: Concurrent request handling
- **Resource Usage**: Memory and CPU monitoring
- **Benchmark validation**: Meets defined performance targets

### 4. Load Tests (`@pytest.mark.load`)
- **Concurrent Users**: 100+ simultaneous users
- **High Volume**: 1000+ requests per minute
- **Stress Testing**: System behavior at limits
- **Extended execution**: Up to 15 minutes

### 5. Security Tests (`@pytest.mark.security`)
- **Input Validation**: SQL injection, XSS prevention
- **Authentication**: JWT token validation
- **Authorization**: Role-based access control
- **Data Security**: Encryption and secure storage

## Running Tests

### Quick Test Suite (CI/CD)
```bash
# Run essential tests for continuous integration
python tests/framework/test_runner.py --suite quick
```

### Full Test Suite
```bash
# Run all tests (recommended for releases)
python tests/framework/test_runner.py --suite all
```

### Category-Specific Tests
```bash
# Unit tests only
python tests/framework/test_runner.py --suite unit

# Integration tests only  
python tests/framework/test_runner.py --suite integration

# Performance tests only
python tests/framework/test_runner.py --suite performance

# Security tests only
python tests/framework/test_runner.py --suite security
```

### Using Pytest Directly
```bash
# Run all tests
pytest

# Run specific category
pytest -m unit
pytest -m integration
pytest -m performance

# Run specific test file
pytest tests/unit/models/test_database_models.py

# Run with coverage
pytest --cov=src --cov-report=html

# Run performance tests with benchmarks
pytest -m performance --benchmark-only
```

## Performance Benchmarks

The testing framework establishes performance benchmarks:

| Component | Target | Measurement |
|-----------|--------|-------------|
| Database Queries | < 100ms | Single query response time |
| API Responses | < 500ms | P95 response time |
| Cache Operations | < 10ms | Redis get/set operations |
| Concurrent Load | 100+ users | Simultaneous user capacity |
| Video Processing | < 5min | Full pipeline completion |

## Test Configuration

### Environment Variables
```bash
# Test Database
TEST_POSTGRES_HOST=localhost
TEST_POSTGRES_PORT=5433
TEST_POSTGRES_DB=auriel_ai_test_db
TEST_POSTGRES_USER=test_user
TEST_POSTGRES_PASSWORD=test_password

# Test Cache
TEST_REDIS_HOST=localhost
TEST_REDIS_PORT=6379
TEST_REDIS_DB=1

# Test APIs
TEST_DIRECTUS_URL=http://localhost:8055
TEST_SUPABASE_URL=http://localhost:54321
```

### Test Data Management
- **Isolated Test Database**: Uses separate test database
- **Automatic Cleanup**: Each test gets fresh fixtures
- **Mock Services**: External services are mocked
- **Temporary Files**: Test files are automatically cleaned up

## Test Fixtures

### Database Fixtures
- `db_connection`: PostgreSQL connection with automatic rollback
- `redis_client`: Redis client with test database isolation
- `test_db`: Database utilities for test data creation

### Mock Data Fixtures
- `mock_user_data`: User account test data
- `mock_video_metadata`: Video file metadata
- `mock_video_file`: Temporary video file for upload tests
- `test_data_factory`: Factory for creating test records

### Performance Fixtures
- `performance_timer`: Timing utility for performance assertions
- `performance_benchmarks`: Defined performance targets

## Continuous Integration

### Pre-commit Hooks
```bash
# Install pre-commit hooks
pre-commit install

# Run manually
pre-commit run --all-files
```

### CI/CD Pipeline Integration
```yaml
# Example GitHub Actions integration
- name: Run Tests
  run: |
    python tests/framework/test_runner.py --suite quick --output ci_results.json
    
- name: Performance Tests
  run: |
    python tests/framework/test_runner.py --suite performance --output perf_results.json
```

## Test Reporting

### Coverage Reports
- **HTML Report**: `htmlcov/index.html`
- **Terminal Report**: Shows missing coverage
- **XML Report**: For CI/CD integration

### Performance Reports
- **Benchmark Results**: JSON format with timing data
- **Load Test Results**: Throughput and response time metrics
- **Resource Usage**: Memory and CPU consumption data

### Test Results
- **JSON Output**: Machine-readable test results
- **Detailed Logs**: Debug information for failed tests
- **Screenshots**: For UI integration tests (when implemented)

## Best Practices

### Writing Tests
1. **Isolation**: Each test should be independent
2. **Descriptive Names**: Test names should describe what they verify
3. **Arrange-Act-Assert**: Clear test structure
4. **Fast Execution**: Unit tests should run quickly
5. **Deterministic**: Tests should always produce same results

### Performance Testing
1. **Realistic Data**: Use production-like data volumes
2. **Environment Consistency**: Run on consistent hardware
3. **Baseline Comparison**: Compare against previous runs
4. **Resource Monitoring**: Track memory, CPU, and I/O usage

### Security Testing
1. **Input Validation**: Test all input boundaries
2. **Authentication**: Verify all auth mechanisms
3. **Data Protection**: Ensure sensitive data is encrypted
4. **Access Control**: Test authorization rules

## Debugging Failed Tests

### Common Issues
1. **Database Connection**: Check test database is running
2. **Redis Connection**: Verify Redis test instance
3. **Environment Variables**: Ensure all test config is set
4. **File Permissions**: Check temporary file access
5. **Port Conflicts**: Ensure test ports are available

### Debug Commands
```bash
# Run with verbose output
pytest -v -s

# Run single test with debug
pytest tests/unit/models/test_database_models.py::TestVideoModels::test_video_insert_and_retrieve -v -s

# Run with debugging
pytest --pdb

# Run with coverage debug
pytest --cov-report=term-missing --cov-fail-under=0
```

## Contributing

When adding new features:
1. Write tests first (TDD approach)
2. Ensure tests cover all code paths
3. Add performance tests for critical paths
4. Update documentation for new test categories
5. Run full test suite before submitting PR

## Monitoring and Alerts

### Performance Degradation
- Tests will fail if performance degrades beyond thresholds
- Benchmark reports track performance trends
- Alerts can be configured for CI/CD systems

### Test Health
- Monitor test execution times
- Track test flakiness and failure rates
- Regular review of test coverage metrics

---

For questions or issues with the testing framework, please refer to the project documentation or create an issue in the repository.