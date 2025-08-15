"""
Monitoring and Metrics for Emotion Detection Engine (System 06)
==============================================================

This module provides specialized monitoring capabilities for the emotion detection system,
including emotion-specific metrics, viral content tracking, and performance monitoring.
"""

import time
import logging
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from collections import defaultdict, Counter
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class EmotionMetrics:
    """Metrics specific to emotion detection"""
    total_frames_processed: int = 0
    total_faces_detected: int = 0
    total_emotions_detected: int = 0
    
    # Emotion distribution
    emotion_counts: Dict[str, int] = None
    
    # Processing performance
    average_processing_time_per_frame: float = 0.0
    average_faces_per_frame: float = 0.0
    
    # Quality metrics
    average_face_quality: float = 0.0
    average_confidence: float = 0.0
    
    # Viral content metrics
    viral_moments_detected: int = 0
    average_viral_score: float = 0.0
    peak_emotions_detected: int = 0
    
    def __post_init__(self):
        if self.emotion_counts is None:
            self.emotion_counts = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return asdict(self)


@dataclass
class SystemHealthMetrics:
    """Health metrics for the emotion detection system"""
    is_healthy: bool = True
    deepface_available: bool = False
    fallback_active: bool = False
    model_load_time: float = 0.0
    last_health_check: Optional[datetime] = None
    
    # Error tracking
    consecutive_errors: int = 0
    error_rate_last_hour: float = 0.0
    
    # Resource usage
    memory_usage_mb: float = 0.0
    gpu_usage_percent: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        data = asdict(self)
        if self.last_health_check:
            data['last_health_check'] = self.last_health_check.isoformat()
        return data


