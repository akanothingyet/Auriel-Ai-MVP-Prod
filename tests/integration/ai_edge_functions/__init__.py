"""
AI Edge Functions Integration Testing Package
Checkpoint 15.1.1: End-to-end testing framework for all AI Edge Functions

This package provides comprehensive integration testing capabilities for AI-powered Edge Functions
including test execution, orchestration, data generation, and reporting.
"""

from .test_e2e_ai_edge_functions import (
    AIEdgeFunctionTestFramework,
    TestResult,
    TestScenario,
    EdgeFunctionConfig,
    run_basic_e2e_tests,
    run_full_e2e_test_suite
)

from .test_orchestration_engine import (
    TestOrchestrationEngine,
    TestWorkflow,
    OrchestrationJob,
    TestStatus,
    TestPriority,
    run_comprehensive_validation,
    run_performance_validation,
    run_all_validation_workflows
)

from .test_data_generator import (
    AIEdgeFunctionDataGenerator,
    GeneratedDataset,
    DataGenerationConfig,
    DataComplexity,
    TestDataType,
    generate_comprehensive_test_suite
)

from .test_reporting_engine import (
    TestReportingEngine,
    ComprehensiveTestReport,
    FunctionReport,
    TestMetrics,
    PerformanceMetrics,
    generate_report_from_results
)

__version__ = "1.0.0"
__author__ = "Auriel AI Testing Team"

# Package-level constants
DEFAULT_BASE_URL = "http://localhost:54321/functions/v1"
DEFAULT_TIMEOUT = 30
DEFAULT_OUTPUT_DIR = "tests/results"

# Edge Function endpoints
EDGE_FUNCTIONS = {
    "predict-viral-score": "/predict-viral-score",
    "recognize-patterns": "/recognize-patterns", 
    "moderate-content": "/moderate-content",
    "process-video": "/process-video",
    "ml-inference": "/ml-inference",
    "adaptive-learning": "/adaptive-learning",
    "batch-process": "/batch-process",
    "webhook-handler": "/webhook-handler",
    "scheduled-jobs": "/scheduled-jobs"
}

# Performance SLA targets (in milliseconds)
PERFORMANCE_TARGETS = {
    "predict-viral-score": 2000,
    "recognize-patterns": 3000,
    "moderate-content": 1500,
    "process-video": 5000,
    "ml-inference": 1000,
    "adaptive-learning": 2500,
    "batch-process": 10000,
    "webhook-handler": 500,
    "scheduled-jobs": 1000
}

__all__ = [
    # Main framework classes
    "AIEdgeFunctionTestFramework",
    "TestOrchestrationEngine", 
    "AIEdgeFunctionDataGenerator",
    "TestReportingEngine",
    
    # Data classes
    "TestResult",
    "TestScenario", 
    "EdgeFunctionConfig",
    "TestWorkflow",
    "OrchestrationJob",
    "GeneratedDataset",
    "DataGenerationConfig",
    "ComprehensiveTestReport",
    "FunctionReport",
    "TestMetrics",
    "PerformanceMetrics",
    
    # Enums
    "TestStatus",
    "TestPriority",
    "DataComplexity", 
    "TestDataType",
    
    # Utility functions
    "run_basic_e2e_tests",
    "run_full_e2e_test_suite",
    "run_comprehensive_validation",
    "run_performance_validation", 
    "run_all_validation_workflows",
    "generate_comprehensive_test_suite",
    "generate_report_from_results",
    
    # Constants
    "DEFAULT_BASE_URL",
    "DEFAULT_TIMEOUT",
    "DEFAULT_OUTPUT_DIR",
    "EDGE_FUNCTIONS",
    "PERFORMANCE_TARGETS"
]