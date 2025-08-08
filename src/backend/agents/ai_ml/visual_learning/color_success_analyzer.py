"""
Color Success Analyzer
======================

Analyzes color patterns and their correlation with engagement success.
Uses machine learning to understand which color schemes drive higher engagement
across different platforms and content types.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
from sklearn.cluster import KMeans
from sklearn.metrics import accuracy_score
import colorsys
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)


class ColorSuccessAnalyzer:
    """Analyzes color patterns and their correlation with engagement success."""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize color success analyzer.
        
        Args:
            model_path: Path to pre-trained color analysis model
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize color analysis models
        self.color_engagement_model = self._init_color_engagement_model(model_path)
        self.color_harmony_analyzer = ColorHarmonyAnalyzer()
        self.color_trend_tracker = ColorTrendTracker()
        self.platform_color_preferences = PlatformColorPreferences()
        
        # Success correlation data
        self.success_correlations = defaultdict(list)
        self.color_performance_db = {}
        
        # Analysis thresholds
        self.thresholds = {
            'engagement_threshold': 0.7,
            'harmony_importance': 0.3,
            'trend_weight': 0.4,
            'platform_weight': 0.3
        }
    
    def _init_color_engagement_model(self, model_path: Optional[str]) -> nn.Module:
        """Initialize color to engagement prediction model."""
        model = ColorEngagementNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded color model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def analyze_color_success(self, frames: List[np.ndarray], 
                            engagement_data: Optional[Dict[str, float]] = None,
                            platform: str = 'general') -> Dict[str, Any]:
        """
        Analyze color patterns and predict success potential.
        
        Args:
            frames: List of video frames
            engagement_data: Historical engagement metrics
            platform: Target platform for optimization
            
        Returns:
            Dictionary with color analysis and success predictions
        """
        analysis = {
            'dominant_colors': [],
            'color_harmony': {},
            'engagement_prediction': 0.0,
            'success_factors': {},
            'platform_optimization': {},
            'recommendations': []
        }
        
        try:
            # Extract dominant colors across frames
            dominant_colors = self._extract_dominant_colors_sequence(frames)
            analysis['dominant_colors'] = dominant_colors
            
            # Analyze color harmony
            harmony_analysis = self.color_harmony_analyzer.analyze_harmony(dominant_colors)
            analysis['color_harmony'] = harmony_analysis
            
            # Predict engagement based on colors
            engagement_pred = self._predict_color_engagement(dominant_colors, platform)
            analysis['engagement_prediction'] = float(engagement_pred)
            
            # Analyze success factors
            success_factors = self._analyze_success_factors(
                dominant_colors, harmony_analysis, platform
            )
            analysis['success_factors'] = success_factors
            
            # Platform-specific optimization
            platform_opt = self.platform_color_preferences.optimize_for_platform(
                dominant_colors, platform
            )
            analysis['platform_optimization'] = platform_opt
            
            # Generate recommendations
            recommendations = self._generate_color_recommendations(
                dominant_colors, engagement_pred, platform, harmony_analysis
            )
            analysis['recommendations'] = recommendations
            
            # Learn from engagement data if provided
            if engagement_data:
                self._learn_from_engagement(dominant_colors, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in color success analysis: {e}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _extract_dominant_colors_sequence(self, frames: List[np.ndarray], 
                                        n_colors: int = 5) -> List[Dict[str, Any]]:
        """Extract dominant colors from sequence of frames."""
        color_sequence = []
        
        for i, frame in enumerate(frames):
            # Extract dominant colors for this frame
            dominant_colors = self._extract_frame_colors(frame, n_colors)
            
            # Calculate color persistence across frames
            persistence = self._calculate_color_persistence(
                color_sequence, dominant_colors
            ) if color_sequence else 1.0
            
            color_data = {
                'frame_index': i,
                'colors': dominant_colors,
                'persistence': persistence,
                'dominance_scores': self._calculate_dominance_scores(frame, dominant_colors)
            }
            
            color_sequence.append(color_data)
        
        return color_sequence
    
    def _extract_frame_colors(self, frame: np.ndarray, n_colors: int) -> List[Tuple[int, int, int]]:
        """Extract dominant colors from a single frame."""
        # Resize for faster processing
        small_frame = cv2.resize(frame, (100, 100))
        pixels = small_frame.reshape(-1, 3)
        
        # Apply K-means clustering
        kmeans = KMeans(n_clusters=n_colors, random_state=42, n_init=10)
        kmeans.fit(pixels)
        
        # Get color centers and sort by frequency
        colors = kmeans.cluster_centers_.astype(int)
        labels = kmeans.labels_
        color_counts = np.bincount(labels)
        sorted_indices = np.argsort(-color_counts)
        
        dominant_colors = [tuple(colors[i]) for i in sorted_indices]
        return dominant_colors
    
    def _calculate_dominance_scores(self, frame: np.ndarray, 
                                  colors: List[Tuple[int, int, int]]) -> List[float]:
        """Calculate how dominant each color is in the frame."""
        scores = []
        for color in colors:
            color_array = np.array(color)
            diff = np.abs(frame.astype(np.float32) - color_array)
            mask = np.all(diff < 30, axis=2)
            dominance = np.sum(mask) / (frame.shape[0] * frame.shape[1])
            scores.append(float(dominance))
        return scores
    
    def _calculate_color_persistence(self, previous_colors: List[Dict[str, Any]], 
                                   current_colors: List[Tuple[int, int, int]]) -> float:
        """Calculate how persistent colors are across frames."""
        if not previous_colors:
            return 1.0
        
        # Get previous frame colors
        prev_colors = previous_colors[-1]['colors']
        
        # Calculate color similarity
        similarities = []
        for curr_color in current_colors:
            max_similarity = 0.0
            for prev_color in prev_colors:
                similarity = self._color_similarity(curr_color, prev_color)
                max_similarity = max(max_similarity, similarity)
            similarities.append(max_similarity)
        
        return float(np.mean(similarities))
    
    def _color_similarity(self, color1: Tuple[int, int, int], 
                         color2: Tuple[int, int, int]) -> float:
        """Calculate similarity between two colors."""
        diff = np.array(color1) - np.array(color2)
        distance = np.sqrt(np.sum(diff ** 2))
        # Normalize to 0-1 scale (max distance is sqrt(3*255^2))
        max_distance = np.sqrt(3 * 255 ** 2)
        similarity = 1.0 - (distance / max_distance)
        return max(0.0, similarity)
    
    def _predict_color_engagement(self, color_sequence: List[Dict[str, Any]], 
                                platform: str) -> float:
        """Predict engagement based on color patterns."""
        try:
            # Extract features from color sequence
            features = self._extract_color_features(color_sequence, platform)
            features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
            
            # Get prediction from model
            with torch.no_grad():
                prediction = self.color_engagement_model(features_tensor)
                engagement_score = torch.sigmoid(prediction).item()
            
            return engagement_score
        
        except Exception as e:
            logger.error(f"Error predicting color engagement: {e}")
            return 0.5  # Default neutral score
    
    def _extract_color_features(self, color_sequence: List[Dict[str, Any]], 
                              platform: str) -> List[float]:
        """Extract feature vector from color sequence."""
        features = []
        
        # Color diversity features
        all_colors = []
        for frame_data in color_sequence:
            all_colors.extend(frame_data['colors'])
        
        unique_colors = len(set(all_colors))
        color_diversity = unique_colors / max(1, len(all_colors))
        features.append(color_diversity)
        
        # Average persistence
        avg_persistence = np.mean([fd['persistence'] for fd in color_sequence])
        features.append(avg_persistence)
        
        # Color harmony score
        if color_sequence:
            first_colors = color_sequence[0]['colors']
            harmony_score = self.color_harmony_analyzer.calculate_harmony_score(first_colors)
            features.append(harmony_score)
        else:
            features.append(0.5)
        
        # Platform preference alignment
        platform_score = self.platform_color_preferences.get_platform_score(
            all_colors, platform
        )
        features.append(platform_score)
        
        # Color temperature features
        temp_features = self._analyze_color_temperature(all_colors)
        features.extend(temp_features)
        
        # Pad to expected feature dimension
        target_dim = 64
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _analyze_color_temperature(self, colors: List[Tuple[int, int, int]]) -> List[float]:
        """Analyze color temperature characteristics."""
        if not colors:
            return [0.5, 0.5, 0.5]  # neutral values
        
        temperatures = []
        saturations = []
        brightnesses = []
        
        for color in colors:
            # Convert to HSV
            rgb = np.array(color) / 255.0
            hsv = colorsys.rgb_to_hsv(*rgb)
            
            # Estimate temperature based on hue
            hue = hsv[0]
            if 0.0 <= hue <= 0.1 or 0.9 <= hue <= 1.0:  # Red range - warm
                temp = 0.8
            elif 0.1 < hue <= 0.2:  # Orange/Yellow - warm
                temp = 0.9
            elif 0.4 < hue <= 0.7:  # Blue/Cyan - cool
                temp = 0.2
            else:  # Green/Purple - neutral
                temp = 0.5
            
            temperatures.append(temp)
            saturations.append(hsv[1])
            brightnesses.append(hsv[2])
        
        return [
            float(np.mean(temperatures)),
            float(np.mean(saturations)),
            float(np.mean(brightnesses))
        ]
    
    def _analyze_success_factors(self, color_sequence: List[Dict[str, Any]], 
                               harmony_analysis: Dict[str, Any],
                               platform: str) -> Dict[str, float]:
        """Analyze factors contributing to color success."""
        factors = {}
        
        # Harmony contribution
        harmony_score = harmony_analysis.get('overall_score', 0.5)
        factors['color_harmony'] = float(harmony_score)
        
        # Trend alignment
        trend_score = self.color_trend_tracker.get_trend_alignment(color_sequence)
        factors['trend_alignment'] = float(trend_score)
        
        # Platform optimization
        platform_score = self.platform_color_preferences.get_optimization_score(
            color_sequence, platform
        )
        factors['platform_optimization'] = float(platform_score)
        
        # Color consistency
        consistency_score = self._calculate_color_consistency(color_sequence)
        factors['color_consistency'] = float(consistency_score)
        
        # Visual impact
        impact_score = self._calculate_visual_impact(color_sequence)
        factors['visual_impact'] = float(impact_score)
        
        return factors
    
    def _calculate_color_consistency(self, color_sequence: List[Dict[str, Any]]) -> float:
        """Calculate color consistency across the sequence."""
        if len(color_sequence) <= 1:
            return 1.0
        
        persistence_scores = [fd['persistence'] for fd in color_sequence[1:]]
        return np.mean(persistence_scores)
    
    def _calculate_visual_impact(self, color_sequence: List[Dict[str, Any]]) -> float:
        """Calculate the visual impact of the color scheme."""
        if not color_sequence:
            return 0.5
        
        # Calculate based on color contrast and saturation
        impact_scores = []
        
        for frame_data in color_sequence:
            colors = frame_data['colors']
            if len(colors) >= 2:
                # Calculate contrast between dominant colors
                contrast = self._calculate_color_contrast(colors[0], colors[1])
                impact_scores.append(contrast)
        
        return np.mean(impact_scores) if impact_scores else 0.5
    
    def _calculate_color_contrast(self, color1: Tuple[int, int, int], 
                                color2: Tuple[int, int, int]) -> float:
        """Calculate contrast between two colors."""
        # Convert to grayscale luminance
        def luminance(color):
            r, g, b = [c / 255.0 for c in color]
            # Apply gamma correction
            r = r / 12.92 if r <= 0.03928 else ((r + 0.055) / 1.055) ** 2.4
            g = g / 12.92 if g <= 0.03928 else ((g + 0.055) / 1.055) ** 2.4
            b = b / 12.92 if b <= 0.03928 else ((b + 0.055) / 1.055) ** 2.4
            return 0.2126 * r + 0.7152 * g + 0.0722 * b
        
        lum1 = luminance(color1)
        lum2 = luminance(color2)
        
        # Calculate contrast ratio
        light = max(lum1, lum2)
        dark = min(lum1, lum2)
        contrast_ratio = (light + 0.05) / (dark + 0.05)
        
        # Normalize to 0-1 scale
        return min(1.0, contrast_ratio / 21.0)  # 21 is max possible contrast
    
    def _generate_color_recommendations(self, color_sequence: List[Dict[str, Any]], 
                                      engagement_score: float,
                                      platform: str,
                                      harmony_analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate recommendations for color optimization."""
        recommendations = []
        
        # Low engagement recommendations
        if engagement_score < self.thresholds['engagement_threshold']:
            recommendations.append({
                'type': 'engagement_boost',
                'priority': 'high',
                'suggestion': 'Consider using more vibrant or contrasting colors',
                'confidence': 0.8,
                'expected_improvement': 0.2
            })
        
        # Harmony improvements
        harmony_score = harmony_analysis.get('overall_score', 0.5)
        if harmony_score < 0.6:
            recommendations.append({
                'type': 'color_harmony',
                'priority': 'medium',
                'suggestion': 'Improve color harmony using complementary or analogous schemes',
                'confidence': 0.7,
                'expected_improvement': 0.15
            })
        
        # Platform-specific recommendations
        platform_recs = self.platform_color_preferences.get_recommendations(
            color_sequence, platform
        )
        recommendations.extend(platform_recs)
        
        # Trend alignment recommendations
        trend_recs = self.color_trend_tracker.get_trend_recommendations(color_sequence)
        recommendations.extend(trend_recs)
        
        return recommendations
    
    def _learn_from_engagement(self, color_sequence: List[Dict[str, Any]], 
                             engagement_data: Dict[str, float],
                             platform: str):
        """Learn from engagement data to improve future predictions."""
        try:
            # Extract features and engagement score
            features = self._extract_color_features(color_sequence, platform)
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            
            # Store correlation data
            correlation_key = f"{platform}_{len(color_sequence)}"
            self.success_correlations[correlation_key].append({
                'features': features,
                'engagement': engagement_score,
                'timestamp': np.datetime64('now')
            })
            
            # Update platform preferences
            self.platform_color_preferences.update_preferences(
                color_sequence, engagement_data, platform
            )
            
            # Update trend tracker
            self.color_trend_tracker.update_trends(color_sequence, engagement_score)
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")


