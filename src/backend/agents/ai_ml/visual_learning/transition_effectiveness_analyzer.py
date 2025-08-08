"""
Transition Effectiveness Analyzer
================================

Analyzes transition patterns and their effectiveness in driving engagement.
Learns which types of transitions (cuts, fades, wipes, etc.) work best
for different content types and platforms.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class TransitionEffectivenessAnalyzer:
    """Analyzes transition patterns and their effectiveness."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize transition effectiveness analyzer."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize analysis components
        self.transition_classifier = self._init_transition_classifier(model_path)
        self.transition_detector = TransitionDetector()
        self.timing_analyzer = TransitionTimingAnalyzer()
        self.effectiveness_predictor = TransitionEffectivenessPredictor()
        
        # Learning data
        self.transition_effectiveness = defaultdict(list)
        self.platform_preferences = {}
        
    def _init_transition_classifier(self, model_path: Optional[str]) -> nn.Module:
        """Initialize transition classification model."""
        model = TransitionClassificationNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded transition model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def analyze_transition_effectiveness(self, frames: List[np.ndarray],
                                       engagement_data: Optional[Dict[str, float]] = None,
                                       platform: str = 'general') -> Dict[str, Any]:
        """Analyze transition effectiveness across frames."""
        analysis = {
            'detected_transitions': [],
            'transition_types': {},
            'timing_analysis': {},
            'effectiveness_scores': {},
            'platform_optimization': {},
            'recommendations': []
        }
        
        try:
            if len(frames) < 2:
                logger.warning("Need at least 2 frames for transition analysis")
                return analysis
            
            # Detect transitions
            detected_transitions = self.transition_detector.detect_transitions(frames)
            analysis['detected_transitions'] = detected_transitions
            
            # Classify transition types
            transition_types = self._classify_transition_types(frames, detected_transitions)
            analysis['transition_types'] = transition_types
            
            # Analyze timing
            timing_analysis = self.timing_analyzer.analyze_timing(detected_transitions, frames)
            analysis['timing_analysis'] = timing_analysis
            
            # Calculate effectiveness scores
            effectiveness_scores = self._calculate_effectiveness_scores(
                detected_transitions, transition_types, platform
            )
            analysis['effectiveness_scores'] = effectiveness_scores
            
            # Platform optimization
            platform_optimization = self._analyze_platform_optimization(
                transition_types, platform
            )
            analysis['platform_optimization'] = platform_optimization
            
            # Generate recommendations
            recommendations = self._generate_transition_recommendations(
                analysis, platform
            )
            analysis['recommendations'] = recommendations
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(analysis, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in transition effectiveness analysis: {e}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _classify_transition_types(self, frames: List[np.ndarray], 
                                 detected_transitions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Classify types of transitions detected."""
        transition_classification = {
            'types_detected': [],
            'type_counts': defaultdict(int),
            'type_confidences': {},
            'transition_sequence': []
        }
        
        for transition in detected_transitions:
            frame_idx = transition['frame_index']
            
            if frame_idx < len(frames) - 1:
                # Extract features for classification
                features = self._extract_transition_features(
                    frames[frame_idx], frames[frame_idx + 1], transition
                )
                features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
                
                # Classify transition
                with torch.no_grad():
                    prediction = self.transition_classifier(features_tensor)
                    transition_probs = torch.softmax(prediction, dim=1)
                
                # Decode predictions
                transition_types = [
                    'cut', 'fade_in', 'fade_out', 'dissolve', 'wipe_left', 'wipe_right',
                    'wipe_up', 'wipe_down', 'zoom_in', 'zoom_out', 'push', 'slide'
                ]
                
                probs = transition_probs.squeeze().cpu().numpy()
                top_idx = np.argmax(probs)
                
                if top_idx < len(transition_types):
                    predicted_type = transition_types[top_idx]
                    confidence = float(probs[top_idx])
                    
                    transition_classification['types_detected'].append({
                        'frame_index': frame_idx,
                        'type': predicted_type,
                        'confidence': confidence
                    })
                    
                    transition_classification['type_counts'][predicted_type] += 1
                    transition_classification['transition_sequence'].append(predicted_type)
                    
                    if predicted_type not in transition_classification['type_confidences']:
                        transition_classification['type_confidences'][predicted_type] = []
                    transition_classification['type_confidences'][predicted_type].append(confidence)
        
        # Calculate average confidences
        for trans_type, confidences in transition_classification['type_confidences'].items():
            transition_classification['type_confidences'][trans_type] = float(np.mean(confidences))
        
        return transition_classification
    
    def _extract_transition_features(self, frame1: np.ndarray, frame2: np.ndarray,
                                   transition_data: Dict[str, Any]) -> List[float]:
        """Extract features for transition classification."""
        features = []
        
        # Convert to grayscale for analysis
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Frame difference features
        diff = cv2.absdiff(gray1, gray2)
        features.extend([
            float(np.mean(diff) / 255.0),
            float(np.std(diff) / 255.0),
            float(np.max(diff) / 255.0),
            float(np.sum(diff > 50) / diff.size)  # Significant change ratio
        ])
        
        # Brightness change features
        brightness1 = np.mean(gray1) / 255.0
        brightness2 = np.mean(gray2) / 255.0
        brightness_change = brightness2 - brightness1
        features.extend([
            float(brightness1),
            float(brightness2),
            float(brightness_change),
            float(abs(brightness_change))
        ])
        
        # Edge features
        edges1 = cv2.Canny(gray1, 50, 150)
        edges2 = cv2.Canny(gray2, 50, 150)
        edge_diff = cv2.absdiff(edges1, edges2)
        features.extend([
            float(np.sum(edges1 > 0) / edges1.size),
            float(np.sum(edges2 > 0) / edges2.size),
            float(np.sum(edge_diff > 0) / edge_diff.size)
        ])
        
        # Spatial distribution features
        h, w = gray1.shape
        
        # Quadrant analysis
        quadrants1 = [
            gray1[:h//2, :w//2], gray1[:h//2, w//2:],
            gray1[h//2:, :w//2], gray1[h//2:, w//2:]
        ]
        quadrants2 = [
            gray2[:h//2, :w//2], gray2[:h//2, w//2:],
            gray2[h//2:, :w//2], gray2[h//2:, w//2:]
        ]
        
        quadrant_changes = []
        for q1, q2 in zip(quadrants1, quadrants2):
            change = abs(np.mean(q1) - np.mean(q2)) / 255.0
            quadrant_changes.append(change)
        
        features.extend(quadrant_changes)
        
        # Directional features (for wipe detection)
        # Horizontal differences
        h_diff1 = np.mean(np.abs(np.diff(gray1, axis=1)))
        h_diff2 = np.mean(np.abs(np.diff(gray2, axis=1)))
        # Vertical differences
        v_diff1 = np.mean(np.abs(np.diff(gray1, axis=0)))
        v_diff2 = np.mean(np.abs(np.diff(gray2, axis=0)))
        
        features.extend([
            float(h_diff1 / 255.0),
            float(h_diff2 / 255.0),
            float(v_diff1 / 255.0),
            float(v_diff2 / 255.0)
        ])
        
        # Transition metadata features
        features.extend([
            transition_data.get('intensity', 0.0),
            transition_data.get('smoothness', 0.0)
        ])
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _calculate_effectiveness_scores(self, detected_transitions: List[Dict[str, Any]],
                                      transition_types: Dict[str, Any],
                                      platform: str) -> Dict[str, float]:
        """Calculate effectiveness scores for transitions."""
        effectiveness = {
            'overall_transition_quality': 0.0,
            'type_effectiveness': {},
            'timing_effectiveness': 0.0,
            'platform_alignment': 0.0
        }
        
        if not detected_transitions:
            return effectiveness
        
        # Overall transition quality
        qualities = [t.get('quality', 0.5) for t in detected_transitions]
        effectiveness['overall_transition_quality'] = float(np.mean(qualities))
        
        # Type effectiveness
        type_counts = transition_types.get('type_counts', {})
        type_confidences = transition_types.get('type_confidences', {})
        
        for trans_type, count in type_counts.items():
            confidence = type_confidences.get(trans_type, 0.5)
            historical_effectiveness = self._get_historical_effectiveness(trans_type, platform)
            
            # Combine confidence and historical data
            type_score = (confidence * 0.4 + historical_effectiveness * 0.6)
            effectiveness['type_effectiveness'][trans_type] = float(type_score)
        
        # Timing effectiveness
        timing_scores = [t.get('timing_score', 0.5) for t in detected_transitions]
        effectiveness['timing_effectiveness'] = float(np.mean(timing_scores))
        
        # Platform alignment
        platform_alignment = self._calculate_platform_alignment(transition_types, platform)
        effectiveness['platform_alignment'] = float(platform_alignment)
        
        return effectiveness
    
    def _get_historical_effectiveness(self, transition_type: str, platform: str) -> float:
        """Get historical effectiveness for transition type."""
        key = f"{platform}_{transition_type}"
        data = self.transition_effectiveness.get(key, [])
        
        if data:
            recent_data = data[-20:]  # Use recent data
            return float(np.mean([entry['engagement'] for entry in recent_data]))
        
        # Default effectiveness scores
        defaults = {
            'cut': 0.7,
            'fade_in': 0.6,
            'fade_out': 0.6,
            'dissolve': 0.5,
            'wipe_left': 0.4,
            'wipe_right': 0.4,
            'wipe_up': 0.3,
            'wipe_down': 0.3,
            'zoom_in': 0.6,
            'zoom_out': 0.6,
            'push': 0.5,
            'slide': 0.5
        }
        
        return defaults.get(transition_type, 0.5)
    
    def _calculate_platform_alignment(self, transition_types: Dict[str, Any], platform: str) -> float:
        """Calculate how well transitions align with platform preferences."""
        platform_preferences = {
            'tiktok': {
                'preferred': ['cut', 'zoom_in', 'zoom_out'],
                'discouraged': ['dissolve', 'wipe_up', 'wipe_down']
            },
            'instagram': {
                'preferred': ['fade_in', 'fade_out', 'dissolve'],
                'discouraged': ['wipe_left', 'wipe_right']
            },
            'youtube': {
                'preferred': ['cut', 'fade_in', 'fade_out', 'dissolve'],
                'discouraged': ['wipe_up', 'wipe_down']
            }
        }
        
        prefs = platform_preferences.get(platform, platform_preferences['youtube'])
        type_counts = transition_types.get('type_counts', {})
        
        if not type_counts:
            return 0.5
        
        total_transitions = sum(type_counts.values())
        alignment_score = 0.0
        
        for trans_type, count in type_counts.items():
            weight = count / total_transitions
            
            if trans_type in prefs['preferred']:
                alignment_score += weight * 1.0
            elif trans_type in prefs['discouraged']:
                alignment_score += weight * 0.2
            else:
                alignment_score += weight * 0.6
        
        return alignment_score
    
    def _analyze_platform_optimization(self, transition_types: Dict[str, Any], 
                                     platform: str) -> Dict[str, Any]:
        """Analyze platform-specific optimization opportunities."""
        optimization = {
            'current_alignment': 0.0,
            'recommended_changes': [],
            'optimal_transitions': [],
            'transitions_to_avoid': []
        }
        
        # Current alignment
        alignment = self._calculate_platform_alignment(transition_types, platform)
        optimization['current_alignment'] = float(alignment)
        
        # Platform-specific recommendations
        if platform == 'tiktok':
            optimization['optimal_transitions'] = ['cut', 'zoom_in', 'zoom_out']
            optimization['transitions_to_avoid'] = ['dissolve', 'wipe_up', 'wipe_down']
            
            if alignment < 0.7:
                optimization['recommended_changes'].append({
                    'suggestion': 'Use more quick cuts and zoom transitions',
                    'priority': 'high',
                    'expected_improvement': 0.2
                })
        
        elif platform == 'instagram':
            optimization['optimal_transitions'] = ['fade_in', 'fade_out', 'dissolve']
            optimization['transitions_to_avoid'] = ['wipe_left', 'wipe_right']
            
            if alignment < 0.7:
                optimization['recommended_changes'].append({
                    'suggestion': 'Use more smooth fades and dissolves',
                    'priority': 'medium',
                    'expected_improvement': 0.15
                })
        
        elif platform == 'youtube':
            optimization['optimal_transitions'] = ['cut', 'fade_in', 'fade_out', 'dissolve']
            optimization['transitions_to_avoid'] = ['wipe_up', 'wipe_down']
            
            if alignment < 0.7:
                optimization['recommended_changes'].append({
                    'suggestion': 'Use professional cuts and fades',
                    'priority': 'medium',
                    'expected_improvement': 0.12
                })
        
        return optimization
    
    def _generate_transition_recommendations(self, analysis: Dict[str, Any], 
                                           platform: str) -> List[Dict[str, Any]]:
        """Generate transition improvement recommendations."""
        recommendations = []
        
        effectiveness_scores = analysis.get('effectiveness_scores', {})
        platform_optimization = analysis.get('platform_optimization', {})
        
        # Overall quality recommendations
        overall_quality = effectiveness_scores.get('overall_transition_quality', 0.5)
        if overall_quality < 0.6:
            recommendations.append({
                'category': 'transition_quality',
                'priority': 'high',
                'suggestion': 'Improve overall transition quality',
                'specific_actions': [
                    'Use smoother transitions',
                    'Ensure proper timing',
                    'Avoid jarring cuts',
                    'Match transition style to content'
                ],
                'expected_improvement': 0.2
            })
        
        # Platform alignment recommendations
        platform_alignment = effectiveness_scores.get('platform_alignment', 0.5)
        if platform_alignment < 0.7:
            platform_recs = platform_optimization.get('recommended_changes', [])
            for rec in platform_recs:
                recommendations.append({
                    'category': 'platform_alignment',
                    'priority': rec['priority'],
                    'suggestion': rec['suggestion'],
                    'specific_actions': [
                        f"Use {', '.join(platform_optimization.get('optimal_transitions', []))}",
                        f"Avoid {', '.join(platform_optimization.get('transitions_to_avoid', []))}"
                    ],
                    'expected_improvement': rec['expected_improvement']
                })
        
        # Timing recommendations
        timing_effectiveness = effectiveness_scores.get('timing_effectiveness', 0.5)
        if timing_effectiveness < 0.6:
            recommendations.append({
                'category': 'transition_timing',
                'priority': 'medium',
                'suggestion': 'Optimize transition timing',
                'specific_actions': [
                    'Match transitions to content rhythm',
                    'Use appropriate transition duration',
                    'Consider pacing and flow'
                ],
                'expected_improvement': 0.15
            })
        
        # Type-specific recommendations
        type_effectiveness = effectiveness_scores.get('type_effectiveness', {})
        low_performing_types = [
            trans_type for trans_type, score in type_effectiveness.items()
            if score < 0.5
        ]
        
        if low_performing_types:
            recommendations.append({
                'category': 'transition_types',
                'priority': 'low',
                'suggestion': f'Reconsider use of {", ".join(low_performing_types)}',
                'specific_actions': [
                    'Replace low-performing transitions',
                    'Use more effective transition types',
                    'Consider context when choosing transitions'
                ],
                'expected_improvement': 0.1
            })
        
        return recommendations
    
    def _learn_from_engagement(self, analysis: Dict[str, Any],
                             engagement_data: Dict[str, float],
                             platform: str):
        """Learn from engagement data to improve effectiveness predictions."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            
            # Learn from transition types
            transition_types = analysis.get('transition_types', {})
            types_detected = transition_types.get('types_detected', [])
            
            for transition_data in types_detected:
                trans_type = transition_data['type']
                confidence = transition_data['confidence']
                
                learning_entry = {
                    'engagement': engagement_score,
                    'confidence': confidence,
                    'timestamp': np.datetime64('now')
                }
                
                key = f"{platform}_{trans_type}"
                self.transition_effectiveness[key].append(learning_entry)
            
            # Update platform preferences
            self._update_platform_preferences(platform, engagement_score, transition_types)
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")
    
    def _update_platform_preferences(self, platform: str, engagement_score: float,
                                   transition_types: Dict[str, Any]):
        """Update platform-specific transition preferences."""
        if platform not in self.platform_preferences:
            self.platform_preferences[platform] = defaultdict(list)
        
        type_counts = transition_types.get('type_counts', {})
        total_transitions = sum(type_counts.values()) if type_counts else 1
        
        for trans_type, count in type_counts.items():
            usage_ratio = count / total_transitions
            
            self.platform_preferences[platform][trans_type].append({
                'engagement': engagement_score,
                'usage_ratio': usage_ratio,
                'timestamp': np.datetime64('now')
            })


class TransitionClassificationNet(nn.Module):
    """Neural network for transition type classification."""
    
    def __init__(self, input_dim: int = 32, num_transition_types: int = 12):
        super().__init__()
        
        self.network = nn.Sequential(
            nn.Linear(input_dim, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(64, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(32, 16),
            nn.BatchNorm1d(16),
            nn.ReLU(),
            
            nn.Linear(16, num_transition_types)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class TransitionDetector:
    """Detects transitions between frames."""
    
    def detect_transitions(self, frames: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Detect transitions in frame sequence."""
        transitions = []
        
        for i in range(1, len(frames)):
            transition_data = self._detect_single_transition(frames[i-1], frames[i], i)
            if transition_data['is_transition']:
                transitions.append(transition_data)
        
        return transitions
    
    def _detect_single_transition(self, frame1: np.ndarray, frame2: np.ndarray, 
                                frame_index: int) -> Dict[str, Any]:
        """Detect transition between two frames."""
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Calculate frame difference
        diff = cv2.absdiff(gray1, gray2)
        diff_mean = np.mean(diff)
        diff_std = np.std(diff)
        
        # Transition detection thresholds
        transition_threshold = 30.0
        is_transition = diff_mean > transition_threshold
        
        # Calculate transition characteristics
        intensity = min(1.0, diff_mean / 100.0)
        smoothness = 1.0 - (diff_std / (diff_mean + 1e-6))
        quality = self._assess_transition_quality(frame1, frame2, diff)
        
        return {
            'frame_index': frame_index,
            'is_transition': is_transition,
            'intensity': float(intensity),
            'smoothness': float(max(0.0, smoothness)),
            'quality': float(quality),
            'diff_mean': float(diff_mean),
            'timing_score': 0.5  # Will be calculated by timing analyzer
        }
    
    def _assess_transition_quality(self, frame1: np.ndarray, frame2: np.ndarray, 
                                 diff: np.ndarray) -> float:
        """Assess the quality of a detected transition."""
        # Quality based on smoothness and characteristics
        gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
        gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
        
        # Check for artifacts
        edges1 = cv2.Canny(gray1, 50, 150)
        edges2 = cv2.Canny(gray2, 50, 150)
        
        edge_consistency = 1.0 - abs(np.sum(edges1 > 0) - np.sum(edges2 > 0)) / max(1, np.sum(edges1 > 0) + np.sum(edges2 > 0))
        
        # Brightness consistency
        brightness_diff = abs(np.mean(gray1) - np.mean(gray2)) / 255.0
        brightness_quality = 1.0 - min(1.0, brightness_diff * 2)
        
        # Overall quality
        quality = (edge_consistency * 0.6 + brightness_quality * 0.4)
        return max(0.0, min(1.0, quality))


class TransitionTimingAnalyzer:
    """Analyzes timing aspects of transitions."""
    
    def analyze_timing(self, transitions: List[Dict[str, Any]], 
                      frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze timing characteristics of transitions."""
        if not transitions:
            return {}
        
        timing_analysis = {
            'transition_frequency': 0.0,
            'timing_consistency': 0.0,
            'rhythm_score': 0.0,
            'pacing_analysis': {}
        }
        
        # Transition frequency
        total_frames = len(frames)
        num_transitions = len(transitions)
        timing_analysis['transition_frequency'] = float(num_transitions / max(1, total_frames - 1))
        
        # Timing consistency
        if len(transitions) > 1:
            intervals = []
            for i in range(1, len(transitions)):
                interval = transitions[i]['frame_index'] - transitions[i-1]['frame_index']
                intervals.append(interval)
            
            if intervals:
                timing_analysis['timing_consistency'] = float(1.0 - np.std(intervals) / (np.mean(intervals) + 1e-6))
        else:
            timing_analysis['timing_consistency'] = 1.0
        
        # Rhythm score
        timing_analysis['rhythm_score'] = self._calculate_rhythm_score(transitions)
        
        # Pacing analysis
        timing_analysis['pacing_analysis'] = self._analyze_pacing(transitions, total_frames)
        
        # Update timing scores in transitions
        for transition in transitions:
            transition['timing_score'] = float(
                timing_analysis['timing_consistency'] * 0.5 + 
                timing_analysis['rhythm_score'] * 0.5
            )
        
        return timing_analysis
    
    def _calculate_rhythm_score(self, transitions: List[Dict[str, Any]]) -> float:
        """Calculate rhythm score based on transition timing."""
        if len(transitions) < 3:
            return 0.5
        
        # Extract transition intensities
        intensities = [t['intensity'] for t in transitions]
        
        # Look for rhythmic patterns
        # Simple approach: check for periodicity
        if len(intensities) >= 4:
            # Calculate autocorrelation
            normalized = np.array(intensities) - np.mean(intensities)
            if np.std(normalized) > 0:
                autocorr = np.correlate(normalized, normalized, mode='full')
                autocorr = autocorr[autocorr.size // 2:]
                
                if len(autocorr) > 1:
                    max_correlation = np.max(autocorr[1:]) / autocorr[0] if autocorr[0] != 0 else 0.0
                    return float(max(0.0, max_correlation))
        
        return 0.5
    
    def _analyze_pacing(self, transitions: List[Dict[str, Any]], total_frames: int) -> Dict[str, Any]:
        """Analyze pacing characteristics."""
        pacing = {
            'early_transitions': 0,
            'middle_transitions': 0,
            'late_transitions': 0,
            'pacing_distribution': 'unknown'
        }
        
        if not transitions:
            return pacing
        
        # Divide video into thirds
        third = total_frames // 3
        
        for transition in transitions:
            frame_idx = transition['frame_index']
            
            if frame_idx < third:
                pacing['early_transitions'] += 1
            elif frame_idx < 2 * third:
                pacing['middle_transitions'] += 1
            else:
                pacing['late_transitions'] += 1
        
        # Determine pacing distribution
        early_ratio = pacing['early_transitions'] / len(transitions)
        middle_ratio = pacing['middle_transitions'] / len(transitions)
        late_ratio = pacing['late_transitions'] / len(transitions)
        
        if early_ratio > 0.5:
            pacing['pacing_distribution'] = 'front_loaded'
        elif late_ratio > 0.5:
            pacing['pacing_distribution'] = 'back_loaded'
        elif middle_ratio > 0.5:
            pacing['pacing_distribution'] = 'middle_focused'
        else:
            pacing['pacing_distribution'] = 'even'
        
        return pacing


class TransitionEffectivenessPredictor:
    """Predicts effectiveness of transition choices."""
    
    def __init__(self):
        self.effectiveness_model = self._init_effectiveness_model()
    
    def _init_effectiveness_model(self) -> nn.Module:
        """Initialize effectiveness prediction model."""
        return nn.Sequential(
            nn.Linear(16, 32),
            nn.ReLU(),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, 1),
            nn.Sigmoid()
        )
    
    def predict_effectiveness(self, transition_features: List[float]) -> float:
        """Predict effectiveness of transition."""
        if len(transition_features) < 16:
            transition_features.extend([0.0] * (16 - len(transition_features)))
        
        features_tensor = torch.FloatTensor(transition_features[:16]).unsqueeze(0)
        
        with torch.no_grad():
            effectiveness = self.effectiveness_model(features_tensor)
            return float(effectiveness.item())
    
    def extract_prediction_features(self, transition_data: Dict[str, Any], 
                                  context: Dict[str, Any]) -> List[float]:
        """Extract features for effectiveness prediction."""
        features = []
        
        # Transition characteristics
        features.extend([
            transition_data.get('intensity', 0.0),
            transition_data.get('smoothness', 0.0),
            transition_data.get('quality', 0.0),
            transition_data.get('timing_score', 0.0)
        ])
        
        # Context features
        features.extend([
            context.get('content_energy', 0.5),
            context.get('audience_engagement', 0.5),
            context.get('platform_preference', 0.5),
            context.get('content_type_match', 0.5)
        ])
        
        # Additional features (pad to 16)
        while len(features) < 16:
            features.append(0.5)
        
        return features[:16]