"""
Emotional Arc Tracking System

This module tracks and analyzes emotional arcs throughout videos to identify
compelling narrative structures that drive engagement.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Optional, Tuple, Any, Callable
from dataclasses import dataclass
import logging
from datetime import datetime
from scipy import signal
from scipy.interpolate import interp1d
import matplotlib.pyplot as plt
from io import BytesIO
import base64

from ..core.base_model import BaseModel
from ..patterns.pattern_database import PatternDatabase


logger = logging.getLogger(__name__)


@dataclass
class EmotionalArc:
    """Represents an emotional arc in a video"""
    arc_type: str  # 'rise', 'fall', 'peak', 'valley', 'plateau', 'oscillation'
    start_time: float
    end_time: float
    start_emotion: str
    end_emotion: str
    intensity_curve: List[float]
    valence_curve: List[float]
    arousal_curve: List[float]
    face_ids: List[int]
    quality_score: float
    viral_potential: float
    

@dataclass 
class ArcPattern:
    """Successful emotional arc pattern"""
    name: str
    description: str
    key_points: List[Tuple[float, str]]  # (time_percentage, emotion)
    success_rate: float
    platforms: List[str]
    content_types: List[str]


class EmotionalArcNetwork(nn.Module):
    """Neural network for arc pattern recognition"""
    
    def __init__(self, input_dim: int = 128, hidden_dim: int = 256, num_arc_types: int = 10):
        super().__init__()
        
        # Bidirectional LSTM for temporal patterns
        self.lstm = nn.LSTM(
            input_dim, hidden_dim, num_layers=3,
            batch_first=True, bidirectional=True, dropout=0.3
        )
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            hidden_dim * 2, num_heads=8, batch_first=True
        )
        
        # Arc classification
        self.arc_classifier = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, num_arc_types)
        )
        
        # Quality predictor
        self.quality_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1),
            nn.Sigmoid()
        )
        
        # Viral potential predictor
        self.viral_predictor = nn.Sequential(
            nn.Linear(hidden_dim * 2, hidden_dim),
            nn.ReLU(), 
            nn.Linear(hidden_dim, 1),
            nn.Sigmoid()
        )
        
    def forward(self, x: torch.Tensor) -> Dict[str, torch.Tensor]:
        # LSTM processing
        lstm_out, _ = self.lstm(x)
        
        # Self-attention
        attn_out, _ = self.attention(lstm_out, lstm_out, lstm_out)
        
        # Global pooling
        pooled = torch.mean(attn_out, dim=1)
        
        # Predictions
        arc_logits = self.arc_classifier(pooled)
        quality = self.quality_predictor(pooled)
        viral_potential = self.viral_predictor(pooled)
        
        return {
            'arc_logits': arc_logits,
            'quality': quality,
            'viral_potential': viral_potential,
            'attention_weights': attn_out
        }


class EmotionalArcTracker(BaseModel):
    """Tracks and analyzes emotional arcs in videos"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        # Arc types
        self.arc_types = [
            'hero_journey',      # Low -> High -> Higher
            'tragedy',           # High -> Low
            'comedy',            # Variable with happy ending
            'thriller',          # Building tension -> Release
            'romance',           # Connection -> Conflict -> Resolution
            'transformation',    # Steady change
            'rollercoaster',     # Multiple peaks and valleys
            'crescendo',         # Building to climax
            'twist',             # Unexpected change
            'circular'           # End where started
        ]
        
        # Successful arc patterns
        self.arc_patterns = {
            'hero_journey': ArcPattern(
                name='Hero Journey',
                description='Classic three-act structure with challenges and triumph',
                key_points=[
                    (0.1, 'neutral'),
                    (0.3, 'challenge'),
                    (0.5, 'struggle'), 
                    (0.8, 'breakthrough'),
                    (0.95, 'triumph')
                ],
                success_rate=0.92,
                platforms=['youtube', 'instagram'],
                content_types=['motivational', 'tutorial', 'transformation']
            ),
            'shock_and_awe': ArcPattern(
                name='Shock and Awe',
                description='Immediate high impact followed by explanation',
                key_points=[
                    (0.05, 'surprise'),
                    (0.1, 'excitement'),
                    (0.3, 'curiosity'),
                    (0.7, 'understanding'),
                    (0.9, 'satisfaction')
                ],
                success_rate=0.88,
                platforms=['tiktok', 'twitter'],
                content_types=['entertainment', 'news', 'educational']
            ),
            'emotional_rollercoaster': ArcPattern(
                name='Emotional Rollercoaster', 
                description='Multiple emotional peaks keeping viewer engaged',
                key_points=[
                    (0.1, 'joy'),
                    (0.25, 'surprise'),
                    (0.4, 'tension'),
                    (0.6, 'relief'),
                    (0.8, 'excitement'),
                    (0.95, 'satisfaction')
                ],
                success_rate=0.85,
                platforms=['youtube', 'tiktok'],
                content_types=['entertainment', 'vlog', 'reaction']
            )
        }
        
        # Neural network model
        self.model = EmotionalArcNetwork()
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=0.0001)
        
        # Pattern database
        self.pattern_db = PatternDatabase()
        
        # Platform-specific arc preferences
        self.platform_arc_preferences = {
            'tiktok': {
                'preferred_arcs': ['shock_and_awe', 'twist', 'crescendo'],
                'optimal_duration': 30,
                'key_moment_density': 'high'  # Many peaks
            },
            'youtube': {
                'preferred_arcs': ['hero_journey', 'transformation', 'rollercoaster'],
                'optimal_duration': 600,
                'key_moment_density': 'medium'
            },
            'instagram': {
                'preferred_arcs': ['circular', 'crescendo', 'transformation'],
                'optimal_duration': 60,
                'key_moment_density': 'medium'
            }
        }
        
        # Emotion dimensions
        self.emotion_dimensions = {
            # emotion: (valence, arousal)
            'joy': (0.8, 0.7),
            'excitement': (0.7, 0.9),
            'surprise': (0.5, 0.8),
            'anticipation': (0.6, 0.6),
            'trust': (0.7, 0.3),
            'sadness': (-0.7, -0.5),
            'anger': (-0.7, 0.8),
            'fear': (-0.8, 0.7),
            'disgust': (-0.8, 0.5),
            'neutral': (0.0, 0.0)
        }
        
    def track_emotional_arc(
        self,
        emotion_sequence: List[Dict[str, Any]],
        face_sequence: Optional[List[Dict[str, Any]]] = None,
        platform: str = 'default',
        content_type: str = 'general'
    ) -> Dict[str, Any]:
        """Track emotional arc through video"""
        
        try:
            # Convert emotions to dimensional representation
            valence_curve, arousal_curve = self._create_emotion_curves(emotion_sequence)
            
            # Smooth curves
            smooth_valence = self._smooth_curve(valence_curve)
            smooth_arousal = self._smooth_curve(arousal_curve)
            
            # Detect arc segments
            arcs = self._detect_arc_segments(smooth_valence, smooth_arousal, emotion_sequence)
            
            # Classify overall arc
            overall_arc = self._classify_overall_arc(smooth_valence, smooth_arousal)
            
            # Match to known patterns
            pattern_matches = self._match_arc_patterns(arcs, overall_arc, platform)
            
            # Calculate arc quality
            arc_quality = self._evaluate_arc_quality(
                arcs, smooth_valence, smooth_arousal, platform, content_type
            )
            
            # Generate arc visualization
            visualization = self._create_arc_visualization(
                smooth_valence, smooth_arousal, arcs
            )
            
            # Get optimization suggestions
            suggestions = self._generate_arc_suggestions(
                arcs, pattern_matches, platform, content_type
            )
            
            return {
                'arcs': arcs,
                'overall_arc_type': overall_arc,
                'pattern_matches': pattern_matches,
                'arc_quality': arc_quality,
                'visualization': visualization,
                'suggestions': suggestions,
                'platform_alignment': self._calculate_platform_alignment(
                    overall_arc, arcs, platform
                ),
                'viral_potential': self._calculate_arc_viral_potential(
                    arcs, pattern_matches, arc_quality
                ),
                'key_moments': self._identify_arc_key_moments(arcs, emotion_sequence),
                'pacing_analysis': self._analyze_pacing(arcs, smooth_valence, smooth_arousal)
            }
            
        except Exception as e:
            logger.error(f"Error tracking emotional arc: {str(e)}")
            return {
                'error': str(e),
                'arcs': [],
                'viral_potential': 0.0
            }
    
    def _create_emotion_curves(
        self,
        emotion_sequence: List[Dict[str, Any]]
    ) -> Tuple[np.ndarray, np.ndarray]:
        """Convert emotion sequence to valence and arousal curves"""
        
        valence_curve = []
        arousal_curve = []
        
        for item in emotion_sequence:
            emotions = item.get('emotions', {})
            
            if emotions:
                # Calculate weighted valence and arousal
                total_weight = sum(emotions.values())
                if total_weight > 0:
                    weighted_valence = 0
                    weighted_arousal = 0
                    
                    for emotion, weight in emotions.items():
                        if emotion in self.emotion_dimensions:
                            v, a = self.emotion_dimensions[emotion]
                            weighted_valence += v * weight
                            weighted_arousal += a * weight
                    
                    valence_curve.append(weighted_valence / total_weight)
                    arousal_curve.append(weighted_arousal / total_weight)
                else:
                    valence_curve.append(0.0)
                    arousal_curve.append(0.0)
            else:
                valence_curve.append(0.0)
                arousal_curve.append(0.0)
        
        return np.array(valence_curve), np.array(arousal_curve)
    
    def _smooth_curve(self, curve: np.ndarray, window_size: int = 5) -> np.ndarray:
        """Smooth emotion curve using moving average"""
        
        if len(curve) < window_size:
            return curve
        
        # Use Savitzky-Golay filter for smoothing
        return signal.savgol_filter(curve, window_size, 3)
    
    def _detect_arc_segments(
        self,
        valence: np.ndarray,
        arousal: np.ndarray,
        emotion_sequence: List[Dict[str, Any]]
    ) -> List[EmotionalArc]:
        """Detect individual arc segments"""
        
        arcs = []
        
        # Find turning points
        valence_peaks, _ = signal.find_peaks(valence, distance=5)
        valence_valleys, _ = signal.find_peaks(-valence, distance=5)
        arousal_peaks, _ = signal.find_peaks(arousal, distance=5)
        
        # Combine all significant points
        significant_points = sorted(set(
            [0] + list(valence_peaks) + list(valence_valleys) + 
            list(arousal_peaks) + [len(valence) - 1]
        ))
        
        # Create arcs between significant points
        for i in range(len(significant_points) - 1):
            start_idx = significant_points[i]
            end_idx = significant_points[i + 1]
            
            if end_idx - start_idx < 3:  # Skip very short segments
                continue
            
            # Determine arc type
            valence_change = valence[end_idx] - valence[start_idx]
            arousal_change = arousal[end_idx] - arousal[start_idx]
            
            arc_type = self._classify_arc_segment(
                valence[start_idx:end_idx+1],
                arousal[start_idx:end_idx+1],
                valence_change,
                arousal_change
            )
            
            # Get emotions at start and end
            start_emotion = self._get_dominant_emotion(emotion_sequence[start_idx])
            end_emotion = self._get_dominant_emotion(emotion_sequence[end_idx])
            
            # Calculate quality score
            quality_score = self._calculate_segment_quality(
                valence[start_idx:end_idx+1],
                arousal[start_idx:end_idx+1]
            )
            
            arc = EmotionalArc(
                arc_type=arc_type,
                start_time=start_idx,
                end_time=end_idx,
                start_emotion=start_emotion,
                end_emotion=end_emotion,
                intensity_curve=arousal[start_idx:end_idx+1].tolist(),
                valence_curve=valence[start_idx:end_idx+1].tolist(),
                arousal_curve=arousal[start_idx:end_idx+1].tolist(),
                face_ids=[],  # Would be populated with actual face tracking
                quality_score=quality_score,
                viral_potential=self._estimate_segment_viral_potential(
                    arc_type, quality_score, end_idx - start_idx
                )
            )
            
            arcs.append(arc)
        
        return arcs
    
    def _classify_arc_segment(
        self,
        valence_segment: np.ndarray,
        arousal_segment: np.ndarray,
        valence_change: float,
        arousal_change: float
    ) -> str:
        """Classify individual arc segment"""
        
        # Simple classification based on changes
        if abs(valence_change) < 0.1 and abs(arousal_change) < 0.1:
            return 'plateau'
        elif valence_change > 0.3:
            if arousal_change > 0.2:
                return 'rise'
            else:
                return 'positive_shift'
        elif valence_change < -0.3:
            if arousal_change > 0.2:
                return 'tension'
            else:
                return 'fall'
        elif arousal_change > 0.3:
            return 'escalation'
        elif arousal_change < -0.3:
            return 'resolution'
        else:
            # Check for oscillation
            if np.std(valence_segment) > 0.2 or np.std(arousal_segment) > 0.2:
                return 'oscillation'
            return 'transition'
    
    def _get_dominant_emotion(self, emotion_data: Dict[str, Any]) -> str:
        """Get dominant emotion from emotion data"""
        
        emotions = emotion_data.get('emotions', {})
        if emotions:
            return max(emotions, key=emotions.get)
        return 'neutral'
    
    def _calculate_segment_quality(
        self,
        valence_segment: np.ndarray,
        arousal_segment: np.ndarray
    ) -> float:
        """Calculate quality score for arc segment"""
        
        # Factors for quality:
        # 1. Clear direction (not too noisy)
        valence_smoothness = 1.0 - min(1.0, np.std(np.diff(valence_segment)) * 2)
        arousal_smoothness = 1.0 - min(1.0, np.std(np.diff(arousal_segment)) * 2)
        
        # 2. Significant change
        valence_range = np.ptp(valence_segment)
        arousal_range = np.ptp(arousal_segment)
        significance = min(1.0, (valence_range + arousal_range) / 2)
        
        # 3. Not too long or short (normalized by expected segment length of 10)
        length_score = 1.0 - abs(len(valence_segment) - 10) / 20
        length_score = max(0, length_score)
        
        # Combine factors
        quality = (valence_smoothness + arousal_smoothness + significance + length_score) / 4
        
        return quality
    
    def _estimate_segment_viral_potential(
        self,
        arc_type: str,
        quality_score: float,
        duration: int
    ) -> float:
        """Estimate viral potential of arc segment"""
        
        # Arc type scores
        arc_scores = {
            'rise': 0.8,
            'fall': 0.6,
            'tension': 0.75,
            'escalation': 0.85,
            'resolution': 0.7,
            'oscillation': 0.65,
            'plateau': 0.5,
            'positive_shift': 0.75,
            'transition': 0.6
        }
        
        base_score = arc_scores.get(arc_type, 0.5)
        
        # Duration factor (prefer medium-length segments)
        if 5 <= duration <= 20:
            duration_factor = 1.0
        elif duration < 5:
            duration_factor = 0.8
        else:
            duration_factor = 0.9
        
        return base_score * quality_score * duration_factor
    
    def _classify_overall_arc(
        self,
        valence: np.ndarray,
        arousal: np.ndarray
    ) -> str:
        """Classify the overall emotional arc of the video"""
        
        # Use neural network for classification
        features = self._create_arc_features(valence, arousal)
        features_tensor = torch.FloatTensor(features).unsqueeze(0).unsqueeze(0)
        
        self.model.eval()
        with torch.no_grad():
            outputs = self.model(features_tensor)
            arc_probs = F.softmax(outputs['arc_logits'], dim=-1)
            arc_idx = torch.argmax(arc_probs).item()
        
        # Map to arc type
        if arc_idx < len(self.arc_types):
            return self.arc_types[arc_idx]
        
        # Fallback to rule-based classification
        return self._rule_based_arc_classification(valence, arousal)
    
    def _create_arc_features(
        self,
        valence: np.ndarray,
        arousal: np.ndarray
    ) -> np.ndarray:
        """Create feature vector for arc classification"""
        
        features = []
        
        # Statistical features
        features.extend([
            np.mean(valence), np.std(valence), np.ptp(valence),
            np.mean(arousal), np.std(arousal), np.ptp(arousal),
            valence[0], valence[-1], arousal[0], arousal[-1],  # Start and end
            np.max(valence), np.min(valence), np.max(arousal), np.min(arousal)
        ])
        
        # Trend features
        if len(valence) > 1:
            valence_trend = np.polyfit(range(len(valence)), valence, 1)[0]
            arousal_trend = np.polyfit(range(len(arousal)), arousal, 1)[0]
            features.extend([valence_trend, arousal_trend])
        else:
            features.extend([0.0, 0.0])
        
        # Segment features (divide into quarters)
        n_segments = 4
        segment_size = len(valence) // n_segments
        for i in range(n_segments):
            start = i * segment_size
            end = (i + 1) * segment_size if i < n_segments - 1 else len(valence)
            if end > start:
                features.extend([
                    np.mean(valence[start:end]),
                    np.mean(arousal[start:end])
                ])
            else:
                features.extend([0.0, 0.0])
        
        # Pad to fixed size
        feature_vector = np.zeros(128)
        feature_vector[:len(features)] = features
        
        return feature_vector
    
    def _rule_based_arc_classification(
        self,
        valence: np.ndarray,
        arousal: np.ndarray
    ) -> str:
        """Fallback rule-based arc classification"""
        
        # Check start and end
        valence_change = valence[-1] - valence[0]
        arousal_change = arousal[-1] - arousal[0]
        
        # Check for specific patterns
        if abs(valence[-1] - valence[0]) < 0.1 and abs(arousal[-1] - arousal[0]) < 0.1:
            return 'circular'
        elif valence_change > 0.5:
            return 'hero_journey'
        elif valence_change < -0.5:
            return 'tragedy'
        elif np.std(valence) > 0.4 or np.std(arousal) > 0.4:
            return 'rollercoaster'
        elif arousal[-1] > arousal[0] + 0.3:
            return 'crescendo'
        else:
            return 'transformation'
    
    def _match_arc_patterns(
        self,
        arcs: List[EmotionalArc],
        overall_arc: str,
        platform: str
    ) -> List[Dict[str, Any]]:
        """Match detected arcs to known successful patterns"""
        
        matches = []
        
        # Check overall arc matches
        if overall_arc in self.arc_patterns:
            pattern = self.arc_patterns[overall_arc]
            if platform in pattern.platforms:
                matches.append({
                    'pattern': pattern.name,
                    'match_type': 'overall',
                    'confidence': 0.8,
                    'success_rate': pattern.success_rate,
                    'description': pattern.description
                })
        
        # Check for partial pattern matches
        for pattern_name, pattern in self.arc_patterns.items():
            if self._check_key_point_match(arcs, pattern.key_points):
                matches.append({
                    'pattern': pattern.name,
                    'match_type': 'partial',
                    'confidence': 0.6,
                    'success_rate': pattern.success_rate,
                    'description': f"Partial match to {pattern.description}"
                })
        
        return sorted(matches, key=lambda x: x['confidence'], reverse=True)
    
    def _check_key_point_match(
        self,
        arcs: List[EmotionalArc],
        key_points: List[Tuple[float, str]]
    ) -> bool:
        """Check if arcs match key points of a pattern"""
        
        if not arcs:
            return False
        
        total_duration = arcs[-1].end_time
        matches = 0
        
        for time_pct, expected_emotion in key_points:
            target_time = time_pct * total_duration
            
            # Find arc at target time
            for arc in arcs:
                if arc.start_time <= target_time <= arc.end_time:
                    # Check if emotion roughly matches
                    if (arc.start_emotion == expected_emotion or 
                        arc.end_emotion == expected_emotion):
                        matches += 1
                    break
        
        # Return true if at least 60% of key points match
        return matches >= len(key_points) * 0.6
    
    def _evaluate_arc_quality(
        self,
        arcs: List[EmotionalArc],
        valence: np.ndarray,
        arousal: np.ndarray,
        platform: str,
        content_type: str
    ) -> Dict[str, Any]:
        """Evaluate overall arc quality"""
        
        if not arcs:
            return {'score': 0.0, 'factors': {}}
        
        # Quality factors
        factors = {}
        
        # 1. Arc clarity (how well-defined are the arcs)
        arc_qualities = [arc.quality_score for arc in arcs]
        factors['clarity'] = np.mean(arc_qualities) if arc_qualities else 0.0
        
        # 2. Emotional range
        factors['emotional_range'] = np.ptp(valence) * 0.5 + np.ptp(arousal) * 0.5
        
        # 3. Pacing (not too many or too few arcs)
        total_duration = arcs[-1].end_time
        arcs_per_minute = len(arcs) / (total_duration / 60) if total_duration > 0 else 0
        if 2 <= arcs_per_minute <= 6:
            factors['pacing'] = 1.0
        else:
            factors['pacing'] = 0.5
        
        # 4. Platform alignment
        platform_prefs = self.platform_arc_preferences.get(
            platform, 
            {'key_moment_density': 'medium'}
        )
        
        if platform_prefs['key_moment_density'] == 'high' and arcs_per_minute > 4:
            factors['platform_fit'] = 1.0
        elif platform_prefs['key_moment_density'] == 'low' and arcs_per_minute < 3:
            factors['platform_fit'] = 1.0
        else:
            factors['platform_fit'] = 0.7
        
        # 5. Ending strength
        last_arc_quality = arcs[-1].quality_score if arcs else 0.0
        factors['ending_strength'] = last_arc_quality
        
        # Calculate overall score
        overall_score = np.mean(list(factors.values()))
        
        return {
            'score': overall_score,
            'factors': factors,
            'strengths': [k for k, v in factors.items() if v > 0.8],
            'weaknesses': [k for k, v in factors.items() if v < 0.5]
        }
    
    def _create_arc_visualization(
        self,
        valence: np.ndarray,
        arousal: np.ndarray,
        arcs: List[EmotionalArc]
    ) -> str:
        """Create visualization of emotional arc"""
        
        try:
            plt.figure(figsize=(10, 6))
            
            # Create time axis
            time_axis = np.arange(len(valence))
            
            # Plot valence and arousal
            plt.subplot(2, 1, 1)
            plt.plot(time_axis, valence, 'b-', label='Valence', linewidth=2)
            plt.fill_between(time_axis, valence, alpha=0.3)
            plt.ylabel('Valence')
            plt.ylim(-1, 1)
            plt.legend()
            plt.grid(True, alpha=0.3)
            
            # Mark arc boundaries
            for arc in arcs:
                plt.axvline(x=arc.start_time, color='gray', linestyle='--', alpha=0.5)
            
            plt.subplot(2, 1, 2)
            plt.plot(time_axis, arousal, 'r-', label='Arousal', linewidth=2)
            plt.fill_between(time_axis, arousal, alpha=0.3)
            plt.ylabel('Arousal')
            plt.xlabel('Time')
            plt.ylim(-1, 1)
            plt.legend()
            plt.grid(True, alpha=0.3)
            
            # Mark arc boundaries
            for arc in arcs:
                plt.axvline(x=arc.start_time, color='gray', linestyle='--', alpha=0.5)
            
            plt.tight_layout()
            
            # Convert to base64
            buffer = BytesIO()
            plt.savefig(buffer, format='png', dpi=100)
            buffer.seek(0)
            image_base64 = base64.b64encode(buffer.getvalue()).decode()
            plt.close()
            
            return f"data:image/png;base64,{image_base64}"
            
        except Exception as e:
            logger.error(f"Error creating visualization: {str(e)}")
            return ""
    
    def _generate_arc_suggestions(
        self,
        arcs: List[EmotionalArc],
        pattern_matches: List[Dict[str, Any]],
        platform: str,
        content_type: str
    ) -> List[str]:
        """Generate suggestions for improving emotional arc"""
        
        suggestions = []
        
        # Check if any successful patterns were matched
        if not pattern_matches:
            suggestions.append(
                "Consider following proven emotional arc patterns like 'Hero Journey' "
                "or 'Shock and Awe' for better engagement"
            )
        
        # Platform-specific suggestions
        if platform in self.platform_arc_preferences:
            prefs = self.platform_arc_preferences[platform]
            
            # Check arc density
            if arcs:
                total_duration = arcs[-1].end_time
                arcs_per_minute = len(arcs) / (total_duration / 60) if total_duration > 0 else 0
                
                if prefs['key_moment_density'] == 'high' and arcs_per_minute < 3:
                    suggestions.append(
                        f"{platform} favors more frequent emotional peaks - "
                        "consider adding more dynamic moments"
                    )
                elif prefs['key_moment_density'] == 'low' and arcs_per_minute > 5:
                    suggestions.append(
                        f"{platform} works better with fewer, stronger emotional moments"
                    )
        
        # Arc quality suggestions
        if arcs:
            low_quality_arcs = [arc for arc in arcs if arc.quality_score < 0.5]
            if len(low_quality_arcs) > len(arcs) * 0.3:
                suggestions.append(
                    "Several emotional transitions lack clarity - "
                    "consider stronger emotional contrasts"
                )
        
        # Ending suggestions
        if arcs and arcs[-1].quality_score < 0.7:
            suggestions.append(
                "The ending lacks emotional impact - consider a stronger "
                "resolution or memorable final moment"
            )
        
        return suggestions[:5]
    
    def _calculate_platform_alignment(
        self,
        overall_arc: str,
        arcs: List[EmotionalArc],
        platform: str
    ) -> float:
        """Calculate how well the arc aligns with platform preferences"""
        
        if platform not in self.platform_arc_preferences:
            return 0.5
        
        prefs = self.platform_arc_preferences[platform]
        alignment_score = 0.0
        
        # Check if overall arc matches preferences
        if overall_arc in prefs.get('preferred_arcs', []):
            alignment_score += 0.5
        
        # Check pacing alignment
        if arcs:
            total_duration = arcs[-1].end_time
            arcs_per_minute = len(arcs) / (total_duration / 60) if total_duration > 0 else 0
            
            expected_density = {
                'high': 5,
                'medium': 3,
                'low': 1.5
            }
            
            expected = expected_density.get(prefs['key_moment_density'], 3)
            density_diff = abs(arcs_per_minute - expected) / expected
            
            if density_diff < 0.3:
                alignment_score += 0.5
            elif density_diff < 0.5:
                alignment_score += 0.3
            else:
                alignment_score += 0.1
        
        return min(1.0, alignment_score)
    
    def _calculate_arc_viral_potential(
        self,
        arcs: List[EmotionalArc],
        pattern_matches: List[Dict[str, Any]],
        arc_quality: Dict[str, Any]
    ) -> float:
        """Calculate overall viral potential based on emotional arc"""
        
        if not arcs:
            return 0.0
        
        # Base score from individual arcs
        arc_scores = [arc.viral_potential for arc in arcs]
        base_score = np.mean(arc_scores) if arc_scores else 0.0
        
        # Pattern match bonus
        pattern_bonus = 0.0
        if pattern_matches:
            best_match = pattern_matches[0]
            pattern_bonus = best_match['success_rate'] * best_match['confidence'] * 0.3
        
        # Quality multiplier
        quality_multiplier = arc_quality['score']
        
        # Calculate final score
        viral_potential = (base_score + pattern_bonus) * quality_multiplier
        
        return min(1.0, viral_potential)
    
    def _identify_arc_key_moments(
        self,
        arcs: List[EmotionalArc],
        emotion_sequence: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Identify key moments within the emotional arc"""
        
        key_moments = []
        
        for arc in arcs:
            # Find peak intensity within arc
            if arc.intensity_curve:
                peak_idx = np.argmax(arc.intensity_curve)
                peak_time = arc.start_time + peak_idx
                
                key_moments.append({
                    'timestamp': peak_time,
                    'type': 'emotional_peak',
                    'arc_type': arc.arc_type,
                    'emotion': arc.end_emotion,
                    'importance': arc.viral_potential,
                    'description': f"{arc.arc_type} peak at {peak_time:.1f}s"
                })
        
        # Sort by importance
        key_moments.sort(key=lambda x: x['importance'], reverse=True)
        
        return key_moments[:10]  # Top 10 moments
    
    def _analyze_pacing(
        self,
        arcs: List[EmotionalArc],
        valence: np.ndarray,
        arousal: np.ndarray
    ) -> Dict[str, Any]:
        """Analyze emotional pacing throughout video"""
        
        if not arcs:
            return {'quality': 'no_data', 'description': 'No arcs to analyze'}
        
        # Calculate arc durations
        arc_durations = [arc.end_time - arc.start_time for arc in arcs]
        
        # Analyze pacing patterns
        pacing_info = {
            'total_arcs': len(arcs),
            'average_arc_duration': np.mean(arc_durations),
            'arc_duration_variance': np.std(arc_durations),
            'shortest_arc': min(arc_durations),
            'longest_arc': max(arc_durations)
        }
        
        # Determine pacing quality
        if pacing_info['arc_duration_variance'] < 5:
            pacing_quality = 'consistent'
            description = "Steady, predictable pacing"
        elif pacing_info['arc_duration_variance'] < 10:
            pacing_quality = 'varied'
            description = "Good variation in pacing"
        else:
            pacing_quality = 'erratic'
            description = "Highly variable pacing - may feel disjointed"
        
        # Check for acceleration/deceleration
        if len(arc_durations) > 3:
            first_half = arc_durations[:len(arc_durations)//2]
            second_half = arc_durations[len(arc_durations)//2:]
            
            if np.mean(second_half) < np.mean(first_half) * 0.7:
                pacing_quality = 'accelerating'
                description = "Pacing accelerates - building energy"
            elif np.mean(second_half) > np.mean(first_half) * 1.3:
                pacing_quality = 'decelerating'
                description = "Pacing slows down - may lose energy"
        
        return {
            'quality': pacing_quality,
            'description': description,
            'metrics': pacing_info,
            'recommendation': self._get_pacing_recommendation(pacing_quality)
        }
    
    def _get_pacing_recommendation(self, pacing_quality: str) -> str:
        """Get recommendation based on pacing quality"""
        
        recommendations = {
            'consistent': "Good consistent pacing - maintain this rhythm",
            'varied': "Excellent pacing variety keeps viewers engaged",
            'erratic': "Consider smoothing transitions between emotional moments",
            'accelerating': "Great building energy - ensure strong payoff",
            'decelerating': "Consider maintaining energy toward the end"
        }
        
        return recommendations.get(pacing_quality, "Monitor pacing for optimal engagement")
    
    def learn_from_performance(
        self,
        arcs: List[EmotionalArc],
        overall_arc: str,
        performance_metrics: Dict[str, float],
        platform: str
    ):
        """Learn from actual performance data"""
        
        # Store successful arc patterns
        if performance_metrics.get('engagement', 0) > 0.8:
            # Extract pattern
            key_points = []
            total_duration = arcs[-1].end_time if arcs else 1.0
            
            for arc in arcs:
                time_pct = arc.start_time / total_duration
                key_points.append((time_pct, arc.start_emotion))
            
            # Create new pattern
            new_pattern = ArcPattern(
                name=f"Learned_{overall_arc}_{platform}",
                description=f"High-performing pattern on {platform}",
                key_points=key_points,
                success_rate=performance_metrics['engagement'],
                platforms=[platform],
                content_types=[]
            )
            
            # Store in pattern database
            self.pattern_db.add_pattern(
                'emotional_arc',
                {
                    'pattern': new_pattern,
                    'performance': performance_metrics,
                    'platform': platform
                }
            )
            
            logger.info(f"Learned new successful arc pattern: {new_pattern.name}")