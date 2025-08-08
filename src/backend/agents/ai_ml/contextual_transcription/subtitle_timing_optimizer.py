"""
Subtitle Timing Optimizer

Learns and optimizes subtitle display timing for maximum readability
and engagement across different platforms and content types.
"""

import numpy as np
import torch
import torch.nn as nn
from typing import List, Dict, Any, Tuple, Optional
import logging
from dataclasses import dataclass

from ..core.base_model import BaseModel
from ..core.interfaces import ModelInterface

logger = logging.getLogger(__name__)


@dataclass
class SubtitleTiming:
    """Represents optimal subtitle timing parameters"""
    words_per_subtitle: int
    min_display_time: float  # seconds
    max_display_time: float  # seconds
    words_per_minute: int
    fade_in_time: float  # seconds
    fade_out_time: float  # seconds
    overlap_time: float  # seconds between subtitles


class TimingOptimizationModel(nn.Module):
    """Neural network for subtitle timing optimization"""
    
    def __init__(self, input_features: int = 20):
        super().__init__()
        self.fc1 = nn.Linear(input_features, 64)
        self.fc2 = nn.Linear(64, 32)
        self.fc3 = nn.Linear(32, 16)
        
        # Output heads for different timing parameters
        self.display_time_predictor = nn.Linear(16, 1)
        self.reading_speed_predictor = nn.Linear(16, 1)
        self.overlap_predictor = nn.Linear(16, 1)
        
        self.relu = nn.ReLU()
        self.dropout = nn.Dropout(0.2)
        
    def forward(self, x):
        x = self.dropout(self.relu(self.fc1(x)))
        x = self.dropout(self.relu(self.fc2(x)))
        features = self.relu(self.fc3(x))
        
        display_time = self.display_time_predictor(features)
        reading_speed = self.reading_speed_predictor(features)
        overlap = self.overlap_predictor(features)
        
        return display_time, reading_speed, overlap