class EmotionDetectionMonitor:
    """
    Specialized monitoring for the Emotion Detection Engine
    
    Tracks emotion-specific metrics, viral content analysis,
    and system performance for comprehensive monitoring.
    """
    
    def __init__(self, system_name: str = "Emotion Detection Engine"):
        self.system_name = system_name
        self.start_time = time.time()
        
        # Metrics storage
        self.emotion_metrics = EmotionMetrics()
        self.health_metrics = SystemHealthMetrics()
        
        # Tracking data
        self.processing_times: List[float] = []
        self.error_log: List[Dict[str, Any]] = []
        self.viral_scores: List[float] = []
        self.emotion_timeline: List[Dict[str, Any]] = []
        
        # Performance windows
        self.max_history_size = 1000
        self.health_check_interval = 300  # 5 minutes
        
        logger.info(f"EmotionDetectionMonitor initialized for {system_name}")
    
    def record_processing_event(self, 
                               processing_time: float,
                               frames_processed: int,
                               faces_detected: int,
                               emotions_data: List[Dict[str, Any]],
                               viral_score: float = 0.0):
        """
        Record a video processing event
        
        Args:
            processing_time: Time taken for processing
            frames_processed: Number of frames processed
            faces_detected: Number of faces detected
            emotions_data: List of emotion detection results
            viral_score: Calculated viral score for the content
        """
        try:
            # Update basic metrics
            self.emotion_metrics.total_frames_processed += frames_processed
            self.emotion_metrics.total_faces_detected += faces_detected
            
            # Track processing times
            self.processing_times.append(processing_time)
            if len(self.processing_times) > self.max_history_size:
                self.processing_times.pop(0)
            
            # Update average processing time
            self.emotion_metrics.average_processing_time_per_frame = sum(self.processing_times) / len(self.processing_times)
            
            # Update faces per frame
            if self.emotion_metrics.total_frames_processed > 0:
                self.emotion_metrics.average_faces_per_frame = (
                    self.emotion_metrics.total_faces_detected / self.emotion_metrics.total_frames_processed
                )
            
            # Process emotion data
            if emotions_data:
                self._process_emotion_data(emotions_data)
            
            # Track viral scores
            if viral_score > 0:
                self.viral_scores.append(viral_score)
                if len(self.viral_scores) > self.max_history_size:
                    self.viral_scores.pop(0)
                
                if viral_score > 0.7:  # Viral threshold
                    self.emotion_metrics.viral_moments_detected += 1
                
                # Update average viral score
                self.emotion_metrics.average_viral_score = sum(self.viral_scores) / len(self.viral_scores)
            
            # Record timeline entry
            self.emotion_timeline.append({
                'timestamp': datetime.now().isoformat(),
                'frames_processed': frames_processed,
                'faces_detected': faces_detected,
                'viral_score': viral_score,
                'processing_time': processing_time
            })
            
            # Limit timeline history
            if len(self.emotion_timeline) > self.max_history_size:
                self.emotion_timeline.pop(0)
            
        except Exception as e:
            logger.error(f"Error recording processing event: {e}")
    
    def _process_emotion_data(self, emotions_data: List[Dict[str, Any]]):
        """Process and aggregate emotion detection data"""
        try:
            total_emotions = 0
            total_confidence = 0
            total_face_quality = 0
            
            # Initialize emotion counts if needed
            if not self.emotion_metrics.emotion_counts:
                self.emotion_metrics.emotion_counts = defaultdict(int)
            
            for emotion_item in emotions_data:
                # Count emotions by dominant emotion
                if 'dominant_emotion' in emotion_item:
                    emotion = emotion_item['dominant_emotion']
                    self.emotion_metrics.emotion_counts[emotion] += 1
                    total_emotions += 1
                
                # Aggregate confidence scores
                if 'confidence' in emotion_item:
                    total_confidence += emotion_item['confidence']
                
                # Aggregate face quality scores
                if 'face_quality_score' in emotion_item:
                    total_face_quality += emotion_item['face_quality_score']
            
            # Update metrics
            self.emotion_metrics.total_emotions_detected += total_emotions
            
            if total_emotions > 0:
                # Update average confidence
                frame_avg_confidence = total_confidence / total_emotions
                current_total = (self.emotion_metrics.average_confidence * 
                               (self.emotion_metrics.total_emotions_detected - total_emotions))
                self.emotion_metrics.average_confidence = (
                    (current_total + total_confidence) / self.emotion_metrics.total_emotions_detected
                )
                
                # Update average face quality
                frame_avg_quality = total_face_quality / total_emotions
                current_total_quality = (self.emotion_metrics.average_face_quality * 
                                       (self.emotion_metrics.total_emotions_detected - total_emotions))
                self.emotion_metrics.average_face_quality = (
                    (current_total_quality + total_face_quality) / self.emotion_metrics.total_emotions_detected
                )
            
        except Exception as e:
            logger.error(f"Error processing emotion data: {e}")
    
    def record_error(self, error_message: str, error_type: str = "processing_error"):
        """
        Record an error event
        
        Args:
            error_message: Description of the error
            error_type: Type of error (processing_error, model_error, etc.)
        """
        try:
            error_entry = {
                'timestamp': datetime.now().isoformat(),
                'error_type': error_type,
                'message': error_message
            }
            
            self.error_log.append(error_entry)
            
            # Limit error log size
            if len(self.error_log) > self.max_history_size:
                self.error_log.pop(0)
            
            # Update consecutive errors
            self.health_metrics.consecutive_errors += 1
            
            # Calculate error rate for last hour
            one_hour_ago = datetime.now() - timedelta(hours=1)
            recent_errors = [
                error for error in self.error_log
                if datetime.fromisoformat(error['timestamp']) > one_hour_ago
            ]
            
            total_recent_events = len([
                event for event in self.emotion_timeline
                if datetime.fromisoformat(event['timestamp']) > one_hour_ago
            ])
            
            if total_recent_events > 0:
                self.health_metrics.error_rate_last_hour = len(recent_errors) / total_recent_events
            
        except Exception as e:
            logger.error(f"Error recording error event: {e}")
    
    def record_successful_processing(self):
        """Record a successful processing event (resets error counter)"""
        self.health_metrics.consecutive_errors = 0
    
    def update_system_health(self, 
                           deepface_available: bool,
                           fallback_active: bool,
                           model_load_time: float = 0.0):
        """
        Update system health status
        
        Args:
            deepface_available: Whether DeepFace is available
            fallback_active: Whether fallback mode is active
            model_load_time: Time taken to load models
        """
        try:
            self.health_metrics.deepface_available = deepface_available
            self.health_metrics.fallback_active = fallback_active
            self.health_metrics.model_load_time = model_load_time
            self.health_metrics.last_health_check = datetime.now()
            
            # Determine overall health
            self.health_metrics.is_healthy = (
                (deepface_available or fallback_active) and
                self.health_metrics.consecutive_errors < 10 and
                self.health_metrics.error_rate_last_hour < 0.5
            )
            
        except Exception as e:
            logger.error(f"Error updating system health: {e}")
    
    def get_monitoring_summary(self) -> Dict[str, Any]:
        """Get comprehensive monitoring summary"""
        try:
            uptime = time.time() - self.start_time
            
            # Get recent performance metrics
            recent_processing_times = self.processing_times[-100:] if self.processing_times else []
            recent_viral_scores = self.viral_scores[-100:] if self.viral_scores else []
            
            summary = {
                'system_name': self.system_name,
                'uptime_seconds': uptime,
                'uptime_formatted': str(timedelta(seconds=int(uptime))),
                
                # Emotion metrics
                'emotion_metrics': self.emotion_metrics.to_dict(),
                
                # Health status
                'health_metrics': self.health_metrics.to_dict(),
                
                # Performance insights
                'performance': {
                    'recent_avg_processing_time': sum(recent_processing_times) / len(recent_processing_times) if recent_processing_times else 0,
                    'recent_max_processing_time': max(recent_processing_times) if recent_processing_times else 0,
                    'recent_min_processing_time': min(recent_processing_times) if recent_processing_times else 0,
                    'total_processing_events': len(self.processing_times),
                },
                
                # Viral content insights
                'viral_analysis': {
                    'recent_avg_viral_score': sum(recent_viral_scores) / len(recent_viral_scores) if recent_viral_scores else 0,
                    'recent_max_viral_score': max(recent_viral_scores) if recent_viral_scores else 0,
                    'viral_moments_detected': self.emotion_metrics.viral_moments_detected,
                    'viral_content_rate': (self.emotion_metrics.viral_moments_detected / 
                                         max(1, len(self.processing_times))) * 100
                },
                
                # Error analysis
                'error_analysis': {
                    'total_errors': len(self.error_log),
                    'recent_error_rate': self.health_metrics.error_rate_last_hour,
                    'consecutive_errors': self.health_metrics.consecutive_errors,
                    'error_types': self._get_error_type_counts()
                }
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Error generating monitoring summary: {e}")
            return {
                'system_name': self.system_name,
                'error': f"Failed to generate summary: {e}"
            }
    
    def _get_error_type_counts(self) -> Dict[str, int]:
        """Get counts of different error types"""
        error_types = Counter()
        for error in self.error_log:
            error_types[error.get('error_type', 'unknown')] += 1
        return dict(error_types)
    
    def get_emotion_distribution(self) -> Dict[str, float]:
        """Get percentage distribution of detected emotions"""
        if not self.emotion_metrics.emotion_counts:
            return {}
        
        total = sum(self.emotion_metrics.emotion_counts.values())
        if total == 0:
            return {}
        
        return {
            emotion: (count / total) * 100
            for emotion, count in self.emotion_metrics.emotion_counts.items()
        }
    
    def get_recent_timeline(self, hours: int = 24) -> List[Dict[str, Any]]:
        """Get recent processing timeline"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        return [
            event for event in self.emotion_timeline
            if datetime.fromisoformat(event['timestamp']) > cutoff_time
        ]
    
    def reset_metrics(self):
        """Reset all metrics (useful for testing or periodic resets)"""
        try:
            self.emotion_metrics = EmotionMetrics()
            self.health_metrics.consecutive_errors = 0
            self.health_metrics.error_rate_last_hour = 0.0
            self.processing_times.clear()
            self.error_log.clear()
            self.viral_scores.clear()
            self.emotion_timeline.clear()
            
            logger.info(f"Metrics reset for {self.system_name}")
            
        except Exception as e:
            logger.error(f"Error resetting metrics: {e}")