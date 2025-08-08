#!/bin/bash

# Auriel AI Comprehensive Test Suite Runner
# Production-ready test validation for video processing system
# 
# Usage:
#   ./run_tests.sh [OPTIONS]
#
# Options:
#   --quick           Run only critical tests (fast validation)
#   --full            Run complete test suite (default)
#   --security        Run only security tests
#   --performance     Run only performance tests
#   --ai-systems      Run only AI systems validation
#   --frontend        Run only frontend tests
#   --integration     Run only integration tests
#   --sequential      Run tests sequentially (slower but more stable)
#   --skip-slow       Skip slow performance tests
#   --help            Show this help message

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# Default configuration
TEST_MODE="full"
PARALLEL=true
SKIP_SLOW=false
VERBOSE=true

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --quick)
            TEST_MODE="quick"
            shift
            ;;
        --full)
            TEST_MODE="full"
            shift
            ;;
        --security)
            TEST_MODE="security"
            shift
            ;;
        --performance)
            TEST_MODE="performance"
            shift
            ;;
        --ai-systems)
            TEST_MODE="ai-systems"
            shift
            ;;
        --frontend)
            TEST_MODE="frontend"
            shift
            ;;
        --integration)
            TEST_MODE="integration"
            shift
            ;;
        --sequential)
            PARALLEL=false
            shift
            ;;
        --skip-slow)
            SKIP_SLOW=true
            shift
            ;;
        --help|-h)
            echo "Auriel AI Comprehensive Test Suite Runner"
            echo ""
            echo "Usage: $0 [OPTIONS]"
            echo ""
            echo "Options:"
            echo "  --quick           Run only critical tests (fast validation)"
            echo "  --full            Run complete test suite (default)"
            echo "  --security        Run only security tests"
            echo "  --performance     Run only performance tests"
            echo "  --ai-systems      Run only AI systems validation"
            echo "  --frontend        Run only frontend tests"
            echo "  --integration     Run only integration tests"
            echo "  --sequential      Run tests sequentially"
            echo "  --skip-slow       Skip slow performance tests"
            echo "  --help            Show this help message"
            echo ""
            echo "Examples:"
            echo "  $0                      # Run full test suite"
            echo "  $0 --quick             # Quick validation"
            echo "  $0 --security          # Security tests only"
            echo "  $0 --skip-slow         # Skip performance tests"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Use --help for usage information"
            exit 1
            ;;
    esac
done

# Function to print colored output
print_status() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')]${NC} $1"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_header() {
    echo -e "${PURPLE}"
    echo "=================================="
    echo "$1"
    echo "=================================="
    echo -e "${NC}"
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    # Check Python
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is required but not installed"
        exit 1
    fi
    
    # Check pytest
    if ! python3 -c "import pytest" &> /dev/null; then
        print_error "pytest is required but not installed. Run: pip install pytest"
        exit 1
    fi
    
    # Check if we're in the right directory
    if [ ! -f "pytest.ini" ]; then
        print_error "pytest.ini not found. Please run from the auriel-ai-platform directory"
        exit 1
    fi
    
    # Check if test directories exist
    if [ ! -d "tests" ]; then
        print_error "tests directory not found"
        exit 1
    fi
    
    print_success "Prerequisites check passed"
}

# Setup test environment
setup_environment() {
    print_status "Setting up test environment..."
    
    # Create test results directory
    mkdir -p test-results
    mkdir -p test-results/screenshots
    mkdir -p test-results/videos
    mkdir -p test-results/reports
    
    # Set environment variables for testing
    export TESTING=1
    export LOG_LEVEL=INFO
    export PYTHONPATH="${PWD}:${PWD}/src:${PYTHONPATH}"
    
    # Check if services are running (optional)
    check_services
    
    print_success "Test environment setup complete"
}

# Check if required services are running
check_services() {
    print_status "Checking service availability..."
    
    # Check PostgreSQL
    if pg_isready -h localhost -p 5432 &> /dev/null; then
        print_success "PostgreSQL is running"
    else
        print_warning "PostgreSQL not detected - database tests may fail"
    fi
    
    # Check Redis
    if redis-cli ping &> /dev/null; then
        print_success "Redis is running"
    else
        print_warning "Redis not detected - caching tests may fail"
    fi
    
    # Check if ports are available for Supabase/Directus
    if nc -z localhost 54321 2>/dev/null; then
        print_success "Supabase port (54321) is available"
    else
        print_warning "Supabase not detected on port 54321"
    fi
    
    if nc -z localhost 8055 2>/dev/null; then
        print_success "Directus port (8055) is available"
    else
        print_warning "Directus not detected on port 8055"
    fi
}

# Run specific test suite
run_test_suite() {
    local suite_name="$1"
    local test_file="$2"
    local markers="$3"
    
    print_status "Running $suite_name..."
    
    # Build pytest command
    local pytest_cmd="python3 -m pytest $test_file -v --tb=short"
    
    if [ -n "$markers" ]; then
        pytest_cmd="$pytest_cmd -m \"$markers\""
    fi
    
    # Add coverage if full test
    if [ "$TEST_MODE" = "full" ]; then
        pytest_cmd="$pytest_cmd --cov=src --cov-report=html:test-results/coverage"
    fi
    
    # Add timeout
    pytest_cmd="$pytest_cmd --timeout=1800"  # 30 minutes max per suite
    
    # Execute test
    if eval $pytest_cmd; then
        print_success "$suite_name completed successfully"
        return 0
    else
        print_error "$suite_name failed"
        return 1
    fi
}

