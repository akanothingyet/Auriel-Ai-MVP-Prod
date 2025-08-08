"""
Unit tests for AI Orchestration Engine
Tests the central coordination hub for all 52 AI intelligence systems
"""

import pytest
import asyncio
import time
from unittest.mock import Mock, patch, MagicMock, AsyncMock
from datetime import datetime
import json
import threading
from concurrent.futures import ThreadPoolExecutor

from backend.agents.ai_ml.orchestration.ai_orchestration_engine import (
    AIOrchestrationEngine,
    ProcessingPriority,
    AISystemType,
    ProcessingRequest,
    SystemStatus,
    ResourceAllocation
)


class TestAIOrchestrationEngine:
    """Test suite for AI Orchestration Engine"""
    
    @pytest.fixture
    def orchestrator(self):
        """Create AIOrchestrationEngine instance for testing"""
        return AIOrchestrationEngine()
    
    @pytest.fixture
    def sample_request(self):
        """Create sample processing request"""
        return ProcessingRequest(
            request_id="test_request_123",
            system_type=AISystemType.INTAKE,
            priority=ProcessingPriority.HIGH,
            data={"video_path": "/test/video.mp4"},
            user_id="test_user",
            timestamp=datetime.now()
        )
    
    @pytest.fixture
    def mock_gpu_manager(self):
        """Mock GPU manager for testing"""
        mock_manager = Mock()
        mock_manager.is_available.return_value = True
        mock_manager.get_available_memory.return_value = 8192
        mock_manager.allocate_memory.return_value = True
        mock_manager.deallocate_memory.return_value = True
        return mock_manager
    
    def test_orchestrator_initialization(self, orchestrator):
        """Test AIOrchestrationEngine initialization"""
        assert orchestrator is not None
        assert hasattr(orchestrator, 'process_request')
        assert hasattr(orchestrator, 'get_system_status')
        assert hasattr(orchestrator, 'register_ai_system')
        assert orchestrator.active_systems == {}
        assert orchestrator.request_queue == []
    
    @pytest.mark.unit
    def test_processing_priority_enum(self):
        """Test ProcessingPriority enum values"""
        assert ProcessingPriority.LOW.value == "low"
        assert ProcessingPriority.MEDIUM.value == "medium"
        assert ProcessingPriority.HIGH.value == "high"
        assert ProcessingPriority.CRITICAL.value == "critical"
    
    @pytest.mark.unit
    def test_ai_system_type_enum(self):
        """Test AISystemType enum contains expected systems"""
        # Test core systems
        assert AISystemType.INTAKE.value == "intake"
        assert AISystemType.CLIP_SELECTION.value == "clip_selection"
        assert AISystemType.FACE_EMOTION.value == "face_emotion"
        assert AISystemType.TRANSCRIPTION.value == "transcription"
        assert AISystemType.PATTERN_RECOGNITION.value == "pattern_recognition"
        assert AISystemType.BATCH_PROCESSING.value == "batch_processing"
        
        # Verify we have all expected AI systems
        ai_system_values = [system.value for system in AISystemType]
        assert len(ai_system_values) >= 16  # At least 16 core systems
    
    @pytest.mark.unit
    def test_processing_request_creation(self, sample_request):
        """Test ProcessingRequest object creation"""
        assert sample_request.request_id == "test_request_123"
        assert sample_request.system_type == AISystemType.INTAKE
        assert sample_request.priority == ProcessingPriority.HIGH
        assert sample_request.data == {"video_path": "/test/video.mp4"}
        assert sample_request.user_id == "test_user"
        assert isinstance(sample_request.timestamp, datetime)
    
    @pytest.mark.unit
    def test_register_ai_system(self, orchestrator):
        """Test AI system registration"""
        mock_system = Mock()
        mock_system.name = "test_system"
        mock_system.capabilities = ["video_processing", "analysis"]
        mock_system.is_healthy.return_value = True
        
        success = orchestrator.register_ai_system(AISystemType.INTAKE, mock_system)
        
        assert success is True
        assert AISystemType.INTAKE in orchestrator.active_systems
        assert orchestrator.active_systems[AISystemType.INTAKE] == mock_system
    
    @pytest.mark.unit
    def test_register_duplicate_system(self, orchestrator):
        """Test registering duplicate AI system"""
        mock_system1 = Mock()
        mock_system2 = Mock()
        
        # Register first system
        orchestrator.register_ai_system(AISystemType.INTAKE, mock_system1)
        
        # Try to register duplicate
        success = orchestrator.register_ai_system(AISystemType.INTAKE, mock_system2)
        
        assert success is False
        assert orchestrator.active_systems[AISystemType.INTAKE] == mock_system1
    
    @pytest.mark.unit
    def test_unregister_ai_system(self, orchestrator):
        """Test AI system unregistration"""
        mock_system = Mock()
        orchestrator.register_ai_system(AISystemType.INTAKE, mock_system)
        
        success = orchestrator.unregister_ai_system(AISystemType.INTAKE)
        
        assert success is True
        assert AISystemType.INTAKE not in orchestrator.active_systems
    
    @pytest.mark.unit
    def test_unregister_nonexistent_system(self, orchestrator):
        """Test unregistering nonexistent AI system"""
        success = orchestrator.unregister_ai_system(AISystemType.INTAKE)
        assert success is False
    
    @pytest.mark.unit
    def test_get_system_status_all_healthy(self, orchestrator):
        """Test system status when all systems are healthy"""
        # Register healthy systems
        for system_type in [AISystemType.INTAKE, AISystemType.CLIP_SELECTION, AISystemType.FACE_EMOTION]:
            mock_system = Mock()
            mock_system.is_healthy.return_value = True
            mock_system.get_metrics.return_value = {
                "requests_processed": 100,
                "average_response_time": 0.5,
                "error_rate": 0.01
            }
            orchestrator.register_ai_system(system_type, mock_system)
        
        status = orchestrator.get_system_status()
        
        assert status.overall_health == "healthy"
        assert status.active_systems == 3
        assert status.total_requests > 0
        assert status.average_response_time > 0
    
    @pytest.mark.unit
    def test_get_system_status_unhealthy_system(self, orchestrator):
        """Test system status with unhealthy system"""
        # Register one healthy and one unhealthy system
        healthy_system = Mock()
        healthy_system.is_healthy.return_value = True
        healthy_system.get_metrics.return_value = {"requests_processed": 100}
        
        unhealthy_system = Mock()
        unhealthy_system.is_healthy.return_value = False
        unhealthy_system.get_metrics.return_value = {"requests_processed": 0}
        
        orchestrator.register_ai_system(AISystemType.INTAKE, healthy_system)
        orchestrator.register_ai_system(AISystemType.CLIP_SELECTION, unhealthy_system)
        
        status = orchestrator.get_system_status()
        
        assert status.overall_health == "degraded"
        assert status.active_systems == 1  # Only healthy systems count as active
        assert status.failed_systems == 1
    
    @pytest.mark.unit
    def test_priority_queue_ordering(self, orchestrator):
        """Test request queue priority ordering"""
        # Create requests with different priorities
        low_request = ProcessingRequest(
            request_id="low_1",
            system_type=AISystemType.INTAKE,
            priority=ProcessingPriority.LOW,
            data={},
            user_id="user1",
            timestamp=datetime.now()
        )
        
        high_request = ProcessingRequest(
            request_id="high_1",
            system_type=AISystemType.INTAKE,
            priority=ProcessingPriority.HIGH,
            data={},
            user_id="user2",
            timestamp=datetime.now()
        )
        
        critical_request = ProcessingRequest(
            request_id="critical_1",
            system_type=AISystemType.INTAKE,
            priority=ProcessingPriority.CRITICAL,
            data={},
            user_id="user3",
            timestamp=datetime.now()
        )
        
        # Add in non-priority order
        orchestrator.add_to_queue(low_request)
        orchestrator.add_to_queue(critical_request)
        orchestrator.add_to_queue(high_request)
        
        # Queue should be ordered by priority
        queue = orchestrator.get_queue_snapshot()
        assert queue[0].priority == ProcessingPriority.CRITICAL
        assert queue[1].priority == ProcessingPriority.HIGH
        assert queue[2].priority == ProcessingPriority.LOW
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_process_request_success(self, orchestrator, sample_request):
        """Test successful request processing"""
        # Register mock AI system
        mock_system = AsyncMock()
        mock_system.process_async.return_value = {
            "status": "success",
            "result": {"analysis": "completed"},
            "processing_time": 1.5
        }
        orchestrator.register_ai_system(AISystemType.INTAKE, mock_system)
        
        result = await orchestrator.process_request(sample_request)
        
        assert result["status"] == "success"
        assert "result" in result
        assert "processing_time" in result
        mock_system.process_async.assert_called_once_with(sample_request.data)
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_process_request_system_not_available(self, orchestrator, sample_request):
        """Test processing when system is not available"""
        # Don't register the required system
        result = await orchestrator.process_request(sample_request)
        
        assert result["status"] == "error"
        assert "not available" in result["error"].lower()
    
    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_process_request_system_failure(self, orchestrator, sample_request):
        """Test processing when system fails"""
        mock_system = AsyncMock()
        mock_system.process_async.side_effect = Exception("System processing error")
        orchestrator.register_ai_system(AISystemType.INTAKE, mock_system)
        
        result = await orchestrator.process_request(sample_request)
        
        assert result["status"] == "error"
        assert "System processing error" in result["error"]
    
    @pytest.mark.unit
    def test_resource_allocation_tracking(self, orchestrator, mock_gpu_manager):
        """Test resource allocation and tracking"""
        with patch('src.core.gpu.manager.GPUManager', return_value=mock_gpu_manager):
            allocation = orchestrator.allocate_resources(
                system_type=AISystemType.FACE_EMOTION,
                memory_required=2048,
                compute_required=0.5
            )
            
            assert allocation.allocated is True
            assert allocation.memory_allocated == 2048
            assert allocation.compute_allocated == 0.5
            mock_gpu_manager.allocate_memory.assert_called_once()
    
    @pytest.mark.unit
    def test_resource_allocation_insufficient_memory(self, orchestrator, mock_gpu_manager):
        """Test resource allocation when insufficient memory"""
        mock_gpu_manager.get_available_memory.return_value = 1024  # Less than required
        mock_gpu_manager.allocate_memory.return_value = False
        
        with patch('src.core.gpu.manager.GPUManager', return_value=mock_gpu_manager):
            allocation = orchestrator.allocate_resources(
                system_type=AISystemType.FACE_EMOTION,
                memory_required=2048,
                compute_required=0.5
            )
            
            assert allocation.allocated is False
            assert "Insufficient GPU memory" in allocation.error_message
    
    @pytest.mark.unit
    def test_load_balancing(self, orchestrator):
        """Test load balancing across multiple instances"""
        # Register multiple instances of the same system type
        system1 = Mock()
        system1.get_load.return_value = 0.8  # High load
        system1.is_healthy.return_value = True
        
        system2 = Mock()
        system2.get_load.return_value = 0.3  # Low load
        system2.is_healthy.return_value = True
        
        orchestrator.register_ai_system(AISystemType.INTAKE, system1, instance_id="instance_1")
        orchestrator.register_ai_system(AISystemType.INTAKE, system2, instance_id="instance_2")
        
        # Should route to system with lower load
        selected_system = orchestrator._select_optimal_system(AISystemType.INTAKE)
        assert selected_system == system2
    
    @pytest.mark.unit
    def test_circuit_breaker_pattern(self, orchestrator):
        """Test circuit breaker pattern for failing systems"""
        mock_system = Mock()
        mock_system.is_healthy.return_value = False
        mock_system.get_failure_count.return_value = 5  # High failure count
        
        orchestrator.register_ai_system(AISystemType.INTAKE, mock_system)
        
        # Circuit breaker should prevent routing to failing system
        is_available = orchestrator._is_system_available(AISystemType.INTAKE)
        assert is_available is False
    
    @pytest.mark.performance
    def test_concurrent_request_processing(self, orchestrator, performance_timer):
        """Test concurrent request processing performance"""
        # Register mock system
        mock_system = Mock()
        mock_system.process.return_value = {"status": "success"}
        orchestrator.register_ai_system(AISystemType.INTAKE, mock_system)
        
        # Create multiple requests
        requests = []
        for i in range(10):
            request = ProcessingRequest(
                request_id=f"request_{i}",
                system_type=AISystemType.INTAKE,
                priority=ProcessingPriority.MEDIUM,
                data={"test_data": i},
                user_id=f"user_{i}",
                timestamp=datetime.now()
            )
            requests.append(request)
        
        performance_timer.start()
        
        # Process requests concurrently
        with ThreadPoolExecutor(max_workers=5) as executor:
            futures = [executor.submit(orchestrator.process_request_sync, req) for req in requests]
            results = [future.result() for future in futures]
        
        performance_timer.stop()
        
        # All requests should complete successfully
        assert len(results) == 10
        assert all(result["status"] == "success" for result in results)
        
        # Should complete within reasonable time
        performance_timer.assert_under(2.0)  # 2 seconds for 10 concurrent requests
    
    @pytest.mark.unit
    def test_metrics_aggregation(self, orchestrator):
        """Test metrics aggregation across systems"""
        # Register systems with metrics
        system1 = Mock()
        system1.get_metrics.return_value = {
            "requests_processed": 100,
            "average_response_time": 0.5,
            "error_rate": 0.01
        }
        
        system2 = Mock()
        system2.get_metrics.return_value = {
            "requests_processed": 200,
            "average_response_time": 0.3,
            "error_rate": 0.02
        }
        
        orchestrator.register_ai_system(AISystemType.INTAKE, system1)
        orchestrator.register_ai_system(AISystemType.CLIP_SELECTION, system2)
        
        aggregated_metrics = orchestrator.get_aggregated_metrics()
        
        assert aggregated_metrics["total_requests"] == 300
        assert aggregated_metrics["average_response_time"] == 0.4  # Weighted average
        assert aggregated_metrics["average_error_rate"] == 0.015  # Average
    
    @pytest.mark.unit
    def test_system_health_monitoring(self, orchestrator):
        """Test continuous system health monitoring"""
        mock_system = Mock()
        mock_system.is_healthy.side_effect = [True, True, False, True]  # Simulate intermittent failure
        
        orchestrator.register_ai_system(AISystemType.INTAKE, mock_system)
        
        # Monitor health over time
        health_checks = []
        for _ in range(4):
            health_checks.append(orchestrator._check_system_health(AISystemType.INTAKE))
        
        assert health_checks == [True, True, False, True]
        assert mock_system.is_healthy.call_count == 4
    
    @pytest.mark.unit
    def test_request_timeout_handling(self, orchestrator):
        """Test request timeout handling"""
        mock_system = Mock()
        
        def slow_process(*args, **kwargs):
            time.sleep(2)  # Simulate slow processing
            return {"status": "success"}
        
        mock_system.process.side_effect = slow_process
        orchestrator.register_ai_system(AISystemType.INTAKE, mock_system)
        
        request = ProcessingRequest(
            request_id="timeout_test",
            system_type=AISystemType.INTAKE,
            priority=ProcessingPriority.MEDIUM,
            data={},
            user_id="test_user",
            timestamp=datetime.now(),
            timeout=1.0  # 1 second timeout
        )
        
        result = orchestrator.process_request_sync(request)
        
        assert result["status"] == "error"
        assert "timeout" in result["error"].lower()
    
    @pytest.mark.unit
    def test_system_configuration_validation(self, orchestrator):
        """Test AI system configuration validation"""
        invalid_system = Mock()
        invalid_system.validate_configuration.return_value = False
        invalid_system.get_configuration_errors.return_value = ["Missing required parameter: model_path"]
        
        success = orchestrator.register_ai_system(AISystemType.INTAKE, invalid_system)
        
        assert success is False
        assert AISystemType.INTAKE not in orchestrator.active_systems
    
    @pytest.mark.integration
    def test_end_to_end_processing_flow(self, orchestrator):
        """Test complete end-to-end processing flow"""
        # Register all required systems
        intake_system = Mock()
        intake_system.process.return_value = {"preprocessed_data": "video_frames"}
        
        analysis_system = Mock()
        analysis_system.process.return_value = {"emotions": ["happy", "excited"]}
        
        orchestrator.register_ai_system(AISystemType.INTAKE, intake_system)
        orchestrator.register_ai_system(AISystemType.FACE_EMOTION, analysis_system)
        
        # Create processing pipeline
        request = ProcessingRequest(
            request_id="e2e_test",
            system_type=AISystemType.INTAKE,
            priority=ProcessingPriority.HIGH,
            data={"video_path": "/test/video.mp4"},
            user_id="test_user",
            timestamp=datetime.now()
        )
        
        # Process through pipeline
        result = orchestrator.process_request_sync(request)
        
        assert result["status"] == "success"
        assert "preprocessed_data" in result["result"]
        
        # Chain to next system
        analysis_request = ProcessingRequest(
            request_id="e2e_analysis",
            system_type=AISystemType.FACE_EMOTION,
            priority=ProcessingPriority.HIGH,
            data=result["result"],
            user_id="test_user",
            timestamp=datetime.now()
        )
        
        analysis_result = orchestrator.process_request_sync(analysis_request)
        
        assert analysis_result["status"] == "success"
        assert "emotions" in analysis_result["result"]