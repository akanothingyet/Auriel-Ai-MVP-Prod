"""
Platform Style Preferences
==========================

Learns and manages style preferences for different platforms.
Tracks which visual styles perform best on each platform and automatically
adjusts recommendations based on platform-specific audience preferences.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import logging
from collections import defaultdict
from enum import Enum

logger = logging.getLogger(__name__)


class StyleCategory(Enum):
    """Visual style categories."""
    MINIMAL = "minimal"
    VIBRANT = "vibrant"
    DRAMATIC = "dramatic"
    SOFT = "soft"
    PROFESSIONAL = "professional"
    AESTHETIC = "aesthetic"
    DARK = "dark"
    BRIGHT = "bright"
    WARM = "warm"
    COOL = "cool"
    VINTAGE = "vintage"
    MODERN = "modern"
    CINEMATIC = "cinematic"
    CASUAL = "casual"
    ARTISTIC = "artistic"


class PlatformStylePreferences:
    """Learns and manages platform-specific style preferences."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize platform style preferences."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize analysis components
        self.style_preference_model = self._init_preference_model(model_path)
        self.platform_analyzers = {
            'tiktok': TikTokStyleAnalyzer(),
            'instagram': InstagramStyleAnalyzer(),
            'youtube': YouTubeStyleAnalyzer()
        }
        
        # Learning data
        self.platform_performance = defaultdict(lambda: defaultdict(list))
        self.style_trends = defaultdict(list)
        self.audience_preferences = {}
        
        # Initialize base preferences
        self.base_preferences = self._init_base_preferences()
        
    def _init_preference_model(self, model_path: Optional[str]) -> nn.Module:
        """Initialize style preference prediction model."""
        model = StylePreferenceNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded style preference model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def _init_base_preferences(self) -> Dict[str, Dict[str, float]]:
        """Initialize base platform preferences."""
        return {
            'tiktok': {
                StyleCategory.VIBRANT.value: 0.9,
                StyleCategory.DRAMATIC.value: 0.8,
                StyleCategory.MODERN.value: 0.8,
                StyleCategory.BRIGHT.value: 0.7,
                StyleCategory.WARM.value: 0.6,
                StyleCategory.MINIMAL.value: 0.4,
                StyleCategory.VINTAGE.value: 0.3,
                StyleCategory.SOFT.value: 0.3
            },
            'instagram': {
                StyleCategory.AESTHETIC.value: 0.9,
                StyleCategory.WARM.value: 0.8,
                StyleCategory.SOFT.value: 0.7,
                StyleCategory.VINTAGE.value: 0.7,
                StyleCategory.ARTISTIC.value: 0.6,
                StyleCategory.MINIMAL.value: 0.6,
                StyleCategory.DRAMATIC.value: 0.4,
                StyleCategory.DARK.value: 0.3
            },
            'youtube': {
                StyleCategory.PROFESSIONAL.value: 0.9,
                StyleCategory.CINEMATIC.value: 0.8,
                StyleCategory.MODERN.value: 0.7,
                StyleCategory.BRIGHT.value: 0.6,
                StyleCategory.MINIMAL.value: 0.6,
                StyleCategory.CASUAL.value: 0.5,
                StyleCategory.VINTAGE.value: 0.4,
                StyleCategory.DRAMATIC.value: 0.5
            }
        }
    
    def analyze_style_preferences(self, frames: List[np.ndarray],
                                platform: str,
                                engagement_data: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """Analyze style preferences for platform."""
        analysis = {
            'detected_styles': [],
            'platform_alignment': 0.0,
            'preference_scores': {},
            'style_recommendations': [],
            'trend_analysis': {},
            'audience_match': 0.0
        }
        
        try:
            if not frames or platform not in self.platform_analyzers:
                logger.warning(f"Invalid input: frames={len(frames) if frames else 0}, platform={platform}")
                return analysis
            
            # Detect styles in content
            detected_styles = self._detect_content_styles(frames)
            analysis['detected_styles'] = detected_styles
            
            # Analyze platform alignment
            platform_alignment = self._calculate_platform_alignment(detected_styles, platform)
            analysis['platform_alignment'] = platform_alignment
            
            # Calculate preference scores
            preference_scores = self._calculate_preference_scores(detected_styles, platform)
            analysis['preference_scores'] = preference_scores
            
            # Generate style recommendations
            style_recommendations = self._generate_style_recommendations(
                detected_styles, platform, preference_scores
            )
            analysis['style_recommendations'] = style_recommendations
            
            # Analyze style trends
            trend_analysis = self._analyze_style_trends(detected_styles, platform)
            analysis['trend_analysis'] = trend_analysis
            
            # Calculate audience match
            audience_match = self._calculate_audience_match(detected_styles, platform)
            analysis['audience_match'] = audience_match
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(analysis, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in style preference analysis: {e}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _detect_content_styles(self, frames: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Detect visual styles in content."""
        detected_styles = []
        
        # Analyze representative frame
        frame = frames[len(frames) // 2] if frames else None
        if frame is None:
            return detected_styles
        
        # Extract style features
        style_features = self._extract_style_features(frame)
        
        # Classify styles using neural network
        features_tensor = torch.FloatTensor(style_features).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            prediction = self.style_preference_model(features_tensor)
            style_probs = torch.sigmoid(prediction).squeeze().cpu().numpy()
        
        # Map predictions to style categories
        style_categories = [style.value for style in StyleCategory]
        
        for i, prob in enumerate(style_probs):
            if i < len(style_categories) and prob > 0.3:  # Threshold for detection
                detected_styles.append({
                    'style': style_categories[i],
                    'confidence': float(prob),
                    'strength': float(prob),
                    'characteristics': self._analyze_style_characteristics(frame, style_categories[i])
                })
        
        return detected_styles
    
    def _extract_style_features(self, frame: np.ndarray) -> List[float]:
        """Extract features for style classification."""
        features = []
        
        # Convert to different color spaces
        import cv2
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Color features
        features.extend([
            float(np.mean(hsv[:, :, 0]) / 180.0),  # Hue
            float(np.mean(hsv[:, :, 1]) / 255.0),  # Saturation
            float(np.mean(hsv[:, :, 2]) / 255.0),  # Value
            float(np.std(hsv[:, :, 1]) / 255.0),   # Saturation variance
            float(np.std(hsv[:, :, 2]) / 255.0)    # Value variance
        ])
        
        # Contrast and brightness features
        features.extend([
            float(np.mean(gray) / 255.0),          # Brightness
            float(np.std(gray) / 255.0),           # Contrast
            float(np.min(gray) / 255.0),           # Shadow detail
            float(np.max(gray) / 255.0)            # Highlight detail
        ])
        
        # Color temperature features
        b_mean = np.mean(frame[:, :, 0])
        g_mean = np.mean(frame[:, :, 1])
        r_mean = np.mean(frame[:, :, 2])
        
        features.extend([
            float((r_mean - b_mean) / 255.0),      # Warmth
            float((g_mean - (r_mean + b_mean) / 2) / 255.0)  # Tint
        ])
        
        # Texture and detail features
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        features.extend([
            float(np.var(laplacian) / 1000.0),     # Texture variance
            float(np.mean(np.abs(laplacian)) / 255.0)  # Edge strength
        ])
        
        # Composition features
        h, w = gray.shape
        center_region = gray[h//4:3*h//4, w//4:3*w//4]
        edge_regions = [
            gray[:h//4, :], gray[3*h//4:, :],      # Top and bottom
            gray[:, :w//4], gray[:, 3*w//4:]       # Left and right
        ]
        
        center_brightness = np.mean(center_region) / 255.0
        edge_brightness = np.mean([np.mean(region) for region in edge_regions]) / 255.0
        
        features.extend([
            float(center_brightness),
            float(edge_brightness),
            float(center_brightness - edge_brightness)  # Vignette indicator
        ])
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _analyze_style_characteristics(self, frame: np.ndarray, style: str) -> Dict[str, float]:
        """Analyze characteristics of a specific style."""
        characteristics = {}
        
        import cv2
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        if style == StyleCategory.MINIMAL.value:
            # Analyze minimalism characteristics
            characteristics.update({
                'simplicity': self._calculate_visual_simplicity(frame),
                'whitespace': self._calculate_whitespace_ratio(gray),
                'color_restraint': 1.0 - (np.std(hsv[:, :, 1]) / 255.0)
            })
        
        elif style == StyleCategory.VIBRANT.value:
            # Analyze vibrancy characteristics
            characteristics.update({
                'saturation_intensity': float(np.mean(hsv[:, :, 1]) / 255.0),
                'color_diversity': self._calculate_color_diversity(frame),
                'energy_level': float(np.std(hsv) / 255.0)
            })
        
        elif style == StyleCategory.DRAMATIC.value:
            # Analyze dramatic characteristics
            characteristics.update({
                'contrast_level': float(np.std(gray) / 255.0),
                'shadow_depth': float(np.sum(gray < 85) / gray.size),
                'highlight_intensity': float(np.sum(gray > 170) / gray.size)
            })
        
        elif style == StyleCategory.WARM.value:
            # Analyze warmth characteristics
            r_mean = np.mean(frame[:, :, 2])
            b_mean = np.mean(frame[:, :, 0])
            characteristics.update({
                'warmth_level': float((r_mean - b_mean) / 255.0),
                'red_dominance': float(r_mean / 255.0),
                'orange_presence': self._detect_orange_presence(frame)
            })
        
        elif style == StyleCategory.VINTAGE.value:
            # Analyze vintage characteristics
            characteristics.update({
                'desaturation_level': 1.0 - float(np.mean(hsv[:, :, 1]) / 255.0),
                'sepia_tone': self._detect_sepia_tone(frame),
                'grain_level': self._estimate_grain_level(gray)
            })
        
        # Add common characteristics
        characteristics.update({
            'overall_brightness': float(np.mean(gray) / 255.0),
            'overall_contrast': float(np.std(gray) / 255.0),
            'color_harmony': self._calculate_color_harmony(frame)
        })
        
        return characteristics
    
    def _calculate_platform_alignment(self, detected_styles: List[Dict[str, Any]], 
                                    platform: str) -> float:
        """Calculate alignment with platform preferences."""
        if not detected_styles:
            return 0.5
        
        platform_prefs = self.base_preferences.get(platform, {})
        if not platform_prefs:
            return 0.5
        
        alignment_score = 0.0
        total_weight = 0.0
        
        for style_data in detected_styles:
            style = style_data['style']
            confidence = style_data['confidence']
            
            preference_score = platform_prefs.get(style, 0.5)
            alignment_score += preference_score * confidence
            total_weight += confidence
        
        return float(alignment_score / total_weight) if total_weight > 0 else 0.5
    
    def _calculate_preference_scores(self, detected_styles: List[Dict[str, Any]], 
                                   platform: str) -> Dict[str, float]:
        """Calculate preference scores for detected styles."""
        preference_scores = {}
        
        # Get learned preferences or use base preferences
        learned_prefs = self._get_learned_preferences(platform)
        base_prefs = self.base_preferences.get(platform, {})
        
        for style_data in detected_styles:
            style = style_data['style']
            confidence = style_data['confidence']
            
            # Combine learned and base preferences
            learned_score = learned_prefs.get(style, 0.5)
            base_score = base_prefs.get(style, 0.5)
            
            # Weight toward learned preferences if we have enough data
            data_count = len(self.platform_performance[platform][style])
            learning_weight = min(1.0, data_count / 10.0)  # Full weight after 10 samples
            
            combined_score = (learned_score * learning_weight + 
                            base_score * (1.0 - learning_weight))
            
            preference_scores[style] = float(combined_score * confidence)
        
        return preference_scores
    
    def _get_learned_preferences(self, platform: str) -> Dict[str, float]:
        """Get learned preferences for platform."""
        learned_prefs = {}
        
        for style, performance_data in self.platform_performance[platform].items():
            if len(performance_data) >= 3:  # Need minimum data
                recent_data = performance_data[-10:]  # Use recent performance
                avg_performance = np.mean([entry['engagement'] for entry in recent_data])
                learned_prefs[style] = float(avg_performance)
        
        return learned_prefs
    
    def _generate_style_recommendations(self, detected_styles: List[Dict[str, Any]],
                                      platform: str,
                                      preference_scores: Dict[str, float]) -> List[Dict[str, Any]]:
        """Generate style recommendations for platform optimization."""
        recommendations = []
        
        # Get platform analyzer
        analyzer = self.platform_analyzers.get(platform)
        if not analyzer:
            return recommendations
        
        # Get platform-specific recommendations
        platform_recs = analyzer.get_style_recommendations(detected_styles, preference_scores)
        recommendations.extend(platform_recs)
        
        # General improvement recommendations
        avg_preference_score = np.mean(list(preference_scores.values())) if preference_scores else 0.5
        
        if avg_preference_score < 0.6:
            recommendations.append({
                'category': 'style_alignment',
                'priority': 'high',
                'suggestion': f'Improve style alignment for {platform}',
                'current_score': float(avg_preference_score),
                'target_score': 0.8,
                'expected_improvement': 0.2
            })
        
        # Style diversity recommendations
        if len(detected_styles) > 4:
            recommendations.append({
                'category': 'style_simplification',
                'priority': 'medium',
                'suggestion': 'Simplify visual style for clearer identity',
                'specific_actions': [
                    'Focus on 2-3 main visual styles',
                    'Ensure style consistency',
                    'Avoid conflicting style elements'
                ],
                'expected_improvement': 0.1
            })
        
        return recommendations
    
    def _analyze_style_trends(self, detected_styles: List[Dict[str, Any]], 
                            platform: str) -> Dict[str, Any]:
        """Analyze current style trends for platform."""
        trend_analysis = {
            'trending_styles': [],
            'declining_styles': [],
            'stable_styles': [],
            'trend_alignment': 0.0
        }
        
        # Get recent trend data
        recent_trends = self.style_trends.get(platform, [])
        if len(recent_trends) < 5:
            return trend_analysis
        
        # Analyze trend directions
        recent_data = recent_trends[-20:]  # Last 20 entries
        style_trends = defaultdict(list)
        
        for trend_entry in recent_data:
            for style, score in trend_entry['style_scores'].items():
                style_trends[style].append(score)
        
        for style, scores in style_trends.items():
            if len(scores) >= 3:
                # Calculate trend direction
                trend_direction = np.corrcoef(range(len(scores)), scores)[0, 1]
                
                if trend_direction > 0.3:
                    trend_analysis['trending_styles'].append({
                        'style': style,
                        'trend_strength': float(trend_direction),
                        'current_score': float(scores[-1])
                    })
                elif trend_direction < -0.3:
                    trend_analysis['declining_styles'].append({
                        'style': style,
                        'trend_strength': float(abs(trend_direction)),
                        'current_score': float(scores[-1])
                    })
                else:
                    trend_analysis['stable_styles'].append({
                        'style': style,
                        'current_score': float(scores[-1])
                    })
        
        # Calculate trend alignment
        detected_style_names = [s['style'] for s in detected_styles]
        trending_style_names = [t['style'] for t in trend_analysis['trending_styles']]
        
        alignment_count = len(set(detected_style_names) & set(trending_style_names))
        trend_analysis['trend_alignment'] = float(alignment_count / max(1, len(detected_style_names)))
        
        return trend_analysis
    
    def _calculate_audience_match(self, detected_styles: List[Dict[str, Any]], 
                                platform: str) -> float:
        """Calculate audience preference match."""
        audience_prefs = self.audience_preferences.get(platform, {})
        
        if not audience_prefs or not detected_styles:
            return 0.5
        
        match_score = 0.0
        total_weight = 0.0
        
        for style_data in detected_styles:
            style = style_data['style']
            confidence = style_data['confidence']
            
            audience_score = audience_prefs.get(style, 0.5)
            match_score += audience_score * confidence
            total_weight += confidence
        
        return float(match_score / total_weight) if total_weight > 0 else 0.5
    
    def _learn_from_engagement(self, analysis: Dict[str, Any],
                             engagement_data: Dict[str, float],
                             platform: str):
        """Learn from engagement data to improve style preferences."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            
            # Learn from detected styles
            detected_styles = analysis.get('detected_styles', [])
            for style_data in detected_styles:
                style = style_data['style']
                confidence = style_data['confidence']
                
                learning_entry = {
                    'engagement': engagement_score,
                    'confidence': confidence,
                    'characteristics': style_data['characteristics'],
                    'timestamp': np.datetime64('now')
                }
                
                self.platform_performance[platform][style].append(learning_entry)
            
            # Update style trends
            style_scores = analysis.get('preference_scores', {})
            if style_scores:
                trend_entry = {
                    'style_scores': style_scores,
                    'engagement': engagement_score,
                    'timestamp': np.datetime64('now')
                }
                
                if platform not in self.style_trends:
                    self.style_trends[platform] = []
                self.style_trends[platform].append(trend_entry)
            
            # Update audience preferences
            self._update_audience_preferences(platform, engagement_score, detected_styles)
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")
    
    def _update_audience_preferences(self, platform: str, engagement_score: float,
                                   detected_styles: List[Dict[str, Any]]):
        """Update audience preferences based on engagement."""
        if platform not in self.audience_preferences:
            self.audience_preferences[platform] = {}
        
        # Update preferences based on high-performing content
        if engagement_score > 0.7:  # High engagement threshold
            for style_data in detected_styles:
                style = style_data['style']
                confidence = style_data['confidence']
                
                # Increase preference for successful styles
                current_pref = self.audience_preferences[platform].get(style, 0.5)
                updated_pref = current_pref + (confidence * 0.1)  # Small incremental update
                self.audience_preferences[platform][style] = min(1.0, updated_pref)
        
        elif engagement_score < 0.3:  # Low engagement threshold
            for style_data in detected_styles:
                style = style_data['style']
                confidence = style_data['confidence']
                
                # Decrease preference for unsuccessful styles
                current_pref = self.audience_preferences[platform].get(style, 0.5)
                updated_pref = current_pref - (confidence * 0.05)  # Smaller decrease
                self.audience_preferences[platform][style] = max(0.0, updated_pref)
    
    # Helper methods for style analysis
    def _calculate_visual_simplicity(self, frame: np.ndarray) -> float:
        """Calculate visual simplicity score."""
        import cv2
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Edge detection for complexity
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        # Color complexity
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        color_variance = np.var(hsv[:, :, 1])  # Saturation variance
        
        # Combine metrics (lower values = more simple)
        complexity = edge_density + (color_variance / 255.0)
        simplicity = 1.0 - min(1.0, complexity)
        
        return float(simplicity)
    
    def _calculate_whitespace_ratio(self, gray: np.ndarray) -> float:
        """Calculate whitespace ratio in image."""
        # Threshold for "white" space (bright areas with low detail)
        bright_threshold = 200
        bright_mask = gray > bright_threshold
        
        # Calculate variance in bright areas
        if np.sum(bright_mask) > 0:
            bright_variance = np.var(gray[bright_mask])
            low_detail_mask = bright_mask & (bright_variance < 100)
            whitespace_ratio = np.sum(low_detail_mask) / gray.size
        else:
            whitespace_ratio = 0.0
        
        return float(whitespace_ratio)
    
    def _calculate_color_diversity(self, frame: np.ndarray) -> float:
        """Calculate color diversity in frame."""
        import cv2
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Calculate number of distinct hues
        hue_hist = cv2.calcHist([hsv], [0], None, [180], [0, 180])
        non_zero_hues = np.count_nonzero(hue_hist)
        
        # Normalize by maximum possible hues
        diversity = non_zero_hues / 180.0
        
        return float(diversity)
    
    def _detect_orange_presence(self, frame: np.ndarray) -> float:
        """Detect presence of orange tones."""
        import cv2
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Orange hue range (approximately 10-25 in OpenCV HSV)
        orange_mask = (hsv[:, :, 0] >= 10) & (hsv[:, :, 0] <= 25) & (hsv[:, :, 1] > 50)
        orange_ratio = np.sum(orange_mask) / orange_mask.size
        
        return float(orange_ratio)
    
    def _detect_sepia_tone(self, frame: np.ndarray) -> float:
        """Detect sepia tone characteristics."""
        # Sepia typically has warm, desaturated colors
        import cv2
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Check for warm hues with low saturation
        warm_hues = (hsv[:, :, 0] >= 10) & (hsv[:, :, 0] <= 40)  # Orange to yellow
        low_saturation = hsv[:, :, 1] < 100
        sepia_mask = warm_hues & low_saturation
        
        sepia_ratio = np.sum(sepia_mask) / sepia_mask.size
        return float(sepia_ratio)
    
    def _estimate_grain_level(self, gray: np.ndarray) -> float:
        """Estimate film grain level."""
        import cv2
        
        # High frequency noise estimation
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        noise = gray.astype(np.float32) - blur.astype(np.float32)
        grain_level = np.std(noise) / 255.0
        
        return float(grain_level)
    
    def _calculate_color_harmony(self, frame: np.ndarray) -> float:
        """Calculate color harmony score."""
        import cv2
        from sklearn.cluster import KMeans
        
        # Extract dominant colors
        small_frame = cv2.resize(frame, (100, 100))
        pixels = small_frame.reshape(-1, 3)
        
        try:
            kmeans = KMeans(n_clusters=5, random_state=42, n_init=10)
            kmeans.fit(pixels)
            dominant_colors = kmeans.cluster_centers_
            
            # Convert to HSV for harmony analysis
            import colorsys
            hsv_colors = []
            for color in dominant_colors:
                rgb = color / 255.0
                hsv = colorsys.rgb_to_hsv(*rgb)
                hsv_colors.append(hsv)
            
            # Calculate hue relationships
            hue_diffs = []
            for i in range(len(hsv_colors)):
                for j in range(i + 1, len(hsv_colors)):
                    diff = abs(hsv_colors[i][0] - hsv_colors[j][0])
                    diff = min(diff, 1.0 - diff)  # Handle circular hue
                    hue_diffs.append(diff)
            
            if hue_diffs:
                avg_diff = np.mean(hue_diffs)
                # Good harmony at specific intervals
                harmony_targets = [0.0, 0.33, 0.5, 0.67]
                min_distance = min(abs(avg_diff - target) for target in harmony_targets)
                harmony_score = 1.0 - (min_distance * 2)
                return float(max(0.0, min(1.0, harmony_score)))
        
        except Exception:
            pass
        
        return 0.5


class StylePreferenceNet(nn.Module):
    """Neural network for style preference prediction."""
    
    def __init__(self, input_dim: int = 32, num_styles: int = 15):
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
            
            nn.Linear(16, num_styles)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class TikTokStyleAnalyzer:
    """Analyzes styles for TikTok platform."""
    
    def get_style_recommendations(self, detected_styles: List[Dict[str, Any]],
                                preference_scores: Dict[str, float]) -> List[Dict[str, Any]]:
        """Get TikTok-specific style recommendations."""
        recommendations = []
        
        # Check for vibrant style
        has_vibrant = any(s['style'] == StyleCategory.VIBRANT.value for s in detected_styles)
        if not has_vibrant:
            recommendations.append({
                'category': 'tiktok_vibrancy',
                'priority': 'high',
                'suggestion': 'Add vibrant visual elements for TikTok',
                'specific_actions': [
                    'Boost color saturation',
                    'Use bright, eye-catching colors',
                    'Add dynamic visual elements'
                ],
                'expected_improvement': 0.2
            })
        
        # Check for modern style
        has_modern = any(s['style'] == StyleCategory.MODERN.value for s in detected_styles)
        if not has_modern:
            recommendations.append({
                'category': 'tiktok_modernization',
                'priority': 'medium',
                'suggestion': 'Modernize visual style for TikTok audience',
                'specific_actions': [
                    'Use contemporary visual trends',
                    'Apply modern editing techniques',
                    'Follow current TikTok aesthetics'
                ],
                'expected_improvement': 0.15
            })
        
        return recommendations


class InstagramStyleAnalyzer:
    """Analyzes styles for Instagram platform."""
    
    def get_style_recommendations(self, detected_styles: List[Dict[str, Any]],
                                preference_scores: Dict[str, float]) -> List[Dict[str, Any]]:
        """Get Instagram-specific style recommendations."""
        recommendations = []
        
        # Check for aesthetic style
        has_aesthetic = any(s['style'] == StyleCategory.AESTHETIC.value for s in detected_styles)
        if not has_aesthetic:
            recommendations.append({
                'category': 'instagram_aesthetic',
                'priority': 'high',
                'suggestion': 'Enhance aesthetic appeal for Instagram',
                'specific_actions': [
                    'Apply Instagram-friendly filters',
                    'Focus on visual harmony',
                    'Use pleasing color palettes'
                ],
                'expected_improvement': 0.18
            })
        
        # Check for warm style
        has_warm = any(s['style'] == StyleCategory.WARM.value for s in detected_styles)
        if not has_warm:
            recommendations.append({
                'category': 'instagram_warmth',
                'priority': 'medium',
                'suggestion': 'Add warmth to visual style',
                'specific_actions': [
                    'Increase warm color tones',
                    'Apply warm-toned filters',
                    'Enhance golden hour aesthetics'
                ],
                'expected_improvement': 0.12
            })
        
        return recommendations


class YouTubeStyleAnalyzer:
    """Analyzes styles for YouTube platform."""
    
    def get_style_recommendations(self, detected_styles: List[Dict[str, Any]],
                                preference_scores: Dict[str, float]) -> List[Dict[str, Any]]:
        """Get YouTube-specific style recommendations."""
        recommendations = []
        
        # Check for professional style
        has_professional = any(s['style'] == StyleCategory.PROFESSIONAL.value for s in detected_styles)
        if not has_professional:
            recommendations.append({
                'category': 'youtube_professionalism',
                'priority': 'high',
                'suggestion': 'Enhance professional appearance for YouTube',
                'specific_actions': [
                    'Use professional color grading',
                    'Ensure consistent visual quality',
                    'Apply cinematic techniques'
                ],
                'expected_improvement': 0.15
            })
        
        # Check for cinematic style
        has_cinematic = any(s['style'] == StyleCategory.CINEMATIC.value for s in detected_styles)
        if not has_cinematic:
            recommendations.append({
                'category': 'youtube_cinematic',
                'priority': 'medium',
                'suggestion': 'Add cinematic elements for YouTube',
                'specific_actions': [
                    'Use cinematic aspect ratios',
                    'Apply professional transitions',
                    'Enhance visual storytelling'
                ],
                'expected_improvement': 0.12
            })
        
        return recommendations