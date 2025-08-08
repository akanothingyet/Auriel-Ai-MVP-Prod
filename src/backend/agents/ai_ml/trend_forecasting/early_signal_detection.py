"""
Early Signal Detection System
=============================

Advanced system for detecting early signals of trend emergence before they peak.
Uses multi-platform data analysis and pattern recognition to identify trends in their early stages.

Part of Checkpoint 4.3: Trend Prediction & Forecasting System
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Set
from dataclasses import dataclass
from enum import Enum
import json
from collections import defaultdict, deque
import warnings
warnings.filterwarnings('ignore')

# Social media and analytics
import requests
from urllib.parse import urlparse
import hashlib

logger = logging.getLogger(__name__)


class SignalType(Enum):
    """Types of early signals"""
    INFLUENCER_ADOPTION = "influencer_adoption"
    HASHTAG_ACCELERATION = "hashtag_acceleration"  
    CROSS_PLATFORM_SPILLOVER = "cross_platform_spillover"
    CREATOR_DIVERSITY_SPIKE = "creator_diversity_spike"
    ENGAGEMENT_VELOCITY = "engagement_velocity"
    SEARCH_VOLUME_SURGE = "search_volume_surge"
    GEOGRAPHIC_EXPANSION = "geographic_expansion"
    COLLABORATIVE_CONTENT = "collaborative_content"
    REMIX_PROLIFERATION = "remix_proliferation"
    ALGORITHM_BOOST = "algorithm_boost"


@dataclass
class SignalData:
    """Raw signal data point"""
    signal_type: SignalType
    platform: str
    timestamp: datetime
    value: float
    metadata: Dict[str, Any]
    source: str
    confidence: float


@dataclass
class SignalPattern:
    """Detected signal pattern"""
    pattern_id: str
    signal_type: SignalType
    platforms: List[str]
    detection_time: datetime
    strength: float
    velocity: float  # Rate of increase
    consistency: float  # How consistent the signal is
    supporting_data_points: int
    predicted_emergence_date: datetime
    confidence: float
    related_keywords: List[str]
    geographic_concentration: Dict[str, float]


class EarlySignalDetector:
    """
    Advanced early signal detection system for trend emergence prediction
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or self._get_default_config()
        
        # Signal storage
        self.signal_history: Dict[SignalType, List[SignalData]] = defaultdict(list)
        self.detected_patterns: Dict[str, SignalPattern] = {}
        
        # Pattern recognition
        self.signal_thresholds = self._initialize_signal_thresholds()
        self.velocity_calculators: Dict[SignalType, deque] = {
            signal_type: deque(maxlen=self.config['velocity_window'])
            for signal_type in SignalType
        }
        
        # Mock data sources for MVP
        self.mock_data_sources = {
            'influencer_data': self._generate_mock_influencer_data(),
            'hashtag_data': self._generate_mock_hashtag_data(),
            'search_data': self._generate_mock_search_data(),
            'engagement_data': self._generate_mock_engagement_data()
        }
        
        # Initialize with historical signals
        self._initialize_signal_history()
        
        logger.info("Early Signal Detection System initialized")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'detection_window_hours': 24,
            'velocity_window': 7,
            'confidence_threshold': 0.6,
            'platforms': ['instagram', 'tiktok', 'youtube', 'twitter'],
            'signal_retention_days': 30,
            'min_data_points_for_pattern': 5,
            'cross_platform_correlation_threshold': 0.4,
            'geographic_expansion_threshold': 3  # minimum regions
        }
    
    def _initialize_signal_thresholds(self) -> Dict[SignalType, Dict[str, float]]:
        """Initialize detection thresholds for each signal type"""
        return {
            SignalType.INFLUENCER_ADOPTION: {
                'weak': 0.3, 'moderate': 0.6, 'strong': 0.8
            },
            SignalType.HASHTAG_ACCELERATION: {
                'weak': 0.25, 'moderate': 0.5, 'strong': 0.75
            },
            SignalType.CROSS_PLATFORM_SPILLOVER: {
                'weak': 0.4, 'moderate': 0.65, 'strong': 0.85
            },
            SignalType.CREATOR_DIVERSITY_SPIKE: {
                'weak': 0.35, 'moderate': 0.55, 'strong': 0.8
            },
            SignalType.ENGAGEMENT_VELOCITY: {
                'weak': 0.3, 'moderate': 0.6, 'strong': 0.9
            },
            SignalType.SEARCH_VOLUME_SURGE: {
                'weak': 0.4, 'moderate': 0.7, 'strong': 0.9
            },
            SignalType.GEOGRAPHIC_EXPANSION: {
                'weak': 0.3, 'moderate': 0.6, 'strong': 0.8
            },
            SignalType.COLLABORATIVE_CONTENT: {
                'weak': 0.25, 'moderate': 0.5, 'strong': 0.75
            },
            SignalType.REMIX_PROLIFERATION: {
                'weak': 0.3, 'moderate': 0.6, 'strong': 0.85
            },
            SignalType.ALGORITHM_BOOST: {
                'weak': 0.45, 'moderate': 0.7, 'strong': 0.9
            }
        }
    
    def _initialize_signal_history(self):
        """Initialize with mock historical signal data"""
        logger.info("Initializing signal history...")
        
        # Generate historical signals for the past 30 days
        end_time = datetime.now()
        start_time = end_time - timedelta(days=30)
        
        platforms = self.config['platforms']
        
        # Generate signals for each type and platform
        for signal_type in SignalType:
            for platform in platforms:
                # Generate 20-50 historical data points per signal type/platform
                num_points = np.random.randint(20, 51)
                
                for _ in range(num_points):
                    # Random timestamp within the range
                    timestamp = start_time + timedelta(
                        seconds=np.random.randint(0, int((end_time - start_time).total_seconds()))
                    )
                    
                    # Generate realistic signal value
                    value = self._generate_realistic_signal_value(signal_type, platform)
                    
                    # Create signal data
                    signal_data = SignalData(
                        signal_type=signal_type,
                        platform=platform,
                        timestamp=timestamp,
                        value=value,
                        metadata=self._generate_signal_metadata(signal_type, platform),
                        source="mock_detector",
                        confidence=np.random.uniform(0.6, 0.95)
                    )
                    
                    self.signal_history[signal_type].append(signal_data)
        
        # Sort all signals by timestamp
        for signal_type in SignalType:
            self.signal_history[signal_type].sort(key=lambda x: x.timestamp)
        
        total_signals = sum(len(signals) for signals in self.signal_history.values())
        logger.info(f"Initialized {total_signals} historical signal data points")
    
    def _generate_realistic_signal_value(self, signal_type: SignalType, platform: str) -> float:
        """Generate realistic signal values based on type and platform"""
        
        # Base values for different signal types
        base_ranges = {
            SignalType.INFLUENCER_ADOPTION: (0.1, 0.9),
            SignalType.HASHTAG_ACCELERATION: (0.2, 0.8),
            SignalType.CROSS_PLATFORM_SPILLOVER: (0.15, 0.85),
            SignalType.CREATOR_DIVERSITY_SPIKE: (0.25, 0.75),
            SignalType.ENGAGEMENT_VELOCITY: (0.3, 0.95),
            SignalType.SEARCH_VOLUME_SURGE: (0.2, 0.9),
            SignalType.GEOGRAPHIC_EXPANSION: (0.2, 0.8),
            SignalType.COLLABORATIVE_CONTENT: (0.15, 0.7),
            SignalType.REMIX_PROLIFERATION: (0.25, 0.85),
            SignalType.ALGORITHM_BOOST: (0.1, 0.9)
        }
        
        # Platform multipliers
        platform_multipliers = {
            'tiktok': 1.2, 'instagram': 1.0, 'youtube': 0.9, 'twitter': 0.8
        }
        
        base_min, base_max = base_ranges.get(signal_type, (0.2, 0.8))
        multiplier = platform_multipliers.get(platform, 1.0)
        
        # Generate value with some randomness
        value = np.random.uniform(base_min, base_max) * multiplier
        
        # Add temporal patterns (some signals stronger at certain times)
        current_hour = datetime.now().hour
        if signal_type in [SignalType.ENGAGEMENT_VELOCITY, SignalType.HASHTAG_ACCELERATION]:
            # Higher during peak hours (afternoon/evening)
            if 14 <= current_hour <= 22:
                value *= 1.2
            else:
                value *= 0.8
        
        return np.clip(value, 0.0, 1.0)
    
    def _generate_signal_metadata(self, signal_type: SignalType, platform: str) -> Dict[str, Any]:
        """Generate metadata for signal data"""
        
        base_metadata = {
            'data_source': f"{platform}_api",
            'collection_method': 'automated',
            'sample_size': np.random.randint(100, 5000),
            'geographic_scope': np.random.choice(['global', 'regional', 'local'])
        }
        
        # Signal-specific metadata
        if signal_type == SignalType.INFLUENCER_ADOPTION:
            base_metadata.update({
                'influencer_tier': np.random.choice(['micro', 'mid', 'macro', 'mega']),
                'follower_range': np.random.choice(['10K-100K', '100K-1M', '1M-10M', '10M+']),
                'adoption_rate': np.random.uniform(0.05, 0.25)
            })
        
        elif signal_type == SignalType.HASHTAG_ACCELERATION:
            base_metadata.update({
                'hashtag_family': np.random.choice(['dance', 'comedy', 'educational', 'lifestyle']),
                'usage_growth_rate': np.random.uniform(0.1, 0.5),
                'unique_creators': np.random.randint(50, 2000)
            })
        
        elif signal_type == SignalType.CROSS_PLATFORM_SPILLOVER:
            base_metadata.update({
                'origin_platform': np.random.choice(['tiktok', 'instagram', 'youtube']),
                'spillover_velocity': np.random.uniform(0.2, 0.8),
                'content_adaptation_rate': np.random.uniform(0.3, 0.9)
            })
        
        return base_metadata
    
    async def detect_signals(self, trend_keywords: List[str] = None) -> List[SignalPattern]:
        """
        Main signal detection method - analyzes all signal types for emerging patterns
        """
        logger.info("Running early signal detection analysis...")
        
        detected_patterns = []
        current_time = datetime.now()
        
        # Analyze each signal type
        for signal_type in SignalType:
            patterns = await self._analyze_signal_type(
                signal_type, trend_keywords or [], current_time
            )
            detected_patterns.extend(patterns)
        
        # Cross-reference patterns for multi-signal confirmation
        validated_patterns = self._validate_cross_signal_patterns(detected_patterns)
        
        # Update detected patterns storage
        for pattern in validated_patterns:
            self.detected_patterns[pattern.pattern_id] = pattern
        
        # Sort by strength and confidence
        validated_patterns.sort(
            key=lambda p: (p.strength * p.confidence, p.velocity), 
            reverse=True
        )
        
        logger.info(f"Detected {len(validated_patterns)} early signal patterns")
        return validated_patterns
    
    async def _analyze_signal_type(
        self, 
        signal_type: SignalType, 
        trend_keywords: List[str],
        current_time: datetime
    ) -> List[SignalPattern]:
        """Analyze a specific signal type for emerging patterns"""
        
        patterns = []
        
        # Get recent signals for this type
        recent_signals = self._get_recent_signals(signal_type, current_time)
        
        if len(recent_signals) < self.config['min_data_points_for_pattern']:
            return patterns
        
        # Group signals by platform
        platform_signals = defaultdict(list)
        for signal in recent_signals:
            platform_signals[signal.platform].append(signal)
        
        # Analyze each platform
        for platform, signals in platform_signals.items():
            pattern = await self._detect_platform_pattern(
                signal_type, platform, signals, trend_keywords
            )
            
            if pattern:
                patterns.append(pattern)
        
        # Look for cross-platform patterns
        if len(platform_signals) >= 2:
            cross_pattern = await self._detect_cross_platform_pattern(
                signal_type, platform_signals, trend_keywords
            )
            if cross_pattern:
                patterns.append(cross_pattern)
        
        return patterns
    
    def _get_recent_signals(self, signal_type: SignalType, current_time: datetime) -> List[SignalData]:
        """Get recent signals within detection window"""
        cutoff_time = current_time - timedelta(hours=self.config['detection_window_hours'])
        
        return [
            signal for signal in self.signal_history[signal_type]
            if signal.timestamp >= cutoff_time
        ]
    
    async def _detect_platform_pattern(
        self,
        signal_type: SignalType,
        platform: str,
        signals: List[SignalData],
        trend_keywords: List[str]
    ) -> Optional[SignalPattern]:
        """Detect pattern for a specific signal type and platform"""
        
        if len(signals) < 3:
            return None
        
        # Sort by timestamp
        signals.sort(key=lambda x: x.timestamp)
        
        # Calculate pattern metrics
        values = [s.value for s in signals]
        timestamps = [s.timestamp for s in signals]
        
        # Calculate strength (recent average vs threshold)
        recent_strength = np.mean(values[-5:]) if len(values) >= 5 else np.mean(values)
        threshold = self.signal_thresholds[signal_type]['weak']
        
        if recent_strength < threshold:
            return None
        
        # Calculate velocity (rate of change)
        velocity = self._calculate_signal_velocity(values, timestamps)
        
        # Calculate consistency (how steady the signal is)
        consistency = 1.0 - (np.std(values) / (np.mean(values) + 1e-6))
        consistency = max(0.0, min(1.0, consistency))
        
        # Predict emergence date based on velocity
        emergence_date = self._predict_emergence_date(values, timestamps, velocity)
        
        # Calculate confidence
        confidence = self._calculate_pattern_confidence(
            signal_type, recent_strength, velocity, consistency, len(signals)
        )
        
        if confidence < self.config['confidence_threshold']:
            return None
        
        # Extract related keywords from metadata
        related_keywords = self._extract_keywords_from_signals(signals, trend_keywords)
        
        # Generate pattern ID
        pattern_id = self._generate_pattern_id(signal_type, platform, timestamps[0])
        
        return SignalPattern(
            pattern_id=pattern_id,
            signal_type=signal_type,
            platforms=[platform],
            detection_time=datetime.now(),
            strength=recent_strength,
            velocity=velocity,
            consistency=consistency,
            supporting_data_points=len(signals),
            predicted_emergence_date=emergence_date,
            confidence=confidence,
            related_keywords=related_keywords,
            geographic_concentration=self._analyze_geographic_concentration(signals)
        )
    
    async def _detect_cross_platform_pattern(
        self,
        signal_type: SignalType,
        platform_signals: Dict[str, List[SignalData]],
        trend_keywords: List[str]
    ) -> Optional[SignalPattern]:
        """Detect cross-platform signal patterns"""
        
        platforms = list(platform_signals.keys())
        
        # Calculate correlation between platforms
        correlations = []
        
        for i, platform1 in enumerate(platforms):
            for platform2 in platforms[i+1:]:
                signals1 = platform_signals[platform1]
                signals2 = platform_signals[platform2]
                
                correlation = self._calculate_platform_correlation(signals1, signals2)
                correlations.append(correlation)
        
        avg_correlation = np.mean(correlations) if correlations else 0.0
        
        if avg_correlation < self.config['cross_platform_correlation_threshold']:
            return None
        
        # Combine signals from all platforms
        all_signals = []
        for signals in platform_signals.values():
            all_signals.extend(signals)
        
        all_signals.sort(key=lambda x: x.timestamp)
        
        # Calculate combined metrics
        values = [s.value for s in all_signals]
        timestamps = [s.timestamp for s in all_signals]
        
        strength = np.mean(values[-10:]) if len(values) >= 10 else np.mean(values)
        velocity = self._calculate_signal_velocity(values, timestamps)
        consistency = avg_correlation  # Use correlation as consistency measure
        
        # Higher confidence for cross-platform patterns
        confidence = self._calculate_pattern_confidence(
            signal_type, strength, velocity, consistency, len(all_signals)
        ) * 1.2  # Boost for cross-platform validation
        confidence = min(1.0, confidence)
        
        if confidence < self.config['confidence_threshold']:
            return None
        
        emergence_date = self._predict_emergence_date(values, timestamps, velocity)
        related_keywords = self._extract_keywords_from_signals(all_signals, trend_keywords)
        
        pattern_id = self._generate_pattern_id(signal_type, "cross_platform", timestamps[0])
        
        return SignalPattern(
            pattern_id=pattern_id,
            signal_type=signal_type,
            platforms=platforms,
            detection_time=datetime.now(),
            strength=strength,
            velocity=velocity,
            consistency=consistency,
            supporting_data_points=len(all_signals),
            predicted_emergence_date=emergence_date,
            confidence=confidence,
            related_keywords=related_keywords,
            geographic_concentration=self._analyze_geographic_concentration(all_signals)
        )
    
    def _calculate_signal_velocity(self, values: List[float], timestamps: List[datetime]) -> float:
        """Calculate velocity (rate of change) of signal"""
        
        if len(values) < 2:
            return 0.0
        
        # Use linear regression to find trend
        time_deltas = [(t - timestamps[0]).total_seconds() / 3600 for t in timestamps]  # Hours
        
        if len(set(time_deltas)) < 2:  # All same timestamp
            return 0.0
        
        # Simple linear regression
        n = len(values)
        sum_x = sum(time_deltas)
        sum_y = sum(values)
        sum_xy = sum(x * y for x, y in zip(time_deltas, values))
        sum_x2 = sum(x * x for x in time_deltas)
        
        denominator = n * sum_x2 - sum_x * sum_x
        if abs(denominator) < 1e-6:
            return 0.0
        
        slope = (n * sum_xy - sum_x * sum_y) / denominator
        
        # Normalize by average value
        avg_value = np.mean(values)
        if avg_value > 0:
            normalized_velocity = slope / avg_value
        else:
            normalized_velocity = slope
        
        return float(normalized_velocity)
    
    def _predict_emergence_date(
        self, 
        values: List[float], 
        timestamps: List[datetime], 
        velocity: float
    ) -> datetime:
        """Predict when trend will fully emerge based on signal trajectory"""
        
        if len(values) == 0:
            return datetime.now() + timedelta(days=7)
        
        current_value = values[-1]
        emergence_threshold = 0.8  # Threshold for full emergence
        
        if velocity > 0 and current_value < emergence_threshold:
            # Calculate days to reach emergence threshold
            days_to_emergence = (emergence_threshold - current_value) / (velocity * 24)  # velocity per hour
            days_to_emergence = max(1, min(30, days_to_emergence))  # Cap between 1-30 days
        elif current_value >= emergence_threshold:
            # Already emerged or very close
            days_to_emergence = np.random.uniform(1, 3)
        else:
            # Low or negative velocity
            days_to_emergence = np.random.uniform(7, 21)
        
        return datetime.now() + timedelta(days=days_to_emergence)
    
    def _calculate_pattern_confidence(
        self,
        signal_type: SignalType,
        strength: float,
        velocity: float,
        consistency: float,
        data_points: int
    ) -> float:
        """Calculate confidence score for detected pattern"""
        
        confidence_components = []
        
        # Strength component (30%)
        strength_thresholds = self.signal_thresholds[signal_type]
        if strength >= strength_thresholds['strong']:
            strength_score = 1.0
        elif strength >= strength_thresholds['moderate']:
            strength_score = 0.7
        else:
            strength_score = 0.4
        confidence_components.append(strength_score * 0.3)
        
        # Velocity component (25%)
        velocity_score = min(1.0, abs(velocity) * 10)  # Scale velocity
        confidence_components.append(velocity_score * 0.25)
        
        # Consistency component (25%)
        confidence_components.append(consistency * 0.25)
        
        # Data quantity component (20%)
        data_score = min(1.0, data_points / 10)  # 10+ data points = full score
        confidence_components.append(data_score * 0.2)
        
        return sum(confidence_components)
    
    def _calculate_platform_correlation(
        self, 
        signals1: List[SignalData], 
        signals2: List[SignalData]
    ) -> float:
        """Calculate correlation between signals from two platforms"""
        
        # Align signals by time windows (hourly buckets)
        def bucket_signals(signals):
            buckets = defaultdict(list)
            for signal in signals:
                hour_bucket = signal.timestamp.replace(minute=0, second=0, microsecond=0)
                buckets[hour_bucket].append(signal.value)
            
            return {bucket: np.mean(values) for bucket, values in buckets.items()}
        
        buckets1 = bucket_signals(signals1)
        buckets2 = bucket_signals(signals2)
        
        # Find common time buckets
        common_buckets = set(buckets1.keys()) & set(buckets2.keys())
        
        if len(common_buckets) < 3:
            return 0.0
        
        # Calculate correlation
        values1 = [buckets1[bucket] for bucket in sorted(common_buckets)]
        values2 = [buckets2[bucket] for bucket in sorted(common_buckets)]
        
        correlation = np.corrcoef(values1, values2)[0, 1]
        
        return correlation if not np.isnan(correlation) else 0.0
    
    def _extract_keywords_from_signals(
        self, 
        signals: List[SignalData], 
        trend_keywords: List[str]
    ) -> List[str]:
        """Extract relevant keywords from signal metadata"""
        
        keywords = set()
        
        # Add provided trend keywords
        keywords.update(trend_keywords)
        
        # Extract from signal metadata
        for signal in signals[-5:]:  # Use recent signals
            metadata = signal.metadata
            
            # Extract keywords from various metadata fields
            if 'hashtag_family' in metadata:
                keywords.add(metadata['hashtag_family'])
            
            if 'content_category' in metadata:
                keywords.add(metadata['content_category'])
            
            if 'geographic_scope' in metadata:
                keywords.add(f"geo_{metadata['geographic_scope']}")
        
        # Add signal type as keyword
        keywords.add(signal.signal_type.value.replace('_', ' '))
        
        return list(keywords)[:10]  # Limit to 10 keywords
    
    def _analyze_geographic_concentration(self, signals: List[SignalData]) -> Dict[str, float]:
        """Analyze geographic concentration of signals"""
        
        geographic_data = defaultdict(int)
        
        for signal in signals:
            geo_scope = signal.metadata.get('geographic_scope', 'unknown')
            geographic_data[geo_scope] += 1
        
        total_signals = len(signals)
        geographic_concentration = {
            geo: count / total_signals 
            for geo, count in geographic_data.items()
        }
        
        return geographic_concentration
    
    def _generate_pattern_id(
        self, 
        signal_type: SignalType, 
        platform: str, 
        timestamp: datetime
    ) -> str:
        """Generate unique pattern ID"""
        
        id_string = f"{signal_type.value}_{platform}_{timestamp.isoformat()}"
        return hashlib.md5(id_string.encode()).hexdigest()[:16]
    
    def _validate_cross_signal_patterns(self, patterns: List[SignalPattern]) -> List[SignalPattern]:
        """Validate patterns by looking for cross-signal confirmation"""
        
        validated = []
        
        for pattern in patterns:
            validation_score = 1.0
            
            # Look for supporting signals from other types
            supporting_signals = 0
            for other_pattern in patterns:
                if (other_pattern.pattern_id != pattern.pattern_id and
                    len(set(pattern.platforms) & set(other_pattern.platforms)) > 0 and
                    abs((pattern.predicted_emergence_date - other_pattern.predicted_emergence_date).days) <= 7):
                    supporting_signals += 1
            
            # Boost confidence for patterns with supporting signals
            if supporting_signals > 0:
                validation_score = 1.0 + (supporting_signals * 0.1)
                pattern.confidence = min(1.0, pattern.confidence * validation_score)
            
            # Only include patterns above confidence threshold
            if pattern.confidence >= self.config['confidence_threshold']:
                validated.append(pattern)
        
        return validated
    
    def _generate_mock_influencer_data(self) -> Dict[str, Any]:
        """Generate mock influencer adoption data"""
        return {
            'adoption_rates': {
                'micro_influencers': np.random.uniform(0.05, 0.3, 100),
                'mid_tier_influencers': np.random.uniform(0.1, 0.4, 50),
                'macro_influencers': np.random.uniform(0.15, 0.5, 20)
            },
            'platforms': {
                'tiktok': {'adoption_velocity': 0.8, 'saturation': 0.3},
                'instagram': {'adoption_velocity': 0.6, 'saturation': 0.5},
                'youtube': {'adoption_velocity': 0.4, 'saturation': 0.7}
            }
        }
    
    def _generate_mock_hashtag_data(self) -> Dict[str, Any]:
        """Generate mock hashtag acceleration data"""
        return {
            'trending_hashtags': [
                '#aiart', '#dancechallenge', '#cookinghacks', '#techreview',
                '#fashionweek', '#workoutmotivation', '#comedyskit', '#musiccover'
            ],
            'acceleration_metrics': {
                hashtag: {
                    'growth_rate': np.random.uniform(0.1, 0.8),
                    'usage_velocity': np.random.uniform(0.2, 0.9),
                    'creator_diversity': np.random.uniform(0.3, 0.7)
                }
                for hashtag in ['#aiart', '#dancechallenge', '#cookinghacks', '#techreview']
            }
        }
    
    def _generate_mock_search_data(self) -> Dict[str, Any]:
        """Generate mock search volume data"""
        return {
            'search_trends': {
                'ai content creation': np.random.uniform(0.4, 0.9),
                'viral dance moves': np.random.uniform(0.3, 0.8),
                'cooking tutorials': np.random.uniform(0.2, 0.7),
                'tech gadget reviews': np.random.uniform(0.3, 0.6)
            },
            'surge_indicators': {
                'sudden_spikes': np.random.randint(5, 20),
                'sustained_growth': np.random.uniform(0.2, 0.6),
                'geographic_expansion': np.random.randint(3, 15)
            }
        }
    
    def _generate_mock_engagement_data(self) -> Dict[str, Any]:
        """Generate mock engagement velocity data"""
        return {
            'engagement_metrics': {
                'likes_velocity': np.random.uniform(0.3, 0.9, 50),
                'comments_velocity': np.random.uniform(0.2, 0.7, 50),
                'shares_velocity': np.random.uniform(0.1, 0.8, 50),
                'saves_velocity': np.random.uniform(0.15, 0.6, 50)
            },
            'platform_performance': {
                'tiktok': {'avg_velocity': 0.8, 'peak_hours': [16, 17, 18, 19, 20]},
                'instagram': {'avg_velocity': 0.6, 'peak_hours': [19, 20, 21, 22]},
                'youtube': {'avg_velocity': 0.5, 'peak_hours': [20, 21, 22]}
            }
        }
    
    async def get_signal_summary(self, hours: int = 24) -> Dict[str, Any]:
        """Get summary of recent signal activity"""
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        summary = {
            'time_window_hours': hours,
            'total_signals_detected': 0,
            'signals_by_type': {},
            'signals_by_platform': {},
            'average_confidence': 0.0,
            'top_patterns': [],
            'emerging_trends_predicted': 0
        }
        
        all_recent_signals = []
        
        # Collect recent signals
        for signal_type, signals in self.signal_history.items():
            recent_signals = [s for s in signals if s.timestamp >= cutoff_time]
            all_recent_signals.extend(recent_signals)
            
            summary['signals_by_type'][signal_type.value] = len(recent_signals)
        
        summary['total_signals_detected'] = len(all_recent_signals)
        
        # Platform breakdown
        platform_counts = defaultdict(int)
        confidences = []
        
        for signal in all_recent_signals:
            platform_counts[signal.platform] += 1
            confidences.append(signal.confidence)
        
        summary['signals_by_platform'] = dict(platform_counts)
        summary['average_confidence'] = np.mean(confidences) if confidences else 0.0
        
        # Recent patterns
        recent_patterns = [
            {
                'pattern_id': pattern.pattern_id,
                'signal_type': pattern.signal_type.value,
                'platforms': pattern.platforms,
                'strength': pattern.strength,
                'confidence': pattern.confidence,
                'predicted_emergence': pattern.predicted_emergence_date.isoformat()
            }
            for pattern in self.detected_patterns.values()
            if pattern.detection_time >= cutoff_time
        ]
        
        # Sort by confidence * strength
        recent_patterns.sort(
            key=lambda p: p['confidence'] * p['strength'], 
            reverse=True
        )
        
        summary['top_patterns'] = recent_patterns[:5]
        summary['emerging_trends_predicted'] = len([
            p for p in recent_patterns 
            if p['confidence'] > 0.7 and p['strength'] > 0.6
        ])
        
        return summary
    
    def get_detector_status(self) -> Dict[str, Any]:
        """Get detector system status"""
        return {
            'detector_version': '1.0',
            'signal_types_monitored': len(SignalType),
            'platforms_monitored': len(self.config['platforms']),
            'total_signals_stored': sum(len(signals) for signals in self.signal_history.values()),
            'patterns_detected': len(self.detected_patterns),
            'confidence_threshold': self.config['confidence_threshold'],
            'detection_window_hours': self.config['detection_window_hours'],
            'last_analysis': datetime.now().isoformat(),
            'mock_data_available': True
        }


# Global detector instance
early_signal_detector = EarlySignalDetector()


# Convenience functions for external integration
async def detect_early_signals(trend_keywords: List[str] = None) -> List[SignalPattern]:
    """Detect early signals for trend emergence"""
    return await early_signal_detector.detect_signals(trend_keywords)


async def get_signal_summary(hours: int = 24) -> Dict[str, Any]:
    """Get summary of recent signal activity"""
    return await early_signal_detector.get_signal_summary(hours)


def get_early_detection_status() -> Dict[str, Any]:
    """Get early detection system status"""
    return early_signal_detector.get_detector_status()