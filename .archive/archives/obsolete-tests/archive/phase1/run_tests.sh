#!/bin/bash

# Phase 1 Infrastructure Test Runner
# Comprehensive testing for all Phase 1 components

set -e

echo "==================================="
echo "Auriel AI Phase 1 Infrastructure Tests"
echo "==================================="
echo ""

# Check if services are running
echo "Checking required services..."

# PostgreSQL
if ! pg_isready -h localhost -p 5432 > /dev/null 2>&1; then
    echo "❌ PostgreSQL is not running on port 5432"
    exit 1
else
    echo "✅ PostgreSQL is running"
fi

# pgBouncer
if ! pg_isready -h localhost -p 6432 > /dev/null 2>&1; then
    echo "⚠️  pgBouncer is not running on port 6432 (optional)"
else
    echo "✅ pgBouncer is running"
fi

# Redis
if ! redis-cli ping > /dev/null 2>&1; then
    echo "❌ Redis is not running"
    exit 1
else
    echo "✅ Redis is running"
fi

echo ""
echo "Running tests..."
echo ""

# Install test dependencies if needed
pip install pytest pytest-asyncio pytest-benchmark psycopg2-binary redis

# Run different test categories
echo "1. Testing PostgreSQL Optimizations..."
pytest tests/phase1/test_infrastructure.py::TestPostgreSQLOptimization -v

echo ""
echo "2. Testing Redis Caching Layer..."
pytest tests/phase1/test_infrastructure.py::TestRedisCaching -v

echo ""
echo "3. Testing Security Implementations..."
pytest tests/phase1/test_infrastructure.py::TestSecurity -v

echo ""
echo "4. Running Integration Tests..."
pytest tests/phase1/test_infrastructure.py::TestIntegration -v -m integration

echo ""
echo "5. Running Performance Tests (optional)..."
read -p "Run performance tests? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    pytest tests/phase1/test_infrastructure.py::TestPerformance -v -m performance
fi

echo ""
echo "==================================="
echo "Test Summary"
echo "==================================="

# Generate test report
pytest tests/phase1/test_infrastructure.py \
    --tb=short \
    --junit-xml=tests/phase1/test-results.xml \
    --html=tests/phase1/test-report.html \
    --self-contained-html \
    --cov=src \
    --cov-report=html:tests/phase1/coverage \
    --cov-report=term \
    || true

echo ""
echo "Test reports generated:"
echo "- XML Report: tests/phase1/test-results.xml"
echo "- HTML Report: tests/phase1/test-report.html"
echo "- Coverage Report: tests/phase1/coverage/index.html"

echo ""
echo "✅ Phase 1 testing complete!"