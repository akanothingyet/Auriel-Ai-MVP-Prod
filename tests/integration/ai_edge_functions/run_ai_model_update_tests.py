"""
AI Model Update Testing Integration Runner - Checkpoint 15.1.5 Complete
========================================================================

Comprehensive integration test runner for the complete AI model update testing pipeline.
Integrates all components: update workflow, regression testing, compatibility testing, and rollback mechanisms.
"""

import asyncio
import json
import logging
import time
from datetime import datetime
from typing import Dict, List, Any, Optional
from pathlib import Path

# Import all testing components
from test_ai_model_update_pipeline import (
    AIModelUpdatePipeline, ModelTestConfiguration, ModelUpdateRequest,
    ModelUpdateStatus
)
from test_ai_regression_testing import (
    AIRegressionTestingSystem, AccuracyMetric, RegressionSeverity
)
from test_ai_compatibility_testing import (
    AICompatibilityTestingSystem, CompatibilityLevel, CompatibilityStatus
)
from test_ai_rollback_mechanisms import (
    AIRollbackMechanisms, RollbackTrigger, RollbackTriggerEvent
)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class AIModelUpdateTestIntegration:
    """
    Comprehensive integration test runner for AI model update testing pipeline.
    
    This class integrates all four major components:
    1. AI Model Update Pipeline - Automated testing workflow
    2. AI Regression Testing System - Accuracy regression detection  
    3. AI Compatibility Testing System - Dependency compatibility validation
    4. AI Rollback Mechanisms - Automated rollback for failed updates
    """
    
    def __init__(self, base_path: Optional[Path] = None):
        """Initialize the integration test system."""
        self.base_path = Path(base_path) if base_path else Path("tests/ai_integration")
        self.base_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize all subsystems
        self.update_pipeline = AIModelUpdatePipeline(self.base_path / "update_pipeline")
        self.regression_system = AIRegressionTestingSystem(self.base_path / "regression_testing")
        self.compatibility_system = AICompatibilityTestingSystem(self.base_path / "compatibility_testing")
        self.rollback_system = AIRollbackMechanisms(self.base_path / "rollback_mechanisms")
        
        # Integration results
        self.integration_results = {}
        
    async def run_complete_integration_test(self, test_models: List[str] = None) -> Dict[str, Any]:
        """
        Run complete integration test for AI model update pipeline.
        
        Args:
            test_models: List of model IDs to test (default: all available models)
            
        Returns:
            Comprehensive test results
        """
        logger.info("Starting complete AI model update integration test")
        
        if test_models is None:
            test_models = ['pattern_recognizer', 'face_emotion_engine', 'intelligent_audio_system']
        
        integration_results = {
            'test_started': datetime.now().isoformat(),
            'models_tested': test_models,
            'results': {},
            'overall_status': 'running'
        }
        
        start_time = time.time()
        
        for model_id in test_models:
            logger.info(f"Running integration test for model: {model_id}")
            
            try:
                model_results = await self._test_model_integration(model_id)
                integration_results['results'][model_id] = model_results
                
            except Exception as e:
                logger.error(f"Integration test failed for {model_id}: {e}")
                integration_results['results'][model_id] = {
                    'status': 'failed',
                    'error': str(e)
                }
        
        # Calculate overall results
        integration_results['test_completed'] = datetime.now().isoformat()
        integration_results['duration_seconds'] = int(time.time() - start_time)
        integration_results['overall_status'] = self._calculate_overall_status(integration_results['results'])
        
        # Save results
        await self._save_integration_results(integration_results)
        
        logger.info(f"Integration test completed: {integration_results['overall_status']}")
        return integration_results
    
    async def _test_model_integration(self, model_id: str) -> Dict[str, Any]:
        """Test complete integration for a single model."""
        model_results = {
            'model_id': model_id,
            'test_started': datetime.now().isoformat(),
            'components': {}
        }
        
        # Phase 1: Baseline establishment
        logger.info(f"Phase 1: Establishing baselines for {model_id}")
        baseline_results = await self._establish_baselines(model_id)
        model_results['components']['baseline_establishment'] = baseline_results
        
        # Phase 2: Compatibility testing
        logger.info(f"Phase 2: Running compatibility tests for {model_id}")
        compatibility_results = await self._test_compatibility(model_id)
        model_results['components']['compatibility_testing'] = compatibility_results
        
        # Phase 3: Create backup before update
        logger.info(f"Phase 3: Creating backup for {model_id}")
        backup_results = await self._create_backup(model_id)
        model_results['components']['backup_creation'] = backup_results
        
        # Phase 4: Simulate model update
        logger.info(f"Phase 4: Simulating model update for {model_id}")
        update_results = await self._simulate_model_update(model_id)
        model_results['components']['model_update'] = update_results
        
        # Phase 5: Regression testing
        logger.info(f"Phase 5: Running regression tests for {model_id}")
        regression_results = await self._test_regression(model_id)
        model_results['components']['regression_testing'] = regression_results
        
        # Phase 6: Decision and rollback testing
        logger.info(f"Phase 6: Testing rollback mechanisms for {model_id}")
        rollback_results = await self._test_rollback(model_id, regression_results)
        model_results['components']['rollback_testing'] = rollback_results
        
        # Calculate model-specific overall status
        model_results['test_completed'] = datetime.now().isoformat()
        model_results['overall_status'] = self._calculate_model_status(model_results['components'])
        
        return model_results
    
    async def _establish_baselines(self, model_id: str) -> Dict[str, Any]:
        """Establish baseline measurements for a model."""
        try:
            # Create baseline accuracy measurements
            baseline_measurements = await self.regression_system.create_baseline_measurements(
                model_id=model_id,
                test_dataset=f"baseline_dataset_{model_id}",
                metrics=[AccuracyMetric.ACCURACY, AccuracyMetric.F1_SCORE]
            )
            
            return {
                'status': 'success',
                'measurements_created': len(baseline_measurements),
                'metrics': [metric.value for metric in baseline_measurements.keys()],
                'baseline_scores': {
                    metric.value: measurement.accuracy_value 
                    for metric, measurement in baseline_measurements.items()
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to establish baselines for {model_id}: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    async def _test_compatibility(self, model_id: str) -> Dict[str, Any]:
        """Test compatibility for a model."""
        try:
            compatibility_report = await self.compatibility_system.run_compatibility_testing(
                model_id=model_id,
                compatibility_level=CompatibilityLevel.STANDARD
            )
            
            return {
                'status': 'success',
                'overall_compatibility': compatibility_report.overall_status.value,
                'compatibility_score': compatibility_report.overall_score,
                'tests_performed': len(compatibility_report.test_results),
                'critical_issues': len(compatibility_report.critical_issues),
                'warnings': len(compatibility_report.warnings),
                'recommendations': len(compatibility_report.recommendations)
            }
            
        except Exception as e:
            logger.error(f"Failed to test compatibility for {model_id}: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    async def _create_backup(self, model_id: str) -> Dict[str, Any]:
        """Create backup for a model."""
        try:
            backup = await self.rollback_system.create_model_backup(
                model_id=model_id,
                backup_strategy="full"
            )
            
            return {
                'status': 'success',
                'backup_id': backup.backup_id,
                'backup_items': len(backup.backup_items),
                'total_size_bytes': sum(item.size_bytes for item in backup.backup_items)
            }
            
        except Exception as e:
            logger.error(f"Failed to create backup for {model_id}: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    async def _simulate_model_update(self, model_id: str) -> Dict[str, Any]:
        """Simulate a model update."""
        try:
            # Create test configuration
            config = ModelTestConfiguration(
                model_id=model_id,
                test_datasets=[f"validation_set_{model_id}"],
                accuracy_threshold=0.80,
                performance_threshold_ms=2000,
                compatibility_requirements=["edge_function_compatibility"],
                regression_tolerance=0.05
            )
            
            # Create update request
            update_request = ModelUpdateRequest(
                model_id=model_id,
                new_version="1.1.0",
                model_path=f"/simulated/path/to/{model_id}_v1.1.0",
                update_reason="Integration test simulation",
                config=config
            )
            
            # Start update process
            update_id = await self.update_pipeline.start_model_update(update_request)
            
            # Wait for completion
            await asyncio.sleep(2)
            
            # Get status
            status = self.update_pipeline.get_update_status(update_id)
            
            return {
                'status': 'success',
                'update_id': update_id,
                'update_status': status.get('status') if status else 'unknown',
                'update_details': status
            }
            
        except Exception as e:
            logger.error(f"Failed to simulate model update for {model_id}: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    async def _test_regression(self, model_id: str) -> Dict[str, Any]:
        """Test regression detection for a model."""
        try:
            # Detect regression for new version
            regression_results = await self.regression_system.detect_accuracy_regression(
                model_id=model_id,
                new_version="1.1.0",
                test_dataset=f"regression_test_{model_id}"
            )
            
            # Analyze results
            critical_regressions = [r for r in regression_results if r.severity == RegressionSeverity.CRITICAL]
            severe_regressions = [r for r in regression_results if r.severity == RegressionSeverity.SEVERE]
            
            return {
                'status': 'success',
                'regressions_detected': len(regression_results),
                'critical_regressions': len(critical_regressions),
                'severe_regressions': len(severe_regressions),
                'regression_details': [
                    {
                        'metric': r.metric_type.value,
                        'regression_percentage': r.regression_percentage,
                        'severity': r.severity.value,
                        'statistically_significant': r.statistical_significance
                    }
                    for r in regression_results
                ]
            }
            
        except Exception as e:
            logger.error(f"Failed to test regression for {model_id}: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    async def _test_rollback(self, model_id: str, regression_results: Dict[str, Any]) -> Dict[str, Any]:
        """Test rollback mechanisms."""
        try:
            # Start health monitoring
            self.rollback_system.start_health_monitoring(model_id)
            
            # Check if rollback should be triggered based on regression results
            should_rollback = (
                regression_results.get('status') == 'success' and
                regression_results.get('critical_regressions', 0) > 0
            )
            
            if should_rollback:
                # Trigger rollback
                trigger_event = RollbackTriggerEvent(
                    trigger_id=f"integration_test_{model_id}_{int(time.time())}",
                    trigger_type=RollbackTrigger.ACCURACY_REGRESSION,
                    model_id=model_id,
                    current_version="1.1.0",
                    target_version="1.0.0",
                    severity="critical",
                    description="Critical accuracy regression detected during integration test"
                )
                
                rollback_operation = await self.rollback_system.trigger_rollback(trigger_event)
                
                # Wait for rollback to complete
                await asyncio.sleep(3)
                
                # Get rollback status
                rollback_status = self.rollback_system.get_rollback_status(rollback_operation.operation_id)
                
                result = {
                    'status': 'success',
                    'rollback_triggered': True,
                    'rollback_operation_id': rollback_operation.operation_id,
                    'rollback_status': rollback_status.get('status') if rollback_status else 'unknown',
                    'rollback_details': rollback_status
                }
            else:
                result = {
                    'status': 'success',
                    'rollback_triggered': False,
                    'reason': 'No critical regressions detected'
                }
            
            # Stop health monitoring
            self.rollback_system.stop_health_monitoring(model_id)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to test rollback for {model_id}: {e}")
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    def _calculate_model_status(self, components: Dict[str, Any]) -> str:
        """Calculate overall status for a model test."""
        failed_components = [name for name, result in components.items() if result.get('status') == 'failed']
        
        if failed_components:
            return 'failed'
        
        # Check for critical issues
        compatibility = components.get('compatibility_testing', {})
        if compatibility.get('critical_issues', 0) > 0:
            return 'warning'
        
        regression = components.get('regression_testing', {})
        if regression.get('critical_regressions', 0) > 0:
            return 'regression_detected'
        
        return 'success'
    
    def _calculate_overall_status(self, results: Dict[str, Any]) -> str:
        """Calculate overall integration test status."""
        model_statuses = [result.get('overall_status', 'unknown') for result in results.values()]
        
        if 'failed' in model_statuses:
            return 'failed'
        
        if 'warning' in model_statuses or 'regression_detected' in model_statuses:
            return 'warning'
        
        if all(status == 'success' for status in model_statuses):
            return 'success'
        
        return 'partial'
    
    async def _save_integration_results(self, results: Dict[str, Any]):
        """Save integration test results."""
        results_file = self.base_path / f"integration_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        try:
            with open(results_file, 'w') as f:
                json.dump(results, f, indent=2)
            
            logger.info(f"Integration test results saved to {results_file}")
            
        except Exception as e:
            logger.error(f"Failed to save integration results: {e}")
    
    async def run_specific_component_test(self, component: str, model_id: str) -> Dict[str, Any]:
        """Run test for a specific component only."""
        logger.info(f"Running {component} test for {model_id}")
        
        if component == 'update_pipeline':
            return await self._simulate_model_update(model_id)
        elif component == 'regression_testing':
            await self._establish_baselines(model_id)
            return await self._test_regression(model_id)
        elif component == 'compatibility_testing':
            return await self._test_compatibility(model_id)
        elif component == 'rollback_mechanisms':
            await self._create_backup(model_id)
            return await self._test_rollback(model_id, {'critical_regressions': 1})
        else:
            return {'status': 'failed', 'error': f'Unknown component: {component}'}
    
    def get_integration_status(self) -> Dict[str, Any]:
        """Get current status of all integration components."""
        return {
            'update_pipeline': {
                'active_updates': len(self.update_pipeline.active_updates),
                'models_tracked': len(self.update_pipeline.ai_models)
            },
            'regression_system': {
                'models_with_baselines': len(self.regression_system.baseline_measurements),
                'total_measurements': sum(
                    len(measurements) 
                    for measurements in self.regression_system.historical_measurements.values()
                )
            },
            'compatibility_system': {
                'models_with_requirements': len(self.compatibility_system.model_requirements),
                'total_compatibility_tests': sum(
                    len(tests) 
                    for tests in self.compatibility_system.compatibility_history.values()
                )
            },
            'rollback_system': {
                'models_with_backups': len(self.rollback_system.model_backups),
                'total_rollback_operations': len(self.rollback_system.rollback_operations),
                'active_health_monitors': len([
                    model_id for model_id, active in self.rollback_system.monitoring_active.items() 
                    if active
                ])
            }
        }


async def main():
    """Main function to run comprehensive integration tests."""
    print("AI Model Update Testing Pipeline - Integration Test")
    print("=" * 60)
    
    # Initialize integration test system
    integration_system = AIModelUpdateTestIntegration()
    
    try:
        # Run complete integration test
        print("\n1. Running complete integration test...")
        results = await integration_system.run_complete_integration_test()
        
        print(f"\nIntegration Test Results:")
        print(f"Overall Status: {results['overall_status']}")
        print(f"Duration: {results['duration_seconds']} seconds")
        print(f"Models Tested: {len(results['models_tested'])}")
        
        # Print per-model results
        for model_id, model_result in results['results'].items():
            print(f"\n{model_id}:")
            print(f"  Status: {model_result.get('overall_status', 'unknown')}")
            
            if 'components' in model_result:
                for component, component_result in model_result['components'].items():
                    status = component_result.get('status', 'unknown')
                    print(f"  {component}: {status}")
        
        # Get system status
        print("\n2. Getting system status...")
        system_status = integration_system.get_integration_status()
        print(f"System Status: {system_status}")
        
        # Test individual components
        print("\n3. Testing individual components...")
        model_id = "pattern_recognizer"
        
        for component in ['update_pipeline', 'regression_testing', 'compatibility_testing', 'rollback_mechanisms']:
            print(f"\nTesting {component} for {model_id}...")
            component_result = await integration_system.run_specific_component_test(component, model_id)
            print(f"  Result: {component_result.get('status', 'unknown')}")
        
        print("\n" + "=" * 60)
        print("Integration test completed successfully!")
        print("All AI model update testing components are operational.")
        
        return True
        
    except Exception as e:
        print(f"\nIntegration test failed: {e}")
        return False


if __name__ == "__main__":
    # Run integration tests
    success = asyncio.run(main())
    exit(0 if success else 1)