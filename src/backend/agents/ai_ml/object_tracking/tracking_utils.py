"""
Object Tracking Utilities and Performance Optimization
Checkpoint 9.2: Performance optimization for 30 FPS on 1080p with 10+ objects

Features:
- GPU acceleration utilities
- Multi-threading support
- Memory optimization
- Batch processing capabilities
- Performance monitoring and profiling
"""

import time
import logging
from typing import Dict, Any, List, Optional, Tuple, Union
from dataclasses import dataclass, field
from concurrent.futures import ThreadPoolExecutor, as_completed
import numpy as np
import cv2
import torch
from threading import Lock
from collections import defaultdict, deque

@dataclass
class PerformanceMetrics:
    """Performance tracking metrics"""
    avg_fps: float = 0.0
    processing_time_ms: float = 0.0
    gpu_utilization: float = 0.0
    memory_usage_mb: float = 0.0
    active_tracks: int = 0
    frame_drops: int = 0
    inference_time_ms: float = 0.0
    tracking_time_ms: float = 0.0
    
@dataclass
class OptimizationConfig:
    """Configuration for performance optimization"""
    use_gpu: bool = True
    num_threads: int = 4
    batch_size: int = 1
    memory_limit_mb: int = 2048
    target_fps: float = 30.0
    enable_tensorrt: bool = False
    mixed_precision: bool = True
    async_processing: bool = True