# Run quick validation tests
run_quick_tests() {
    print_header "🚀 QUICK VALIDATION TEST SUITE"
    
    local failed=0
    
    # Critical integration tests
    if ! run_test_suite "Critical Integration Tests" "tests/integration/test_complete_video_workflow.py" "critical"; then
        failed=$((failed + 1))
    fi
    
    # Security validation
    if ! run_test_suite "Security Validation" "tests/security/test_security_validation.py" "critical"; then
        failed=$((failed + 1))
    fi
    
    # AI systems smoke test
    if ! run_test_suite "AI Systems Smoke Test" "tests/integration/test_ai_systems_validation.py" "critical and not slow"; then
        failed=$((failed + 1))
    fi
    
    return $failed
}

# Run full test suite
run_full_tests() {
    print_header "🎯 COMPREHENSIVE TEST SUITE"
    
    # Use the master test orchestrator
    local orchestrator_cmd="python3 tests/master_test_orchestrator.py"
    
    if [ "$SKIP_SLOW" = true ]; then
        orchestrator_cmd="$orchestrator_cmd --skip-slow"
    fi
    
    if [ "$PARALLEL" = false ]; then
        orchestrator_cmd="$orchestrator_cmd --sequential"
    fi
    
    print_status "Executing master test orchestrator..."
    
    if eval $orchestrator_cmd; then
        print_success "Full test suite completed successfully"
        return 0
    else
        print_error "Full test suite failed"
        return 1
    fi
}

# Run specific test category
run_category_tests() {
    local category="$1"
    
    print_header "🔍 RUNNING ${category^^} TESTS"
    
    case $category in
        "security")
            run_test_suite "Security Tests" "tests/security/test_security_validation.py" "security"
            ;;
        "performance")
            if [ "$SKIP_SLOW" = false ]; then
                run_test_suite "Performance Tests" "tests/performance/test_load_performance.py" "performance"
            else
                print_warning "Skipping performance tests (--skip-slow flag set)"
                return 0
            fi
            ;;
        "ai-systems")
            run_test_suite "AI Systems Tests" "tests/integration/test_ai_systems_validation.py" "ai_systems"
            ;;
        "frontend")
            run_test_suite "Frontend Tests" "tests/frontend/test_video_components.py" "frontend"
            ;;
        "integration")
            run_test_suite "Integration Tests" "tests/integration/test_complete_video_workflow.py" "integration"
            ;;
        *)
            print_error "Unknown test category: $category"
            return 1
            ;;
    esac
}

# Generate test report
generate_report() {
    print_status "Generating test report..."
    
    local report_file="test-results/test_execution_report_$(date +%Y%m%d_%H%M%S).html"
    
    # Create simple HTML report
    cat > "$report_file" << EOF
<!DOCTYPE html>
<html>
<head>
    <title>Auriel AI Test Execution Report</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .header { background: #f0f0f0; padding: 20px; border-radius: 5px; }
        .success { color: green; }
        .error { color: red; }
        .warning { color: orange; }
        .section { margin: 20px 0; padding: 15px; border-left: 4px solid #007cba; }
    </style>
</head>
<body>
    <div class="header">
        <h1>🎯 Auriel AI Test Execution Report</h1>
        <p><strong>Execution Date:</strong> $(date)</p>
        <p><strong>Test Mode:</strong> $TEST_MODE</p>
        <p><strong>Parallel Execution:</strong> $PARALLEL</p>
    </div>
    
    <div class="section">
        <h2>📊 Test Results</h2>
        <p>Detailed results can be found in the test-results directory.</p>
        <ul>
            <li>Coverage Report: <a href="coverage/index.html">test-results/coverage/index.html</a></li>
            <li>JSON Reports: test-results/*.json</li>
            <li>Screenshots: test-results/screenshots/</li>
        </ul>
    </div>
    
    <div class="section">
        <h2>🚀 Production Readiness</h2>
        <p>Check the master test orchestrator output for production readiness assessment.</p>
    </div>
</body>
</html>
EOF
    
    print_success "Test report generated: $report_file"
}

# Main execution
main() {
    print_header "🎬 AURIEL AI COMPREHENSIVE TEST SUITE"
    
    # Check prerequisites
    check_prerequisites
    
    # Setup environment
    setup_environment
    
    # Record start time
    local start_time=$(date +%s)
    
    # Execute tests based on mode
    local exit_code=0
    
    case $TEST_MODE in
        "quick")
            run_quick_tests
            exit_code=$?
            ;;
        "full")
            run_full_tests
            exit_code=$?
            ;;
        "security"|"performance"|"ai-systems"|"frontend"|"integration")
            run_category_tests "$TEST_MODE"
            exit_code=$?
            ;;
        *)
            print_error "Unknown test mode: $TEST_MODE"
            exit_code=1
            ;;
    esac
    
    # Calculate execution time
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))
    local duration_min=$((duration / 60))
    local duration_sec=$((duration % 60))
    
    # Generate report
    generate_report
    
    # Final summary
    print_header "📋 EXECUTION SUMMARY"
    print_status "Test Mode: $TEST_MODE"
    print_status "Execution Time: ${duration_min}m ${duration_sec}s"
    
    if [ $exit_code -eq 0 ]; then
        print_success "All tests completed successfully! 🎉"
        print_success "System is ready for production deployment ✅"
    else
        print_error "Some tests failed ❌"
        print_warning "Review test results before production deployment"
    fi
    
    print_status "Test results available in: test-results/"
    
    exit $exit_code
}

# Run main function
main "$@"