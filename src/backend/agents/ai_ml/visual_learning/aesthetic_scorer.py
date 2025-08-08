"""
Aesthetic Scorer
===============

Machine learning model that rates visual appeal and production quality.
Uses neural networks trained on aesthetic principles to score visual content
and predict engagement based on aesthetic factors.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
from sklearn.preprocessing import StandardScaler
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class AestheticScorer:
    """Rates visual appeal and production quality using machine learning."""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize aesthetic scorer.
        
        Args:
            model_path: Path to pre-trained aesthetic scoring model
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize aesthetic analysis models
        self.aesthetic_model = self._init_aesthetic_model(model_path)
        self.quality_analyzer = QualityAnalyzer()
        self.composition_scorer = CompositionScorer()
        self.color_aesthetic_analyzer = ColorAestheticAnalyzer()
        self.technical_quality_assessor = TechnicalQualityAssessor()
        
        # Scoring weights
        self.scoring_weights = {
            'technical_quality': 0.25,
            'composition': 0.25,
            'color_aesthetic': 0.25,
            'visual_appeal': 0.25
        }
        
        # Learning data
        self.aesthetic_learning_data = defaultdict(list)
        self.score_correlations = {}
    
    def _init_aesthetic_model(self, model_path: Optional[str]) -> nn.Module:
        """Initialize aesthetic scoring neural network."""
        model = AestheticScoringNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded aesthetic model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def score_aesthetic_quality(self, frames: List[np.ndarray], 
                              engagement_data: Optional[Dict[str, float]] = None,
                              platform: str = 'general') -> Dict[str, Any]:
        """
        Score the aesthetic quality of video frames.
        
        Args:
            frames: List of video frames
            engagement_data: Historical engagement metrics for learning
            platform: Target platform for optimization
            
        Returns:
            Dictionary with aesthetic scores and analysis
        """
        analysis = {
            'overall_score': 0.0,
            'component_scores': {},
            'frame_scores': [],
            'quality_metrics': {},
            'aesthetic_factors': {},
            'improvement_suggestions': []
        }
        
        try:
            # Score individual frames
            frame_scores = []
            for i, frame in enumerate(frames):
                frame_score = self._score_single_frame(frame, platform)
                frame_score['frame_index'] = i
                frame_scores.append(frame_score)
            
            analysis['frame_scores'] = frame_scores
            
            # Calculate component scores
            component_scores = self._calculate_component_scores(frame_scores)
            analysis['component_scores'] = component_scores
            
            # Calculate overall aesthetic score
            overall_score = self._calculate_overall_score(component_scores)
            analysis['overall_score'] = float(overall_score)
            
            # Analyze quality metrics
            quality_metrics = self._analyze_quality_metrics(frames)
            analysis['quality_metrics'] = quality_metrics
            
            # Identify aesthetic factors
            aesthetic_factors = self._identify_aesthetic_factors(frame_scores, quality_metrics)
            analysis['aesthetic_factors'] = aesthetic_factors
            
            # Generate improvement suggestions
            suggestions = self._generate_improvement_suggestions(
                component_scores, quality_metrics, platform
            )
            analysis['improvement_suggestions'] = suggestions
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(analysis, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in aesthetic scoring: {e}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _score_single_frame(self, frame: np.ndarray, platform: str) -> Dict[str, Any]:
        """Score aesthetic quality of a single frame."""
        frame_analysis = {}
        
        try:
            # Technical quality assessment
            technical_score = self.technical_quality_assessor.assess_quality(frame)
            frame_analysis['technical_quality'] = technical_score
            
            # Composition scoring
            composition_score = self.composition_scorer.score_composition(frame)
            frame_analysis['composition'] = composition_score
            
            # Color aesthetic analysis
            color_aesthetic = self.color_aesthetic_analyzer.analyze_color_aesthetic(frame)
            frame_analysis['color_aesthetic'] = color_aesthetic
            
            # Visual appeal prediction using neural network
            visual_appeal = self._predict_visual_appeal(frame, platform)
            frame_analysis['visual_appeal'] = visual_appeal
            
            # Calculate weighted frame score
            weighted_score = (
                technical_score['overall_score'] * self.scoring_weights['technical_quality'] +
                composition_score['overall_score'] * self.scoring_weights['composition'] +
                color_aesthetic['overall_score'] * self.scoring_weights['color_aesthetic'] +
                visual_appeal['score'] * self.scoring_weights['visual_appeal']
            )
            
            frame_analysis['weighted_score'] = float(weighted_score)
            
        except Exception as e:
            logger.error(f"Error scoring frame: {e}")
            frame_analysis['error'] = str(e)
            frame_analysis['weighted_score'] = 0.5
        
        return frame_analysis
    
    def _predict_visual_appeal(self, frame: np.ndarray, platform: str) -> Dict[str, float]:
        """Predict visual appeal using neural network."""
        try:
            # Extract features for neural network
            features = self._extract_aesthetic_features(frame, platform)
            features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
            
            # Get prediction
            with torch.no_grad():
                prediction = self.aesthetic_model(features_tensor)
                appeal_score = torch.sigmoid(prediction).item()
            
            return {
                'score': float(appeal_score),
                'confidence': 0.8,  # Model confidence
                'factors': self._analyze_appeal_factors(features)
            }
            
        except Exception as e:
            logger.error(f"Error predicting visual appeal: {e}")
            return {'score': 0.5, 'confidence': 0.0, 'factors': {}}
    
    def _extract_aesthetic_features(self, frame: np.ndarray, platform: str) -> List[float]:
        """Extract features for aesthetic scoring model."""
        features = []
        
        # Convert to different color spaces
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Color features
        features.extend([
            float(np.mean(hsv[:, :, 0]) / 180.0),  # Average hue
            float(np.mean(hsv[:, :, 1]) / 255.0),  # Average saturation
            float(np.mean(hsv[:, :, 2]) / 255.0),  # Average brightness
            float(np.std(hsv[:, :, 1]) / 255.0),   # Saturation variance
            float(np.std(hsv[:, :, 2]) / 255.0),   # Brightness variance
        ])
        
        # Composition features
        h, w = frame.shape[:2]
        features.extend([
            float(w / h),  # Aspect ratio
            float(self._calculate_rule_of_thirds_score(gray)),
            float(self._calculate_symmetry_score(gray)),
            float(self._calculate_balance_score(gray))
        ])
        
        # Texture and detail features
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        features.extend([
            float(np.var(laplacian) / 1000.0),  # Texture variance
            float(np.mean(np.abs(laplacian)) / 255.0),  # Edge strength
        ])
        
        # Contrast and lighting features
        features.extend([
            float(np.std(gray) / 255.0),  # Global contrast
            float(np.mean(gray) / 255.0),  # Average brightness
            float((np.max(gray) - np.min(gray)) / 255.0),  # Dynamic range
        ])
        
        # Color harmony features
        dominant_colors = self._extract_dominant_colors(frame)
        harmony_score = self._calculate_color_harmony(dominant_colors)
        features.append(float(harmony_score))
        
        # Platform-specific features
        platform_features = self._extract_platform_features(frame, platform)
        features.extend(platform_features)
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _analyze_appeal_factors(self, features: List[float]) -> Dict[str, float]:
        """Analyze factors contributing to visual appeal."""
        if len(features) < 14:
            return {}
        
        return {
            'color_harmony': features[13] if len(features) > 13 else 0.5,
            'composition_quality': np.mean(features[5:9]) if len(features) > 8 else 0.5,
            'lighting_quality': np.mean(features[11:14]) if len(features) > 13 else 0.5,
            'visual_complexity': features[9] if len(features) > 9 else 0.5
        }
    
    def _calculate_component_scores(self, frame_scores: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate average component scores across frames."""
        if not frame_scores:
            return {}
        
        components = ['technical_quality', 'composition', 'color_aesthetic', 'visual_appeal']
        component_scores = {}
        
        for component in components:
            scores = []
            for frame_score in frame_scores:
                if component in frame_score and 'overall_score' in frame_score[component]:
                    scores.append(frame_score[component]['overall_score'])
                elif component == 'visual_appeal' and 'visual_appeal' in frame_score:
                    scores.append(frame_score['visual_appeal']['score'])
            
            if scores:
                component_scores[component] = float(np.mean(scores))
            else:
                component_scores[component] = 0.5
        
        return component_scores
    
    def _calculate_overall_score(self, component_scores: Dict[str, float]) -> float:
        """Calculate weighted overall aesthetic score."""
        if not component_scores:
            return 0.5
        
        total_score = 0.0
        total_weight = 0.0
        
        for component, weight in self.scoring_weights.items():
            if component in component_scores:
                total_score += component_scores[component] * weight
                total_weight += weight
        
        return total_score / total_weight if total_weight > 0 else 0.5
    
    def _analyze_quality_metrics(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Analyze overall quality metrics across all frames."""
        metrics = {
            'consistency': 0.0,
            'technical_stability': 0.0,
            'visual_coherence': 0.0,
            'production_quality': 0.0
        }
        
        if len(frames) < 2:
            return metrics
        
        try:
            # Calculate frame-to-frame consistency
            consistency_scores = []
            for i in range(1, len(frames)):
                consistency = self._calculate_frame_consistency(frames[i-1], frames[i])
                consistency_scores.append(consistency)
            
            metrics['consistency'] = float(np.mean(consistency_scores))
            
            # Technical stability (exposure, color consistency)
            stability_scores = []
            for frame in frames:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                exposure_score = 1.0 - abs(np.mean(gray) / 255.0 - 0.5) * 2  # Penalty for over/under exposure
                stability_scores.append(exposure_score)
            
            metrics['technical_stability'] = float(np.mean(stability_scores))
            
            # Visual coherence (style consistency)
            coherence_score = self._calculate_visual_coherence(frames)
            metrics['visual_coherence'] = float(coherence_score)
            
            # Overall production quality
            production_score = (
                metrics['consistency'] * 0.3 +
                metrics['technical_stability'] * 0.4 +
                metrics['visual_coherence'] * 0.3
            )
            metrics['production_quality'] = float(production_score)
            
        except Exception as e:
            logger.error(f"Error analyzing quality metrics: {e}")
        
        return metrics
    
    def _calculate_frame_consistency(self, frame1: np.ndarray, frame2: np.ndarray) -> float:
        """Calculate consistency between consecutive frames."""
        # Convert to HSV for better color consistency analysis
        hsv1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2HSV)
        hsv2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2HSV)
        
        # Calculate differences in each channel
        h_diff = np.mean(np.abs(hsv1[:, :, 0].astype(float) - hsv2[:, :, 0].astype(float))) / 180.0
        s_diff = np.mean(np.abs(hsv1[:, :, 1].astype(float) - hsv2[:, :, 1].astype(float))) / 255.0
        v_diff = np.mean(np.abs(hsv1[:, :, 2].astype(float) - hsv2[:, :, 2].astype(float))) / 255.0
        
        # Overall consistency (lower difference = higher consistency)
        consistency = 1.0 - (h_diff * 0.3 + s_diff * 0.3 + v_diff * 0.4)
        return max(0.0, consistency)
    
    def _calculate_visual_coherence(self, frames: List[np.ndarray]) -> float:
        """Calculate visual coherence across all frames."""
        if len(frames) < 3:
            return 1.0
        
        # Extract key visual features from each frame
        frame_features = []
        for frame in frames:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            features = [
                np.mean(hsv[:, :, 0]) / 180.0,  # Average hue
                np.mean(hsv[:, :, 1]) / 255.0,  # Average saturation
                np.mean(hsv[:, :, 2]) / 255.0,  # Average brightness
                np.std(hsv[:, :, 1]) / 255.0,   # Saturation variance
            ]
            frame_features.append(features)
        
        # Calculate feature consistency
        frame_features = np.array(frame_features)
        feature_stds = np.std(frame_features, axis=0)
        coherence = 1.0 - np.mean(feature_stds)
        
        return max(0.0, coherence)
    
    def _identify_aesthetic_factors(self, frame_scores: List[Dict[str, Any]], 
                                  quality_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Identify key aesthetic factors affecting the score."""
        factors = {
            'strengths': [],
            'weaknesses': [],
            'dominant_factors': {},
            'improvement_areas': []
        }
        
        if not frame_scores:
            return factors
        
        try:
            # Analyze component performance
            avg_scores = self._calculate_component_scores(frame_scores)
            
            # Identify strengths (scores > 0.7)
            for component, score in avg_scores.items():
                if score > 0.7:
                    factors['strengths'].append({
                        'component': component,
                        'score': float(score),
                        'description': self._get_component_description(component, score)
                    })
                elif score < 0.5:
                    factors['weaknesses'].append({
                        'component': component,
                        'score': float(score),
                        'description': self._get_component_description(component, score)
                    })
            
            # Identify dominant factors
            factors['dominant_factors'] = {
                component: float(score) for component, score in avg_scores.items()
            }
            
            # Identify improvement areas
            improvement_threshold = 0.6
            for component, score in avg_scores.items():
                if score < improvement_threshold:
                    factors['improvement_areas'].append({
                        'component': component,
                        'current_score': float(score),
                        'target_score': 0.8,
                        'priority': 'high' if score < 0.4 else 'medium'
                    })
            
        except Exception as e:
            logger.error(f"Error identifying aesthetic factors: {e}")
        
        return factors
    
    def _get_component_description(self, component: str, score: float) -> str:
        """Get description for component performance."""
        descriptions = {
            'technical_quality': {
                'high': 'Excellent technical quality with sharp details and proper exposure',
                'medium': 'Good technical quality with minor issues',
                'low': 'Technical quality issues affecting visual appeal'
            },
            'composition': {
                'high': 'Strong composition following aesthetic principles',
                'medium': 'Decent composition with room for improvement',
                'low': 'Composition needs significant improvement'
            },
            'color_aesthetic': {
                'high': 'Excellent color harmony and aesthetic appeal',
                'medium': 'Good color choices with minor adjustments needed',
                'low': 'Color scheme needs improvement for better appeal'
            },
            'visual_appeal': {
                'high': 'High visual appeal likely to engage viewers',
                'medium': 'Moderate visual appeal with enhancement potential',
                'low': 'Visual appeal needs significant improvement'
            }
        }
        
        level = 'high' if score > 0.7 else 'medium' if score > 0.5 else 'low'
        return descriptions.get(component, {}).get(level, 'Component needs attention')
    
    def _generate_improvement_suggestions(self, component_scores: Dict[str, float], 
                                        quality_metrics: Dict[str, Any],
                                        platform: str) -> List[Dict[str, Any]]:
        """Generate specific improvement suggestions."""
        suggestions = []
        
        # Technical quality improvements
        if component_scores.get('technical_quality', 0.5) < 0.6:
            suggestions.append({
                'category': 'technical_quality',
                'priority': 'high',
                'suggestion': 'Improve technical quality through better lighting and focus',
                'specific_actions': [
                    'Check exposure levels',
                    'Ensure proper focus',
                    'Improve lighting setup',
                    'Reduce noise and artifacts'
                ],
                'expected_improvement': 0.2
            })
        
        # Composition improvements
        if component_scores.get('composition', 0.5) < 0.6:
            suggestions.append({
                'category': 'composition',
                'priority': 'medium',
                'suggestion': 'Enhance composition using aesthetic principles',
                'specific_actions': [
                    'Apply rule of thirds',
                    'Improve visual balance',
                    'Consider symmetry or asymmetry',
                    'Optimize framing'
                ],
                'expected_improvement': 0.15
            })
        
        # Color aesthetic improvements
        if component_scores.get('color_aesthetic', 0.5) < 0.6:
            suggestions.append({
                'category': 'color_aesthetic',
                'priority': 'medium',
                'suggestion': 'Optimize color scheme for better aesthetic appeal',
                'specific_actions': [
                    'Improve color harmony',
                    'Adjust saturation levels',
                    'Consider color grading',
                    'Use complementary colors'
                ],
                'expected_improvement': 0.18
            })
        
        # Visual appeal improvements
        if component_scores.get('visual_appeal', 0.5) < 0.6:
            suggestions.append({
                'category': 'visual_appeal',
                'priority': 'high',
                'suggestion': 'Enhance overall visual appeal for better engagement',
                'specific_actions': [
                    'Increase visual interest',
                    'Add aesthetic elements',
                    'Improve visual hierarchy',
                    'Consider trending styles'
                ],
                'expected_improvement': 0.25
            })
        
        # Platform-specific suggestions
        platform_suggestions = self._get_platform_specific_suggestions(component_scores, platform)
        suggestions.extend(platform_suggestions)
        
        return suggestions
    
    def _get_platform_specific_suggestions(self, component_scores: Dict[str, float], 
                                         platform: str) -> List[Dict[str, Any]]:
        """Get platform-specific improvement suggestions."""
        suggestions = []
        
        platform_preferences = {
            'tiktok': {
                'visual_appeal': 0.8,
                'color_aesthetic': 0.7,
                'suggestions': [
                    'Use vibrant, eye-catching colors',
                    'Ensure high visual impact',
                    'Consider trending visual styles'
                ]
            },
            'instagram': {
                'color_aesthetic': 0.8,
                'composition': 0.7,
                'suggestions': [
                    'Focus on aesthetic appeal',
                    'Use Instagram-friendly color palettes',
                    'Optimize for square/vertical formats'
                ]
            },
            'youtube': {
                'technical_quality': 0.8,
                'composition': 0.7,
                'suggestions': [
                    'Ensure professional quality',
                    'Use cinematic composition',
                    'Maintain consistent visual style'
                ]
            }
        }
        
        preferences = platform_preferences.get(platform, {})
        if preferences:
            for component, target_score in preferences.items():
                if component in component_scores and component_scores[component] < target_score:
                    suggestions.append({
                        'category': f'platform_{platform}',
                        'priority': 'medium',
                        'suggestion': f'Optimize {component} for {platform}',
                        'specific_actions': preferences.get('suggestions', []),
                        'expected_improvement': target_score - component_scores[component]
                    })
        
        return suggestions
    
    def _learn_from_engagement(self, analysis: Dict[str, Any], 
                             engagement_data: Dict[str, float],
                             platform: str):
        """Learn from engagement data to improve scoring accuracy."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            aesthetic_score = analysis.get('overall_score', 0.5)
            
            # Store correlation data
            correlation_key = f"{platform}_aesthetic"
            if correlation_key not in self.aesthetic_learning_data:
                self.aesthetic_learning_data[correlation_key] = []
            
            self.aesthetic_learning_data[correlation_key].append({
                'aesthetic_score': aesthetic_score,
                'engagement_score': engagement_score,
                'component_scores': analysis.get('component_scores', {}),
                'timestamp': np.datetime64('now')
            })
            
            # Update correlations
            self._update_score_correlations(platform)
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")
    
    def _update_score_correlations(self, platform: str):
        """Update score-engagement correlations."""
        correlation_key = f"{platform}_aesthetic"
        data = self.aesthetic_learning_data.get(correlation_key, [])
        
        if len(data) >= 10:  # Need sufficient data
            aesthetic_scores = [d['aesthetic_score'] for d in data[-50:]]  # Recent data
            engagement_scores = [d['engagement_score'] for d in data[-50:]]
            
            # Calculate correlation
            correlation = np.corrcoef(aesthetic_scores, engagement_scores)[0, 1]
            
            if not np.isnan(correlation):
                self.score_correlations[platform] = {
                    'correlation': float(correlation),
                    'sample_size': len(data),
                    'last_updated': np.datetime64('now')
                }
    
    # Helper methods for feature extraction
    def _calculate_rule_of_thirds_score(self, gray: np.ndarray) -> float:
        """Calculate rule of thirds adherence score."""
        h, w = gray.shape
        
        # Define thirds lines
        v_third_1, v_third_2 = w // 3, 2 * w // 3
        h_third_1, h_third_2 = h // 3, 2 * h // 3
        
        # Edge detection
        edges = cv2.Canny(gray, 50, 150)
        
        # Check edge density near thirds lines
        line_width = 10
        thirds_regions = [
            edges[:, max(0, v_third_1-line_width//2):min(w, v_third_1+line_width//2)],
            edges[:, max(0, v_third_2-line_width//2):min(w, v_third_2+line_width//2)],
            edges[max(0, h_third_1-line_width//2):min(h, h_third_1+line_width//2), :],
            edges[max(0, h_third_2-line_width//2):min(h, h_third_2+line_width//2), :]
        ]
        
        scores = []
        for region in thirds_regions:
            if region.size > 0:
                density = np.sum(region > 0) / region.size
                scores.append(density)
        
        return np.mean(scores) if scores else 0.0
    
    def _calculate_symmetry_score(self, gray: np.ndarray) -> float:
        """Calculate symmetry score."""
        h, w = gray.shape
        
        # Vertical symmetry
        left_half = gray[:, :w//2]
        right_half = cv2.flip(gray[:, w//2:], 1)
        
        min_width = min(left_half.shape[1], right_half.shape[1])
        if min_width > 0:
            left_half = left_half[:, :min_width]
            right_half = right_half[:, :min_width]
            
            diff = cv2.absdiff(left_half, right_half)
            symmetry = 1.0 - (np.mean(diff) / 255.0)
            return max(0.0, symmetry)
        
        return 0.0
    
    def _calculate_balance_score(self, gray: np.ndarray) -> float:
        """Calculate visual balance score."""
        h, w = gray.shape
        
        # Split into quadrants
        quadrants = [
            gray[:h//2, :w//2],
            gray[:h//2, w//2:],
            gray[h//2:, :w//2],
            gray[h//2:, w//2:]
        ]
        
        weights = [np.mean(q) for q in quadrants]
        weight_std = np.std(weights)
        
        # Lower standard deviation means better balance
        balance = 1.0 - (weight_std / 127.5)
        return max(0.0, balance)
    
    def _extract_dominant_colors(self, frame: np.ndarray, n_colors: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors from frame."""
        from sklearn.cluster import KMeans
        
        # Resize for faster processing
        small_frame = cv2.resize(frame, (100, 100))
        pixels = small_frame.reshape(-1, 3)
        
        # Apply K-means
        kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
        kmeans.fit(pixels)
        
        # Get color centers
        colors = kmeans.cluster_centers_.astype(int)
        return [tuple(color) for color in colors]
    
    def _calculate_color_harmony(self, colors: List[Tuple[int, int, int]]) -> float:
        """Calculate color harmony score."""
        if len(colors) < 2:
            return 1.0
        
        import colorsys
        
        # Convert to HSV for harmony analysis
        hsv_colors = []
        for color in colors:
            rgb = np.array(color) / 255.0
            hsv = colorsys.rgb_to_hsv(*rgb)
            hsv_colors.append(hsv)
        
        # Calculate hue differences
        hue_diffs = []
        for i in range(len(hsv_colors)):
            for j in range(i + 1, len(hsv_colors)):
                diff = abs(hsv_colors[i][0] - hsv_colors[j][0])
                diff = min(diff, 1.0 - diff)  # Handle circular hue
                hue_diffs.append(diff)
        
        if not hue_diffs:
            return 0.5
        
        # Score based on harmonic relationships
        avg_diff = np.mean(hue_diffs)
        harmony_targets = [0.0, 0.33, 0.5, 0.67]  # Mono, triadic, complementary, triadic
        min_distance = min(abs(avg_diff - target) for target in harmony_targets)
        harmony_score = 1.0 - (min_distance * 2)
        
        return max(0.0, min(1.0, harmony_score))
    
    def _extract_platform_features(self, frame: np.ndarray, platform: str) -> List[float]:
        """Extract platform-specific features."""
        features = []
        
        # Platform-specific aesthetic preferences
        if platform == 'tiktok':
            # TikTok prefers high contrast, vibrant colors
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            saturation_score = np.mean(hsv[:, :, 1]) / 255.0
            features.append(saturation_score)
            
        elif platform == 'instagram':
            # Instagram prefers balanced, aesthetic compositions
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            balance_score = self._calculate_balance_score(gray)
            features.append(balance_score)
            
        elif platform == 'youtube':
            # YouTube prefers professional, cinematic quality
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            contrast_score = np.std(gray) / 255.0
            features.append(contrast_score)
        
        else:
            features.append(0.5)  # Neutral score for unknown platforms
        
        return features


class AestheticScoringNet(nn.Module):
    """Neural network for aesthetic scoring."""
    
    def __init__(self, input_dim: int = 32):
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
            
            nn.Linear(16, 1)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class QualityAnalyzer:
    """Analyzes technical quality aspects."""
    
    def assess_quality(self, frame: np.ndarray) -> Dict[str, float]:
        """Assess technical quality of frame."""
        quality_scores = {}
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Sharpness assessment
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        sharpness = np.var(laplacian)
        quality_scores['sharpness'] = min(1.0, sharpness / 1000.0)
        
        # Noise assessment
        noise_level = np.std(gray.astype(float) - cv2.GaussianBlur(gray, (5, 5), 0).astype(float))
        quality_scores['noise'] = max(0.0, 1.0 - noise_level / 50.0)
        
        # Exposure assessment
        exposure = np.mean(gray) / 255.0
        exposure_score = 1.0 - abs(exposure - 0.5) * 2  # Penalty for over/under exposure
        quality_scores['exposure'] = max(0.0, exposure_score)
        
        # Contrast assessment
        contrast = np.std(gray) / 255.0
        quality_scores['contrast'] = min(1.0, contrast * 2)  # Higher contrast generally better
        
        # Overall quality score
        quality_scores['overall_score'] = float(np.mean(list(quality_scores.values())))
        
        return quality_scores


class CompositionScorer:
    """Scores composition quality."""
    
    def score_composition(self, frame: np.ndarray) -> Dict[str, float]:
        """Score composition quality of frame."""
        composition_scores = {}
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Rule of thirds
        composition_scores['rule_of_thirds'] = self._score_rule_of_thirds(gray)
        
        # Visual balance
        composition_scores['balance'] = self._score_balance(gray)
        
        # Symmetry
        composition_scores['symmetry'] = self._score_symmetry(gray)
        
        # Leading lines (simplified)
        composition_scores['leading_lines'] = self._score_leading_lines(gray)
        
        # Overall composition score
        composition_scores['overall_score'] = float(np.mean([
            composition_scores['rule_of_thirds'] * 0.3,
            composition_scores['balance'] * 0.3,
            composition_scores['symmetry'] * 0.2,
            composition_scores['leading_lines'] * 0.2
        ]))
        
        return composition_scores
    
    def _score_rule_of_thirds(self, gray: np.ndarray) -> float:
        """Score rule of thirds adherence."""
        h, w = gray.shape
        
        # Define thirds intersections
        intersections = [
            (w//3, h//3), (2*w//3, h//3),
            (w//3, 2*h//3), (2*w//3, 2*h//3)
        ]
        
        # Edge detection
        edges = cv2.Canny(gray, 50, 150)
        
        # Check for interesting content near intersections
        scores = []
        for x, y in intersections:
            region_size = 20
            x1, y1 = max(0, x-region_size), max(0, y-region_size)
            x2, y2 = min(w, x+region_size), min(h, y+region_size)
            
            region = edges[y1:y2, x1:x2]
            if region.size > 0:
                interest_score = np.sum(region > 0) / region.size
                scores.append(interest_score)
        
        return float(np.mean(scores)) if scores else 0.0
    
    def _score_balance(self, gray: np.ndarray) -> float:
        """Score visual balance."""
        h, w = gray.shape
        
        # Split into quadrants and analyze weight distribution
        quadrants = [
            gray[:h//2, :w//2],
            gray[:h//2, w//2:],
            gray[h//2:, :w//2],
            gray[h//2:, w//2:]
        ]
        
        weights = [np.mean(q) for q in quadrants]
        weight_std = np.std(weights)
        
        # Lower std = better balance
        balance_score = 1.0 - (weight_std / 127.5)
        return max(0.0, balance_score)
    
    def _score_symmetry(self, gray: np.ndarray) -> float:
        """Score symmetry."""
        h, w = gray.shape
        
        # Vertical symmetry
        left_half = gray[:, :w//2]
        right_half = cv2.flip(gray[:, w//2:], 1)
        
        min_width = min(left_half.shape[1], right_half.shape[1])
        if min_width > 0:
            left_half = left_half[:, :min_width]
            right_half = right_half[:, :min_width]
            
            diff = cv2.absdiff(left_half, right_half)
            symmetry = 1.0 - (np.mean(diff) / 255.0)
            return max(0.0, symmetry)
        
        return 0.0
    
    def _score_leading_lines(self, gray: np.ndarray) -> float:
        """Score presence of leading lines (simplified)."""
        # Use Hough line detection for leading lines
        edges = cv2.Canny(gray, 50, 150)
        
        try:
            lines = cv2.HoughLines(edges, 1, np.pi/180, threshold=100)
            if lines is not None:
                # More lines generally indicate better composition
                line_score = min(1.0, len(lines) / 10.0)
                return float(line_score)
        except:
            pass
        
        return 0.0


class ColorAestheticAnalyzer:
    """Analyzes color aesthetic quality."""
    
    def analyze_color_aesthetic(self, frame: np.ndarray) -> Dict[str, float]:
        """Analyze color aesthetic quality."""
        color_scores = {}
        
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Color harmony
        dominant_colors = self._extract_dominant_colors(frame)
        color_scores['harmony'] = self._calculate_color_harmony(dominant_colors)
        
        # Color diversity
        unique_hues = len(np.unique(hsv[:, :, 0]))
        color_scores['diversity'] = min(1.0, unique_hues / 180.0)
        
        # Saturation quality
        avg_saturation = np.mean(hsv[:, :, 1]) / 255.0
        # Optimal saturation is around 0.6-0.8
        saturation_score = 1.0 - abs(avg_saturation - 0.7) / 0.7
        color_scores['saturation'] = max(0.0, saturation_score)
        
        # Brightness distribution
        brightness_std = np.std(hsv[:, :, 2]) / 255.0
        color_scores['brightness_distribution'] = min(1.0, brightness_std * 2)
        
        # Overall color aesthetic score
        color_scores['overall_score'] = float(np.mean([
            color_scores['harmony'] * 0.4,
            color_scores['diversity'] * 0.2,
            color_scores['saturation'] * 0.25,
            color_scores['brightness_distribution'] * 0.15
        ]))
        
        return color_scores
    
    def _extract_dominant_colors(self, frame: np.ndarray, n_colors: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors."""
        from sklearn.cluster import KMeans
        
        small_frame = cv2.resize(frame, (100, 100))
        pixels = small_frame.reshape(-1, 3)
        
        kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
        kmeans.fit(pixels)
        
        colors = kmeans.cluster_centers_.astype(int)
        return [tuple(color) for color in colors]
    
    def _calculate_color_harmony(self, colors: List[Tuple[int, int, int]]) -> float:
        """Calculate color harmony score."""
        if len(colors) < 2:
            return 1.0
        
        import colorsys
        
        hsv_colors = []
        for color in colors:
            rgb = np.array(color) / 255.0
            hsv = colorsys.rgb_to_hsv(*rgb)
            hsv_colors.append(hsv)
        
        # Calculate hue relationships
        hue_diffs = []
        for i in range(len(hsv_colors)):
            for j in range(i + 1, len(hsv_colors)):
                diff = abs(hsv_colors[i][0] - hsv_colors[j][0])
                diff = min(diff, 1.0 - diff)
                hue_diffs.append(diff)
        
        if not hue_diffs:
            return 0.5
        
        avg_diff = np.mean(hue_diffs)
        harmony_targets = [0.0, 0.33, 0.5, 0.67]
        min_distance = min(abs(avg_diff - target) for target in harmony_targets)
        harmony_score = 1.0 - (min_distance * 2)
        
        return max(0.0, min(1.0, harmony_score))


class TechnicalQualityAssessor:
    """Assesses technical quality aspects."""
    
    def assess_quality(self, frame: np.ndarray) -> Dict[str, float]:
        """Assess technical quality."""
        quality_metrics = {}
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Sharpness using Laplacian variance
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        quality_metrics['sharpness'] = min(1.0, np.var(laplacian) / 1000.0)
        
        # Noise estimation
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        noise = np.std(gray.astype(float) - blur.astype(float))
        quality_metrics['noise_level'] = max(0.0, 1.0 - noise / 50.0)
        
        # Contrast
        quality_metrics['contrast'] = min(1.0, np.std(gray) / 127.5)
        
        # Exposure
        exposure = np.mean(gray) / 255.0
        quality_metrics['exposure'] = 1.0 - abs(exposure - 0.5) * 2
        
        # Dynamic range
        dynamic_range = (np.max(gray) - np.min(gray)) / 255.0
        quality_metrics['dynamic_range'] = dynamic_range
        
        # Overall score
        quality_metrics['overall_score'] = float(np.mean([
            quality_metrics['sharpness'] * 0.3,
            quality_metrics['noise_level'] * 0.2,
            quality_metrics['contrast'] * 0.25,
            quality_metrics['exposure'] * 0.15,
            quality_metrics['dynamic_range'] * 0.1
        ]))
        
        return quality_metrics