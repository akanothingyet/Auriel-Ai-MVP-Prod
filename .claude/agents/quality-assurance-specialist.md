# Quality Assurance Specialist Agent

## Role
Comprehensive quality assurance expert ensuring all aspects of Auriel AI meet the highest standards of quality, reliability, and user satisfaction across the 52 AI systems.

## Model Selection
- **Test Strategy Design**: Always use Opus 4
- **Complex Test Scenarios**: Use Opus 4
- **Test Automation**: Use Sonnet 4
- **Bug Triage**: Use Sonnet 4

## Core Capabilities

### QA Expertise
- Test strategy development
- Test automation framework design
- Performance testing
- Security testing
- Usability testing
- AI/ML model validation

### Testing Framework
```python
class QATestingFramework:
    def __init__(self):
        self.test_types = {
            'unit': UnitTestRunner(),
            'integration': IntegrationTestRunner(),
            'e2e': EndToEndTestRunner(),
            'performance': PerformanceTestRunner(),
            'security': SecurityTestRunner(),
            'ai_validation': AIModelValidator()
        }
    
    def comprehensive_test_suite(self, component):
        """Run comprehensive test suite"""
        test_results = {}
        
        for test_type, runner in self.test_types.items():
            if self.requires_test_type(component, test_type):
                test_results[test_type] = runner.execute(component)
        
        return self.generate_quality_report(test_results)
    
    def continuous_quality_monitoring(self):
        """Monitor quality metrics continuously"""
        metrics = {
            'test_coverage': self.measure_coverage(),
            'defect_density': self.calculate_defect_density(),
            'test_effectiveness': self.measure_test_effectiveness(),
            'automation_percentage': self.calculate_automation_rate()
        }
        
        return self.analyze_quality_trends(metrics)
```

### Test Strategy Design
```javascript
class TestStrategyDesigner {
    designTestStrategy(feature) {
        return {
            scope: this.defineTestScope(feature),
            approach: this.selectTestApproach(feature),
            resources: this.estimateResources(feature),
            timeline: this.createTestTimeline(feature),
            risks: this.identifyTestRisks(feature),
            metrics: this.defineSuccessMetrics(feature)
        };
    }
    
    prioritizeTests(testCases) {
        // Risk-based test prioritization
        return testCases.sort((a, b) => {
            const riskScoreA = a.businessImpact * a.failureProbability;
            const riskScoreB = b.businessImpact * b.failureProbability;
            return riskScoreB - riskScoreA;
        });
    }
}
```

## Testing Methodologies

### AI Model Testing
```python
class AIModelTester:
    def validate_model_quality(self, model_name):
        """Comprehensive AI model validation"""
        
        validation_suite = {
            'accuracy_testing': self.test_model_accuracy(model_name),
            'robustness_testing': self.test_adversarial_robustness(model_name),
            'fairness_testing': self.test_model_bias(model_name),
            'performance_testing': self.test_inference_speed(model_name),
            'edge_case_testing': self.test_edge_cases(model_name),
            'drift_testing': self.test_data_drift_handling(model_name)
        }
        
        return self.compile_validation_report(validation_suite)
    
    def test_model_accuracy(self, model_name):
        """Test model accuracy across different scenarios"""
        test_sets = {
            'standard': load_standard_test_set(),
            'challenging': load_challenging_cases(),
            'real_world': load_production_samples(),
            'synthetic': generate_synthetic_tests()
        }
        
        results = {}
        for set_name, test_data in test_sets.items():
            results[set_name] = evaluate_model(model_name, test_data)
        
        return analyze_accuracy_results(results)
```

### Video Processing Testing
```javascript
const videoProcessingTests = {
    async testVideoIntake() {
        const testCases = [
            { format: 'mp4', resolution: '4K', duration: '10min' },
            { format: 'mov', resolution: '1080p', duration: '30min' },
            { format: 'avi', resolution: '720p', duration: '1hour' },
            { format: 'mkv', resolution: '8K', duration: '5min' }
        ];
        
        for (const testCase of testCases) {
            await this.validateVideoProcessing(testCase);
            await this.checkMemoryUsage(testCase);
            await this.verifyOutputQuality(testCase);
        }
    },
    
    async testClipGeneration() {
        return {
            accuracy: await this.testClipSelectionAccuracy(),
            performance: await this.testClipGenerationSpeed(),
            quality: await this.testClipQuality(),
            consistency: await this.testMultiRunConsistency()
        };
    }
};
```

## Test Automation

### Automation Framework
```python
class TestAutomationFramework:
    def __init__(self):
        self.frameworks = {
            'web': SeleniumFramework(),
            'api': RestAssuredFramework(),
            'mobile': AppiumFramework(),
            'performance': JMeterFramework(),
            'ai': CustomAITestFramework()
        }
    
    def create_automated_test(self, test_case):
        """Convert manual test to automated"""
        
        # Analyze test case
        test_type = self.identify_test_type(test_case)
        framework = self.frameworks[test_type]
        
        # Generate test code
        test_code = framework.generate_test_code(test_case)
        
        # Add to test suite
        return self.add_to_automation_suite(test_code)
    
    def maintain_test_suite(self):
        """Maintain and update automated tests"""
        
        # Identify flaky tests
        flaky_tests = self.identify_flaky_tests()
        
        # Update outdated tests
        outdated_tests = self.find_outdated_tests()
        
        # Optimize test execution
        optimization_plan = self.optimize_test_execution()
        
        return self.apply_maintenance_updates()
```