class SubtitleTimingOptimizer(BaseModel):
    """
    Optimizes subtitle timing for maximum readability and engagement
    """
    
    def __init__(self, model_config: Optional[Dict[str, Any]] = None):
        super().__init__(model_config)
        self.model = TimingOptimizationModel()
        self.platform_timings = self._initialize_platform_timings()
        self.content_type_preferences = self._initialize_content_preferences()
        
    def _initialize_platform_timings(self) -> Dict[str, SubtitleTiming]:
        """Initialize platform-specific timing preferences"""
        return {
            'tiktok': SubtitleTiming(
                words_per_subtitle=8,
                min_display_time=0.8,
                max_display_time=2.5,
                words_per_minute=180,
                fade_in_time=0.1,
                fade_out_time=0.1,
                overlap_time=0.1
            ),
            'youtube': SubtitleTiming(
                words_per_subtitle=12,
                min_display_time=1.5,
                max_display_time=4.0,
                words_per_minute=150,
                fade_in_time=0.2,
                fade_out_time=0.2,
                overlap_time=0.0
            ),
            'instagram': SubtitleTiming(
                words_per_subtitle=10,
                min_display_time=1.0,
                max_display_time=3.0,
                words_per_minute=160,
                fade_in_time=0.15,
                fade_out_time=0.15,
                overlap_time=0.05
            )
        }
        
    def _initialize_content_preferences(self) -> Dict[str, Dict[str, float]]:
        """Initialize content type timing preferences"""
        return {
            'educational': {
                'speed_multiplier': 0.85,  # Slower for comprehension
                'display_extension': 1.2,  # Longer display times
                'words_per_subtitle': 15
            },
            'entertainment': {
                'speed_multiplier': 1.1,  # Faster pacing
                'display_extension': 0.9,
                'words_per_subtitle': 8
            },
            'music': {
                'speed_multiplier': 1.0,
                'display_extension': 1.0,
                'words_per_subtitle': 6  # Sync with beats
            }
        }
        
    def optimize_timing(self, transcript_segments: List[Dict[str, Any]], 
                       platform: str = 'general',
                       content_type: str = 'general',
                       audio_analysis: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Optimize subtitle timing for transcript segments
        
        Args:
            transcript_segments: List of transcript segments with text and timestamps
            platform: Target platform
            content_type: Type of content
            audio_analysis: Optional audio features (pace, energy, etc.)
            
        Returns:
            Optimized timing information
        """
        logger.info(f"Optimizing subtitle timing for {platform} - {content_type}")
        
        # Get base timing profile
        base_timing = self._get_base_timing(platform)
        
        # Analyze transcript characteristics
        transcript_features = self._analyze_transcript_features(transcript_segments)
        
        # Generate optimized timings
        optimized_segments = self._generate_optimized_timings(
            transcript_segments, base_timing, transcript_features, content_type
        )
        
        # Apply audio synchronization if available
        if audio_analysis:
            optimized_segments = self._sync_with_audio(optimized_segments, audio_analysis)
            
        # Calculate reading difficulty and adjust
        reading_metrics = self._calculate_reading_metrics(optimized_segments)
        
        return {
            'optimized_segments': optimized_segments,
            'timing_profile': self._create_timing_profile(base_timing, content_type),
            'reading_metrics': reading_metrics,
            'platform_adjustments': self._get_platform_adjustments(platform),
            'recommendations': self._generate_timing_recommendations(
                reading_metrics, platform
            )
        }
        
    def _get_base_timing(self, platform: str) -> SubtitleTiming:
        """Get base timing for platform"""
        return self.platform_timings.get(
            platform, 
            self.platform_timings['youtube']  # Default
        )
        
    def _analyze_transcript_features(self, segments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze transcript features affecting timing"""
        features = {
            'avg_word_length': 0,
            'complexity_score': 0,
            'pace_variation': 0,
            'total_words': 0,
            'segment_count': len(segments)
        }
        
        all_words = []
        segment_lengths = []
        
        for segment in segments:
            words = segment['text'].split()
            all_words.extend(words)
            segment_lengths.append(len(words))
            
        features['total_words'] = len(all_words)
        features['avg_word_length'] = np.mean([len(w) for w in all_words])
        features['complexity_score'] = self._calculate_complexity(all_words)
        features['pace_variation'] = np.std(segment_lengths) if segment_lengths else 0
        
        return features
        
    def _calculate_complexity(self, words: List[str]) -> float:
        """Calculate text complexity score"""
        # Simple complexity based on word length and variety
        avg_length = np.mean([len(w) for w in words])
        unique_ratio = len(set(words)) / len(words)
        
        # Complex words (>7 characters)
        complex_words = sum(1 for w in words if len(w) > 7)
        complex_ratio = complex_words / len(words)
        
        complexity = (avg_length / 10) * 0.3 + unique_ratio * 0.3 + complex_ratio * 0.4
        return min(1.0, complexity)
        
    def _generate_optimized_timings(self, segments: List[Dict[str, Any]],
                                   base_timing: SubtitleTiming,
                                   features: Dict[str, Any],
                                   content_type: str) -> List[Dict[str, Any]]:
        """Generate optimized subtitle timings"""
        optimized = []
        
        # Get content type adjustments
        content_prefs = self.content_type_preferences.get(content_type, {})
        speed_multiplier = content_prefs.get('speed_multiplier', 1.0)
        display_extension = content_prefs.get('display_extension', 1.0)
        
        # Adjust for complexity
        complexity_adjustment = 1 + (features['complexity_score'] * 0.3)
        
        for segment in segments:
            words = segment['text'].split()
            word_count = len(words)
            
            # Calculate optimal display time
            base_time = word_count / (base_timing.words_per_minute / 60)
            adjusted_time = base_time * speed_multiplier * complexity_adjustment * display_extension
            
            # Apply min/max constraints
            display_time = max(
                base_timing.min_display_time,
                min(base_timing.max_display_time, adjusted_time)
            )
            
            # Create optimized segment
            optimized_segment = {
                'text': segment['text'],
                'start_time': segment.get('start_time', 0),
                'end_time': segment.get('start_time', 0) + display_time,
                'display_time': display_time,
                'word_count': word_count,
                'reading_speed': word_count / display_time * 60,  # WPM
                'fade_in': base_timing.fade_in_time,
                'fade_out': base_timing.fade_out_time
            }
            
            optimized.append(optimized_segment)
            
        return optimized
        
    def _sync_with_audio(self, segments: List[Dict[str, Any]], 
                        audio_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Synchronize subtitles with audio features"""
        # This would sync with speech pace, music beats, etc.
        # Simplified implementation
        
        if 'speech_segments' in audio_analysis:
            # Align subtitle timing with speech segments
            for i, segment in enumerate(segments):
                if i < len(audio_analysis['speech_segments']):
                    speech_timing = audio_analysis['speech_segments'][i]
                    segment['start_time'] = speech_timing['start']
                    segment['end_time'] = speech_timing['end']
                    
        return segments
        
    def _calculate_reading_metrics(self, segments: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate reading difficulty metrics"""
        reading_speeds = [seg['reading_speed'] for seg in segments]
        
        metrics = {
            'avg_reading_speed': np.mean(reading_speeds),
            'max_reading_speed': np.max(reading_speeds),
            'min_reading_speed': np.min(reading_speeds),
            'speed_variation': np.std(reading_speeds),
            'difficulty_score': self._calculate_difficulty_score(segments),
            'comfort_level': self._assess_comfort_level(reading_speeds)
        }
        
        return metrics
        
    def _calculate_difficulty_score(self, segments: List[Dict[str, Any]]) -> float:
        """Calculate overall reading difficulty"""
        difficulties = []
        
        for segment in segments:
            # Factors: speed, word count, display time
            speed_factor = min(1.0, segment['reading_speed'] / 200)  # 200 WPM as max
            length_factor = min(1.0, segment['word_count'] / 20)  # 20 words as max
            time_factor = 1 - (segment['display_time'] / 5)  # 5 seconds as reference
            
            difficulty = (speed_factor * 0.5 + length_factor * 0.3 + time_factor * 0.2)
            difficulties.append(difficulty)
            
        return np.mean(difficulties)
        
    def _assess_comfort_level(self, reading_speeds: List[float]) -> str:
        """Assess reading comfort level"""
        avg_speed = np.mean(reading_speeds)
        
        if avg_speed < 120:
            return 'very_comfortable'
        elif avg_speed < 150:
            return 'comfortable'
        elif avg_speed < 180:
            return 'moderate'
        elif avg_speed < 210:
            return 'challenging'
        else:
            return 'difficult'
            
    def _create_timing_profile(self, base_timing: SubtitleTiming, 
                              content_type: str) -> Dict[str, Any]:
        """Create complete timing profile"""
        content_prefs = self.content_type_preferences.get(content_type, {})
        
        return {
            'words_per_subtitle': content_prefs.get('words_per_subtitle', base_timing.words_per_subtitle),
            'display_times': {
                'min': base_timing.min_display_time,
                'max': base_timing.max_display_time
            },
            'reading_speed': base_timing.words_per_minute,
            'transitions': {
                'fade_in': base_timing.fade_in_time,
                'fade_out': base_timing.fade_out_time,
                'overlap': base_timing.overlap_time
            },
            'content_adjustments': content_prefs
        }
        
    def _get_platform_adjustments(self, platform: str) -> Dict[str, str]:
        """Get platform-specific timing adjustments"""
        adjustments = {
            'tiktok': {
                'priority': 'Keep it fast and snappy',
                'special_consideration': 'Sync with trending audio if applicable'
            },
            'youtube': {
                'priority': 'Balance readability with pacing',
                'special_consideration': 'Consider longer videos need consistent pacing'
            },
            'instagram': {
                'priority': 'Match visual aesthetic',
                'special_consideration': 'Account for mobile viewing'
            }
        }
        
        return adjustments.get(platform, {
            'priority': 'Optimize for readability',
            'special_consideration': 'General timing guidelines'
        })
        
    def _generate_timing_recommendations(self, metrics: Dict[str, Any], 
                                       platform: str) -> List[str]:
        """Generate timing improvement recommendations"""
        recommendations = []
        
        # Check reading speed
        if metrics['avg_reading_speed'] > 180:
            recommendations.append("Reduce subtitle speed for better comprehension")
        elif metrics['avg_reading_speed'] < 120:
            recommendations.append("Increase subtitle pacing to maintain engagement")
            
        # Check variation
        if metrics['speed_variation'] > 50:
            recommendations.append("Standardize subtitle timing for consistent reading experience")
            
        # Check difficulty
        if metrics['difficulty_score'] > 0.7:
            recommendations.append("Simplify subtitle chunks or increase display time")
            
        # Platform-specific
        if platform == 'tiktok' and metrics['avg_reading_speed'] < 150:
            recommendations.append("TikTok viewers expect faster pacing - consider shorter subtitles")
        elif platform == 'youtube' and metrics['comfort_level'] == 'difficult':
            recommendations.append("YouTube allows for more readable pacing - extend display times")
            
        return recommendations
        
    def learn_from_engagement(self, timing_data: List[Dict[str, Any]], 
                            engagement_metrics: Dict[str, float]):
        """Learn optimal timing from engagement data"""
        logger.info("Learning from subtitle timing engagement data")
        
        # Extract features from timing data
        features = []
        for data in timing_data:
            feature_vector = [
                data['avg_reading_speed'] / 200,  # Normalize
                data['speed_variation'] / 100,
                data['difficulty_score'],
                len(data['segments']) / 100,
                data['platform'] == 'tiktok',
                data['platform'] == 'youtube',
                data['platform'] == 'instagram'
            ]
            features.append(feature_vector)
            
        # This would train the model on the engagement data
        # Simplified for demonstration
        logger.info(f"Updated timing model with {len(features)} samples")