class PerformanceOptimizer:
    """
    Performance optimization system for object tracking
    
    Provides GPU acceleration, multi-threading, and memory management
    to achieve 30 FPS processing on 1080p with 10+ objects.
    """
    
    def __init__(self, config: OptimizationConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # Performance monitoring
        self.metrics = PerformanceMetrics()
        self.timing_history = deque(maxlen=100)
        self.fps_history = deque(maxlen=30)
        
        # GPU management
        self.device = None
        self.gpu_stream = None
        self._init_gpu()
        
        # Threading
        self.thread_pool = ThreadPoolExecutor(max_workers=config.num_threads)
        self.processing_lock = Lock()
        
        # Memory management
        self.memory_pool = {}
        self.frame_cache = deque(maxlen=5)
        
        # Performance profiler
        self.profiler_data = defaultdict(list)
        
        self.logger.info(f"PerformanceOptimizer initialized - GPU: {self.config.use_gpu}, Threads: {self.config.num_threads}")

    def _init_gpu(self):
        """Initialize GPU acceleration"""
        if not self.config.use_gpu:
            return
            
        try:
            if torch.cuda.is_available():
                self.device = torch.device("cuda:0")
                
                # Create CUDA stream for async operations
                self.gpu_stream = torch.cuda.Stream()
                
                # Enable mixed precision if supported
                if self.config.mixed_precision and hasattr(torch.cuda, 'amp'):
                    self.scaler = torch.cuda.amp.GradScaler()
                
                # Set memory management
                torch.cuda.set_per_process_memory_fraction(0.8)
                torch.cuda.empty_cache()
                
                self.logger.info(f"GPU initialized: {torch.cuda.get_device_name()}")
            else:
                self.logger.warning("CUDA not available, falling back to CPU")
                self.device = torch.device("cpu")
        except Exception as e:
            self.logger.error(f"GPU initialization failed: {e}")
            self.device = torch.device("cpu")

    def optimize_frame_processing(self, frame: np.ndarray) -> np.ndarray:
        """Optimize frame preprocessing for faster inference"""
        with self._profile_operation("frame_preprocessing"):
            try:
                # Use GPU acceleration if available
                if self.device and self.device.type == "cuda":
                    return self._gpu_preprocess(frame)
                else:
                    return self._cpu_preprocess(frame)
                    
            except Exception as e:
                self.logger.warning(f"Frame optimization failed: {e}")
                return frame

    def _gpu_preprocess(self, frame: np.ndarray) -> np.ndarray:
        """GPU-accelerated frame preprocessing"""
        try:
            with torch.cuda.stream(self.gpu_stream):
                # Convert to tensor and move to GPU
                tensor_frame = torch.from_numpy(frame).cuda(non_blocking=True)
                
                # Apply preprocessing operations on GPU
                if len(tensor_frame.shape) == 3:
                    tensor_frame = tensor_frame.permute(2, 0, 1)  # HWC to CHW
                
                # Normalize
                tensor_frame = tensor_frame.float() / 255.0
                
                # Apply any additional GPU operations here
                
                # Move back to CPU if needed
                processed = tensor_frame.cpu().numpy()
                
                # Convert back to expected format
                if len(processed.shape) == 3:
                    processed = processed.transpose(1, 2, 0)  # CHW to HWC
                    processed = (processed * 255).astype(np.uint8)
                
                return processed
                
        except Exception as e:
            self.logger.warning(f"GPU preprocessing failed: {e}")
            return self._cpu_preprocess(frame)

    def _cpu_preprocess(self, frame: np.ndarray) -> np.ndarray:
        """Optimized CPU preprocessing"""
        # Use OpenCV's optimized operations
        processed = cv2.fastNlMeansDenoising(frame) if frame.shape[2] == 1 else frame
        
        # Additional CPU optimizations
        if frame.dtype != np.uint8:
            processed = processed.astype(np.uint8)
        
        return processed

    def batch_process_detections(
        self,
        frames: List[np.ndarray],
        detection_function
    ) -> List[Any]:
        """Process multiple frames in batches for better GPU utilization"""
        with self._profile_operation("batch_detection"):
            if len(frames) <= 1:
                return [detection_function(frames[0])] if frames else []
            
            try:
                if self.device and self.device.type == "cuda":
                    return self._gpu_batch_process(frames, detection_function)
                else:
                    return self._cpu_batch_process(frames, detection_function)
                    
            except Exception as e:
                self.logger.error(f"Batch processing failed: {e}")
                # Fallback to sequential processing
                return [detection_function(frame) for frame in frames]

    def _gpu_batch_process(self, frames: List[np.ndarray], detection_function) -> List[Any]:
        """GPU batch processing with memory optimization"""
        batch_size = min(self.config.batch_size, len(frames))
        results = []
        
        for i in range(0, len(frames), batch_size):
            batch_frames = frames[i:i + batch_size]
            
            with torch.cuda.stream(self.gpu_stream):
                # Process batch on GPU
                batch_results = []
                for frame in batch_frames:
                    result = detection_function(frame)
                    batch_results.append(result)
                
                results.extend(batch_results)
                
                # Clear GPU cache periodically
                if i % (batch_size * 4) == 0:
                    torch.cuda.empty_cache()
        
        return results

    def _cpu_batch_process(self, frames: List[np.ndarray], detection_function) -> List[Any]:
        """Multi-threaded CPU batch processing"""
        futures = []
        
        for frame in frames:
            future = self.thread_pool.submit(detection_function, frame)
            futures.append(future)
        
        results = []
        for future in as_completed(futures):
            try:
                result = future.result(timeout=5.0)  # 5 second timeout
                results.append(result)
            except Exception as e:
                self.logger.warning(f"Frame processing failed: {e}")
                results.append(None)
        
        return results

    def optimize_tracking_update(self, tracker, detections, frame_info) -> Any:
        """Optimize tracker update operations"""
        with self._profile_operation("tracking_update"):
            try:
                # Pre-filter detections by confidence
                filtered_detections = self._filter_detections(detections)
                
                # Optimize tracker parameters based on current performance
                self._adaptive_tracker_config(tracker)
                
                # Update tracker
                result = tracker.update(filtered_detections, *frame_info)
                
                return result
                
            except Exception as e:
                self.logger.error(f"Tracking optimization failed: {e}")
                return tracker.update(detections, *frame_info)

    def _filter_detections(self, detections) -> Any:
        """Filter detections to improve performance"""
        if detections is None or len(detections) == 0:
            return detections
        
        # Filter by confidence threshold
        min_confidence = 0.3
        
        if hasattr(detections, 'shape') and len(detections.shape) == 2:
            # Numpy array format [x1, y1, x2, y2, conf, class]
            if detections.shape[1] >= 5:
                mask = detections[:, 4] >= min_confidence
                filtered = detections[mask]
                
                # Limit number of detections to prevent performance degradation
                if len(filtered) > self.config.num_threads * 3:
                    # Sort by confidence and take top detections
                    sorted_indices = np.argsort(filtered[:, 4])[::-1]
                    filtered = filtered[sorted_indices[:self.config.num_threads * 3]]
                
                return filtered
        
        return detections

    def _adaptive_tracker_config(self, tracker):
        """Dynamically adjust tracker parameters based on performance"""
        current_fps = self.get_current_fps()
        target_fps = self.config.target_fps
        
        if hasattr(tracker, 'track_thresh') and hasattr(tracker, 'match_thresh'):
            if current_fps < target_fps * 0.8:  # Performance is low
                # Reduce tracking quality for speed
                tracker.track_thresh = min(0.6, tracker.track_thresh + 0.1)
                tracker.match_thresh = max(0.7, tracker.match_thresh - 0.1)
            elif current_fps > target_fps * 1.1:  # Performance is good
                # Increase tracking quality
                tracker.track_thresh = max(0.3, tracker.track_thresh - 0.05)
                tracker.match_thresh = min(0.9, tracker.match_thresh + 0.05)

    def monitor_performance(self, processing_time: float, active_tracks: int):
        """Monitor and log performance metrics"""
        current_time = time.time()
        
        # Update timing history
        self.timing_history.append(processing_time)
        
        # Calculate FPS
        fps = 1.0 / processing_time if processing_time > 0 else 0
        self.fps_history.append(fps)
        
        # Update metrics
        self.metrics.avg_fps = np.mean(list(self.fps_history))
        self.metrics.processing_time_ms = processing_time * 1000
        self.metrics.active_tracks = active_tracks
        
        # GPU utilization (if available)
        if torch.cuda.is_available():
            self.metrics.gpu_utilization = torch.cuda.utilization() if hasattr(torch.cuda, 'utilization') else 0
            self.metrics.memory_usage_mb = torch.cuda.memory_allocated() / 1024 / 1024
        
        # Check for frame drops
        if fps < self.config.target_fps * 0.9:
            self.metrics.frame_drops += 1
        
        # Log performance periodically
        if len(self.timing_history) % 30 == 0:  # Every 30 frames
            self._log_performance_summary()

    def _log_performance_summary(self):
        """Log performance summary"""
        avg_time = np.mean(list(self.timing_history))
        avg_fps = np.mean(list(self.fps_history))
        
        self.logger.info(
            f"Performance: {avg_fps:.1f} FPS, "
            f"{avg_time*1000:.1f}ms/frame, "
            f"{self.metrics.active_tracks} tracks, "
            f"{self.metrics.frame_drops} drops"
        )
        
        if torch.cuda.is_available():
            self.logger.info(
                f"GPU: {self.metrics.gpu_utilization:.1f}% util, "
                f"{self.metrics.memory_usage_mb:.0f}MB mem"
            )

    def get_current_fps(self) -> float:
        """Get current processing FPS"""
        return np.mean(list(self.fps_history)) if self.fps_history else 0.0

    def get_performance_stats(self) -> Dict[str, Any]:
        """Get detailed performance statistics"""
        return {
            "avg_fps": self.metrics.avg_fps,
            "target_fps": self.config.target_fps,
            "processing_time_ms": self.metrics.processing_time_ms,
            "gpu_utilization": self.metrics.gpu_utilization,
            "memory_usage_mb": self.metrics.memory_usage_mb,
            "active_tracks": self.metrics.active_tracks,
            "frame_drops": self.metrics.frame_drops,
            "device": str(self.device),
            "threads": self.config.num_threads,
            "profiler_data": dict(self.profiler_data)
        }

    def _profile_operation(self, operation_name: str):
        """Context manager for profiling operations"""
        return OperationProfiler(operation_name, self.profiler_data)

    def optimize_memory_usage(self):
        """Optimize memory usage and cleanup"""
        try:
            # Clear frame cache if getting full
            if len(self.frame_cache) >= 4:
                self.frame_cache.clear()
            
            # Clear profiler data periodically
            if any(len(data) > 1000 for data in self.profiler_data.values()):
                for key in self.profiler_data:
                    self.profiler_data[key] = self.profiler_data[key][-100:]  # Keep last 100
            
            # GPU memory cleanup
            if torch.cuda.is_available():
                current_memory = torch.cuda.memory_allocated() / 1024 / 1024
                if current_memory > self.config.memory_limit_mb:
                    torch.cuda.empty_cache()
                    self.logger.info(f"GPU memory cleared: {current_memory:.0f}MB -> {torch.cuda.memory_allocated() / 1024 / 1024:.0f}MB")
                    
        except Exception as e:
            self.logger.warning(f"Memory optimization failed: {e}")

    def shutdown(self):
        """Clean shutdown of performance optimizer"""
        try:
            self.thread_pool.shutdown(wait=True)
            
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            
            self.logger.info("PerformanceOptimizer shutdown complete")
            
        except Exception as e:
            self.logger.error(f"Shutdown error: {e}")

class OperationProfiler:
    """Context manager for profiling specific operations"""
    
    def __init__(self, operation_name: str, profiler_data: Dict):
        self.operation_name = operation_name
        self.profiler_data = profiler_data
        self.start_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = time.time() - self.start_time
            self.profiler_data[self.operation_name].append(duration)

class TrackingUtilities:
    """Utility functions for object tracking operations"""
    
    @staticmethod
    def calculate_iou(box1: Tuple[float, float, float, float], 
                     box2: Tuple[float, float, float, float]) -> float:
        """Calculate Intersection over Union (IoU) between two bounding boxes"""
        x1_1, y1_1, x2_1, y2_1 = box1
        x1_2, y1_2, x2_2, y2_2 = box2
        
        # Calculate intersection area
        x1_i = max(x1_1, x1_2)
        y1_i = max(y1_1, y1_2)
        x2_i = min(x2_1, x2_2)
        y2_i = min(y2_1, y2_2)
        
        if x2_i <= x1_i or y2_i <= y1_i:
            return 0.0
        
        intersection = (x2_i - x1_i) * (y2_i - y1_i)
        
        # Calculate union area
        area1 = (x2_1 - x1_1) * (y2_1 - y1_1)
        area2 = (x2_2 - x1_2) * (y2_2 - y1_2)
        union = area1 + area2 - intersection
        
        return intersection / union if union > 0 else 0.0
    
    @staticmethod
    def non_max_suppression(boxes: np.ndarray, scores: np.ndarray, 
                          iou_threshold: float = 0.5) -> List[int]:
        """Apply Non-Maximum Suppression to remove duplicate detections"""
        if len(boxes) == 0:
            return []
        
        # Sort by scores in descending order
        indices = np.argsort(scores)[::-1]
        keep = []
        
        while len(indices) > 0:
            # Pick the detection with highest score
            current = indices[0]
            keep.append(current)
            
            if len(indices) == 1:
                break
            
            # Calculate IoU with remaining detections
            current_box = boxes[current]
            remaining_boxes = boxes[indices[1:]]
            
            ious = np.array([
                TrackingUtilities.calculate_iou(current_box, box) 
                for box in remaining_boxes
            ])
            
            # Keep detections with IoU below threshold
            indices = indices[1:][ious < iou_threshold]
        
        return keep
    
    @staticmethod
    def smooth_trajectory(positions: List[Tuple[float, float]], 
                         window_size: int = 5) -> List[Tuple[float, float]]:
        """Smooth object trajectory using moving average"""
        if len(positions) <= window_size:
            return positions
        
        smoothed = []
        half_window = window_size // 2
        
        for i in range(len(positions)):
            start_idx = max(0, i - half_window)
            end_idx = min(len(positions), i + half_window + 1)
            
            window_positions = positions[start_idx:end_idx]
            
            avg_x = np.mean([pos[0] for pos in window_positions])
            avg_y = np.mean([pos[1] for pos in window_positions])
            
            smoothed.append((avg_x, avg_y))
        
        return smoothed