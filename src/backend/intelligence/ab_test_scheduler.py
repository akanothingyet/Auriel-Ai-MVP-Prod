"""
Automated A/B Test Scheduler and Management System
Handles test scheduling, execution, and result collection
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass
from enum import Enum
import logging
from concurrent.futures import ThreadPoolExecutor
import threading
from queue import Queue, PriorityQueue
import uuid
import numpy as np

from .ab_testing_engine import ABTestingEngine, TestStatus, TestType, ABTest

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ScheduleType(Enum):
    IMMEDIATE = "immediate"
    DELAYED = "delayed"
    RECURRING = "recurring"
    CONDITIONAL = "conditional"

@dataclass
class TestSchedule:
    """Represents a scheduled test"""
    schedule_id: str
    test_config: Dict[str, Any]
    schedule_type: ScheduleType
    scheduled_time: datetime
    recurrence_interval: Optional[timedelta] = None
    condition_function: Optional[Callable] = None
    max_executions: int = 1
    execution_count: int = 0
    priority: int = 5  # 1-10, higher is more important
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now()

class TestExecutor:
    """Executes A/B tests based on configuration"""
    
    def __init__(self, ab_engine: ABTestingEngine):
        self.ab_engine = ab_engine
        self.execution_callbacks: Dict[str, Callable] = {}
        
    def register_callback(self, test_type: str, callback: Callable):
        """Register a callback for a specific test type"""
        self.execution_callbacks[test_type] = callback
    
    async def execute_test(self, test_config: Dict[str, Any]) -> Optional[str]:
        """Execute a test based on configuration"""
        try:
            # Create test
            test_id = self.ab_engine.create_test(
                name=test_config.get("name", "Automated Test"),
                description=test_config.get("description", "Automated A/B test"),
                test_type=TestType(test_config.get("test_type", "content_variant")),
                base_config=test_config.get("base_config", {}),
                variant_count=test_config.get("variant_count", 4),
                confidence_level=test_config.get("confidence_level", 0.95),
                minimum_sample_size=test_config.get("minimum_sample_size", 100)
            )
            
            # Start test
            self.ab_engine.start_test(test_id)
            
            # Execute test logic based on type
            test_type = test_config.get("test_type", "content_variant")
            if test_type in self.execution_callbacks:
                await self.execution_callbacks[test_type](test_id, test_config)
            else:
                await self._default_test_execution(test_id, test_config)
            
            return test_id
        except Exception as e:
            logger.error(f"Error executing test: {e}")
            return None
    
    async def _default_test_execution(self, test_id: str, test_config: Dict[str, Any]):
        """Default test execution for basic scenarios"""
        try:
            # Simulate test execution
            duration = test_config.get("duration_minutes", 60)
            sample_rate = test_config.get("sample_rate", 10)  # samples per minute
            
            total_samples = duration * sample_rate
            samples_per_variant = total_samples // test_config.get("variant_count", 4)
            
            # Get test details
            test = self.ab_engine.active_tests[test_id]
            
            # Simulate data collection
            for variant in test.variants:
                for _ in range(samples_per_variant):
                    # Simulate performance data
                    base_performance = test_config.get("base_performance", 0.5)
                    noise = np.random.normal(0, 0.1)
                    
                    # Add variant-specific effects
                    variant_effect = self._calculate_variant_effect(variant, test_config)
                    performance = base_performance + variant_effect + noise
                    
                    # Add result
                    self.ab_engine.add_result(test_id, variant.variant_id, performance)
                    
                    # Small delay to simulate real-time collection
                    await asyncio.sleep(0.01)
            
            # Complete test
            self.ab_engine.complete_test(test_id)
            
        except Exception as e:
            logger.error(f"Error in default test execution: {e}")
    
    def _calculate_variant_effect(self, variant, test_config: Dict[str, Any]) -> float:
        """Calculate variant-specific effect on performance"""
        try:
            # Base effect
            effect = 0.0
            
            # Parameter-based effects
            base_config = test_config.get("base_config", {})
            
            for param_name, param_value in variant.parameters.items():
                if param_name in base_config:
                    base_value = base_config[param_name]
                    
                    # Calculate relative change
                    if isinstance(param_value, (int, float)) and isinstance(base_value, (int, float)):
                        if base_value != 0:
                            relative_change = (param_value - base_value) / base_value
                            effect += relative_change * 0.1  # Small effect per parameter
            
            return effect
        except Exception as e:
            logger.error(f"Error calculating variant effect: {e}")
            return 0.0

class ABTestScheduler:
    """Advanced A/B Test Scheduler with automation capabilities"""
    
    def __init__(self, ab_engine: ABTestingEngine):
        self.ab_engine = ab_engine
        self.executor = TestExecutor(ab_engine)
        self.scheduled_tests: Dict[str, TestSchedule] = {}
        self.test_queue = PriorityQueue()
        self.running = False
        self.scheduler_thread = None
        self.execution_thread = None
        self.result_collectors: Dict[str, Callable] = {}
        
    def start(self):
        """Start the scheduler"""
        try:
            if self.running:
                return
            
            self.running = True
            
            # Start scheduler thread
            self.scheduler_thread = threading.Thread(target=self._scheduler_loop)
            self.scheduler_thread.daemon = True
            self.scheduler_thread.start()
            
            # Start execution thread
            self.execution_thread = threading.Thread(target=self._execution_loop)
            self.execution_thread.daemon = True
            self.execution_thread.start()
            
            logger.info("A/B Test Scheduler started")
        except Exception as e:
            logger.error(f"Error starting scheduler: {e}")
    
    def stop(self):
        """Stop the scheduler"""
        try:
            self.running = False
            
            if self.scheduler_thread:
                self.scheduler_thread.join(timeout=5)
            
            if self.execution_thread:
                self.execution_thread.join(timeout=5)
            
            logger.info("A/B Test Scheduler stopped")
        except Exception as e:
            logger.error(f"Error stopping scheduler: {e}")
    
    def schedule_test(self, test_config: Dict[str, Any], schedule_type: ScheduleType,
                     scheduled_time: datetime = None, recurrence_interval: timedelta = None,
                     condition_function: Callable = None, priority: int = 5,
                     max_executions: int = 1) -> str:
        """Schedule a new A/B test"""
        try:
            schedule_id = str(uuid.uuid4())
            
            if scheduled_time is None:
                scheduled_time = datetime.now()
            
            schedule = TestSchedule(
                schedule_id=schedule_id,
                test_config=test_config,
                schedule_type=schedule_type,
                scheduled_time=scheduled_time,
                recurrence_interval=recurrence_interval,
                condition_function=condition_function,
                max_executions=max_executions,
                priority=priority
            )
            
            self.scheduled_tests[schedule_id] = schedule
            
            # Add to queue if ready
            if self._is_ready_for_execution(schedule):
                self.test_queue.put((-priority, scheduled_time, schedule_id))
            
            logger.info(f"Scheduled test: {test_config.get('name', 'Unnamed')} ({schedule_id})")
            return schedule_id
        except Exception as e:
            logger.error(f"Error scheduling test: {e}")
            raise
    
    def schedule_recurring_test(self, test_config: Dict[str, Any], 
                              interval_hours: int = 24, max_executions: int = 10) -> str:
        """Schedule a recurring test"""
        return self.schedule_test(
            test_config=test_config,
            schedule_type=ScheduleType.RECURRING,
            scheduled_time=datetime.now() + timedelta(hours=interval_hours),
            recurrence_interval=timedelta(hours=interval_hours),
            max_executions=max_executions
        )
    
    def schedule_conditional_test(self, test_config: Dict[str, Any], 
                                condition_function: Callable) -> str:
        """Schedule a test that runs when conditions are met"""
        return self.schedule_test(
            test_config=test_config,
            schedule_type=ScheduleType.CONDITIONAL,
            condition_function=condition_function
        )
    
    def cancel_scheduled_test(self, schedule_id: str) -> bool:
        """Cancel a scheduled test"""
        try:
            if schedule_id in self.scheduled_tests:
                del self.scheduled_tests[schedule_id]
                logger.info(f"Cancelled scheduled test: {schedule_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error cancelling test: {e}")
            return False
    
    def get_scheduled_tests(self) -> List[Dict[str, Any]]:
        """Get all scheduled tests"""
        try:
            tests = []
            for schedule in self.scheduled_tests.values():
                tests.append({
                    "schedule_id": schedule.schedule_id,
                    "name": schedule.test_config.get("name", "Unnamed"),
                    "schedule_type": schedule.schedule_type.value,
                    "scheduled_time": schedule.scheduled_time.isoformat(),
                    "execution_count": schedule.execution_count,
                    "max_executions": schedule.max_executions,
                    "priority": schedule.priority
                })
            return tests
        except Exception as e:
            logger.error(f"Error getting scheduled tests: {e}")
            return []
    
    def register_result_collector(self, test_type: str, collector: Callable):
        """Register a result collector for a specific test type"""
        self.result_collectors[test_type] = collector
    
    def _scheduler_loop(self):
        """Main scheduler loop"""
        while self.running:
            try:
                current_time = datetime.now()
                
                # Check scheduled tests
                for schedule in list(self.scheduled_tests.values()):
                    if self._should_execute_now(schedule, current_time):
                        self.test_queue.put((-schedule.priority, current_time, schedule.schedule_id))
                        
                        # Update schedule for recurring tests
                        if schedule.schedule_type == ScheduleType.RECURRING:
                            if schedule.recurrence_interval:
                                schedule.scheduled_time = current_time + schedule.recurrence_interval
                        
                        # Remove if max executions reached
                        if schedule.execution_count >= schedule.max_executions:
                            del self.scheduled_tests[schedule.schedule_id]
                
                # Sleep for a short interval
                time.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"Error in scheduler loop: {e}")
                time.sleep(30)  # Longer sleep on error
    
    def _execution_loop(self):
        """Main execution loop"""
        while self.running:
            try:
                # Get next test from queue
                if not self.test_queue.empty():
                    priority, scheduled_time, schedule_id = self.test_queue.get()
                    
                    if schedule_id in self.scheduled_tests:
                        schedule = self.scheduled_tests[schedule_id]
                        
                        # Execute test
                        asyncio.run(self._execute_scheduled_test(schedule))
                        
                        # Update execution count
                        schedule.execution_count += 1
                
                # Sleep briefly
                time.sleep(1)
                
            except Exception as e:
                logger.error(f"Error in execution loop: {e}")
                time.sleep(10)
    
    def _is_ready_for_execution(self, schedule: TestSchedule) -> bool:
        """Check if a test is ready for execution"""
        try:
            current_time = datetime.now()
            
            if schedule.schedule_type == ScheduleType.IMMEDIATE:
                return True
            elif schedule.schedule_type == ScheduleType.DELAYED:
                return current_time >= schedule.scheduled_time
            elif schedule.schedule_type == ScheduleType.RECURRING:
                return current_time >= schedule.scheduled_time
            elif schedule.schedule_type == ScheduleType.CONDITIONAL:
                return schedule.condition_function() if schedule.condition_function else False
            
            return False
        except Exception as e:
            logger.error(f"Error checking execution readiness: {e}")
            return False
    
    def _should_execute_now(self, schedule: TestSchedule, current_time: datetime) -> bool:
        """Check if a test should execute now"""
        try:
            if schedule.execution_count >= schedule.max_executions:
                return False
            
            if schedule.schedule_type == ScheduleType.IMMEDIATE:
                return schedule.execution_count == 0
            elif schedule.schedule_type == ScheduleType.DELAYED:
                return current_time >= schedule.scheduled_time and schedule.execution_count == 0
            elif schedule.schedule_type == ScheduleType.RECURRING:
                return current_time >= schedule.scheduled_time
            elif schedule.schedule_type == ScheduleType.CONDITIONAL:
                return schedule.condition_function() if schedule.condition_function else False
            
            return False
        except Exception as e:
            logger.error(f"Error checking execution time: {e}")
            return False
    
    async def _execute_scheduled_test(self, schedule: TestSchedule):
        """Execute a scheduled test"""
        try:
            logger.info(f"Executing scheduled test: {schedule.test_config.get('name', 'Unnamed')}")
            
            # Execute test
            test_id = await self.executor.execute_test(schedule.test_config)
            
            if test_id:
                # Collect results if collector is registered
                test_type = schedule.test_config.get("test_type", "content_variant")
                if test_type in self.result_collectors:
                    await self.result_collectors[test_type](test_id, schedule.test_config)
                
                logger.info(f"Completed scheduled test: {test_id}")
            else:
                logger.error("Failed to execute scheduled test")
                
        except Exception as e:
            logger.error(f"Error executing scheduled test: {e}")

class AutomatedTestManager:
    """High-level manager for automated A/B testing"""
    
    def __init__(self, ab_engine: ABTestingEngine):
        self.ab_engine = ab_engine
        self.scheduler = ABTestScheduler(ab_engine)
        self.test_templates: Dict[str, Dict[str, Any]] = {}
        self.performance_thresholds: Dict[str, float] = {}
        
    def start(self):
        """Start the automated test manager"""
        self.scheduler.start()
        logger.info("Automated Test Manager started")
    
    def stop(self):
        """Stop the automated test manager"""
        self.scheduler.stop()
        logger.info("Automated Test Manager stopped")
    
    def create_test_template(self, template_name: str, template_config: Dict[str, Any]):
        """Create a reusable test template"""
        self.test_templates[template_name] = template_config
        logger.info(f"Created test template: {template_name}")
    
    def schedule_template_test(self, template_name: str, schedule_type: ScheduleType,
                             custom_params: Dict[str, Any] = None) -> str:
        """Schedule a test using a template"""
        try:
            if template_name not in self.test_templates:
                raise ValueError(f"Template '{template_name}' not found")
            
            # Merge template with custom parameters
            test_config = self.test_templates[template_name].copy()
            if custom_params:
                test_config.update(custom_params)
            
            return self.scheduler.schedule_test(test_config, schedule_type)
        except Exception as e:
            logger.error(f"Error scheduling template test: {e}")
            raise
    
    def create_performance_monitoring_test(self, baseline_config: Dict[str, Any],
                                         performance_threshold: float = 0.05) -> str:
        """Create a test that monitors performance against baseline"""
        test_config = {
            "name": "Performance Monitoring Test",
            "description": "Automated performance monitoring",
            "test_type": "content_variant",
            "base_config": baseline_config,
            "variant_count": 2,
            "duration_minutes": 120,
            "base_performance": 0.5
        }
        
        def performance_condition():
            # Check if performance has degraded
            recent_tests = self.ab_engine.list_tests(include_history=True)
            if recent_tests:
                # Simple performance check logic
                return len(recent_tests) % 10 == 0  # Run every 10th test
            return False
        
        return self.scheduler.schedule_conditional_test(test_config, performance_condition)
    
    def get_automation_status(self) -> Dict[str, Any]:
        """Get status of automated testing"""
        return {
            "scheduler_running": self.scheduler.running,
            "scheduled_tests": len(self.scheduler.scheduled_tests),
            "test_templates": len(self.test_templates),
            "active_tests": len(self.ab_engine.active_tests),
            "completed_tests": len(self.ab_engine.test_history)
        }

# Global instance
from .ab_testing_engine import ab_testing_engine
automated_test_manager = AutomatedTestManager(ab_testing_engine)