class ColorEngagementNet(nn.Module):
    """Neural network for predicting engagement from color features."""
    
    def __init__(self, input_dim: int = 64, hidden_dims: List[int] = [128, 64, 32]):
        super().__init__()
        
        layers = []
        prev_dim = input_dim
        
        for hidden_dim in hidden_dims:
            layers.extend([
                nn.Linear(prev_dim, hidden_dim),
                nn.BatchNorm1d(hidden_dim),
                nn.ReLU(),
                nn.Dropout(0.3)
            ])
            prev_dim = hidden_dim
        
        # Output layer
        layers.append(nn.Linear(prev_dim, 1))
        
        self.network = nn.Sequential(*layers)
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class ColorHarmonyAnalyzer:
    """Analyzes color harmony in video content."""
    
    def analyze_harmony(self, color_sequence: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze color harmony across the sequence."""
        if not color_sequence:
            return {'overall_score': 0.5, 'harmony_type': 'unknown'}
        
        # Analyze first frame colors for primary harmony
        first_colors = color_sequence[0]['colors']
        harmony_score = self.calculate_harmony_score(first_colors)
        harmony_type = self._detect_harmony_type(first_colors)
        
        # Calculate consistency across frames
        consistency = self._calculate_harmony_consistency(color_sequence)
        
        return {
            'overall_score': float(harmony_score),
            'harmony_type': harmony_type,
            'consistency': float(consistency),
            'frame_scores': [self.calculate_harmony_score(fd['colors']) for fd in color_sequence]
        }
    
    def calculate_harmony_score(self, colors: List[Tuple[int, int, int]]) -> float:
        """Calculate harmony score for a set of colors."""
        if len(colors) < 2:
            return 1.0
        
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
        
        return float(max(0, min(1, harmony_score)))
    
    def _detect_harmony_type(self, colors: List[Tuple[int, int, int]]) -> str:
        """Detect the type of color harmony."""
        if len(colors) < 2:
            return 'monochromatic'
        
        # Convert to HSV
        hsv_colors = []
        for color in colors[:3]:  # Analyze top 3 colors
            rgb = np.array(color) / 255.0
            hsv = colorsys.rgb_to_hsv(*rgb)
            hsv_colors.append(hsv)
        
        hues = [c[0] for c in hsv_colors]
        hue_range = max(hues) - min(hues)
        
        if hue_range < 0.1:
            return 'monochromatic'
        elif 0.45 < hue_range < 0.55:
            return 'complementary'
        elif 0.3 < hue_range < 0.4 or 0.6 < hue_range < 0.7:
            return 'triadic'
        elif hue_range < 0.25:
            return 'analogous'
        else:
            return 'mixed'
    
    def _calculate_harmony_consistency(self, color_sequence: List[Dict[str, Any]]) -> float:
        """Calculate harmony consistency across frames."""
        if len(color_sequence) <= 1:
            return 1.0
        
        harmony_scores = [self.calculate_harmony_score(fd['colors']) for fd in color_sequence]
        return 1.0 - np.std(harmony_scores)  # Lower std = higher consistency


class ColorTrendTracker:
    """Tracks color trends and their popularity."""
    
    def __init__(self):
        self.trend_data = defaultdict(list)
        self.current_trends = {}
    
    def get_trend_alignment(self, color_sequence: List[Dict[str, Any]]) -> float:
        """Get how well colors align with current trends."""
        if not color_sequence or not self.current_trends:
            return 0.5
        
        # Extract all colors from sequence
        all_colors = []
        for frame_data in color_sequence:
            all_colors.extend(frame_data['colors'])
        
        # Calculate alignment with trending colors
        alignment_scores = []
        for color in all_colors:
            max_alignment = 0.0
            for trend_color in self.current_trends.keys():
                similarity = self._color_similarity(color, trend_color)
                max_alignment = max(max_alignment, similarity)
            alignment_scores.append(max_alignment)
        
        return float(np.mean(alignment_scores))
    
    def get_trend_recommendations(self, color_sequence: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Get recommendations based on current trends."""
        recommendations = []
        
        alignment_score = self.get_trend_alignment(color_sequence)
        
        if alignment_score < 0.6:
            recommendations.append({
                'type': 'trend_alignment',
                'priority': 'medium',
                'suggestion': 'Consider incorporating more trending colors',
                'confidence': 0.6,
                'expected_improvement': 0.1
            })
        
        return recommendations
    
    def update_trends(self, color_sequence: List[Dict[str, Any]], engagement_score: float):
        """Update trend data with new engagement information."""
        timestamp = np.datetime64('now')
        
        for frame_data in color_sequence:
            for color in frame_data['colors']:
                self.trend_data[color].append({
                    'engagement': engagement_score,
                    'timestamp': timestamp
                })
        
        # Update current trends (simplified)
        self._update_current_trends()
    
    def _update_current_trends(self):
        """Update current trending colors."""
        # Simplified trend detection - in production would use more sophisticated analysis
        recent_threshold = np.datetime64('now') - np.timedelta64(30, 'D')
        
        color_scores = {}
        for color, entries in self.trend_data.items():
            recent_entries = [e for e in entries if e['timestamp'] > recent_threshold]
            if recent_entries:
                avg_engagement = np.mean([e['engagement'] for e in recent_entries])
                color_scores[color] = avg_engagement
        
        # Keep top trending colors
        self.current_trends = dict(sorted(
            color_scores.items(), key=lambda x: x[1], reverse=True
        )[:10])
    
    def _color_similarity(self, color1: Tuple[int, int, int], 
                         color2: Tuple[int, int, int]) -> float:
        """Calculate similarity between two colors."""
        diff = np.array(color1) - np.array(color2)
        distance = np.sqrt(np.sum(diff ** 2))
        max_distance = np.sqrt(3 * 255 ** 2)
        return 1.0 - (distance / max_distance)


class PlatformColorPreferences:
    """Manages platform-specific color preferences."""
    
    def __init__(self):
        self.platform_preferences = {
            'tiktok': {
                'preferred_schemes': ['vibrant', 'high_contrast'],
                'saturation_preference': 0.8,
                'brightness_preference': 0.7
            },
            'instagram': {
                'preferred_schemes': ['aesthetic', 'warm'],
                'saturation_preference': 0.6,
                'brightness_preference': 0.6
            },
            'youtube': {
                'preferred_schemes': ['professional', 'balanced'],
                'saturation_preference': 0.5,
                'brightness_preference': 0.5
            }
        }
        
        self.learning_data = defaultdict(list)
    
    def optimize_for_platform(self, color_sequence: List[Dict[str, Any]], 
                            platform: str) -> Dict[str, Any]:
        """Optimize colors for specific platform."""
        preferences = self.platform_preferences.get(platform, {})
        
        optimization = {
            'current_score': self.get_platform_score(color_sequence, platform),
            'recommended_adjustments': [],
            'target_metrics': preferences
        }
        
        if not color_sequence:
            return optimization
        
        # Analyze current colors
        all_colors = []
        for frame_data in color_sequence:
            all_colors.extend(frame_data['colors'])
        
        current_metrics = self._analyze_color_metrics(all_colors)
        
        # Generate adjustment recommendations
        adjustments = []
        
        target_saturation = preferences.get('saturation_preference', 0.5)
        if abs(current_metrics['avg_saturation'] - target_saturation) > 0.2:
            adjustments.append({
                'type': 'saturation',
                'current': current_metrics['avg_saturation'],
                'target': target_saturation,
                'priority': 'medium'
            })
        
        target_brightness = preferences.get('brightness_preference', 0.5)
        if abs(current_metrics['avg_brightness'] - target_brightness) > 0.2:
            adjustments.append({
                'type': 'brightness',
                'current': current_metrics['avg_brightness'],
                'target': target_brightness,
                'priority': 'medium'
            })
        
        optimization['recommended_adjustments'] = adjustments
        return optimization
    
    def get_platform_score(self, color_sequence: List[Dict[str, Any]], platform: str) -> float:
        """Get platform optimization score."""
        if not color_sequence:
            return 0.5
        
        preferences = self.platform_preferences.get(platform, {})
        if not preferences:
            return 0.5
        
        # Extract all colors
        all_colors = []
        for frame_data in color_sequence:
            all_colors.extend(frame_data['colors'])
        
        metrics = self._analyze_color_metrics(all_colors)
        
        # Calculate score based on preferences
        score = 0.0
        weight_sum = 0.0
        
        if 'saturation_preference' in preferences:
            sat_diff = abs(metrics['avg_saturation'] - preferences['saturation_preference'])
            score += (1.0 - sat_diff) * 0.4
            weight_sum += 0.4
        
        if 'brightness_preference' in preferences:
            bright_diff = abs(metrics['avg_brightness'] - preferences['brightness_preference'])
            score += (1.0 - bright_diff) * 0.4
            weight_sum += 0.4
        
        # Scheme preference (simplified)
        score += 0.2  # Base score for having colors
        weight_sum += 0.2
        
        return float(score / weight_sum if weight_sum > 0 else 0.5)
    
    def get_optimization_score(self, color_sequence: List[Dict[str, Any]], platform: str) -> float:
        """Get optimization score for platform."""
        return self.get_platform_score(color_sequence, platform)
    
    def get_recommendations(self, color_sequence: List[Dict[str, Any]], 
                          platform: str) -> List[Dict[str, Any]]:
        """Get platform-specific recommendations."""
        recommendations = []
        score = self.get_platform_score(color_sequence, platform)
        
        if score < 0.7:
            preferences = self.platform_preferences.get(platform, {})
            recommendations.append({
                'type': 'platform_optimization',
                'priority': 'medium',
                'suggestion': f'Optimize colors for {platform} preferences',
                'confidence': 0.7,
                'expected_improvement': 0.15,
                'details': preferences
            })
        
        return recommendations
    
    def update_preferences(self, color_sequence: List[Dict[str, Any]], 
                         engagement_data: Dict[str, float], platform: str):
        """Update platform preferences based on engagement data."""
        if not color_sequence:
            return
        
        all_colors = []
        for frame_data in color_sequence:
            all_colors.extend(frame_data['colors'])
        
        metrics = self._analyze_color_metrics(all_colors)
        engagement_score = engagement_data.get('overall_engagement', 0.5)
        
        self.learning_data[platform].append({
            'metrics': metrics,
            'engagement': engagement_score,
            'timestamp': np.datetime64('now')
        })
        
        # Update preferences based on learning data (simplified)
        self._update_platform_preferences(platform)
    
    def _analyze_color_metrics(self, colors: List[Tuple[int, int, int]]) -> Dict[str, float]:
        """Analyze color metrics."""
        if not colors:
            return {'avg_saturation': 0.5, 'avg_brightness': 0.5, 'avg_hue': 0.5}
        
        saturations = []
        brightnesses = []
        hues = []
        
        for color in colors:
            rgb = np.array(color) / 255.0
            hsv = colorsys.rgb_to_hsv(*rgb)
            hues.append(hsv[0])
            saturations.append(hsv[1])
            brightnesses.append(hsv[2])
        
        return {
            'avg_saturation': float(np.mean(saturations)),
            'avg_brightness': float(np.mean(brightnesses)),
            'avg_hue': float(np.mean(hues))
        }
    
    def _update_platform_preferences(self, platform: str):
        """Update platform preferences based on learning data."""
        data = self.learning_data.get(platform, [])
        if len(data) < 10:  # Need enough data points
            return
        
        # Find high-performing metrics
        high_engagement = [d for d in data if d['engagement'] > 0.7]
        if not high_engagement:
            return
        
        # Update preferences based on successful patterns
        avg_metrics = {
            'saturation_preference': np.mean([d['metrics']['avg_saturation'] for d in high_engagement]),
            'brightness_preference': np.mean([d['metrics']['avg_brightness'] for d in high_engagement])
        }
        
        # Update platform preferences
        if platform not in self.platform_preferences:
            self.platform_preferences[platform] = {}
        
        self.platform_preferences[platform].update(avg_metrics)