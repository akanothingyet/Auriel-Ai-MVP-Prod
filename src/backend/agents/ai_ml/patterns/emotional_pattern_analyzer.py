"""
Emotional Pattern Analyzer
=========================

Analyzes emotional patterns, sequences, peak moments, and audience reactions.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from dataclasses import dataclass
from datetime import datetime
import torch
import torch.nn as nn
import torch.nn.functional as F
from collections import defaultdict
import scipy.stats as stats
from scipy.signal import find_peaks, savgol_filter

from .pattern_types import (
    EmotionalPatternType, PatternMetadata, PatternCategory,
    PatternTypeRegistry
)


@dataclass
class EmotionalState:
    """Represents an emotional state at a point in time."""
    timestamp: float
    emotions: Dict[str, float]  # emotion_name -> intensity (0-1)
    valence: float  # Positive/negative (-1 to 1)
    arousal: float  # Energy level (0-1)
    dominance: float  # Control/submission (0-1)
    confidence: float


@dataclass
class EmotionalSequence:
    """Represents a sequence of emotional states."""
    start_time: float
    end_time: float
    states: List[EmotionalState]
    sequence_type: str
    peak_emotion: str
    peak_intensity: float
    avg_valence: float
    avg_arousal: float


class EmotionSequenceAnalyzer:
    """Analyzes sequences and progressions of emotions."""
    
    def __init__(self):
        self.model = EmotionTransformer()
        self.emotion_categories = {
            'joy': {'valence': 0.8, 'arousal': 0.7},
            'surprise': {'valence': 0.5, 'arousal': 0.8},
            'anger': {'valence': -0.7, 'arousal': 0.8},
            'sadness': {'valence': -0.8, 'arousal': 0.3},
            'fear': {'valence': -0.7, 'arousal': 0.7},
            'disgust': {'valence': -0.6, 'arousal': 0.5},
            'contempt': {'valence': -0.4, 'arousal': 0.4},
            'neutral': {'valence': 0.0, 'arousal': 0.3}
        }
        
    def analyze(self, emotional_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze emotional sequences in content."""
        results = {
            'emotion_sequences': [],
            'emotion_arcs': [],
            'transition_patterns': [],
            'emotional_journey': None
        }
        
        # Convert to emotional states
        states = self._create_emotional_states(emotional_data)
        
        if not states:
            return results
        
        # Detect emotion sequences
        results['emotion_sequences'] = self._detect_emotion_sequences(states)
        
        # Analyze emotion arcs
        results['emotion_arcs'] = self._analyze_emotion_arcs(states)
        
        # Find transition patterns
        results['transition_patterns'] = self._analyze_transitions(states)
        
        # Map overall emotional journey
        results['emotional_journey'] = self._map_emotional_journey(states)
        
        return results
    
    def _create_emotional_states(self, emotional_data: List[Dict[str, Any]]) -> List[EmotionalState]:
        """Convert raw emotion data to emotional states."""
        states = []
        
        for data in emotional_data:
            emotions = data.get('emotions', {})
            
            # Calculate VAD (Valence-Arousal-Dominance) model values
            valence = 0
            arousal = 0
            total_weight = 0
            
            for emotion, intensity in emotions.items():
                if emotion in self.emotion_categories:
                    cat = self.emotion_categories[emotion]
                    valence += cat['valence'] * intensity
                    arousal += cat['arousal'] * intensity
                    total_weight += intensity
            
            if total_weight > 0:
                valence /= total_weight
                arousal /= total_weight
            
            # Estimate dominance from emotion mix
            dominance = self._calculate_dominance(emotions)
            
            state = EmotionalState(
                timestamp=data.get('timestamp', 0),
                emotions=emotions,
                valence=valence,
                arousal=arousal,
                dominance=dominance,
                confidence=data.get('confidence', 0.8)
            )
            states.append(state)
        
        return sorted(states, key=lambda s: s.timestamp)
    
    def _calculate_dominance(self, emotions: Dict[str, float]) -> float:
        """Calculate dominance from emotion mix."""
        dominant_emotions = ['anger', 'disgust', 'contempt']
        submissive_emotions = ['fear', 'sadness']
        
        dominant_score = sum(emotions.get(e, 0) for e in dominant_emotions)
        submissive_score = sum(emotions.get(e, 0) for e in submissive_emotions)
        
        if dominant_score + submissive_score > 0:
            return dominant_score / (dominant_score + submissive_score)
        return 0.5  # Neutral dominance
    
    def _detect_emotion_sequences(self, states: List[EmotionalState]) -> List[EmotionalSequence]:
        """Detect meaningful emotion sequences."""
        sequences = []
        
        if len(states) < 3:
            return sequences
        
        # Use sliding window to find coherent sequences
        window_size = 5
        min_sequence_length = 3
        
        i = 0
        while i < len(states) - min_sequence_length:
            window_end = min(i + window_size, len(states))
            window_states = states[i:window_end]
            
            # Check if this forms a coherent sequence
            sequence = self._check_sequence_coherence(window_states)
            
            if sequence:
                sequences.append(sequence)
                # Skip ahead to avoid overlapping sequences
                i += len(sequence.states) - 1
            else:
                i += 1
        
        return sequences
    
    def _check_sequence_coherence(self, states: List[EmotionalState]) -> Optional[EmotionalSequence]:
        """Check if states form a coherent emotional sequence."""
        if len(states) < 3:
            return None
        
        # Get dominant emotion trajectory
        dominant_emotions = []
        intensities = []
        
        for state in states:
            if state.emotions:
                dominant = max(state.emotions.items(), key=lambda x: x[1])
                dominant_emotions.append(dominant[0])
                intensities.append(dominant[1])
        
        # Check for patterns
        sequence_type = None
        
        # Building sequence (increasing intensity)
        if all(intensities[i] <= intensities[i+1] * 1.1 for i in range(len(intensities)-1)):
            sequence_type = 'building'
        
        # Fading sequence (decreasing intensity)
        elif all(intensities[i] >= intensities[i+1] * 0.9 for i in range(len(intensities)-1)):
            sequence_type = 'fading'
        
        # Peak sequence (rise and fall)
        elif len(intensities) >= 3:
            peak_idx = np.argmax(intensities)
            if 0 < peak_idx < len(intensities) - 1:
                if intensities[0] < intensities[peak_idx] > intensities[-1]:
                    sequence_type = 'peak'
        
        # Oscillating sequence
        elif self._check_oscillation(intensities):
            sequence_type = 'oscillating'
        
        if sequence_type:
            peak_idx = np.argmax(intensities)
            return EmotionalSequence(
                start_time=states[0].timestamp,
                end_time=states[-1].timestamp,
                states=states,
                sequence_type=sequence_type,
                peak_emotion=dominant_emotions[peak_idx],
                peak_intensity=intensities[peak_idx],
                avg_valence=np.mean([s.valence for s in states]),
                avg_arousal=np.mean([s.arousal for s in states])
            )
        
        return None
    
    def _check_oscillation(self, values: List[float]) -> bool:
        """Check if values show oscillating pattern."""
        if len(values) < 4:
            return False
        
        # Count direction changes
        changes = 0
        for i in range(1, len(values) - 1):
            if (values[i] - values[i-1]) * (values[i+1] - values[i]) < 0:
                changes += 1
        
        return changes >= len(values) * 0.4  # At least 40% direction changes
    
    def _analyze_emotion_arcs(self, states: List[EmotionalState]) -> List[Dict[str, Any]]:
        """Analyze emotional arcs throughout content."""
        arcs = []
        
        if len(states) < 5:
            return arcs
        
        # Extract valence and arousal curves
        timestamps = [s.timestamp for s in states]
        valences = [s.valence for s in states]
        arousals = [s.arousal for s in states]
        
        # Smooth curves
        window_length = min(5, len(states))
        if window_length % 2 == 0:
            window_length += 1
            
        valence_smooth = savgol_filter(valences, window_length, 2)
        arousal_smooth = savgol_filter(arousals, window_length, 2)
        
        # Identify arc types based on start, middle, and end
        start_v, mid_v, end_v = valence_smooth[0], valence_smooth[len(valence_smooth)//2], valence_smooth[-1]
        start_a, mid_a, end_a = arousal_smooth[0], arousal_smooth[len(arousal_smooth)//2], arousal_smooth[-1]
        
        # Classic arc patterns
        if start_v > 0 and mid_v < -0.3 and end_v > 0:
            arcs.append({
                'type': 'man_in_hole',
                'description': 'Start positive, face adversity, recover',
                'strength': abs(mid_v - start_v) + abs(end_v - mid_v)
            })
        
        elif start_v < 0 and end_v > 0:
            arcs.append({
                'type': 'rags_to_riches',
                'description': 'Start negative, end positive',
                'strength': end_v - start_v
            })
        
        elif start_v > 0 and end_v < 0:
            arcs.append({
                'type': 'tragedy',
                'description': 'Start positive, end negative',
                'strength': start_v - end_v
            })
        
        # Arousal-based arcs
        if max(arousal_smooth) - min(arousal_smooth) > 0.5:
            peak_idx = np.argmax(arousal_smooth)
            arcs.append({
                'type': 'excitement_peak',
                'peak_time': timestamps[peak_idx],
                'peak_arousal': arousal_smooth[peak_idx],
                'buildup_time': timestamps[peak_idx] - timestamps[0]
            })
        
        return arcs
    
    def _analyze_transitions(self, states: List[EmotionalState]) -> List[Dict[str, Any]]:
        """Analyze emotional transition patterns."""
        transitions = []
        
        for i in range(1, len(states)):
            prev_state = states[i-1]
            curr_state = states[i]
            
            # Get dominant emotions
            prev_dominant = max(prev_state.emotions.items(), key=lambda x: x[1])[0] if prev_state.emotions else 'neutral'
            curr_dominant = max(curr_state.emotions.items(), key=lambda x: x[1])[0] if curr_state.emotions else 'neutral'
            
            if prev_dominant != curr_dominant:
                # Calculate transition metrics
                valence_change = curr_state.valence - prev_state.valence
                arousal_change = curr_state.arousal - prev_state.arousal
                
                transition_speed = np.sqrt(valence_change**2 + arousal_change**2)
                
                transitions.append({
                    'from_emotion': prev_dominant,
                    'to_emotion': curr_dominant,
                    'timestamp': curr_state.timestamp,
                    'valence_change': valence_change,
                    'arousal_change': arousal_change,
                    'speed': transition_speed,
                    'type': self._classify_transition(valence_change, arousal_change)
                })
        
        return transitions
    
    def _classify_transition(self, valence_change: float, arousal_change: float) -> str:
        """Classify emotional transition type."""
        if abs(valence_change) < 0.2 and abs(arousal_change) < 0.2:
            return 'subtle'
        elif valence_change > 0.5:
            return 'uplift'
        elif valence_change < -0.5:
            return 'downturn'
        elif arousal_change > 0.5:
            return 'intensification'
        elif arousal_change < -0.5:
            return 'calming'
        else:
            return 'shift'
    
    def _map_emotional_journey(self, states: List[EmotionalState]) -> Dict[str, Any]:
        """Map the overall emotional journey."""
        if not states:
            return {}
        
        journey = {
            'duration': states[-1].timestamp - states[0].timestamp,
            'start_emotion': None,
            'end_emotion': None,
            'peak_positive': None,
            'peak_negative': None,
            'volatility': 0,
            'overall_valence': 0,
            'overall_arousal': 0
        }
        
        # Identify start and end emotions
        if states[0].emotions:
            journey['start_emotion'] = max(states[0].emotions.items(), key=lambda x: x[1])[0]
        if states[-1].emotions:
            journey['end_emotion'] = max(states[-1].emotions.items(), key=lambda x: x[1])[0]
        
        # Find peaks
        valences = [s.valence for s in states]
        
        max_idx = np.argmax(valences)
        min_idx = np.argmin(valences)
        
        journey['peak_positive'] = {
            'timestamp': states[max_idx].timestamp,
            'emotion': max(states[max_idx].emotions.items(), key=lambda x: x[1])[0] if states[max_idx].emotions else None,
            'valence': valences[max_idx]
        }
        
        journey['peak_negative'] = {
            'timestamp': states[min_idx].timestamp,
            'emotion': max(states[min_idx].emotions.items(), key=lambda x: x[1])[0] if states[min_idx].emotions else None,
            'valence': valences[min_idx]
        }
        
        # Calculate volatility (emotional variability)
        journey['volatility'] = np.std(valences)
        
        # Overall metrics
        journey['overall_valence'] = np.mean(valences)
        journey['overall_arousal'] = np.mean([s.arousal for s in states])
        
        return journey


class EmotionalPeakAnalyzer:
    """Analyzes emotional peak moments and their characteristics."""
    
    def __init__(self):
        self.peak_threshold = 0.7  # Minimum intensity for peak
        self.model = PeakDetectionCNN()
        
    def analyze(self, emotional_states: List[EmotionalState]) -> Dict[str, Any]:
        """Analyze emotional peaks in content."""
        results = {
            'peaks': [],
            'valleys': [],
            'peak_patterns': [],
            'peak_distribution': None
        }
        
        if len(emotional_states) < 3:
            return results
        
        # Extract intensity curve
        intensities = []
        for state in emotional_states:
            max_intensity = max(state.emotions.values()) if state.emotions else 0
            intensities.append(max_intensity)
        
        # Find peaks and valleys
        peaks, peak_props = find_peaks(
            intensities,
            height=self.peak_threshold,
            prominence=0.2,
            distance=5  # Minimum 5 samples between peaks
        )
        
        valleys, valley_props = find_peaks(
            -np.array(intensities),
            prominence=0.2,
            distance=5
        )
        
        # Analyze each peak
        for i, peak_idx in enumerate(peaks):
            peak_state = emotional_states[peak_idx]
            results['peaks'].append(self._analyze_peak(
                peak_state,
                peak_idx,
                emotional_states,
                peak_props['prominences'][i]
            ))
        
        # Analyze valleys (emotional lows)
        for i, valley_idx in enumerate(valleys):
            valley_state = emotional_states[valley_idx]
            results['valleys'].append(self._analyze_valley(
                valley_state,
                valley_idx,
                emotional_states,
                valley_props['prominences'][i]
            ))
        
        # Find peak patterns
        if len(results['peaks']) >= 2:
            results['peak_patterns'] = self._find_peak_patterns(results['peaks'])
        
        # Analyze peak distribution
        results['peak_distribution'] = self._analyze_peak_distribution(
            results['peaks'],
            emotional_states
        )
        
        return results
    
    def _analyze_peak(self, peak_state: EmotionalState, peak_idx: int,
                     all_states: List[EmotionalState], prominence: float) -> Dict[str, Any]:
        """Analyze a single emotional peak."""
        # Find peak boundaries (where it starts rising and stops falling)
        start_idx = peak_idx
        end_idx = peak_idx
        
        # Find start of rise
        for i in range(peak_idx - 1, -1, -1):
            if i == 0 or self._get_max_intensity(all_states[i]) < self._get_max_intensity(all_states[i-1]):
                start_idx = i
                break
        
        # Find end of fall
        for i in range(peak_idx + 1, len(all_states)):
            if i == len(all_states) - 1 or self._get_max_intensity(all_states[i]) > self._get_max_intensity(all_states[i-1]):
                end_idx = i
                break
        
        # Get dominant emotion
        dominant_emotion = max(peak_state.emotions.items(), key=lambda x: x[1])
        
        peak_analysis = {
            'timestamp': peak_state.timestamp,
            'dominant_emotion': dominant_emotion[0],
            'intensity': dominant_emotion[1],
            'prominence': prominence,
            'duration': all_states[end_idx].timestamp - all_states[start_idx].timestamp,
            'buildup_time': peak_state.timestamp - all_states[start_idx].timestamp,
            'decay_time': all_states[end_idx].timestamp - peak_state.timestamp,
            'valence': peak_state.valence,
            'arousal': peak_state.arousal,
            'emotion_mix': peak_state.emotions
        }
        
        # Classify peak type
        peak_analysis['type'] = self._classify_peak(peak_analysis)
        
        return peak_analysis
    
    def _analyze_valley(self, valley_state: EmotionalState, valley_idx: int,
                       all_states: List[EmotionalState], prominence: float) -> Dict[str, Any]:
        """Analyze an emotional valley (low point)."""
        valley_analysis = {
            'timestamp': valley_state.timestamp,
            'valence': valley_state.valence,
            'arousal': valley_state.arousal,
            'prominence': prominence,
            'emotions': valley_state.emotions
        }
        
        # Determine valley type
        if valley_state.valence < -0.5:
            valley_analysis['type'] = 'negative_valley'
        elif valley_state.arousal < 0.3:
            valley_analysis['type'] = 'calm_valley'
        else:
            valley_analysis['type'] = 'neutral_valley'
        
        return valley_analysis
    
    def _get_max_intensity(self, state: EmotionalState) -> float:
        """Get maximum emotion intensity from state."""
        return max(state.emotions.values()) if state.emotions else 0
    
    def _classify_peak(self, peak_analysis: Dict[str, Any]) -> str:
        """Classify the type of emotional peak."""
        emotion = peak_analysis['dominant_emotion']
        buildup_ratio = peak_analysis['buildup_time'] / (peak_analysis['duration'] + 1e-6)
        
        if emotion in ['joy', 'surprise'] and peak_analysis['arousal'] > 0.7:
            return 'excitement_peak'
        elif emotion in ['anger', 'fear'] and peak_analysis['intensity'] > 0.8:
            return 'tension_peak'
        elif emotion == 'sadness' and peak_analysis['valence'] < -0.5:
            return 'emotional_low'
        elif buildup_ratio > 0.7:
            return 'slow_burn_peak'
        elif buildup_ratio < 0.3:
            return 'sudden_peak'
        else:
            return 'balanced_peak'
    
    def _find_peak_patterns(self, peaks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Find patterns in emotional peaks."""
        patterns = []
        
        # Check for escalating peaks
        intensities = [p['intensity'] for p in peaks]
        if all(intensities[i] <= intensities[i+1] for i in range(len(intensities)-1)):
            patterns.append({
                'type': 'escalating_peaks',
                'peak_count': len(peaks),
                'intensity_range': [min(intensities), max(intensities)]
            })
        
        # Check for regular peak spacing
        if len(peaks) >= 3:
            intervals = []
            for i in range(1, len(peaks)):
                intervals.append(peaks[i]['timestamp'] - peaks[i-1]['timestamp'])
            
            cv = np.std(intervals) / (np.mean(intervals) + 1e-6)  # Coefficient of variation
            
            if cv < 0.3:  # Low variation in spacing
                patterns.append({
                    'type': 'regular_peaks',
                    'avg_interval': np.mean(intervals),
                    'regularity': 1 - cv
                })
        
        # Check for emotion consistency
        emotions = [p['dominant_emotion'] for p in peaks]
        emotion_counts = defaultdict(int)
        for emotion in emotions:
            emotion_counts[emotion] += 1
        
        dominant_peak_emotion = max(emotion_counts.items(), key=lambda x: x[1])
        if dominant_peak_emotion[1] / len(peaks) > 0.6:
            patterns.append({
                'type': 'consistent_peak_emotion',
                'emotion': dominant_peak_emotion[0],
                'consistency': dominant_peak_emotion[1] / len(peaks)
            })
        
        return patterns
    
    def _analyze_peak_distribution(self, peaks: List[Dict[str, Any]], 
                                 all_states: List[EmotionalState]) -> Dict[str, Any]:
        """Analyze how peaks are distributed throughout content."""
        if not peaks or not all_states:
            return {}
        
        total_duration = all_states[-1].timestamp - all_states[0].timestamp
        
        distribution = {
            'total_peaks': len(peaks),
            'peak_density': len(peaks) / (total_duration + 1e-6),
            'coverage': sum(p['duration'] for p in peaks) / total_duration,
            'front_loaded': False,
            'back_loaded': False,
            'evenly_distributed': False
        }
        
        if len(peaks) >= 2:
            # Check distribution pattern
            midpoint = total_duration / 2
            front_peaks = sum(1 for p in peaks if p['timestamp'] < midpoint)
            back_peaks = len(peaks) - front_peaks
            
            if front_peaks > back_peaks * 1.5:
                distribution['front_loaded'] = True
            elif back_peaks > front_peaks * 1.5:
                distribution['back_loaded'] = True
            else:
                distribution['evenly_distributed'] = True
        
        return distribution


class AudienceReactionPredictor:
    """Predicts audience emotional reactions to content."""
    
    def __init__(self):
        self.model = ReactionPredictionLSTM()
        self.reaction_mappings = {
            'joy': ['happiness', 'laughter', 'smile'],
            'sadness': ['tears', 'empathy', 'melancholy'],
            'surprise': ['shock', 'amazement', 'gasp'],
            'fear': ['tension', 'anxiety', 'suspense'],
            'anger': ['frustration', 'indignation', 'outrage']
        }
        
    def predict(self, emotional_journey: Dict[str, Any], 
                peaks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Predict audience reactions based on emotional patterns."""
        predictions = {
            'likely_reactions': [],
            'engagement_moments': [],
            'share_triggers': [],
            'comment_triggers': []
        }
        
        # Predict reactions to peaks
        for peak in peaks:
            reaction = self._predict_peak_reaction(peak)
            predictions['likely_reactions'].append(reaction)
            
            # Check if peak is an engagement moment
            if peak['intensity'] > 0.8 and peak['prominence'] > 0.3:
                predictions['engagement_moments'].append({
                    'timestamp': peak['timestamp'],
                    'type': peak['type'],
                    'predicted_action': self._predict_engagement_action(peak)
                })
        
        # Identify share triggers
        predictions['share_triggers'] = self._identify_share_triggers(
            emotional_journey, peaks
        )
        
        # Identify comment triggers
        predictions['comment_triggers'] = self._identify_comment_triggers(peaks)
        
        return predictions
    
    def _predict_peak_reaction(self, peak: Dict[str, Any]) -> Dict[str, Any]:
        """Predict audience reaction to an emotional peak."""
        emotion = peak['dominant_emotion']
        intensity = peak['intensity']
        
        reaction = {
            'timestamp': peak['timestamp'],
            'primary_emotion': emotion,
            'likely_reactions': []
        }
        
        # Get likely reactions based on emotion
        if emotion in self.reaction_mappings:
            base_reactions = self.reaction_mappings[emotion]
            
            # Adjust based on intensity
            if intensity > 0.9:
                reaction['likely_reactions'] = [f"intense_{r}" for r in base_reactions]
            elif intensity > 0.7:
                reaction['likely_reactions'] = base_reactions
            else:
                reaction['likely_reactions'] = [f"mild_{r}" for r in base_reactions]
        
        # Add reaction probability
        reaction['probability'] = min(intensity * 1.1, 1.0)
        
        return reaction
    
    def _predict_engagement_action(self, peak: Dict[str, Any]) -> str:
        """Predict what engagement action a peak might trigger."""
        emotion = peak['dominant_emotion']
        peak_type = peak['type']
        
        if emotion == 'joy' and peak['intensity'] > 0.85:
            return 'like_and_share'
        elif emotion == 'surprise' and peak_type == 'sudden_peak':
            return 'replay_moment'
        elif emotion in ['anger', 'sadness'] and peak['valence'] < -0.5:
            return 'comment_opinion'
        elif peak_type == 'excitement_peak':
            return 'share_excitement'
        else:
            return 'general_engagement'
    
    def _identify_share_triggers(self, journey: Dict[str, Any], 
                               peaks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify moments likely to trigger sharing."""
        triggers = []
        
        # High emotional volatility can trigger sharing
        if journey.get('volatility', 0) > 0.4:
            triggers.append({
                'type': 'emotional_rollercoaster',
                'description': 'High emotional variety keeps viewers engaged',
                'share_likelihood': 0.7
            })
        
        # Positive ending after negative journey
        if (journey.get('overall_valence', 0) < 0 and 
            journey.get('end_emotion') in ['joy', 'surprise']):
            triggers.append({
                'type': 'redemptive_arc',
                'description': 'Positive ending after struggle resonates',
                'share_likelihood': 0.8
            })
        
        # Multiple excitement peaks
        excitement_peaks = [p for p in peaks if p.get('type') == 'excitement_peak']
        if len(excitement_peaks) >= 2:
            triggers.append({
                'type': 'multiple_highs',
                'description': 'Multiple exciting moments increase shareability',
                'share_likelihood': 0.75
            })
        
        return triggers
    
    def _identify_comment_triggers(self, peaks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Identify moments likely to trigger comments."""
        triggers = []
        
        for peak in peaks:
            # Controversial emotions trigger comments
            if peak['dominant_emotion'] in ['anger', 'disgust', 'contempt']:
                triggers.append({
                    'timestamp': peak['timestamp'],
                    'type': 'controversial_moment',
                    'emotion': peak['dominant_emotion'],
                    'comment_likelihood': 0.8
                })
            
            # Sudden emotional shifts trigger reactions
            elif peak.get('type') == 'sudden_peak':
                triggers.append({
                    'timestamp': peak['timestamp'],
                    'type': 'surprising_moment',
                    'emotion': peak['dominant_emotion'],
                    'comment_likelihood': 0.6
                })
        
        return triggers


class EmotionalPatternAnalyzer:
    """Main emotional pattern analyzer combining all components."""
    
    def __init__(self):
        self.sequence_analyzer = EmotionSequenceAnalyzer()
        self.peak_analyzer = EmotionalPeakAnalyzer()
        self.reaction_predictor = AudienceReactionPredictor()
        
    def analyze(self, emotion_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze all emotional patterns in content."""
        results = {
            'sequences': {},
            'peaks': {},
            'audience_reactions': {},
            'emotional_insights': []
        }
        
        # Analyze emotion sequences
        sequence_results = self.sequence_analyzer.analyze(emotion_data)
        results['sequences'] = sequence_results
        
        # Create emotional states for peak analysis
        states = self.sequence_analyzer._create_emotional_states(emotion_data)
        
        # Analyze peaks
        peak_results = self.peak_analyzer.analyze(states)
        results['peaks'] = peak_results
        
        # Predict audience reactions
        if sequence_results.get('emotional_journey') and peak_results.get('peaks'):
            results['audience_reactions'] = self.reaction_predictor.predict(
                sequence_results['emotional_journey'],
                peak_results['peaks']
            )
        
        # Generate insights
        results['emotional_insights'] = self._generate_emotional_insights(results)
        
        return results
    
    def _generate_emotional_insights(self, analysis_results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate actionable insights from emotional analysis."""
        insights = []
        
        # Sequence insights
        sequences = analysis_results.get('sequences', {})
        if sequences.get('emotion_sequences'):
            for seq in sequences['emotion_sequences']:
                if seq.sequence_type == 'building' and seq.peak_intensity > 0.8:
                    insights.append({
                        'type': 'emotional_buildup',
                        'timestamp': seq.start_time,
                        'duration': seq.end_time - seq.start_time,
                        'insight': f"Strong {seq.peak_emotion} buildup creates anticipation",
                        'recommendation': "Ensure payoff matches the buildup intensity"
                    })
        
        # Peak insights
        peaks = analysis_results.get('peaks', {})
        if peaks.get('peak_distribution'):
            dist = peaks['peak_distribution']
            if dist.get('front_loaded'):
                insights.append({
                    'type': 'peak_distribution',
                    'insight': "Emotional peaks concentrated in first half",
                    'recommendation': "Consider saving some peaks for later to maintain engagement"
                })
            elif dist.get('back_loaded'):
                insights.append({
                    'type': 'peak_distribution',
                    'insight': "Building to emotional climax in second half",
                    'recommendation': "Ensure early content maintains interest during buildup"
                })
        
        # Journey insights
        journey = sequences.get('emotional_journey', {})
        if journey:
            if journey.get('volatility', 0) > 0.5:
                insights.append({
                    'type': 'emotional_volatility',
                    'insight': "High emotional volatility detected",
                    'recommendation': "Emotional roller coaster can increase engagement and shares"
                })
            
            if journey.get('overall_valence', 0) < -0.3:
                insights.append({
                    'type': 'negative_tone',
                    'insight': "Overall negative emotional tone",
                    'recommendation': "Consider adding positive moments for balance unless intentional"
                })
        
        # Reaction insights
        reactions = analysis_results.get('audience_reactions', {})
        if reactions.get('share_triggers'):
            for trigger in reactions['share_triggers']:
                if trigger['share_likelihood'] > 0.7:
                    insights.append({
                        'type': 'share_trigger',
                        'trigger_type': trigger['type'],
                        'insight': trigger['description'],
                        'share_potential': trigger['share_likelihood']
                    })
        
        return insights
    
    def create_pattern_metadata(self, pattern_data: Dict[str, Any], pattern_id: str) -> PatternMetadata:
        """Create pattern metadata for storage."""
        # Determine subcategory
        if 'sequence_type' in pattern_data:
            subcategory = EmotionalPatternType.EMOTION_SEQUENCE.value
        elif 'peak_type' in pattern_data:
            subcategory = EmotionalPatternType.PEAK_MOMENT.value
        elif 'arc_type' in pattern_data:
            subcategory = EmotionalPatternType.EMOTION_ARC.value
        else:
            subcategory = EmotionalPatternType.AUDIENCE_REACTION.value
        
        return PatternMetadata(
            pattern_id=pattern_id,
            category=PatternCategory.EMOTIONAL,
            subcategory=subcategory,
            name=pattern_data.get('name', 'Emotional Pattern'),
            description=pattern_data.get('description', ''),
            platforms=pattern_data.get('platforms', ['tiktok', 'instagram', 'youtube']),
            content_types=pattern_data.get('content_types', ['general']),
            success_metrics={
                'engagement_score': pattern_data.get('engagement_score', 0.5),
                'emotional_impact': pattern_data.get('emotional_impact', 0.5),
                'audience_resonance': pattern_data.get('audience_resonance', 0.5)
            },
            tags=pattern_data.get('tags', []),
            confidence_score=pattern_data.get('confidence', 0.7)
        )


# Neural network models for emotional analysis
class EmotionTransformer(nn.Module):
    """Transformer model for emotion sequence analysis."""
    
    def __init__(self, d_model=128, nhead=8, num_layers=4):
        super(EmotionTransformer, self).__init__()
        self.transformer = nn.TransformerEncoder(
            nn.TransformerEncoderLayer(d_model, nhead),
            num_layers
        )
        self.emotion_embedding = nn.Embedding(8, d_model)  # 8 basic emotions
        self.output_projection = nn.Linear(d_model, 16)
        
    def forward(self, x):
        # x shape: (seq_len, batch_size, n_emotions)
        embedded = self.emotion_embedding(x.argmax(dim=-1))
        output = self.transformer(embedded)
        return self.output_projection(output)


class PeakDetectionCNN(nn.Module):
    """CNN for detecting emotional peaks."""
    
    def __init__(self, input_channels=3, hidden_channels=32):
        super(PeakDetectionCNN, self).__init__()
        self.conv1 = nn.Conv1d(input_channels, hidden_channels, kernel_size=5, padding=2)
        self.conv2 = nn.Conv1d(hidden_channels, hidden_channels, kernel_size=3, padding=1)
        self.conv3 = nn.Conv1d(hidden_channels, 1, kernel_size=1)
        
    def forward(self, x):
        # x shape: (batch_size, channels, seq_len)
        x = F.relu(self.conv1(x))
        x = F.relu(self.conv2(x))
        x = torch.sigmoid(self.conv3(x))
        return x.squeeze(1)


class ReactionPredictionLSTM(nn.Module):
    """LSTM for predicting audience reactions."""
    
    def __init__(self, input_size=16, hidden_size=64, num_layers=2):
        super(ReactionPredictionLSTM, self).__init__()
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, batch_first=True)
        self.reaction_head = nn.Linear(hidden_size, 10)  # 10 reaction types
        
    def forward(self, x):
        lstm_out, _ = self.lstm(x)
        reactions = self.reaction_head(lstm_out[:, -1, :])
        return torch.sigmoid(reactions)