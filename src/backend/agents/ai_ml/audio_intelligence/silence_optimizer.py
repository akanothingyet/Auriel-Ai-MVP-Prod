"""
Silence Optimizer - Audio Intelligence System

Optimizes strategic use of silence for maximum impact and engagement.
Analyzes pause patterns and silence timing for viral content creation.
"""

import numpy as np
import torch
import torch.nn as nn
import librosa
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

@dataclass
class SilencePattern:
    """Represents an analyzed silence pattern"""
    pattern_id: str
    start_time: float
    end_time: float
    duration: float
    silence_type: str  # 'dramatic', 'transition', 'emphasis', 'breathing', 'musical'
    impact_score: float
    timing_effectiveness: float
    context_appropriateness: float
    platform_performance: Dict[str, float]
    engagement_correlation: float
    detected_at: datetime
    optimization_suggestions: List[str]

class SilenceOptimizer:
    """Optimizes silence for maximum engagement impact"""
    
    def __init__(self):
        self.platform_preferences = {
            'tiktok': {
                'max_silence_duration': 0.8,
                'optimal_range': (0.1, 0.5),
                'frequency_per_minute': 2.0,
                'dramatic_threshold': 0.3
            },
            'youtube': {
                'max_silence_duration': 2.0,
                'optimal_range': (0.2, 1.5),
                'frequency_per_minute': 1.5,
                'dramatic_threshold': 0.5
            },
            'instagram': {
                'max_silence_duration': 1.0,
                'optimal_range': (0.15, 0.8),
                'frequency_per_minute': 1.8,
                'dramatic_threshold': 0.4
            }
        }
    
    def detect_silence_patterns(self, audio_data: np.ndarray, 
                              sample_rate: int = 22050,
                              silence_threshold: float = 0.01) -> List[SilencePattern]:
        """Detect and analyze silence patterns in audio"""
        try:
            # Calculate RMS energy
            frame_length = 2048
            hop_length = 512
            energy = librosa.feature.rms(y=audio_data, frame_length=frame_length, hop_length=hop_length)[0]
            
            # Detect silence segments
            silent_frames = energy < silence_threshold
            
            # Convert frames to time
            times = librosa.frames_to_time(np.arange(len(energy)), sr=sample_rate, hop_length=hop_length)
            
            # Find continuous silence segments
            silence_segments = self._find_silence_segments(silent_frames, times)
            
            # Analyze each silence segment
            patterns = []
            for start_time, end_time in silence_segments:
                duration = end_time - start_time
                
                # Only analyze significant silences (>0.05 seconds)
                if duration > 0.05:
                    pattern = self._analyze_silence_segment(
                        audio_data, start_time, end_time, duration, sample_rate
                    )
                    if pattern:
                        patterns.append(pattern)
            
            return patterns
            
        except Exception as e:
            logger.error(f"Error detecting silence patterns: {e}")
            return []
    
    def _find_silence_segments(self, silent_frames: np.ndarray, times: np.ndarray) -> List[Tuple[float, float]]:
        """Find continuous silence segments"""
        segments = []
        
        in_silence = False
        start_time = 0
        
        for i, (is_silent, time) in enumerate(zip(silent_frames, times)):
            if is_silent and not in_silence:
                # Start of silence
                start_time = time
                in_silence = True
            elif not is_silent and in_silence:
                # End of silence
                end_time = time
                segments.append((start_time, end_time))
                in_silence = False
        
        # Handle case where audio ends in silence
        if in_silence:
            segments.append((start_time, times[-1]))
        
        return segments
    
    def _analyze_silence_segment(self, audio_data: np.ndarray, start_time: float, 
                               end_time: float, duration: float, sample_rate: int) -> Optional[SilencePattern]:
        """Analyze a specific silence segment"""
        try:
            # Analyze context before and after silence
            context_window = 1.0  # 1 second context
            
            # Get audio context
            total_duration = len(audio_data) / sample_rate
            context_before = self._get_audio_context(
                audio_data, max(0, start_time - context_window), start_time, sample_rate
            )
            context_after = self._get_audio_context(
                audio_data, end_time, min(total_duration, end_time + context_window), sample_rate
            )
            
            # Determine silence type
            silence_type = self._classify_silence_type(context_before, context_after, duration)
            
            # Calculate impact score
            impact_score = self._calculate_impact_score(silence_type, duration, start_time, total_duration)
            
            # Calculate timing effectiveness
            timing_effectiveness = self._calculate_timing_effectiveness(
                start_time, duration, total_duration, context_before, context_after
            )
            
            # Calculate platform performance
            platform_performance = self._calculate_platform_performance(silence_type, duration)
            
            # Generate optimization suggestions
            suggestions = self._generate_optimization_suggestions(silence_type, duration, timing_effectiveness)
            
            return SilencePattern(
                pattern_id=f"{silence_type}_{int(start_time*1000)}_{int(duration*1000)}",
                start_time=start_time,
                end_time=end_time,
                duration=duration,
                silence_type=silence_type,
                impact_score=impact_score,
                timing_effectiveness=timing_effectiveness,
                context_appropriateness=self._calculate_context_appropriateness(context_before, context_after),
                platform_performance=platform_performance,
                engagement_correlation=impact_score * timing_effectiveness,
                detected_at=datetime.now(),
                optimization_suggestions=suggestions
            )
            
        except Exception as e:
            logger.error(f"Error analyzing silence segment: {e}")
            return None
    
    def _get_audio_context(self, audio_data: np.ndarray, start_time: float, 
                          end_time: float, sample_rate: int) -> Dict[str, Any]:
        """Extract audio context features"""
        start_sample = int(start_time * sample_rate)
        end_sample = int(end_time * sample_rate)
        
        if start_sample >= end_sample or end_sample > len(audio_data):
            return {'energy': 0.0, 'spectral_centroid': 0.0, 'tempo': 0.0}
        
        segment = audio_data[start_sample:end_sample]
        
        if len(segment) == 0:
            return {'energy': 0.0, 'spectral_centroid': 0.0, 'tempo': 0.0}
        
        # Energy
        energy = np.mean(librosa.feature.rms(y=segment)[0])
        
        # Spectral centroid
        spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=segment, sr=sample_rate)[0])
        
        # Tempo estimation
        try:
            tempo, _ = librosa.beat.beat_track(y=segment, sr=sample_rate)
        except:
            tempo = 0.0
        
        return {
            'energy': float(energy),
            'spectral_centroid': float(spectral_centroid),
            'tempo': float(tempo)
        }
    
    def _classify_silence_type(self, context_before: Dict[str, Any], 
                             context_after: Dict[str, Any], duration: float) -> str:
        """Classify the type of silence based on context"""
        energy_before = context_before.get('energy', 0)
        energy_after = context_after.get('energy', 0)
        energy_change = abs(energy_after - energy_before)
        
        # Dramatic pause: significant energy change, medium duration
        if energy_change > 0.3 and 0.2 <= duration <= 1.0:
            return 'dramatic'
        
        # Transition: between different energy levels
        elif energy_change > 0.1 and duration <= 0.5:
            return 'transition'
        
        # Emphasis: short pause for effect
        elif duration <= 0.3 and energy_before > 0.2:
            return 'emphasis'
        
        # Musical: longer pause, potentially for musical effect
        elif duration > 0.5 and energy_before > 0.1:
            return 'musical'
        
        # Breathing: natural speech pause
        else:
            return 'breathing'
    
    def _calculate_impact_score(self, silence_type: str, duration: float, 
                              start_time: float, total_duration: float) -> float:
        """Calculate the impact score of a silence"""
        base_scores = {
            'dramatic': 0.9,
            'emphasis': 0.8,
            'transition': 0.7,
            'musical': 0.6,
            'breathing': 0.4
        }
        
        base_score = base_scores.get(silence_type, 0.5)
        
        # Duration impact (too short or too long reduces impact)
        if silence_type == 'dramatic':
            optimal_duration = 0.5
        elif silence_type == 'emphasis':
            optimal_duration = 0.2
        else:
            optimal_duration = 0.3
        
        duration_factor = 1.0 - abs(duration - optimal_duration) / optimal_duration
        duration_factor = max(0.1, duration_factor)
        
        # Position impact (silences in the middle tend to be more impactful)
        position_ratio = start_time / total_duration
        if 0.2 <= position_ratio <= 0.8:
            position_factor = 1.0
        else:
            position_factor = 0.7
        
        return base_score * duration_factor * position_factor
    
    def _calculate_timing_effectiveness(self, start_time: float, duration: float, 
                                      total_duration: float, context_before: Dict[str, Any], 
                                      context_after: Dict[str, Any]) -> float:
        """Calculate timing effectiveness of the silence"""
        # Base effectiveness
        effectiveness = 0.5
        
        # Position effectiveness
        position_ratio = start_time / total_duration
        if 0.1 <= position_ratio <= 0.9:  # Not at very beginning or end
            effectiveness += 0.2
        
        # Context transition effectiveness
        energy_before = context_before.get('energy', 0)
        energy_after = context_after.get('energy', 0)
        
        # High to low energy transition
        if energy_before > 0.5 and energy_after < 0.3:
            effectiveness += 0.2
        # Low to high energy transition
        elif energy_before < 0.3 and energy_after > 0.5:
            effectiveness += 0.1
        
        # Duration appropriateness
        if 0.1 <= duration <= 1.0:
            effectiveness += 0.1
        
        return min(1.0, effectiveness)
    
    def _calculate_context_appropriateness(self, context_before: Dict[str, Any], 
                                         context_after: Dict[str, Any]) -> float:
        """Calculate how appropriate the silence is in its context"""
        # Start with base appropriateness
        appropriateness = 0.6
        
        energy_before = context_before.get('energy', 0)
        energy_after = context_after.get('energy', 0)
        
        # Silence after high energy is often appropriate
        if energy_before > 0.4:
            appropriateness += 0.2
        
        # Silence before high energy can build anticipation
        if energy_after > 0.4:
            appropriateness += 0.1
        
        # Consistent low energy suggests natural pause
        if energy_before < 0.2 and energy_after < 0.2:
            appropriateness += 0.1
        
        return min(1.0, appropriateness)
    
    def _calculate_platform_performance(self, silence_type: str, duration: float) -> Dict[str, float]:
        """Calculate platform-specific performance scores"""
        performance = {}
        
        for platform, prefs in self.platform_preferences.items():
            score = 0.5  # Base score
            
            # Duration preference
            min_dur, max_dur = prefs['optimal_range']
            if min_dur <= duration <= max_dur:
                score += 0.3
            elif duration <= prefs['max_silence_duration']:
                score += 0.1
            
            # Type preference
            if silence_type == 'dramatic' and duration >= prefs['dramatic_threshold']:
                score += 0.2
            elif silence_type in ['emphasis', 'transition']:
                score += 0.1
            
            performance[platform] = min(1.0, score)
        
        return performance
    
    def _generate_optimization_suggestions(self, silence_type: str, duration: float, 
                                         timing_effectiveness: float) -> List[str]:
        """Generate suggestions for optimizing silence"""
        suggestions = []
        
        # Duration suggestions
        if silence_type == 'dramatic' and duration < 0.3:
            suggestions.append("Extend dramatic pause to 0.3-0.5 seconds for greater impact")
        elif silence_type == 'emphasis' and duration > 0.3:
            suggestions.append("Shorten emphasis pause to under 0.3 seconds")
        elif duration > 2.0:
            suggestions.append("Consider breaking long silence or adding subtle background")
        
        # Timing suggestions
        if timing_effectiveness < 0.5:
            suggestions.append("Consider repositioning silence for better timing")
        
        # Type-specific suggestions
        if silence_type == 'dramatic':
            suggestions.append("Use before revealing important information")
        elif silence_type == 'emphasis':
            suggestions.append("Perfect for highlighting key points")
        elif silence_type == 'transition':
            suggestions.append("Great for scene or topic changes")
        
        return suggestions
    
    def optimize_silence_placement(self, audio_data: np.ndarray, 
                                 existing_patterns: List[SilencePattern],
                                 platform: str = 'tiktok') -> Dict[str, Any]:
        """Optimize silence placement for maximum engagement"""
        total_duration = len(audio_data) / 22050  # Assuming 22050 Hz
        
        if platform not in self.platform_preferences:
            platform = 'tiktok'
        
        prefs = self.platform_preferences[platform]
        
        # Calculate current silence metrics
        total_silence_duration = sum(p.duration for p in existing_patterns)
        silence_frequency = len(existing_patterns) / (total_duration / 60)  # per minute
        
        # Analyze optimization opportunities
        recommendations = []
        
        # Frequency optimization
        optimal_frequency = prefs['frequency_per_minute']
        if silence_frequency < optimal_frequency * 0.7:
            recommendations.append(f"Add more strategic pauses (current: {silence_frequency:.1f}/min, optimal: {optimal_frequency}/min)")
        elif silence_frequency > optimal_frequency * 1.3:
            recommendations.append(f"Reduce pause frequency (current: {silence_frequency:.1f}/min, optimal: {optimal_frequency}/min)")
        
        # Duration optimization
        long_silences = [p for p in existing_patterns if p.duration > prefs['max_silence_duration']]
        if long_silences:
            recommendations.append(f"Shorten {len(long_silences)} overly long pauses")
        
        # Quality assessment
        high_impact_silences = [p for p in existing_patterns if p.impact_score > 0.7]
        silence_quality = len(high_impact_silences) / len(existing_patterns) if existing_patterns else 0
        
        # Platform-specific recommendations
        if platform == 'tiktok':
            recommendations.append("Use quick, punchy pauses for TikTok's fast-paced format")
        elif platform == 'youtube':
            recommendations.append("Longer dramatic pauses work well for YouTube storytelling")
        elif platform == 'instagram':
            recommendations.append("Moderate pause length optimal for Instagram engagement")
        
        return {
            'current_frequency': silence_frequency,
            'optimal_frequency': optimal_frequency,
            'total_silence_duration': total_silence_duration,
            'silence_quality_score': silence_quality,
            'high_impact_count': len(high_impact_silences),
            'recommendations': recommendations,
            'platform_optimization': platform
        }
    
    def suggest_silence_additions(self, audio_data: np.ndarray, 
                                sample_rate: int = 22050,
                                platform: str = 'tiktok') -> List[Dict[str, Any]]:
        """Suggest where to add strategic silences"""
        suggestions = []
        
        try:
            # Analyze energy patterns to find good silence candidates
            energy = librosa.feature.rms(y=audio_data, frame_length=2048, hop_length=512)[0]
            times = librosa.frames_to_time(np.arange(len(energy)), sr=sample_rate, hop_length=512)
            
            # Find energy peaks (potential silence placement points)
            from scipy.signal import find_peaks
            peaks, _ = find_peaks(energy, height=np.mean(energy) * 1.5)
            
            for peak in peaks:
                if peak < len(times):
                    time_point = times[peak]
                    
                    # Check if there's already silence nearby
                    existing_patterns = self.detect_silence_patterns(audio_data, sample_rate)
                    nearby_silence = any(
                        abs(p.start_time - time_point) < 1.0 
                        for p in existing_patterns
                    )
                    
                    if not nearby_silence:
                        suggestion = {
                            'time': float(time_point),
                            'type': 'dramatic',
                            'recommended_duration': 0.3 if platform == 'tiktok' else 0.5,
                            'reason': 'After high energy moment for dramatic effect',
                            'confidence': 0.7
                        }
                        suggestions.append(suggestion)
            
            # Limit suggestions
            suggestions = suggestions[:5]
            
        except Exception as e:
            logger.error(f"Error suggesting silence additions: {e}")
        
        return suggestions