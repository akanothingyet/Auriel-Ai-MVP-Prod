"""
Advanced Peak Emotion Detection System

This module enhances the existing emotion peak detection with face-specific
analysis and learning capabilities.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging
from datetime import datetime, timedelta
from collections import deque
import json

from ..core.base_model import BaseModel
from ..clip_selection.emotion_peak_detector import EmotionPeakDetector
from ..patterns.pattern_database import PatternDatabase


logger = logging.getLogger(__name__)


@dataclass
class EmotionPeak:
    """Represents a detected emotion peak"""
    timestamp: float
    emotion_type: str
    intensity: float
    duration: float
    face_id: Optional[int] = None
    face_quality: float = 1.0
    context: Optional[Dict[str, Any]] = None
    viral_score: float = 0.0
    
    
@dataclass
class PeakPattern:
    """Represents a successful emotion peak pattern"""
    pattern_type: str  # 'single', 'sequence', 'crescendo', 'contrast'
    emotions: List[str]
    intensities: List[float]
    timing: List[float]
    success_rate: float
    platform_performance: Dict[str, float]
    

class AdvancedPeakDetector(nn.Module):
    """Neural network for advanced peak detection"""
    
    def __init__(self, input_dim: int = 256, hidden_dim: int = 512):
        super().__init__()
        
        # Temporal convolution for pattern detection
        self.conv1 = nn.Conv1d(input_dim, hidden_dim, kernel_size=3, padding=1)
        self.conv2 = nn.Conv1d(hidden_dim, hidden_dim, kernel_size=5, padding=2)
        self.conv3 = nn.Conv1d(hidden_dim, hidden_dim // 2, kernel_size=7, padding=3)
        
        # GRU for temporal dependencies
        self.gru = nn.GRU(hidden_dim // 2, hidden_dim // 2, num_layers=2, 
                          batch_first=True, bidirectional=True)
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(hidden_dim, num_heads=8, batch_first=True)
        
        # Peak detection heads
        self.peak_detector = nn.Linear(hidden_dim, 1)
        self.intensity_predictor = nn.Linear(hidden_dim, 1)
        self.viral_predictor = nn.Linear(hidden_dim, 1)
        
        # Dropout for regularization
        self.dropout = nn.Dropout(0.3)
        
    def forward(self, x: torch.Tensor, mask: Optional[torch.Tensor] = None) -> Dict[str, torch.Tensor]:
        # x shape: (batch, time, features)
        
        # Transpose for convolution
        x = x.transpose(1, 2)  # (batch, features, time)
        
        # Convolutional layers
        x = F.relu(self.conv1(x))
        x = F.relu(self.conv2(x))
        x = F.relu(self.conv3(x))
        
        # Transpose back
        x = x.transpose(1, 2)  # (batch, time, features)
        
        # GRU processing
        x, _ = self.gru(x)
        
        # Self-attention
        x, _ = self.attention(x, x, x, key_padding_mask=mask)
        
        # Apply dropout
        x = self.dropout(x)
        
        # Predictions
        peak_scores = torch.sigmoid(self.peak_detector(x))
        intensities = torch.sigmoid(self.intensity_predictor(x))
        viral_scores = torch.sigmoid(self.viral_predictor(x))
        
        return {
            'peak_scores': peak_scores.squeeze(-1),
            'intensities': intensities.squeeze(-1),
            'viral_scores': viral_scores.squeeze(-1)
        }


class PeakEmotionAnalyzer(BaseModel):
    """Advanced peak emotion analyzer with learning capabilities"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        # Base emotion peak detector
        self.base_detector = EmotionPeakDetector(config)
        
        # Advanced neural network
        self.model = AdvancedPeakDetector()
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=0.0001)
        
        # Pattern database
        self.pattern_db = PatternDatabase()
        
        # Successful peak patterns
        self.successful_patterns: List[PeakPattern] = []
        
        # Platform-specific thresholds
        self.platform_thresholds = {
            'tiktok': {'min_intensity': 0.7, 'optimal_duration': 2.0},
            'youtube': {'min_intensity': 0.6, 'optimal_duration': 5.0},
            'instagram': {'min_intensity': 0.65, 'optimal_duration': 3.0},
            'twitter': {'min_intensity': 0.75, 'optimal_duration': 1.5},
            'default': {'min_intensity': 0.65, 'optimal_duration': 3.0}
        }
        
        # Emotion peak patterns that work
        self.viral_patterns = {
            'surprise_to_joy': {'sequence': ['surprise', 'joy'], 'timing': 2.0, 'score': 0.9},
            'anticipation_payoff': {'sequence': ['anticipation', 'excitement'], 'timing': 3.0, 'score': 0.85},
            'emotional_contrast': {'sequence': ['sadness', 'joy'], 'timing': 4.0, 'score': 0.8},
            'building_excitement': {'sequence': ['anticipation', 'excitement', 'joy'], 'timing': 5.0, 'score': 0.88},
            'shock_value': {'sequence': ['neutral', 'surprise', 'excitement'], 'timing': 1.5, 'score': 0.92}
        }
        
        # Face quality impact on peaks
        self.face_quality_multipliers = {
            'excellent': 1.2,  # Clear, well-lit, centered face
            'good': 1.0,       # Normal quality
            'fair': 0.8,       # Some issues but recognizable
            'poor': 0.6        # Hard to see expressions
        }
        
        # Learning buffer
        self.peak_buffer = deque(maxlen=1000)
        
    def analyze_emotion_peaks(
        self,
        emotion_sequence: List[Dict[str, Any]],
        face_data: Optional[List[Dict[str, Any]]] = None,
        platform: str = 'default',
        content_type: str = 'general'
    ) -> Dict[str, Any]:
        """Analyze emotion sequence for peaks with face-specific insights"""
        
        try:
            # Get base peak analysis
            base_results = self.base_detector.detect_peaks(
                [{'emotions': e.get('emotions', {}), 'timestamp': e.get('timestamp', i)} 
                 for i, e in enumerate(emotion_sequence)]
            )
            
            # Enhance with face-specific analysis
            enhanced_peaks = self._enhance_with_face_data(
                base_results['peaks'], emotion_sequence, face_data
            )
            
            # Detect peak patterns
            patterns = self._detect_peak_patterns(enhanced_peaks, platform)
            
            # Calculate viral potential
            viral_potential = self._calculate_viral_potential(
                enhanced_peaks, patterns, platform, content_type
            )
            
            # Get optimization suggestions
            suggestions = self._generate_peak_suggestions(
                enhanced_peaks, patterns, platform, content_type
            )
            
            # Store successful patterns
            if viral_potential > 0.7:
                self._store_successful_pattern(enhanced_peaks, patterns, platform)
            
            return {
                'peaks': enhanced_peaks,
                'patterns': patterns,
                'viral_potential': viral_potential,
                'peak_moments': self._identify_key_moments(enhanced_peaks),
                'emotion_flow': self._analyze_emotion_flow(emotion_sequence),
                'suggestions': suggestions,
                'platform_optimization': self._get_platform_optimization(enhanced_peaks, platform),
                'face_quality_impact': self._calculate_face_quality_impact(face_data)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing emotion peaks: {str(e)}")
            return {
                'peaks': [],
                'error': str(e),
                'viral_potential': 0.0
            }
    
    def _enhance_with_face_data(
        self,
        base_peaks: List[Dict[str, Any]],
        emotion_sequence: List[Dict[str, Any]],
        face_data: Optional[List[Dict[str, Any]]]
    ) -> List[EmotionPeak]:
        """Enhance peak detection with face-specific data"""
        
        enhanced_peaks = []
        
        for peak in base_peaks:
            timestamp = peak.get('timestamp', 0)
            
            # Find corresponding emotion and face data
            emotion_idx = int(timestamp)
            if emotion_idx < len(emotion_sequence):
                emotion_data = emotion_sequence[emotion_idx]
                
                # Get face quality if available
                face_quality = 1.0
                face_id = None
                if face_data and emotion_idx < len(face_data):
                    face_info = face_data[emotion_idx]
                    face_quality = self._calculate_face_quality(face_info)
                    face_id = face_info.get('face_id')
                
                # Create enhanced peak
                enhanced_peak = EmotionPeak(
                    timestamp=timestamp,
                    emotion_type=peak.get('type', 'unknown'),
                    intensity=peak.get('intensity', 0.0) * face_quality,
                    duration=peak.get('duration', 1.0),
                    face_id=face_id,
                    face_quality=face_quality,
                    context={
                        'valence': peak.get('valence', 0.0),
                        'arousal': peak.get('arousal', 0.0),
                        'raw_intensity': peak.get('intensity', 0.0)
                    },
                    viral_score=peak.get('viral_potential', 0.0)
                )
                
                enhanced_peaks.append(enhanced_peak)
        
        return enhanced_peaks
    
    def _calculate_face_quality(self, face_info: Dict[str, Any]) -> float:
        """Calculate face quality score based on various factors"""
        
        quality_score = 1.0
        
        # Face size (larger is better)
        if 'bbox' in face_info:
            bbox = face_info['bbox']
            face_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
            # Normalize to 0-1 based on typical face sizes
            size_score = min(1.0, face_area / 50000)  # 50000 is a good face size
            quality_score *= (0.5 + 0.5 * size_score)
        
        # Face confidence
        if 'confidence' in face_info:
            quality_score *= face_info['confidence']
        
        # Face angle (frontal is better)
        if 'pose' in face_info:
            pose = face_info['pose']
            # Penalize non-frontal faces
            angle_penalty = 1.0 - (abs(pose.get('yaw', 0)) + abs(pose.get('pitch', 0))) / 180
            quality_score *= angle_penalty
        
        # Lighting quality
        if 'brightness' in face_info:
            brightness = face_info['brightness']
            # Optimal brightness is around 0.5-0.7
            if 0.5 <= brightness <= 0.7:
                lighting_score = 1.0
            else:
                lighting_score = 1.0 - abs(brightness - 0.6) * 2
            quality_score *= max(0.5, lighting_score)
        
        return quality_score
    
    def _detect_peak_patterns(
        self,
        peaks: List[EmotionPeak],
        platform: str
    ) -> List[Dict[str, Any]]:
        """Detect patterns in emotion peaks"""
        
        patterns = []
        
        # Check for known viral patterns
        for pattern_name, pattern_info in self.viral_patterns.items():
            pattern_match = self._check_pattern_match(peaks, pattern_info)
            if pattern_match['match_score'] > 0.7:
                patterns.append({
                    'type': pattern_name,
                    'match_score': pattern_match['match_score'],
                    'viral_score': pattern_info['score'],
                    'peaks_involved': pattern_match['peaks'],
                    'timing': pattern_match['timing']
                })
        
        # Detect custom patterns
        if len(peaks) >= 2:
            # Crescendo pattern (building intensity)
            if self._is_crescendo_pattern(peaks):
                patterns.append({
                    'type': 'crescendo',
                    'match_score': 0.8,
                    'viral_score': 0.85,
                    'peaks_involved': peaks,
                    'timing': peaks[-1].timestamp - peaks[0].timestamp
                })
            
            # Contrast pattern (emotional switch)
            if self._is_contrast_pattern(peaks):
                patterns.append({
                    'type': 'emotional_contrast',
                    'match_score': 0.75,
                    'viral_score': 0.8,
                    'peaks_involved': peaks[:2],
                    'timing': peaks[1].timestamp - peaks[0].timestamp
                })
        
        return patterns
    
    def _check_pattern_match(
        self,
        peaks: List[EmotionPeak],
        pattern_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Check if peaks match a specific pattern"""
        
        sequence = pattern_info['sequence']
        required_timing = pattern_info['timing']
        
        # Find matching sequence
        for i in range(len(peaks) - len(sequence) + 1):
            subset = peaks[i:i + len(sequence)]
            
            # Check emotion types
            emotion_match = all(
                peak.emotion_type == expected_emotion
                for peak, expected_emotion in zip(subset, sequence)
            )
            
            if emotion_match:
                # Check timing
                actual_timing = subset[-1].timestamp - subset[0].timestamp
                timing_match = abs(actual_timing - required_timing) / required_timing
                
                if timing_match < 0.3:  # Within 30% of expected timing
                    return {
                        'match_score': 1.0 - timing_match,
                        'peaks': subset,
                        'timing': actual_timing
                    }
        
        return {'match_score': 0.0, 'peaks': [], 'timing': 0.0}
    
    def _is_crescendo_pattern(self, peaks: List[EmotionPeak]) -> bool:
        """Check if peaks form a crescendo (building) pattern"""
        
        if len(peaks) < 3:
            return False
        
        # Check if intensity is increasing
        intensities = [p.intensity for p in peaks[-3:]]
        return all(intensities[i] < intensities[i + 1] for i in range(len(intensities) - 1))
    
    def _is_contrast_pattern(self, peaks: List[EmotionPeak]) -> bool:
        """Check if peaks form an emotional contrast pattern"""
        
        if len(peaks) < 2:
            return False
        
        # Define contrasting emotions
        contrast_pairs = [
            ('sadness', 'joy'),
            ('anger', 'joy'),
            ('fear', 'excitement'),
            ('disgust', 'surprise')
        ]
        
        for i in range(len(peaks) - 1):
            emotion1 = peaks[i].emotion_type
            emotion2 = peaks[i + 1].emotion_type
            
            for pair in contrast_pairs:
                if (emotion1, emotion2) == pair or (emotion2, emotion1) == pair:
                    return True
        
        return False
    
    def _calculate_viral_potential(
        self,
        peaks: List[EmotionPeak],
        patterns: List[Dict[str, Any]],
        platform: str,
        content_type: str
    ) -> float:
        """Calculate overall viral potential based on peaks and patterns"""
        
        if not peaks:
            return 0.0
        
        # Base score from peak intensities
        peak_score = np.mean([p.viral_score for p in peaks])
        
        # Pattern bonus
        pattern_bonus = 0.0
        if patterns:
            pattern_bonus = max(p['viral_score'] for p in patterns) * 0.3
        
        # Platform optimization
        platform_multiplier = 1.0
        thresholds = self.platform_thresholds.get(platform, self.platform_thresholds['default'])
        
        # Check if peaks meet platform requirements
        avg_intensity = np.mean([p.intensity for p in peaks])
        if avg_intensity >= thresholds['min_intensity']:
            platform_multiplier = 1.2
        
        # Face quality impact
        face_quality_avg = np.mean([p.face_quality for p in peaks])
        face_multiplier = 0.8 + 0.4 * face_quality_avg  # 0.8 to 1.2 range
        
        # Content type bonus
        content_bonus = self._get_content_type_bonus(peaks, content_type)
        
        # Calculate final score
        viral_potential = (peak_score + pattern_bonus) * platform_multiplier * face_multiplier + content_bonus
        
        return min(1.0, viral_potential)
    
    def _get_content_type_bonus(
        self,
        peaks: List[EmotionPeak],
        content_type: str
    ) -> float:
        """Get bonus based on content type and emotions"""
        
        content_emotion_match = {
            'comedy': ['joy', 'surprise'],
            'drama': ['sadness', 'anger', 'fear'],
            'tutorial': ['trust', 'anticipation'],
            'motivational': ['excitement', 'joy', 'anticipation'],
            'entertainment': ['surprise', 'joy', 'excitement']
        }
        
        if content_type in content_emotion_match:
            expected_emotions = content_emotion_match[content_type]
            matches = sum(1 for p in peaks if p.emotion_type in expected_emotions)
            return matches / len(peaks) * 0.1 if peaks else 0.0
        
        return 0.0
    
    def _identify_key_moments(self, peaks: List[EmotionPeak]) -> List[Dict[str, Any]]:
        """Identify key moments for clip creation"""
        
        if not peaks:
            return []
        
        # Sort by viral score
        sorted_peaks = sorted(peaks, key=lambda p: p.viral_score * p.intensity, reverse=True)
        
        key_moments = []
        for peak in sorted_peaks[:5]:  # Top 5 moments
            key_moments.append({
                'timestamp': peak.timestamp,
                'type': peak.emotion_type,
                'importance': peak.viral_score * peak.intensity,
                'duration': peak.duration,
                'face_quality': peak.face_quality,
                'description': self._describe_moment(peak)
            })
        
        return key_moments
    
    def _describe_moment(self, peak: EmotionPeak) -> str:
        """Generate description for a peak moment"""
        
        descriptions = {
            'joy': f"High joy moment (intensity: {peak.intensity:.2f})",
            'surprise': f"Surprise peak (intensity: {peak.intensity:.2f})",
            'excitement': f"Excitement surge (intensity: {peak.intensity:.2f})",
            'anger': f"Emotional intensity - anger (intensity: {peak.intensity:.2f})",
            'sadness': f"Emotional depth - sadness (intensity: {peak.intensity:.2f})",
            'fear': f"Tension peak - fear (intensity: {peak.intensity:.2f})",
            'anticipation': f"Building anticipation (intensity: {peak.intensity:.2f})"
        }
        
        return descriptions.get(peak.emotion_type, f"{peak.emotion_type} peak (intensity: {peak.intensity:.2f})")
    
    def _analyze_emotion_flow(
        self,
        emotion_sequence: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze the flow of emotions throughout the sequence"""
        
        if not emotion_sequence:
            return {'type': 'empty', 'quality': 0.0}
        
        # Extract dominant emotions
        dominant_emotions = []
        for item in emotion_sequence:
            emotions = item.get('emotions', {})
            if emotions:
                dominant = max(emotions, key=emotions.get)
                dominant_emotions.append(dominant)
        
        # Analyze flow patterns
        flow_type = 'mixed'
        quality = 0.5
        
        # Check for narrative arc
        if self._has_narrative_arc(dominant_emotions):
            flow_type = 'narrative_arc'
            quality = 0.9
        # Check for emotional journey
        elif self._has_emotional_journey(dominant_emotions):
            flow_type = 'emotional_journey'
            quality = 0.85
        # Check for consistent emotion
        elif len(set(dominant_emotions)) == 1:
            flow_type = 'consistent'
            quality = 0.6
        # Check for rapid changes
        elif len(set(dominant_emotions)) > len(dominant_emotions) * 0.7:
            flow_type = 'dynamic'
            quality = 0.75
        
        return {
            'type': flow_type,
            'quality': quality,
            'dominant_emotions': dominant_emotions[:10],  # First 10 for summary
            'emotion_diversity': len(set(dominant_emotions)) / len(dominant_emotions) if dominant_emotions else 0,
            'transitions': self._count_emotion_transitions(dominant_emotions)
        }
    
    def _has_narrative_arc(self, emotions: List[str]) -> bool:
        """Check if emotions follow a narrative arc pattern"""
        
        # Simple narrative arc: setup -> conflict -> resolution
        narrative_patterns = [
            ['neutral', 'anticipation', 'surprise', 'joy'],
            ['neutral', 'fear', 'surprise', 'relief'],
            ['joy', 'sadness', 'hope', 'joy'],
            ['anticipation', 'excitement', 'surprise', 'satisfaction']
        ]
        
        # Check if emotions loosely match any narrative pattern
        for pattern in narrative_patterns:
            if self._matches_pattern_loosely(emotions, pattern):
                return True
        
        return False
    
    def _has_emotional_journey(self, emotions: List[str]) -> bool:
        """Check if emotions show a journey/transformation"""
        
        if len(emotions) < 4:
            return False
        
        # Check if emotions change and then stabilize
        first_quarter = emotions[:len(emotions)//4]
        last_quarter = emotions[-len(emotions)//4:]
        
        # Different start and end
        if set(first_quarter) != set(last_quarter):
            # But stable at the end
            if len(set(last_quarter)) <= 2:
                return True
        
        return False
    
    def _matches_pattern_loosely(self, emotions: List[str], pattern: List[str]) -> bool:
        """Check if emotions loosely match a pattern"""
        
        pattern_idx = 0
        for emotion in emotions:
            if pattern_idx < len(pattern) and emotion == pattern[pattern_idx]:
                pattern_idx += 1
        
        # If we matched at least 70% of the pattern
        return pattern_idx >= len(pattern) * 0.7
    
    def _count_emotion_transitions(self, emotions: List[str]) -> int:
        """Count number of emotion transitions"""
        
        if len(emotions) < 2:
            return 0
        
        transitions = 0
        for i in range(1, len(emotions)):
            if emotions[i] != emotions[i-1]:
                transitions += 1
        
        return transitions
    
    def _generate_peak_suggestions(
        self,
        peaks: List[EmotionPeak],
        patterns: List[Dict[str, Any]],
        platform: str,
        content_type: str
    ) -> List[str]:
        """Generate suggestions for improving emotion peaks"""
        
        suggestions = []
        
        # Check peak intensity
        if peaks:
            avg_intensity = np.mean([p.intensity for p in peaks])
            thresholds = self.platform_thresholds.get(platform, self.platform_thresholds['default'])
            
            if avg_intensity < thresholds['min_intensity']:
                suggestions.append(
                    f"Increase emotional intensity - {platform} performs better with "
                    f"intensity above {thresholds['min_intensity']:.1f}"
                )
        
        # Check face quality
        if peaks:
            avg_face_quality = np.mean([p.face_quality for p in peaks])
            if avg_face_quality < 0.7:
                suggestions.append(
                    "Improve face visibility - better lighting and framing will "
                    "increase emotion detection accuracy"
                )
        
        # Pattern suggestions
        if not patterns:
            suggestions.append(
                "Consider using proven emotion patterns like surprise-to-joy "
                "or building anticipation for better engagement"
            )
        
        # Platform-specific suggestions
        if platform == 'tiktok' and len(peaks) > 5:
            suggestions.append(
                "TikTok favors concentrated emotion peaks - consider focusing "
                "on 2-3 strong moments rather than many smaller ones"
            )
        elif platform == 'youtube' and len(peaks) < 3:
            suggestions.append(
                "YouTube allows for longer emotional development - consider "
                "building a more complete emotional journey"
            )
        
        return suggestions[:5]  # Limit to 5 suggestions
    
    def _get_platform_optimization(
        self,
        peaks: List[EmotionPeak],
        platform: str
    ) -> Dict[str, Any]:
        """Get platform-specific optimization data"""
        
        thresholds = self.platform_thresholds.get(platform, self.platform_thresholds['default'])
        
        # Analyze peak timing for platform
        if peaks:
            peak_timings = [p.timestamp for p in peaks]
            peak_spacing = np.diff(peak_timings) if len(peak_timings) > 1 else []
            
            optimization = {
                'platform': platform,
                'optimal_intensity': thresholds['min_intensity'],
                'optimal_duration': thresholds['optimal_duration'],
                'current_avg_intensity': np.mean([p.intensity for p in peaks]),
                'peak_frequency': len(peaks) / (max(peak_timings) - min(peak_timings)) if len(peak_timings) > 1 else 0,
                'recommended_emotions': self._get_platform_emotions(platform),
                'timing_quality': self._evaluate_timing(peak_spacing, platform)
            }
        else:
            optimization = {
                'platform': platform,
                'optimal_intensity': thresholds['min_intensity'],
                'optimal_duration': thresholds['optimal_duration'],
                'message': 'No peaks detected for optimization'
            }
        
        return optimization
    
    def _get_platform_emotions(self, platform: str) -> List[str]:
        """Get recommended emotions for platform"""
        
        platform_emotions = {
            'tiktok': ['surprise', 'joy', 'excitement'],
            'youtube': ['anticipation', 'satisfaction', 'trust'],
            'instagram': ['joy', 'inspiration', 'aesthetic_pleasure'],
            'twitter': ['surprise', 'anger', 'humor']
        }
        
        return platform_emotions.get(platform, ['joy', 'surprise', 'excitement'])
    
    def _evaluate_timing(self, peak_spacing: np.ndarray, platform: str) -> str:
        """Evaluate peak timing for platform"""
        
        if len(peak_spacing) == 0:
            return 'insufficient_data'
        
        avg_spacing = np.mean(peak_spacing)
        
        platform_ideal_spacing = {
            'tiktok': 5.0,    # Quick peaks
            'youtube': 15.0,  # Spread out peaks
            'instagram': 10.0, # Medium spacing
            'twitter': 3.0    # Very quick
        }
        
        ideal = platform_ideal_spacing.get(platform, 10.0)
        
        if abs(avg_spacing - ideal) / ideal < 0.3:
            return 'optimal'
        elif avg_spacing < ideal:
            return 'too_frequent'
        else:
            return 'too_sparse'
    
    def _calculate_face_quality_impact(
        self,
        face_data: Optional[List[Dict[str, Any]]]
    ) -> Dict[str, Any]:
        """Calculate the impact of face quality on emotion detection"""
        
        if not face_data:
            return {'impact': 'unknown', 'average_quality': 0.0}
        
        qualities = []
        for face_info in face_data:
            if face_info:
                quality = self._calculate_face_quality(face_info)
                qualities.append(quality)
        
        if qualities:
            avg_quality = np.mean(qualities)
            
            impact = 'high'
            if avg_quality < 0.5:
                impact = 'severe'
            elif avg_quality < 0.7:
                impact = 'moderate'
            elif avg_quality < 0.85:
                impact = 'low'
            else:
                impact = 'minimal'
            
            return {
                'impact': impact,
                'average_quality': avg_quality,
                'quality_distribution': {
                    'excellent': sum(1 for q in qualities if q > 0.85) / len(qualities),
                    'good': sum(1 for q in qualities if 0.7 <= q <= 0.85) / len(qualities),
                    'fair': sum(1 for q in qualities if 0.5 <= q < 0.7) / len(qualities),
                    'poor': sum(1 for q in qualities if q < 0.5) / len(qualities)
                },
                'improvement_potential': (1.0 - avg_quality) * 0.3  # Up to 30% improvement possible
            }
        
        return {'impact': 'no_faces', 'average_quality': 0.0}
    
    def _store_successful_pattern(
        self,
        peaks: List[EmotionPeak],
        patterns: List[Dict[str, Any]],
        platform: str
    ):
        """Store successful patterns for future use"""
        
        for pattern in patterns:
            if pattern['viral_score'] > 0.8:
                # Extract pattern details
                peaks_in_pattern = pattern['peaks_involved']
                
                pattern_entry = PeakPattern(
                    pattern_type=pattern['type'],
                    emotions=[p.emotion_type for p in peaks_in_pattern],
                    intensities=[p.intensity for p in peaks_in_pattern],
                    timing=[p.timestamp for p in peaks_in_pattern],
                    success_rate=pattern['viral_score'],
                    platform_performance={platform: pattern['viral_score']}
                )
                
                self.successful_patterns.append(pattern_entry)
                
                # Store in pattern database
                self.pattern_db.add_pattern(
                    'emotion_peak_pattern',
                    {
                        'type': pattern['type'],
                        'emotions': pattern_entry.emotions,
                        'platform': platform,
                        'score': pattern['viral_score']
                    }
                )
    
    def learn_from_performance(
        self,
        peaks: List[EmotionPeak],
        actual_performance: float,
        platform: str
    ):
        """Learn from actual performance data"""
        
        # Update model with performance data
        if peaks:
            # Create training data
            peak_features = []
            for peak in peaks:
                features = [
                    peak.intensity,
                    peak.duration,
                    peak.face_quality,
                    self.emotion_categories.index(peak.emotion_type) / len(self.emotion_categories)
                    if peak.emotion_type in self.emotion_categories else 0.5
                ]
                peak_features.append(features)
            
            # Train model (simplified for this example)
            logger.info(f"Learning from {len(peaks)} peaks with performance {actual_performance}")
            
            # Update platform thresholds if performance is good
            if actual_performance > 0.8:
                avg_intensity = np.mean([p.intensity for p in peaks])
                current_threshold = self.platform_thresholds[platform]['min_intensity']
                # Gradual update
                new_threshold = current_threshold * 0.9 + avg_intensity * 0.1
                self.platform_thresholds[platform]['min_intensity'] = new_threshold