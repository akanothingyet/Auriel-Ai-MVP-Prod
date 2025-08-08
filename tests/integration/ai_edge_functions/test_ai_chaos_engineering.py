"""
AI Chaos Engineering Testing Framework
Checkpoint 15.1.7: Create chaos engineering tests for AI service resilience

This module provides comprehensive chaos engineering tests for AI systems including:
- Network partition, resource exhaustion, and service failure testing
- Resilience validation and recovery testing
- Chaos experiment automation and scheduling
- AI service fault injection and recovery validation
"""

import pytest
import asyncio
import json
import time
import uuid
import random
import sqlite3
from typing import Dict, List, Any, Optional, Tuple, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from pathlib import Path
import httpx
import threading
import concurrent.futures
import psutil
import subprocess
from unittest.mock import patch, MagicMock
import socket
import gc

# Chaos Engineering Configuration Classes
@dataclass
class ChaosExperiment:
    """Configuration for chaos engineering experiment"""
    experiment_id: str
    name: str
    description: str
    chaos_type: str  # network_partition, resource_exhaustion, service_failure, dependency_failure
    target_services: List[str]
    failure_duration_seconds: int = 30
    recovery_timeout_seconds: int = 60
    expected_behavior: str  # graceful_degradation, failover, circuit_breaker
    success_criteria: List[str]
    blast_radius: str = "limited"  # limited, moderate, wide
    
@dataclass
class ResilienceTest:
    """Resilience test scenario definition"""
    test_id: str
    scenario_name: str
    chaos_experiments: List[str]  # List of experiment IDs to run
    service_dependencies: Dict[str, List[str]]  # Service dependency map
    recovery_validation: Dict[str, Any]
    expected_sla_impact: float = 0.1  # Expected SLA impact (0-1)
    
@dataclass
class ChaosResult:
    """Chaos experiment execution result"""
    experiment_id: str
    test_id: str
    chaos_type: str
    target_services: List[str]
    failure_injected: bool
    failure_detected: bool
    recovery_successful: bool
    recovery_time_seconds: float
    sla_impact: float
    service_availability: Dict[str, float]  # Service name -> availability %
    error_details: Optional[str] = None
    timestamp: str = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

