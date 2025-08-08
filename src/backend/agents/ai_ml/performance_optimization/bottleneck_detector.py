"""
Bottleneck Detector - Performance Optimization Engine Component
==============================================================

ML-based analysis to identify performance constraints and bottlenecks
with intelligent pattern recognition and adaptive detection.
"""

import numpy as np
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import torch
import torch.nn as nn
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from collections import deque

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig
from .resource_monitor import ResourceSnapshot

logger = logging.getLogger(__name__)


class BottleneckType(Enum):
    """Types of system bottlenecks."""
    CPU_BOUND = "cpu_bound"
    MEMORY_BOUND = "memory_bound"
    GPU_BOUND = "gpu_bound"
    IO_BOUND = "io_bound"
    NETWORK_BOUND = "network_bound"
    CONCURRENT_BOUND = "concurrent_bound"
    UNKNOWN = "unknown"


class BottleneckSeverity(Enum):
    """Severity levels for bottlenecks."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class BottleneckDetection:
    """Detected bottleneck information."""
    bottleneck_type: BottleneckType
    severity: BottleneckSeverity
    confidence: float
    impact_score: float
    duration: timedelta
    affected_metrics: List[str]
    root_cause: str
    suggested_solutions: List[str]
    detection_timestamp: datetime


class BottleneckAnalyzerNetwork(nn.Module):
    """Neural network for bottleneck analysis."""
    
    def __init__(self, input_dim: int = 15, hidden_dim: int = 64, output_dim: int = 7):
        super().__init__()
        self.feature_extractor = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU()
        )
        
        self.bottleneck_classifier = nn.Sequential(
            nn.Linear(hidden_dim // 2, output_dim),
            nn.Softmax(dim=1)
        )
        
        self.severity_predictor = nn.Sequential(
            nn.Linear(hidden_dim // 2, 1),
            nn.Sigmoid()
        )
    
    def forward(self, x):
        features = self.feature_extractor(x)
        bottleneck_probs = self.bottleneck_classifier(features)
        severity_score = self.severity_predictor(features)
        return bottleneck_probs, severity_score


class BottleneckDetector:
    """
    ML-based bottleneck detection system.
    
    Analyzes system performance metrics to identify bottlenecks using
    neural networks and anomaly detection algorithms.
    """
    
    def __init__(self, config: Optional[ModelConfig] = None):
        self.config = config or self._create_default_config()
        
        # ML models
        self.analyzer_network = BottleneckAnalyzerNetwork()
        self.anomaly_detector = IsolationForest(contamination=0.1, random_state=42)
        self.scaler = StandardScaler()
        
        # Detection state
        self.is_trained = False
        self.detection_history = deque(maxlen=1000)
        self.metric_buffer = deque(maxlen=100)
        
        # Bottleneck patterns
        self.bottleneck_patterns = {
            BottleneckType.CPU_BOUND: {
                'cpu_threshold': 85.0,
                'memory_threshold': 60.0,
                'gpu_threshold': 30.0,
                'pattern_weights': [0.8, 0.2, 0.1, 0.1, 0.1]
            },
            BottleneckType.MEMORY_BOUND: {
                'cpu_threshold': 50.0,
                'memory_threshold': 90.0,
                'gpu_threshold': 40.0,
                'pattern_weights': [0.2, 0.8, 0.1, 0.1, 0.1]
            },
            BottleneckType.GPU_BOUND: {
                'cpu_threshold': 40.0,
                'memory_threshold': 70.0,
                'gpu_threshold': 95.0,
                'pattern_weights': [0.1, 0.3, 0.8, 0.1, 0.1]
            },
            BottleneckType.IO_BOUND: {
                'cpu_threshold': 30.0,
                'memory_threshold': 60.0,
                'disk_io_threshold': 80.0,
                'pattern_weights': [0.1, 0.2, 0.1, 0.8, 0.1]
            },
            BottleneckType.NETWORK_BOUND: {
                'cpu_threshold': 20.0,
                'memory_threshold': 50.0,
                'network_io_threshold': 70.0,
                'pattern_weights': [0.1, 0.1, 0.1, 0.1, 0.8]
            }
        }
        
        logger.info("BottleneckDetector initialized")
    
    def _create_default_config(self) -> ModelConfig:
        """Create default configuration."""
        return ModelConfig(
            name="bottleneck_detector",
            version="1.0.0",
            description="Bottleneck detection configuration",
            input_shape=(15,),
            output_dim=7,
            hidden_dims=[64, 32],
            dropout_rate=0.2,
            activation="relu",
            use_pretrained=False,
            feature_dim=32,
            normalize_features=True
        )
    
    def analyze_bottlenecks(self, metrics: List[ResourceSnapshot]) -> List[BottleneckDetection]:
        """Analyze metrics to detect bottlenecks."""
        try:
            if len(metrics) < 5:
                logger.warning("Insufficient metrics for bottleneck analysis")
                return []
            
            # Add metrics to buffer
            self.metric_buffer.extend(metrics)
            
            # Extract features
            features = self._extract_features(metrics)
            if features is None:
                return []
            
            # Detect bottlenecks using multiple methods
            bottlenecks = []
            
            # Rule-based detection
            rule_based_bottlenecks = self._rule_based_detection(metrics)
            bottlenecks.extend(rule_based_bottlenecks)
            
            # ML-based detection
            if self.is_trained:
                ml_bottlenecks = self._ml_based_detection(features)
                bottlenecks.extend(ml_bottlenecks)
            
            # Anomaly detection
            anomaly_bottlenecks = self._anomaly_detection(features)
            bottlenecks.extend(anomaly_bottlenecks)
            
            # Consolidate and filter bottlenecks
            consolidated_bottlenecks = self._consolidate_bottlenecks(bottlenecks)
            
            # Update detection history
            self.detection_history.extend(consolidated_bottlenecks)
            
            return consolidated_bottlenecks
            
        except Exception as e:
            logger.error(f"Error analyzing bottlenecks: {e}")
            return []
    
    def _extract_features(self, metrics: List[ResourceSnapshot]) -> Optional[np.ndarray]:
        """Extract features from resource metrics."""
        try:
            if not metrics:
                return None
            
            # Calculate statistical features
            cpu_values = [m.cpu_percent for m in metrics]
            memory_values = [m.memory_percent for m in metrics]
            gpu_values = [m.gpu_percent for m in metrics]
            disk_read_values = [m.disk_io_read for m in metrics]
            disk_write_values = [m.disk_io_write for m in metrics]
            network_sent_values = [m.network_io_sent for m in metrics]
            network_recv_values = [m.network_io_recv for m in metrics]
            
            features = [
                # Mean values
                np.mean(cpu_values),
                np.mean(memory_values),
                np.mean(gpu_values),
                np.mean(disk_read_values),
                np.mean(disk_write_values),
                np.mean(network_sent_values),
                np.mean(network_recv_values),
                
                # Standard deviations
                np.std(cpu_values),
                np.std(memory_values),
                np.std(gpu_values),
                
                # Max values
                np.max(cpu_values),
                np.max(memory_values),
                np.max(gpu_values),
                
                # Trends (slope of linear fit)
                self._calculate_trend(cpu_values),
                self._calculate_trend(memory_values)
            ]
            
            return np.array(features).reshape(1, -1)
            
        except Exception as e:
            logger.error(f"Error extracting features: {e}")
            return None
    
    def _calculate_trend(self, values: List[float]) -> float:
        """Calculate trend (slope) of values."""
        try:
            if len(values) < 2:
                return 0.0
            
            x = np.arange(len(values))
            y = np.array(values)
            
            # Linear regression
            slope, _ = np.polyfit(x, y, 1)
            return slope
            
        except Exception:
            return 0.0
    
    def _rule_based_detection(self, metrics: List[ResourceSnapshot]) -> List[BottleneckDetection]:
        """Rule-based bottleneck detection."""
        try:
            bottlenecks = []
            latest_metrics = metrics[-5:]  # Last 5 snapshots
            
            # Check each bottleneck pattern
            for bottleneck_type, pattern in self.bottleneck_patterns.items():
                detection = self._check_pattern(latest_metrics, bottleneck_type, pattern)
                if detection:
                    bottlenecks.append(detection)
            
            return bottlenecks
            
        except Exception as e:
            logger.error(f"Error in rule-based detection: {e}")
            return []
    
    def _check_pattern(self, metrics: List[ResourceSnapshot], 
                      bottleneck_type: BottleneckType, 
                      pattern: Dict[str, Any]) -> Optional[BottleneckDetection]:
        """Check if metrics match a bottleneck pattern."""
        try:
            # Extract relevant values
            cpu_values = [m.cpu_percent for m in metrics]
            memory_values = [m.memory_percent for m in metrics]
            gpu_values = [m.gpu_percent for m in metrics]
            
            # Calculate averages
            avg_cpu = np.mean(cpu_values)
            avg_memory = np.mean(memory_values)
            avg_gpu = np.mean(gpu_values)
            
            # Check thresholds
            pattern_match = False
            confidence = 0.0
            
            if bottleneck_type == BottleneckType.CPU_BOUND:
                if (avg_cpu > pattern['cpu_threshold'] and 
                    avg_memory < pattern['memory_threshold'] and 
                    avg_gpu < pattern['gpu_threshold']):
                    pattern_match = True
                    confidence = min(avg_cpu / 100.0, 1.0)
            
            elif bottleneck_type == BottleneckType.MEMORY_BOUND:
                if (avg_memory > pattern['memory_threshold'] and 
                    avg_cpu < pattern['cpu_threshold']):
                    pattern_match = True
                    confidence = min(avg_memory / 100.0, 1.0)
            
            elif bottleneck_type == BottleneckType.GPU_BOUND:
                if (avg_gpu > pattern['gpu_threshold'] and 
                    avg_cpu < pattern['cpu_threshold']):
                    pattern_match = True
                    confidence = min(avg_gpu / 100.0, 1.0)
            
            if pattern_match:
                severity = self._calculate_severity(confidence)
                impact_score = confidence * 0.8  # Adjust based on confidence
                
                return BottleneckDetection(
                    bottleneck_type=bottleneck_type,
                    severity=severity,
                    confidence=confidence,
                    impact_score=impact_score,
                    duration=timedelta(seconds=len(metrics) * 1.0),  # Assume 1 second intervals
                    affected_metrics=self._get_affected_metrics(bottleneck_type),
                    root_cause=self._get_root_cause(bottleneck_type),
                    suggested_solutions=self._get_suggested_solutions(bottleneck_type),
                    detection_timestamp=datetime.now()
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Error checking pattern: {e}")
            return None
    
    def _ml_based_detection(self, features: np.ndarray) -> List[BottleneckDetection]:
        """ML-based bottleneck detection."""
        try:
            bottlenecks = []
            
            # Normalize features
            normalized_features = self.scaler.transform(features)
            
            # Convert to tensor
            feature_tensor = torch.FloatTensor(normalized_features)
            
            # Predict with neural network
            with torch.no_grad():
                bottleneck_probs, severity_score = self.analyzer_network(feature_tensor)
                
                # Get top predictions
                probs = bottleneck_probs.numpy()[0]
                severity = severity_score.numpy()[0][0]
                
                # Check each bottleneck type
                bottleneck_types = list(BottleneckType)
                for i, prob in enumerate(probs):
                    if prob > 0.3:  # Threshold for detection
                        bottleneck_type = bottleneck_types[i]
                        
                        bottleneck = BottleneckDetection(
                            bottleneck_type=bottleneck_type,
                            severity=self._calculate_severity(severity),
                            confidence=prob,
                            impact_score=prob * severity,
                            duration=timedelta(seconds=30),  # Estimated duration
                            affected_metrics=self._get_affected_metrics(bottleneck_type),
                            root_cause=self._get_root_cause(bottleneck_type),
                            suggested_solutions=self._get_suggested_solutions(bottleneck_type),
                            detection_timestamp=datetime.now()
                        )
                        
                        bottlenecks.append(bottleneck)
            
            return bottlenecks
            
        except Exception as e:
            logger.error(f"Error in ML-based detection: {e}")
            return []
    
    def _anomaly_detection(self, features: np.ndarray) -> List[BottleneckDetection]:
        """Anomaly-based bottleneck detection."""
        try:
            bottlenecks = []
            
            # Need sufficient data for anomaly detection
            if len(self.metric_buffer) < 20:
                return bottlenecks
            
            # Prepare data for anomaly detection
            buffer_features = []
            for i in range(len(self.metric_buffer) - 5):
                window = list(self.metric_buffer)[i:i+5]
                window_features = self._extract_features(window)
                if window_features is not None:
                    buffer_features.append(window_features[0])
            
            if len(buffer_features) < 10:
                return bottlenecks
            
            # Fit anomaly detector
            X = np.array(buffer_features)
            X_scaled = self.scaler.fit_transform(X)
            
            # Predict anomalies
            anomaly_scores = self.anomaly_detector.fit_predict(X_scaled)
            
            # Check if current features are anomalous
            current_features_scaled = self.scaler.transform(features)
            is_anomaly = self.anomaly_detector.predict(current_features_scaled)[0]
            
            if is_anomaly == -1:  # Anomaly detected
                # Create generic bottleneck detection
                bottleneck = BottleneckDetection(
                    bottleneck_type=BottleneckType.UNKNOWN,
                    severity=BottleneckSeverity.MEDIUM,
                    confidence=0.7,
                    impact_score=0.6,
                    duration=timedelta(seconds=15),
                    affected_metrics=['system_performance'],
                    root_cause="Anomalous system behavior detected",
                    suggested_solutions=[
                        "Monitor system resources closely",
                        "Check for unusual processes",
                        "Review recent system changes"
                    ],
                    detection_timestamp=datetime.now()
                )
                
                bottlenecks.append(bottleneck)
            
            return bottlenecks
            
        except Exception as e:
            logger.error(f"Error in anomaly detection: {e}")
            return []
    
    def _consolidate_bottlenecks(self, bottlenecks: List[BottleneckDetection]) -> List[BottleneckDetection]:
        """Consolidate duplicate bottlenecks."""
        try:
            if not bottlenecks:
                return []
            
            # Group by bottleneck type
            grouped = {}
            for bottleneck in bottlenecks:
                key = bottleneck.bottleneck_type
                if key not in grouped:
                    grouped[key] = []
                grouped[key].append(bottleneck)
            
            # Consolidate each group
            consolidated = []
            for bottleneck_type, group in grouped.items():
                if len(group) == 1:
                    consolidated.append(group[0])
                else:
                    # Merge multiple detections of same type
                    merged = self._merge_bottlenecks(group)
                    consolidated.append(merged)
            
            return consolidated
            
        except Exception as e:
            logger.error(f"Error consolidating bottlenecks: {e}")
            return bottlenecks
    
    def _merge_bottlenecks(self, bottlenecks: List[BottleneckDetection]) -> BottleneckDetection:
        """Merge multiple bottlenecks of the same type."""
        try:
            if not bottlenecks:
                return bottlenecks[0]
            
            # Use highest confidence detection as base
            base = max(bottlenecks, key=lambda x: x.confidence)
            
            # Merge properties
            merged_confidence = max(b.confidence for b in bottlenecks)
            merged_impact = max(b.impact_score for b in bottlenecks)
            merged_severity = max(b.severity for b in bottlenecks)
            
            # Combine solutions
            all_solutions = set()
            for b in bottlenecks:
                all_solutions.update(b.suggested_solutions)
            
            return BottleneckDetection(
                bottleneck_type=base.bottleneck_type,
                severity=merged_severity,
                confidence=merged_confidence,
                impact_score=merged_impact,
                duration=base.duration,
                affected_metrics=base.affected_metrics,
                root_cause=base.root_cause,
                suggested_solutions=list(all_solutions),
                detection_timestamp=datetime.now()
            )
            
        except Exception as e:
            logger.error(f"Error merging bottlenecks: {e}")
            return bottlenecks[0]
    
    def _calculate_severity(self, confidence: float) -> BottleneckSeverity:
        """Calculate severity based on confidence."""
        if confidence >= 0.9:
            return BottleneckSeverity.CRITICAL
        elif confidence >= 0.7:
            return BottleneckSeverity.HIGH
        elif confidence >= 0.5:
            return BottleneckSeverity.MEDIUM
        else:
            return BottleneckSeverity.LOW
    
    def _get_affected_metrics(self, bottleneck_type: BottleneckType) -> List[str]:
        """Get affected metrics for bottleneck type."""
        mapping = {
            BottleneckType.CPU_BOUND: ['cpu_usage', 'processing_time', 'queue_length'],
            BottleneckType.MEMORY_BOUND: ['memory_usage', 'swap_usage', 'cache_hit_rate'],
            BottleneckType.GPU_BOUND: ['gpu_usage', 'gpu_memory', 'gpu_temperature'],
            BottleneckType.IO_BOUND: ['disk_read', 'disk_write', 'io_wait'],
            BottleneckType.NETWORK_BOUND: ['network_sent', 'network_recv', 'network_latency'],
            BottleneckType.CONCURRENT_BOUND: ['active_tasks', 'thread_count', 'context_switches'],
            BottleneckType.UNKNOWN: ['system_performance']
        }
        return mapping.get(bottleneck_type, ['system_performance'])
    
    def _get_root_cause(self, bottleneck_type: BottleneckType) -> str:
        """Get root cause description for bottleneck type."""
        causes = {
            BottleneckType.CPU_BOUND: "High CPU utilization limiting processing capacity",
            BottleneckType.MEMORY_BOUND: "Insufficient memory causing excessive swapping",
            BottleneckType.GPU_BOUND: "GPU at maximum capacity limiting parallel processing",
            BottleneckType.IO_BOUND: "Disk I/O operations limiting system throughput",
            BottleneckType.NETWORK_BOUND: "Network bandwidth or latency limiting data transfer",
            BottleneckType.CONCURRENT_BOUND: "Too many concurrent tasks overwhelming system",
            BottleneckType.UNKNOWN: "Unknown performance bottleneck detected"
        }
        return causes.get(bottleneck_type, "Unknown bottleneck")
    
    def _get_suggested_solutions(self, bottleneck_type: BottleneckType) -> List[str]:
        """Get suggested solutions for bottleneck type."""
        solutions = {
            BottleneckType.CPU_BOUND: [
                "Optimize CPU-intensive algorithms",
                "Enable parallel processing",
                "Reduce CPU load through caching",
                "Consider task scheduling optimization"
            ],
            BottleneckType.MEMORY_BOUND: [
                "Optimize memory usage patterns",
                "Implement intelligent caching",
                "Enable memory compression",
                "Consider increasing available memory"
            ],
            BottleneckType.GPU_BOUND: [
                "Optimize GPU memory usage",
                "Implement GPU memory pooling",
                "Balance GPU workload distribution",
                "Consider reducing batch sizes"
            ],
            BottleneckType.IO_BOUND: [
                "Optimize disk I/O patterns",
                "Implement asynchronous I/O",
                "Enable disk caching",
                "Consider SSD upgrade"
            ],
            BottleneckType.NETWORK_BOUND: [
                "Optimize network protocols",
                "Implement data compression",
                "Enable network caching",
                "Consider bandwidth upgrade"
            ],
            BottleneckType.CONCURRENT_BOUND: [
                "Optimize task scheduling",
                "Implement load balancing",
                "Reduce context switching",
                "Consider thread pool optimization"
            ],
            BottleneckType.UNKNOWN: [
                "Monitor system metrics closely",
                "Analyze system logs",
                "Check for resource conflicts",
                "Consider system profiling"
            ]
        }
        return solutions.get(bottleneck_type, ["Investigate system performance"])
    
    def get_detection_history(self) -> List[Dict[str, Any]]:
        """Get bottleneck detection history."""
        try:
            return [
                {
                    'bottleneck_type': detection.bottleneck_type.value,
                    'severity': detection.severity.value,
                    'confidence': detection.confidence,
                    'impact_score': detection.impact_score,
                    'duration': str(detection.duration),
                    'affected_metrics': detection.affected_metrics,
                    'root_cause': detection.root_cause,
                    'suggested_solutions': detection.suggested_solutions,
                    'timestamp': detection.detection_timestamp.isoformat()
                }
                for detection in self.detection_history
            ]
        except Exception as e:
            logger.error(f"Error getting detection history: {e}")
            return []
    
    def cleanup(self):
        """Clean up resources."""
        try:
            logger.info("Cleaning up BottleneckDetector...")
            
            # Clear buffers
            self.detection_history.clear()
            self.metric_buffer.clear()
            
            logger.info("BottleneckDetector cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during BottleneckDetector cleanup: {e}")