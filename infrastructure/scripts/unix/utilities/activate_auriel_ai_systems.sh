#!/bin/bash
# Auriel AI Systems Activation Master Script
# Activates all 52 AI systems in the correct order

echo "🚀 Auriel AI Systems Activation Script"
echo "====================================="
echo "This script will activate all 52 AI systems"
echo ""

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to print colored output
print_status() {
    if [ $1 -eq 0 ]; then
        echo -e "${GREEN}✅ $2${NC}"
    else
        echo -e "${RED}❌ $2${NC}"
    fi
}

# Check Python version
echo "📋 Checking prerequisites..."
if command_exists python3; then
    PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
    echo -e "${GREEN}✅ Python $PYTHON_VERSION found${NC}"
else
    echo -e "${RED}❌ Python 3 not found. Please install Python 3.8+${NC}"
    exit 1
fi

# Check if we're in the right directory
if [ ! -f "requirements.txt" ]; then
    echo -e "${RED}❌ Error: requirements.txt not found.${NC}"
    echo "Please run this script from the project root directory."
    exit 1
fi

# Step 1: Validate Dependencies
echo ""
echo "📦 Step 1: Validating AI System Dependencies..."
echo "----------------------------------------------"
python3 scripts/validate_ai_dependencies.py
VALIDATE_STATUS=$?
print_status $VALIDATE_STATUS "Dependency validation completed"

# Step 2: Activate AI Systems
echo ""
echo "🤖 Step 2: Activating All AI Systems..."
echo "--------------------------------------"
python3 scripts/activate_all_ai_systems.py
ACTIVATE_STATUS=$?
print_status $ACTIVATE_STATUS "AI systems activation completed"

# Step 3: Test All Systems
echo ""
echo "🧪 Step 3: Testing All AI Systems..."
echo "-----------------------------------"
python3 scripts/test_all_ai_systems.py
TEST_STATUS=$?
print_status $TEST_STATUS "AI systems testing completed"

# Summary
echo ""
echo "📊 Activation Summary"
echo "===================="

if [ $VALIDATE_STATUS -eq 0 ] && [ $ACTIVATE_STATUS -eq 0 ] && [ $TEST_STATUS -eq 0 ]; then
    echo -e "${GREEN}🎉 All AI systems successfully activated!${NC}"
    echo ""
    echo "Next steps:"
    echo "1. Review the test report: ai_systems_test_report.json"
    echo "2. Check dependency report: ai_dependency_validation_report.json"
    echo "3. Monitor system health in the orchestration engine"
    exit 0
else
    echo -e "${YELLOW}⚠️  Some issues were encountered during activation.${NC}"
    echo ""
    echo "Please check the following reports for details:"
    
    if [ $VALIDATE_STATUS -ne 0 ]; then
        echo "- Dependency validation report: ai_dependency_validation_report.json"
    fi
    
    if [ $ACTIVATE_STATUS -ne 0 ]; then
        echo "- Activation report: ai_systems_activation_report.json"
    fi
    
    if [ $TEST_STATUS -ne 0 ]; then
        echo "- Test report: ai_systems_test_report.json"
    fi
    
    echo ""
    echo "Common fixes:"
    echo "1. Install missing dependencies: pip install -r requirements.txt"
    echo "2. For dlib issues: pip install cmake && pip install dlib"
    echo "3. For system binaries: brew install ffmpeg tesseract (macOS)"
    echo "4. Check the logs for specific error messages"
    
    exit 1
fi