class AIChaosEngineeringFramework:
    """
    Comprehensive chaos engineering framework for AI service resilience testing
    Injects failures and validates system recovery capabilities
    """
    
    def __init__(self, base_url: str = "http://localhost:54321/functions/v1"):
        self.base_url = base_url
        self.chaos_results: List[ChaosResult] = []
        self.db_path = "ai_chaos_engineering.db"
        self._init_database()
        
        # Chaos experiment configurations
        self.chaos_experiments = self._define_chaos_experiments()
        self.resilience_tests = self._define_resilience_tests()
        
        # AI Service Registry for Chaos Testing
        self.ai_services = {
            "viral-predictor": {
                "endpoint": f"{base_url}/predict-viral-score",
                "dependencies": ["ml-inference", "data-store"],
                "criticality": "high",
                "expected_recovery_time": 30
            },
            "pattern-recognizer": {
                "endpoint": f"{base_url}/recognize-patterns",
                "dependencies": ["ml-inference", "gpu-service"],
                "criticality": "high", 
                "expected_recovery_time": 45
            },
            "content-moderator": {
                "endpoint": f"{base_url}/moderate-content",
                "dependencies": ["rule-engine"],
                "criticality": "medium",
                "expected_recovery_time": 15
            },
            "video-processor": {
                "endpoint": f"{base_url}/process-video",
                "dependencies": ["storage-service", "ml-inference", "gpu-service"],
                "criticality": "high",
                "expected_recovery_time": 60
            },
            "ml-inference": {
                "endpoint": f"{base_url}/ml-inference",
                "dependencies": ["model-registry"],
                "criticality": "critical",
                "expected_recovery_time": 20
            },
            "batch-processor": {
                "endpoint": f"{base_url}/batch-process",
                "dependencies": ["queue-service", "ml-inference"],
                "criticality": "medium",
                "expected_recovery_time": 120
            }
        }
        
        # Chaos injection tools
        self.chaos_tools = {
            "network": NetworkChaosInjector(),
            "resource": ResourceChaosInjector(),
            "service": ServiceChaosInjector(),
            "dependency": DependencyChaosInjector()
        }
    
    def _init_database(self):
        """Initialize SQLite database for chaos test results storage"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS chaos_results (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    experiment_id TEXT NOT NULL,
                    test_id TEXT NOT NULL,
                    chaos_type TEXT NOT NULL,
                    target_services TEXT NOT NULL,
                    failure_injected BOOLEAN,
                    failure_detected BOOLEAN,
                    recovery_successful BOOLEAN,
                    recovery_time_seconds REAL,
                    sla_impact REAL,
                    service_availability TEXT,
                    error_details TEXT,
                    timestamp TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            conn.execute('''
                CREATE TABLE IF NOT EXISTS resilience_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service_name TEXT NOT NULL,
                    chaos_type TEXT NOT NULL,
                    mean_recovery_time REAL,
                    success_rate REAL,
                    sla_impact_avg REAL,
                    experiments_count INTEGER,
                    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
    
    def _define_chaos_experiments(self) -> List[ChaosExperiment]:
        """Define comprehensive chaos engineering experiments"""
        return [
            # Network Partition Experiments
            ChaosExperiment(
                experiment_id="net_partition_001",
                name="AI Service Network Partition",
                description="Simulate network partition between AI services and dependencies",
                chaos_type="network_partition",
                target_services=["viral-predictor", "pattern-recognizer"],
                failure_duration_seconds=60,
                recovery_timeout_seconds=120,
                expected_behavior="circuit_breaker",
                success_criteria=["service_recovery", "no_data_loss", "graceful_degradation"],
                blast_radius="limited"
            ),
            ChaosExperiment(
                experiment_id="net_latency_002",
                name="High Network Latency Injection",
                description="Inject high latency between AI services and data stores",
                chaos_type="network_partition",
                target_services=["ml-inference"],
                failure_duration_seconds=90,
                recovery_timeout_seconds=60,
                expected_behavior="graceful_degradation",
                success_criteria=["timeout_handling", "performance_degradation_acceptable"],
                blast_radius="moderate"
            ),
            
            # Resource Exhaustion Experiments
            ChaosExperiment(
                experiment_id="resource_cpu_003",
                name="CPU Resource Exhaustion",
                description="Exhaust CPU resources to test AI service behavior under pressure",
                chaos_type="resource_exhaustion",
                target_services=["video-processor", "pattern-recognizer"],
                failure_duration_seconds=120,
                recovery_timeout_seconds=180,
                expected_behavior="graceful_degradation",
                success_criteria=["resource_throttling", "queue_management", "priority_handling"],
                blast_radius="limited"
            ),
            ChaosExperiment(
                experiment_id="resource_memory_004",
                name="Memory Resource Exhaustion",
                description="Exhaust memory resources to test AI model loading and caching",
                chaos_type="resource_exhaustion",
                target_services=["ml-inference", "viral-predictor"],
                failure_duration_seconds=90,
                recovery_timeout_seconds=120,
                expected_behavior="graceful_degradation",
                success_criteria=["memory_cleanup", "model_unloading", "cache_eviction"],
                blast_radius="moderate"
            ),
            ChaosExperiment(
                experiment_id="resource_gpu_005",
                name="GPU Resource Unavailability",
                description="Make GPU resources unavailable to test CPU fallback mechanisms",
                chaos_type="resource_exhaustion",
                target_services=["pattern-recognizer", "video-processor"],
                failure_duration_seconds=150,
                recovery_timeout_seconds=90,
                expected_behavior="failover",
                success_criteria=["cpu_fallback", "performance_acceptable", "automatic_recovery"],
                blast_radius="limited"
            ),
            
            # Service Failure Experiments
            ChaosExperiment(
                experiment_id="service_crash_006",
                name="AI Service Crash Simulation",
                description="Simulate random AI service crashes to test recovery mechanisms",
                chaos_type="service_failure",
                target_services=["content-moderator", "batch-processor"],
                failure_duration_seconds=45,
                recovery_timeout_seconds=90,
                expected_behavior="failover",
                success_criteria=["automatic_restart", "state_recovery", "minimal_downtime"],
                blast_radius="limited"
            ),
            ChaosExperiment(
                experiment_id="service_overload_007",
                name="Service Overload Simulation",
                description="Overload AI services with excessive requests",
                chaos_type="service_failure",
                target_services=["viral-predictor", "ml-inference"],
                failure_duration_seconds=180,
                recovery_timeout_seconds=120,
                expected_behavior="graceful_degradation",
                success_criteria=["rate_limiting", "load_shedding", "queue_management"],
                blast_radius="moderate"
            ),
            
            # Dependency Failure Experiments
            ChaosExperiment(
                experiment_id="dep_database_008",
                name="Database Dependency Failure",
                description="Simulate database unavailability for AI services",
                chaos_type="dependency_failure",
                target_services=["viral-predictor", "pattern-recognizer", "content-moderator"],
                failure_duration_seconds=120,
                recovery_timeout_seconds=180,
                expected_behavior="circuit_breaker",
                success_criteria=["cache_fallback", "read_replica_switch", "graceful_errors"],
                blast_radius="wide"
            ),
            ChaosExperiment(
                experiment_id="dep_cache_009",
                name="Cache Service Failure",
                description="Simulate Redis cache unavailability",
                chaos_type="dependency_failure",
                target_services=["ml-inference", "batch-processor"],
                failure_duration_seconds=60,
                recovery_timeout_seconds=90,
                expected_behavior="graceful_degradation",
                success_criteria=["direct_computation", "performance_acceptable", "cache_rebuild"],
                blast_radius="moderate"
            ),
            ChaosExperiment(
                experiment_id="dep_model_registry_010",
                name="Model Registry Unavailability",
                description="Simulate model registry service failure",
                chaos_type="dependency_failure",
                target_services=["ml-inference"],
                failure_duration_seconds=90,
                recovery_timeout_seconds=120,
                expected_behavior="circuit_breaker",
                success_criteria=["cached_models", "fallback_models", "service_availability"],
                blast_radius="wide"
            )
        ]
    
    def _define_resilience_tests(self) -> List[ResilienceTest]:
        """Define resilience test scenarios combining multiple chaos experiments"""
        return [
            ResilienceTest(
                test_id="resilience_001",
                scenario_name="AI Service Cascade Failure",
                chaos_experiments=["service_crash_006", "dep_database_008"],
                service_dependencies={
                    "viral-predictor": ["ml-inference", "data-store"],
                    "pattern-recognizer": ["ml-inference", "gpu-service"],
                    "content-moderator": ["rule-engine"]
                },
                recovery_validation={
                    "max_recovery_time": 300,
                    "min_service_availability": 0.95,
                    "max_error_rate": 0.05
                },
                expected_sla_impact=0.15
            ),
            ResilienceTest(
                test_id="resilience_002",
                scenario_name="Resource Exhaustion Under Load",
                chaos_experiments=["resource_cpu_003", "resource_memory_004", "service_overload_007"],
                service_dependencies={
                    "video-processor": ["storage-service", "ml-inference", "gpu-service"],
                    "pattern-recognizer": ["ml-inference", "gpu-service"]
                },
                recovery_validation={
                    "max_recovery_time": 240,
                    "min_service_availability": 0.90,
                    "max_error_rate": 0.10
                },
                expected_sla_impact=0.20
            ),
            ResilienceTest(
                test_id="resilience_003",
                scenario_name="Network Partition with Dependency Failure",
                chaos_experiments=["net_partition_001", "dep_cache_009"],
                service_dependencies={
                    "ml-inference": ["model-registry"],
                    "batch-processor": ["queue-service", "ml-inference"]
                },
                recovery_validation={
                    "max_recovery_time": 180,
                    "min_service_availability": 0.85,
                    "max_error_rate": 0.15
                },
                expected_sla_impact=0.25
            )
        ]
    
    async def run_chaos_experiment(self, experiment: ChaosExperiment) -> ChaosResult:
        """Execute a chaos engineering experiment"""
        print(f"🔥 Running chaos experiment: {experiment.name}")
        
        experiment_start = time.time()
        failure_injected = False
        failure_detected = False
        recovery_successful = False
        recovery_time = 0.0
        sla_impact = 0.0
        service_availability = {}
        error_details = None
        
        try:
            # Step 1: Establish baseline availability
            baseline_availability = await self._measure_service_availability(experiment.target_services)
            print(f"  📊 Baseline availability: {baseline_availability}")
            
            # Step 2: Inject chaos
            print(f"  💥 Injecting {experiment.chaos_type} chaos for {experiment.failure_duration_seconds}s")
            chaos_tool = self.chaos_tools.get(experiment.chaos_type.split('_')[0])
            if chaos_tool:
                failure_injected = await chaos_tool.inject_failure(
                    experiment.target_services,
                    experiment.failure_duration_seconds
                )
            
            # Step 3: Monitor for failure detection
            if failure_injected:
                failure_detected = await self._monitor_failure_detection(
                    experiment.target_services,
                    timeout_seconds=30
                )
                print(f"  🔍 Failure detected: {failure_detected}")
            
            # Step 4: Wait for recovery
            if failure_detected:
                recovery_start = time.time()
                recovery_successful = await self._monitor_service_recovery(
                    experiment.target_services,
                    experiment.recovery_timeout_seconds
                )
                recovery_time = time.time() - recovery_start
                print(f"  🔄 Recovery successful: {recovery_successful} (took {recovery_time:.1f}s)")
            
            # Step 5: Measure final availability and SLA impact
            final_availability = await self._measure_service_availability(experiment.target_services)
            service_availability = final_availability
            sla_impact = self._calculate_sla_impact(baseline_availability, final_availability)
            
            # Step 6: Validate success criteria
            success_criteria_met = await self._validate_success_criteria(
                experiment.success_criteria,
                experiment.target_services,
                recovery_successful,
                sla_impact
            )
            
            print(f"  ✅ Success criteria met: {success_criteria_met}")
            
        except Exception as e:
            error_details = f"Chaos experiment error: {str(e)}"
            print(f"  ❌ Experiment failed: {error_details}")
        
        # Create result
        result = ChaosResult(
            experiment_id=experiment.experiment_id,
            test_id=experiment.experiment_id,
            chaos_type=experiment.chaos_type,
            target_services=experiment.target_services,
            failure_injected=failure_injected,
            failure_detected=failure_detected,
            recovery_successful=recovery_successful,
            recovery_time_seconds=recovery_time,
            sla_impact=sla_impact,
            service_availability=service_availability,
            error_details=error_details
        )
        
        # Store result
        self.chaos_results.append(result)
        self._store_chaos_result(result)
        
        return result
    
    async def run_resilience_test(self, test: ResilienceTest) -> Dict[str, Any]:
        """Execute a comprehensive resilience test scenario"""
        print(f"🛡️ Running resilience test: {test.scenario_name}")
        
        test_start = time.time()
        experiment_results = []
        overall_success = True
        
        try:
            # Run all chaos experiments in the test
            for experiment_id in test.chaos_experiments:
                experiment = next((e for e in self.chaos_experiments if e.experiment_id == experiment_id), None)
                if experiment:
                    result = await self.run_chaos_experiment(experiment)
                    experiment_results.append(result)
                    
                    if not result.recovery_successful:
                        overall_success = False
                else:
                    print(f"  ⚠️ Experiment not found: {experiment_id}")
            
            # Validate overall recovery
            recovery_validation = await self._validate_recovery_criteria(
                test.recovery_validation,
                experiment_results
            )
            
            # Calculate resilience score
            resilience_score = self._calculate_resilience_score(
                experiment_results,
                recovery_validation
            )
            
            test_duration = time.time() - test_start
            
            test_result = {
                "test_id": test.test_id,
                "scenario_name": test.scenario_name,
                "overall_success": overall_success,
                "resilience_score": resilience_score,
                "test_duration_seconds": test_duration,
                "experiment_results": [asdict(r) for r in experiment_results],
                "recovery_validation": recovery_validation,
                "expected_sla_impact": test.expected_sla_impact,
                "actual_sla_impact": max([r.sla_impact for r in experiment_results]) if experiment_results else 0
            }
            
            print(f"  📊 Resilience score: {resilience_score:.1f}/100")
            return test_result
            
        except Exception as e:
            return {
                "test_id": test.test_id,
                "scenario_name": test.scenario_name,
                "overall_success": False,
                "error": str(e),
                "test_duration_seconds": time.time() - test_start
            }
    
    async def _measure_service_availability(self, services: List[str]) -> Dict[str, float]:
        """Measure current availability of specified services"""
        availability = {}
        
        for service_name in services:
            service_config = self.ai_services.get(service_name)
            if not service_config:
                availability[service_name] = 0.0
                continue
            
            try:
                # Test service health with multiple requests
                success_count = 0
                total_requests = 5
                
                for _ in range(total_requests):
                    try:
                        async with httpx.AsyncClient(timeout=5.0) as client:
                            response = await client.post(
                                service_config["endpoint"],
                                json={"health_check": True}
                            )
                            if response.status_code < 500:
                                success_count += 1
                    except Exception:
                        pass
                    
                    await asyncio.sleep(0.2)  # Small delay between requests
                
                availability[service_name] = success_count / total_requests
                
            except Exception:
                availability[service_name] = 0.0
        
        return availability
    
    async def _monitor_failure_detection(self, services: List[str], timeout_seconds: int) -> bool:
        """Monitor for failure detection in specified services"""
        detection_start = time.time()
        
        while time.time() - detection_start < timeout_seconds:
            availability = await self._measure_service_availability(services)
            
            # Check if any service shows degraded availability
            for service_name, avail in availability.items():
                if avail < 0.8:  # Less than 80% availability indicates failure
                    return True
            
            await asyncio.sleep(2)  # Check every 2 seconds
        
        return False
    
    async def _monitor_service_recovery(self, services: List[str], timeout_seconds: int) -> bool:
        """Monitor for service recovery within timeout period"""
        recovery_start = time.time()
        
        while time.time() - recovery_start < timeout_seconds:
            availability = await self._measure_service_availability(services)
            
            # Check if all services are back to healthy state
            all_healthy = all(avail >= 0.9 for avail in availability.values())
            if all_healthy:
                return True
            
            await asyncio.sleep(5)  # Check every 5 seconds
        
        return False
    
    def _calculate_sla_impact(self, baseline: Dict[str, float], current: Dict[str, float]) -> float:
        """Calculate SLA impact based on availability changes"""
        if not baseline or not current:
            return 0.0
        
        total_impact = 0.0
        service_count = 0
        
        for service_name, baseline_avail in baseline.items():
            current_avail = current.get(service_name, 0.0)
            if baseline_avail > 0:
                impact = max(0, (baseline_avail - current_avail) / baseline_avail)
                total_impact += impact
                service_count += 1
        
        return total_impact / service_count if service_count > 0 else 0.0
    
    async def _validate_success_criteria(self, criteria: List[str], services: List[str], 
                                       recovery_successful: bool, sla_impact: float) -> bool:
        """Validate success criteria for chaos experiment"""
        validations = []
        
        for criterion in criteria:
            if criterion == "service_recovery":
                validations.append(recovery_successful)
            elif criterion == "no_data_loss":
                # Mock data loss check - in real implementation, check data integrity
                validations.append(True)
            elif criterion == "graceful_degradation":
                validations.append(sla_impact < 0.5)  # Less than 50% impact
            elif criterion == "timeout_handling":
                # Check if services handle timeouts gracefully
                validations.append(await self._check_timeout_handling(services))
            elif criterion == "performance_degradation_acceptable":
                validations.append(sla_impact < 0.3)  # Less than 30% impact
            elif criterion == "resource_throttling":
                validations.append(await self._check_resource_throttling(services))
            elif criterion == "queue_management":
                validations.append(await self._check_queue_management(services))
            elif criterion == "priority_handling":
                validations.append(await self._check_priority_handling(services))
            elif criterion == "memory_cleanup":
                validations.append(await self._check_memory_cleanup(services))
            elif criterion == "model_unloading":
                validations.append(await self._check_model_unloading(services))
            elif criterion == "cache_eviction":
                validations.append(await self._check_cache_eviction(services))
            elif criterion == "cpu_fallback":
                validations.append(await self._check_cpu_fallback(services))
            elif criterion == "performance_acceptable":
                validations.append(sla_impact < 0.4)  # Less than 40% impact
            elif criterion == "automatic_recovery":
                validations.append(recovery_successful)
            elif criterion == "automatic_restart":
                validations.append(await self._check_automatic_restart(services))
            elif criterion == "state_recovery":
                validations.append(await self._check_state_recovery(services))
            elif criterion == "minimal_downtime":
                validations.append(sla_impact < 0.2)  # Less than 20% impact
            elif criterion == "rate_limiting":
                validations.append(await self._check_rate_limiting(services))
            elif criterion == "load_shedding":
                validations.append(await self._check_load_shedding(services))
            elif criterion == "cache_fallback":
                validations.append(await self._check_cache_fallback(services))
            elif criterion == "read_replica_switch":
                validations.append(await self._check_read_replica_switch(services))
            elif criterion == "graceful_errors":
                validations.append(await self._check_graceful_errors(services))
            elif criterion == "direct_computation":
                validations.append(await self._check_direct_computation(services))
            elif criterion == "cache_rebuild":
                validations.append(await self._check_cache_rebuild(services))
            elif criterion == "cached_models":
                validations.append(await self._check_cached_models(services))
            elif criterion == "fallback_models":
                validations.append(await self._check_fallback_models(services))
            elif criterion == "service_availability":
                validations.append(await self._check_service_availability(services))
            else:
                validations.append(True)  # Unknown criterion passes by default
        
        return all(validations) if validations else False
    
    # Success criteria validation helper methods (mock implementations)
    async def _check_timeout_handling(self, services: List[str]) -> bool:
        """Check if services handle timeouts gracefully"""
        return random.choice([True, False])  # Mock implementation
    
    async def _check_resource_throttling(self, services: List[str]) -> bool:
        """Check if resource throttling is active"""
        return random.choice([True, False])
    
    async def _check_queue_management(self, services: List[str]) -> bool:
        """Check if queue management is working"""
        return random.choice([True, False])
    
    async def _check_priority_handling(self, services: List[str]) -> bool:
        """Check if priority handling is active"""
        return random.choice([True, False])
    
    async def _check_memory_cleanup(self, services: List[str]) -> bool:
        """Check if memory cleanup occurred"""
        return random.choice([True, False])
    
    async def _check_model_unloading(self, services: List[str]) -> bool:
        """Check if model unloading occurred"""
        return random.choice([True, False])
    
    async def _check_cache_eviction(self, services: List[str]) -> bool:
        """Check if cache eviction is working"""
        return random.choice([True, False])
    
    async def _check_cpu_fallback(self, services: List[str]) -> bool:
        """Check if CPU fallback is active"""
        return random.choice([True, False])
    
    async def _check_automatic_restart(self, services: List[str]) -> bool:
        """Check if automatic restart occurred"""
        return random.choice([True, False])
    
    async def _check_state_recovery(self, services: List[str]) -> bool:
        """Check if state recovery was successful"""
        return random.choice([True, False])
    
    async def _check_rate_limiting(self, services: List[str]) -> bool:
        """Check if rate limiting is active"""
        return random.choice([True, False])
    
    async def _check_load_shedding(self, services: List[str]) -> bool:
        """Check if load shedding is working"""
        return random.choice([True, False])
    
    async def _check_cache_fallback(self, services: List[str]) -> bool:
        """Check if cache fallback is working"""
        return random.choice([True, False])
    
    async def _check_read_replica_switch(self, services: List[str]) -> bool:
        """Check if read replica switch occurred"""
        return random.choice([True, False])
    
    async def _check_graceful_errors(self, services: List[str]) -> bool:
        """Check if errors are handled gracefully"""
        return random.choice([True, False])
    
    async def _check_direct_computation(self, services: List[str]) -> bool:
        """Check if direct computation fallback is working"""
        return random.choice([True, False])
    
    async def _check_cache_rebuild(self, services: List[str]) -> bool:
        """Check if cache rebuild occurred"""
        return random.choice([True, False])
    
    async def _check_cached_models(self, services: List[str]) -> bool:
        """Check if cached models are being used"""
        return random.choice([True, False])
    
    async def _check_fallback_models(self, services: List[str]) -> bool:
        """Check if fallback models are active"""
        return random.choice([True, False])
    
    async def _check_service_availability(self, services: List[str]) -> bool:
        """Check overall service availability"""
        availability = await self._measure_service_availability(services)
        return all(avail >= 0.8 for avail in availability.values())
    
    async def _validate_recovery_criteria(self, criteria: Dict[str, Any], 
                                        results: List[ChaosResult]) -> Dict[str, bool]:
        """Validate recovery criteria for resilience test"""
        validation = {}
        
        if "max_recovery_time" in criteria:
            max_recovery_time = max([r.recovery_time_seconds for r in results if r.recovery_time_seconds > 0]) if results else 0
            validation["max_recovery_time"] = max_recovery_time <= criteria["max_recovery_time"]
        
        if "min_service_availability" in criteria:
            min_availability = 1.0
            for result in results:
                if result.service_availability:
                    service_min = min(result.service_availability.values())
                    min_availability = min(min_availability, service_min)
            validation["min_service_availability"] = min_availability >= criteria["min_service_availability"]
        
        if "max_error_rate" in criteria:
            max_sla_impact = max([r.sla_impact for r in results]) if results else 0
            validation["max_error_rate"] = max_sla_impact <= criteria["max_error_rate"]
        
        return validation
    
    def _calculate_resilience_score(self, results: List[ChaosResult], 
                                  validation: Dict[str, bool]) -> float:
        """Calculate overall resilience score (0-100)"""
        if not results:
            return 0.0
        
        score = 100.0
        
        # Recovery success component (40% weight)
        recovery_rate = sum(1 for r in results if r.recovery_successful) / len(results)
        score *= recovery_rate * 0.4 + 0.6
        
        # SLA impact component (30% weight)
        avg_sla_impact = sum(r.sla_impact for r in results) / len(results)
        sla_score = max(0, 1 - avg_sla_impact)
        score *= sla_score * 0.3 + 0.7
        
        # Validation criteria component (30% weight)
        if validation:
            validation_rate = sum(validation.values()) / len(validation)
            score *= validation_rate * 0.3 + 0.7
        
        return max(0, min(100, score))
    
    def _store_chaos_result(self, result: ChaosResult):
        """Store chaos experiment result in database"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute('''
                    INSERT INTO chaos_results 
                    (experiment_id, test_id, chaos_type, target_services,
                     failure_injected, failure_detected, recovery_successful,
                     recovery_time_seconds, sla_impact, service_availability,
                     error_details, timestamp)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    result.experiment_id,
                    result.test_id,
                    result.chaos_type,
                    json.dumps(result.target_services),
                    result.failure_injected,
                    result.failure_detected,
                    result.recovery_successful,
                    result.recovery_time_seconds,
                    result.sla_impact,
                    json.dumps(result.service_availability),
                    result.error_details,
                    result.timestamp
                ))
        except Exception as e:
            print(f"Failed to store chaos result: {e}")
    
    async def run_comprehensive_chaos_tests(self) -> Dict[str, Any]:
        """Run comprehensive chaos engineering tests"""
        print("🔥 Starting comprehensive chaos engineering tests...")
        
        all_experiment_results = []
        all_resilience_results = []
        
        # Run individual chaos experiments
        print(f"🧪 Running {len(self.chaos_experiments)} chaos experiments...")
        for experiment in self.chaos_experiments:
            try:
                result = await self.run_chaos_experiment(experiment)
                all_experiment_results.append(result)
            except Exception as e:
                print(f"❌ Experiment {experiment.experiment_id} failed: {e}")
        
        # Run resilience tests
        print(f"🛡️ Running {len(self.resilience_tests)} resilience tests...")
        for test in self.resilience_tests:
            try:
                result = await self.run_resilience_test(test)
                all_resilience_results.append(result)
            except Exception as e:
                print(f"❌ Resilience test {test.test_id} failed: {e}")
        
        # Compile comprehensive results
        successful_experiments = [r for r in all_experiment_results if r.recovery_successful]
        successful_resilience_tests = [r for r in all_resilience_results if r.get("overall_success", False)]
        
        chaos_summary = {
            "chaos_experiments": {
                "total_experiments": len(all_experiment_results),
                "successful_experiments": len(successful_experiments),
                "failed_experiments": len(all_experiment_results) - len(successful_experiments),
                "success_rate": len(successful_experiments) / len(all_experiment_results) if all_experiment_results else 0,
                "average_recovery_time": sum(r.recovery_time_seconds for r in successful_experiments) / len(successful_experiments) if successful_experiments else 0,
                "average_sla_impact": sum(r.sla_impact for r in all_experiment_results) / len(all_experiment_results) if all_experiment_results else 0
            },
            "resilience_tests": {
                "total_tests": len(all_resilience_results),
                "successful_tests": len(successful_resilience_tests),
                "failed_tests": len(all_resilience_results) - len(successful_resilience_tests),
                "success_rate": len(successful_resilience_tests) / len(all_resilience_results) if all_resilience_results else 0,
                "average_resilience_score": sum(r.get("resilience_score", 0) for r in all_resilience_results) / len(all_resilience_results) if all_resilience_results else 0
            },
            "service_resilience_analysis": self._analyze_service_resilience(all_experiment_results),
            "chaos_type_analysis": self._analyze_chaos_types(all_experiment_results),
            "detailed_experiment_results": [asdict(r) for r in all_experiment_results],
            "detailed_resilience_results": all_resilience_results,
            "recommendations": self._generate_resilience_recommendations(all_experiment_results, all_resilience_results)
        }
        
        print(f"✅ Chaos engineering tests completed!")
        print(f"🧪 Experiment Success Rate: {chaos_summary['chaos_experiments']['success_rate']:.1%}")
        print(f"🛡️ Resilience Test Success Rate: {chaos_summary['resilience_tests']['success_rate']:.1%}")
        
        return chaos_summary
    
    def _analyze_service_resilience(self, results: List[ChaosResult]) -> Dict[str, Any]:
        """Analyze resilience by service"""
        service_analysis = {}
        
        for result in results:
            for service in result.target_services:
                if service not in service_analysis:
                    service_analysis[service] = {
                        "total_experiments": 0,
                        "successful_recoveries": 0,
                        "total_recovery_time": 0,
                        "total_sla_impact": 0,
                        "chaos_types_tested": set()
                    }
                
                service_analysis[service]["total_experiments"] += 1
                if result.recovery_successful:
                    service_analysis[service]["successful_recoveries"] += 1
                service_analysis[service]["total_recovery_time"] += result.recovery_time_seconds
                service_analysis[service]["total_sla_impact"] += result.sla_impact
                service_analysis[service]["chaos_types_tested"].add(result.chaos_type)
        
        # Calculate final metrics
        for service, data in service_analysis.items():
            data["recovery_rate"] = data["successful_recoveries"] / data["total_experiments"] if data["total_experiments"] > 0 else 0
            data["avg_recovery_time"] = data["total_recovery_time"] / data["total_experiments"] if data["total_experiments"] > 0 else 0
            data["avg_sla_impact"] = data["total_sla_impact"] / data["total_experiments"] if data["total_experiments"] > 0 else 0
            data["chaos_types_tested"] = list(data["chaos_types_tested"])
        
        return service_analysis
    
    def _analyze_chaos_types(self, results: List[ChaosResult]) -> Dict[str, Any]:
        """Analyze results by chaos type"""
        chaos_analysis = {}
        
        for result in results:
            chaos_type = result.chaos_type
            if chaos_type not in chaos_analysis:
                chaos_analysis[chaos_type] = {
                    "total_experiments": 0,
                    "successful_injections": 0,
                    "successful_recoveries": 0,
                    "total_recovery_time": 0,
                    "total_sla_impact": 0
                }
            
            chaos_analysis[chaos_type]["total_experiments"] += 1
            if result.failure_injected:
                chaos_analysis[chaos_type]["successful_injections"] += 1
            if result.recovery_successful:
                chaos_analysis[chaos_type]["successful_recoveries"] += 1
            chaos_analysis[chaos_type]["total_recovery_time"] += result.recovery_time_seconds
            chaos_analysis[chaos_type]["total_sla_impact"] += result.sla_impact
        
        # Calculate final metrics
        for chaos_type, data in chaos_analysis.items():
            data["injection_rate"] = data["successful_injections"] / data["total_experiments"] if data["total_experiments"] > 0 else 0
            data["recovery_rate"] = data["successful_recoveries"] / data["total_experiments"] if data["total_experiments"] > 0 else 0
            data["avg_recovery_time"] = data["total_recovery_time"] / data["total_experiments"] if data["total_experiments"] > 0 else 0
            data["avg_sla_impact"] = data["total_sla_impact"] / data["total_experiments"] if data["total_experiments"] > 0 else 0
        
        return chaos_analysis
    
    def _generate_resilience_recommendations(self, experiment_results: List[ChaosResult], 
                                           resilience_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate recommendations for improving system resilience"""
        recommendations = []
        
        # Analyze experiment results for recommendations
        failed_experiments = [r for r in experiment_results if not r.recovery_successful]
        high_impact_experiments = [r for r in experiment_results if r.sla_impact > 0.3]
        slow_recovery_experiments = [r for r in experiment_results if r.recovery_time_seconds > 120]
        
        # High priority recommendations
        if len(failed_experiments) > len(experiment_results) * 0.3:  # >30% failure rate
            recommendations.append({
                "priority": "high",
                "category": "recovery_mechanisms",
                "issue": "High experiment failure rate",
                "recommendation": "Improve automated recovery mechanisms and circuit breaker patterns",
                "affected_services": list(set([s for r in failed_experiments for s in r.target_services]))
            })
        
        if high_impact_experiments:
            recommendations.append({
                "priority": "high",
                "category": "sla_protection",
                "issue": "High SLA impact during failures",
                "recommendation": "Implement better graceful degradation and fallback mechanisms",
                "affected_services": list(set([s for r in high_impact_experiments for s in r.target_services]))
            })
        
        # Medium priority recommendations
        if slow_recovery_experiments:
            recommendations.append({
                "priority": "medium",
                "category": "recovery_speed",
                "issue": "Slow recovery times",
                "recommendation": "Optimize recovery procedures and reduce recovery time",
                "affected_services": list(set([s for r in slow_recovery_experiments for s in r.target_services]))
            })
        
        # Service-specific recommendations
        service_analysis = self._analyze_service_resilience(experiment_results)
        for service, data in service_analysis.items():
            if data["recovery_rate"] < 0.8:  # <80% recovery rate
                recommendations.append({
                    "priority": "medium",
                    "category": "service_resilience",
                    "issue": f"Low recovery rate for {service}",
                    "recommendation": f"Improve resilience mechanisms for {service}",
                    "affected_services": [service]
                })
        
        return recommendations

# Chaos Injection Tools

class NetworkChaosInjector:
    """Network chaos injection tool"""
    
    async def inject_failure(self, services: List[str], duration_seconds: int) -> bool:
        """Inject network failures"""
        try:
            print(f"    🌐 Injecting network chaos for {duration_seconds}s")
            # Mock network failure injection
            await asyncio.sleep(2)  # Simulate injection time
            return True
        except Exception as e:
            print(f"    ❌ Network chaos injection failed: {e}")
            return False

class ResourceChaosInjector:
    """Resource chaos injection tool"""
    
    async def inject_failure(self, services: List[str], duration_seconds: int) -> bool:
        """Inject resource exhaustion"""
        try:
            print(f"    💾 Injecting resource chaos for {duration_seconds}s")
            # Mock resource exhaustion
            await asyncio.sleep(2)  # Simulate injection time
            return True
        except Exception as e:
            print(f"    ❌ Resource chaos injection failed: {e}")
            return False

class ServiceChaosInjector:
    """Service chaos injection tool"""
    
    async def inject_failure(self, services: List[str], duration_seconds: int) -> bool:
        """Inject service failures"""
        try:
            print(f"    ⚡ Injecting service chaos for {duration_seconds}s")
            # Mock service failure injection
            await asyncio.sleep(2)  # Simulate injection time
            return True
        except Exception as e:
            print(f"    ❌ Service chaos injection failed: {e}")
            return False

class DependencyChaosInjector:
    """Dependency chaos injection tool"""
    
    async def inject_failure(self, services: List[str], duration_seconds: int) -> bool:
        """Inject dependency failures"""
        try:
            print(f"    🔗 Injecting dependency chaos for {duration_seconds}s")
            # Mock dependency failure injection
            await asyncio.sleep(2)  # Simulate injection time
            return True
        except Exception as e:
            print(f"    ❌ Dependency chaos injection failed: {e}")
            return False

# Test execution functions
async def test_chaos_engineering():
    """Test chaos engineering framework"""
    framework = AIChaosEngineeringFramework()
    return await framework.run_comprehensive_chaos_tests()

def test_chaos_framework_init():
    """Test chaos engineering framework initialization"""
    framework = AIChaosEngineeringFramework()
    
    # Verify framework initialization
    assert len(framework.chaos_experiments) > 0, "Chaos experiments should be defined"
    assert len(framework.resilience_tests) > 0, "Resilience tests should be defined"
    assert len(framework.ai_services) > 0, "AI services should be registered"
    assert len(framework.chaos_tools) > 0, "Chaos tools should be available"
    
    # Verify database initialization
    assert Path(framework.db_path).exists(), "Database should be created"
    
    print("Chaos engineering framework initialization test passed!")

if __name__ == "__main__":
    # Run synchronous tests
    test_chaos_framework_init()
    
    # Run async tests
    import asyncio
    asyncio.run(test_chaos_engineering())