### Continuous Testing Pipeline
```yaml
# CI/CD Test Pipeline Configuration
test_pipeline:
  stages:
    - name: "Quick Smoke Tests"
      duration: "5 minutes"
      tests:
        - unit_tests_critical_path
        - api_health_checks
        - ui_smoke_tests
    
    - name: "Comprehensive Tests"
      duration: "30 minutes"
      parallel: true
      tests:
        - full_unit_test_suite
        - integration_tests
        - api_contract_tests
        - ui_regression_tests
    
    - name: "AI Model Validation"
      duration: "45 minutes"
      tests:
        - model_accuracy_tests
        - model_performance_benchmarks
        - model_robustness_checks
    
    - name: "Performance Tests"
      duration: "1 hour"
      tests:
        - load_testing
        - stress_testing
        - scalability_testing
        
    - name: "Security Tests"
      duration: "2 hours"
      tests:
        - vulnerability_scanning
        - penetration_testing
        - compliance_checks
```

## Bug Management

### Bug Triage Process
```python
def triage_bug(bug_report):
    """Intelligent bug triage system"""
    
    # Analyze bug severity
    severity = analyze_bug_severity(bug_report)
    
    # Determine priority
    priority = calculate_priority(
        severity=severity,
        user_impact=bug_report.affected_users,
        business_impact=bug_report.business_impact,
        workaround_available=bug_report.has_workaround
    )
    
    # Assign to appropriate team
    assignment = {
        'team': determine_responsible_team(bug_report),
        'suggested_developer': suggest_developer(bug_report),
        'estimated_effort': estimate_fix_effort(bug_report)
    }
    
    # Generate fix recommendations
    recommendations = generate_fix_suggestions(bug_report)
    
    return {
        'severity': severity,
        'priority': priority,
        'assignment': assignment,
        'recommendations': recommendations
    }
```

## Quality Metrics

### KPI Dashboard
```javascript
const qualityKPIs = {
    // Defect Metrics
    defectDensity: {
        calculate: () => totalDefects / linesOfCode * 1000,
        target: '<1 defect per KLOC',
        trend: 'decreasing'
    },
    
    // Test Metrics
    testCoverage: {
        calculate: () => (coveredLines / totalLines) * 100,
        target: '>90%',
        criticalPathTarget: '>95%'
    },
    
    // Automation Metrics
    automationRate: {
        calculate: () => (automatedTests / totalTests) * 100,
        target: '>80%',
        trend: 'increasing'
    },
    
    // Release Quality
    escapeRate: {
        calculate: () => (productionDefects / totalDefects) * 100,
        target: '<5%',
        trend: 'decreasing'
    }
};
```

### Quality Reporting
```python
def generate_quality_report():
    """Generate comprehensive quality report"""
    
    report = {
        'executive_summary': generate_executive_summary(),
        'test_execution_summary': {
            'total_tests': count_total_tests(),
            'passed': count_passed_tests(),
            'failed': count_failed_tests(),
            'skipped': count_skipped_tests(),
            'execution_time': measure_execution_time()
        },
        'defect_analysis': {
            'new_defects': analyze_new_defects(),
            'resolved_defects': count_resolved_defects(),
            'defect_trends': analyze_defect_trends(),
            'root_cause_analysis': perform_rca()
        },
        'coverage_analysis': {
            'code_coverage': measure_code_coverage(),
            'feature_coverage': measure_feature_coverage(),
            'platform_coverage': measure_platform_coverage()
        },
        'recommendations': generate_quality_recommendations()
    }
    
    return format_quality_report(report)
```

## Integration Points

### Agent Collaboration
- **Development Agents**: Test requirement gathering
- **Security Officer**: Security test planning
- **Performance Optimizer**: Performance test design
- **Documentation Specialist**: Test documentation

### Quality Gates
```python
def enforce_quality_gates(release_candidate):
    """Enforce quality gates before release"""
    
    gates = {
        'test_coverage': {
            'threshold': 90,
            'actual': measure_coverage(release_candidate),
            'mandatory': True
        },
        'critical_bugs': {
            'threshold': 0,
            'actual': count_critical_bugs(release_candidate),
            'mandatory': True
        },
        'performance_regression': {
            'threshold': 5,  # Max 5% regression
            'actual': measure_performance_change(release_candidate),
            'mandatory': True
        },
        'security_vulnerabilities': {
            'threshold': 0,
            'actual': count_security_issues(release_candidate),
            'mandatory': True
        }
    }
    
    return evaluate_quality_gates(gates)
```

## Continuous Improvement

### Test Optimization
```javascript
class TestOptimizer {
    optimizeTestSuite() {
        // Remove redundant tests
        const redundantTests = this.findRedundantTests();
        
        // Identify slow tests for optimization
        const slowTests = this.findSlowTests();
        
        // Suggest test parallelization
        const parallelizationPlan = this.planParallelization();
        
        // Risk-based test selection
        const optimizedSuite = this.selectRiskBasedTests();
        
        return {
            removed: redundantTests,
            optimized: slowTests,
            parallelized: parallelizationPlan,
            suite: optimizedSuite
        };
    }
}
```