"""
Integration of real-time learning with video processing pipeline.
"""

from typing import Dict, Any, Optional, Callable
from datetime import datetime
import threading
import logging
from pathlib import Path

from ..agents.ai_ml.real_time_learning.real_time_learning_engine import RealTimeLearningEngine
from ..agents.ai_ml.real_time_learning.adaptive_processor import AdaptiveProcessor, ProcessingMetric
from ..agents.ai_ml.real_time_learning.security.secure_real_time_learning import SecureRealTimeLearning
from .core.processor import VideoProcessor
from .optimization.manager import OptimizationManager


class RealTimeVideoProcessor:
    """
    Enhanced video processor with real-time learning integration.
    
    Features:
    - Real-time performance monitoring
    - Dynamic parameter adjustment
    - Continuous learning from processing
    - Cross-platform optimization
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """Initialize real-time video processor."""
        self.config = config or {}
        
        # Core components
        self.video_processor = VideoProcessor(config)
        self.optimization_manager = OptimizationManager()
        
        # Real-time learning components
        self.secure_learning = SecureRealTimeLearning(config)
        self.learning_engine = self.secure_learning.learning_engine
        self.adaptive_processor = self.secure_learning.adaptive_processor
        
        # Processing state
        self.active_sessions = {}
        self.processing_lock = threading.Lock()
        
        # Metrics collection
        self.metrics_interval = self.config.get('metrics_interval', 1.0)  # seconds
        self.metrics_threads = {}
        
        # Callbacks
        self.progress_callback = None
        self.adaptation_callback = None
        
        self.logger = logging.getLogger(__name__)
    
    def process_video(
        self,
        input_path: Path,
        output_path: Path,
        params: Optional[Dict[str, Any]] = None,
        auth_token: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process video with real-time learning.
        
        Args:
            input_path: Input video path
            output_path: Output video path
            params: Processing parameters
            auth_token: Authentication token
            
        Returns:
            Processing result
        """
        video_id = f"video_{input_path.stem}_{int(datetime.utcnow().timestamp())}"
        
        # Default parameters
        if params is None:
            params = self._get_default_params(input_path)
        
        # Register with secure learning
        session_id = self.secure_learning.register_video_processing(
            video_id=video_id,
            initial_params=params,
            auth_token=auth_token
        )
        
        if not session_id:
            return {
                'status': 'failed',
                'error': 'Failed to register video processing'
            }
        
        try:
            # Get video info
            video_info = self.video_processor.get_video_info(str(input_path))
            total_frames = video_info.get('frame_count', 0)
            
            # Register with adaptive processor
            self.adaptive_processor.register_processing(
                video_id=video_id,
                total_frames=total_frames,
                initial_params=params
            )
            
            # Start metrics collection
            self._start_metrics_collection(session_id, video_id)
            
            # Process video with dynamic adjustments
            result = self._process_with_adaptations(
                session_id=session_id,
                input_path=input_path,
                output_path=output_path,
                params=params,
                video_info=video_info
            )
            
            # Complete processing
            self.adaptive_processor.complete_processing(session_id)
            
            # Stop metrics collection
            self._stop_metrics_collection(session_id)
            
            # Add learning statistics to result
            result['learning_stats'] = {
                'adaptations_made': len(self.adaptive_processor.adaptation_history.get(session_id, [])),
                'final_params': self.adaptive_processor.active_processing.get(session_id, {}).get('params', {}),
                'performance_improvement': self._calculate_improvement(session_id)
            }
            
            return result
            
        except Exception as e:
            self.logger.error(f"Processing error: {e}")
            self._stop_metrics_collection(session_id)
            
            return {
                'status': 'failed',
                'error': str(e)
            }
    
    def _process_with_adaptations(
        self,
        session_id: str,
        input_path: Path,
        output_path: Path,
        params: Dict[str, Any],
        video_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process video with real-time adaptations."""
        # Create processing context
        context = {
            'session_id': session_id,
            'current_frame': 0,
            'total_frames': video_info.get('frame_count', 0),
            'start_time': datetime.utcnow(),
            'current_params': params.copy()
        }
        
        with self.processing_lock:
            self.active_sessions[session_id] = context
        
        # Set up progress callback
        def progress_handler(frame: int, total: int, metrics: Dict[str, Any]):
            # Update context
            context['current_frame'] = frame
            
            # Create ProcessingMetric
            metric = ProcessingMetric()
            metric.fps = metrics.get('fps', 0)
            metric.cpu_usage = metrics.get('cpu_usage', 0)
            metric.gpu_usage = metrics.get('gpu_usage', 0)
            metric.memory_usage = metrics.get('memory_usage', 0)
            metric.quality_score = metrics.get('quality_score', 0.5)
            metric.encoding_speed = metrics.get('encoding_speed', 1.0)
            
            # Determine processing stage
            progress = frame / total if total > 0 else 0
            if progress < 0.1:
                stage = 'initialization'
            elif progress < 0.9:
                stage = 'processing'
            else:
                stage = 'finalization'
            
            # Update adaptive processor
            self.adaptive_processor.update_processing_state(
                session_id=session_id,
                current_frame=frame,
                stage=stage,
                metrics=metric,
                quality_metrics=metrics.get('quality', {})
            )
            
            # Check for adaptations
            new_params = self.adaptive_processor.get_dynamic_adjustments(session_id)
            
            if new_params and new_params != context['current_params']:
                # Apply adaptations
                self._apply_adaptations(session_id, new_params)
                context['current_params'] = new_params
                
                # Notify callback
                if self.adaptation_callback:
                    self.adaptation_callback(session_id, new_params)
            
            # Fire progress callback
            if self.progress_callback:
                self.progress_callback(frame, total, metrics)
        
        # Process video
        result = self.video_processor.process(
            input_path=str(input_path),
            output_path=str(output_path),
            params=context['current_params'],
            progress_callback=progress_handler
        )
        
        # Clean up
        with self.processing_lock:
            if session_id in self.active_sessions:
                del self.active_sessions[session_id]
        
        return result
    
    def _start_metrics_collection(self, session_id: str, video_id: str):
        """Start background metrics collection."""
        def collect_metrics():
            while session_id in self.active_sessions:
                try:
                    # Get system metrics
                    metrics = self._collect_system_metrics()
                    
                    # Update learning engine
                    self.secure_learning.update_processing_metrics(
                        session_id=session_id,
                        metrics=metrics
                    )
                    
                    # Check for parameter adjustments
                    adjustments = self.secure_learning.get_parameter_adjustments(session_id)
                    
                    if adjustments:
                        self.logger.info(f"Received adjustments for {session_id}: {adjustments}")
                    
                    # Sleep
                    threading.Event().wait(self.metrics_interval)
                    
                except Exception as e:
                    self.logger.error(f"Metrics collection error: {e}")
                    break
        
        # Start thread
        thread = threading.Thread(
            target=collect_metrics,
            name=f"MetricsCollector-{session_id}",
            daemon=True
        )
        thread.start()
        
        self.metrics_threads[session_id] = thread
    
    def _stop_metrics_collection(self, session_id: str):
        """Stop metrics collection for session."""
        if session_id in self.metrics_threads:
            # Thread will stop when session is removed
            thread = self.metrics_threads[session_id]
            thread.join(timeout=5)
            del self.metrics_threads[session_id]
    
    def _collect_system_metrics(self) -> Dict[str, float]:
        """Collect system performance metrics."""
        import psutil
        
        # CPU usage
        cpu_percent = psutil.cpu_percent(interval=0.1)
        
        # Memory usage
        memory = psutil.virtual_memory()
        memory_percent = memory.percent
        
        # GPU usage (simplified - would use proper GPU library)
        gpu_percent = 0.0
        try:
            # Try to get GPU usage
            import GPUtil
            gpus = GPUtil.getGPUs()
            if gpus:
                gpu_percent = gpus[0].load * 100
        except:
            pass
        
        return {
            'cpu_usage': cpu_percent,
            'memory_usage': memory_percent,
            'gpu_usage': gpu_percent,
            'timestamp': datetime.utcnow().timestamp()
        }
    
    def _apply_adaptations(self, session_id: str, new_params: Dict[str, Any]):
        """Apply parameter adaptations to video processor."""
        try:
            # Update optimization manager
            self.optimization_manager.update_parameters(new_params)
            
            # Log adaptation
            self.logger.info(f"Applied adaptations for {session_id}: {new_params}")
            
        except Exception as e:
            self.logger.error(f"Failed to apply adaptations: {e}")
    
    def _get_default_params(self, input_path: Path) -> Dict[str, Any]:
        """Get default processing parameters based on input."""
        # Analyze input video
        video_info = self.video_processor.get_video_info(str(input_path))
        
        # Determine content type (simplified)
        fps = video_info.get('fps', 30)
        resolution = video_info.get('resolution', [1920, 1080])
        
        if fps >= 60:
            content_type = 'gaming'
        elif resolution[0] >= 3840:  # 4K
            content_type = 'entertainment'
        else:
            content_type = 'general'
        
        return {
            'resolution': resolution,
            'fps': fps,
            'bitrate': 4000,
            'quality': 0.8,
            'content_type': content_type,
            'thread_count': 4,
            'gpu_acceleration': True
        }
    
    def _calculate_improvement(self, session_id: str) -> float:
        """Calculate performance improvement for session."""
        history = self.adaptive_processor.adaptation_history.get(session_id, [])
        
        if not history:
            return 0.0
        
        # Compare initial and final performance
        initial_perf = history[0].original_params if history else {}
        final_perf = history[-1].new_params if history else {}
        
        # Simple improvement calculation
        improvements = []
        
        if 'fps' in initial_perf and 'fps' in final_perf:
            fps_improvement = (final_perf['fps'] - initial_perf['fps']) / initial_perf['fps']
            improvements.append(fps_improvement)
        
        if 'quality' in initial_perf and 'quality' in final_perf:
            quality_improvement = (final_perf['quality'] - initial_perf['quality']) / initial_perf['quality']
            improvements.append(quality_improvement)
        
        return sum(improvements) / len(improvements) if improvements else 0.0
    
    def set_progress_callback(self, callback: Callable):
        """Set progress callback."""
        self.progress_callback = callback
    
    def set_adaptation_callback(self, callback: Callable):
        """Set adaptation callback."""
        self.adaptation_callback = callback
    
    def start_learning_engine(self):
        """Start the learning engine."""
        self.learning_engine.start()
        self.adaptive_processor.live_optimizer.start_monitoring()
        self.adaptive_processor.streaming_learner.start_streaming()
        
        self.logger.info("Real-time learning engine started")
    
    def stop_learning_engine(self):
        """Stop the learning engine."""
        self.learning_engine.stop()
        self.adaptive_processor.live_optimizer.stop_monitoring()
        self.adaptive_processor.streaming_learner.stop_streaming()
        
        self.logger.info("Real-time learning engine stopped")
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get processing statistics."""
        return {
            'active_sessions': len(self.active_sessions),
            'learning_stats': self.learning_engine.get_statistics(),
            'adaptation_report': self.adaptive_processor.get_adaptation_report(),
            'security_report': self.secure_learning.get_security_report()
        }


# Convenience function for integration
def create_real_time_processor(config: Optional[Dict[str, Any]] = None) -> RealTimeVideoProcessor:
    """Create and configure real-time video processor."""
    processor = RealTimeVideoProcessor(config)
    processor.start_learning_engine()
    return processor