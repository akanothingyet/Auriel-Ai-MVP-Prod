"""
Filter Effectiveness Analyzer
============================

Analyzes the effectiveness of different filters and visual effects on engagement.
Learns which filters work best for different content types and platforms,
tracking performance over time to optimize filter selection.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
import logging
from collections import defaultdict
from enum import Enum

logger = logging.getLogger(__name__)


class FilterType(Enum):
    """Enumeration of filter types."""
    BRIGHTNESS = "brightness"
    CONTRAST = "contrast"
    SATURATION = "saturation"
    WARMTH = "warmth"
    VINTAGE = "vintage"
    DRAMATIC = "dramatic"
    SOFT = "soft"
    SHARP = "sharp"
    VIGNETTE = "vignette"
    BLUR = "blur"
    NOISE = "noise"
    SEPIA = "sepia"
    BLACK_WHITE = "black_white"
    COLOR_POP = "color_pop"
    FADE = "fade"


class FilterEffectivenessAnalyzer:
    """Analyzes effectiveness of filters and visual effects."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize filter effectiveness analyzer."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize analysis components
        self.filter_classifier = self._init_filter_classifier(model_path)
        self.filter_detector = FilterDetector()
        self.effectiveness_predictor = FilterEffectivenessPredictor()
        self.platform_filter_analyzer = PlatformFilterAnalyzer()
        
        # Learning data
        self.filter_performance = defaultdict(list)
        self.platform_preferences = {}
        self.filter_combinations = defaultdict(list)
        
    def _init_filter_classifier(self, model_path: Optional[str]) -> nn.Module:
        """Initialize filter classification model."""
        model = FilterClassificationNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded filter model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def analyze_filter_effectiveness(self, frames: List[np.ndarray],
                                   engagement_data: Optional[Dict[str, float]] = None,
                                   platform: str = 'general') -> Dict[str, Any]:
        """Analyze filter effectiveness in video frames."""
        analysis = {
            'detected_filters': [],
            'filter_combinations': [],
            'effectiveness_scores': {},
            'platform_optimization': {},
            'engagement_correlation': 0.0,
            'recommendations': []
        }
        
        try:
            if not frames:
                logger.warning("No frames provided for filter analysis")
                return analysis
            
            # Detect applied filters
            detected_filters = self._detect_applied_filters(frames)
            analysis['detected_filters'] = detected_filters
            
            # Analyze filter combinations
            filter_combinations = self._analyze_filter_combinations(detected_filters)
            analysis['filter_combinations'] = filter_combinations
            
            # Calculate effectiveness scores
            effectiveness_scores = self._calculate_filter_effectiveness(
                detected_filters, filter_combinations, platform
            )
            analysis['effectiveness_scores'] = effectiveness_scores
            
            # Platform-specific optimization
            platform_optimization = self.platform_filter_analyzer.analyze_platform_fit(
                detected_filters, platform
            )
            analysis['platform_optimization'] = platform_optimization
            
            # Calculate engagement correlation
            engagement_correlation = self._calculate_engagement_correlation(
                detected_filters, platform
            )
            analysis['engagement_correlation'] = engagement_correlation
            
            # Generate recommendations
            recommendations = self._generate_filter_recommendations(
                analysis, platform
            )
            analysis['recommendations'] = recommendations
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(analysis, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in filter effectiveness analysis: {e}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _detect_applied_filters(self, frames: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Detect filters applied to frames."""
        detected_filters = []
        
        for i, frame in enumerate(frames):
            frame_filters = self._detect_frame_filters(frame, i)
            detected_filters.extend(frame_filters)
        
        return detected_filters
    
    def _detect_frame_filters(self, frame: np.ndarray, frame_index: int) -> List[Dict[str, Any]]:
        """Detect filters applied to a single frame."""
        filters = []
        
        # Extract filter features
        filter_features = self._extract_filter_features(frame)
        
        # Classify filters using neural network
        features_tensor = torch.FloatTensor(filter_features).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            prediction = self.filter_classifier(features_tensor)
            filter_probs = torch.sigmoid(prediction).squeeze().cpu().numpy()
        
        # Map predictions to filter types
        filter_types = [filter_type.value for filter_type in FilterType]
        
        for i, prob in enumerate(filter_probs):
            if i < len(filter_types) and prob > 0.3:  # Threshold for detection
                filters.append({
                    'frame_index': frame_index,
                    'filter_type': filter_types[i],
                    'intensity': float(prob),
                    'confidence': float(prob),
                    'features': self._analyze_specific_filter(frame, filter_types[i])
                })
        
        return filters
    
    def _extract_filter_features(self, frame: np.ndarray) -> List[float]:
        """Extract features for filter detection."""
        features = []
        
        # Convert to different color spaces
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Color distribution features
        features.extend([
            float(np.mean(hsv[:, :, 0]) / 180.0),  # Hue
            float(np.mean(hsv[:, :, 1]) / 255.0),  # Saturation
            float(np.mean(hsv[:, :, 2]) / 255.0),  # Value
            float(np.std(hsv[:, :, 1]) / 255.0),   # Saturation variance
        ])
        
        # Brightness and contrast features
        features.extend([
            float(np.mean(gray) / 255.0),          # Brightness
            float(np.std(gray) / 255.0),           # Contrast
            float(np.min(gray) / 255.0),           # Shadow detail
            float(np.max(gray) / 255.0),           # Highlight detail
        ])
        
        # Color temperature features
        b_mean = np.mean(frame[:, :, 0])
        g_mean = np.mean(frame[:, :, 1])
        r_mean = np.mean(frame[:, :, 2])
        
        features.extend([
            float((r_mean - b_mean) / 255.0),      # Warmth indicator
            float((g_mean - (r_mean + b_mean) / 2) / 255.0),  # Tint indicator
        ])
        
        # Texture and sharpness features
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        features.extend([
            float(np.var(laplacian) / 1000.0),     # Sharpness
            float(np.mean(np.abs(laplacian)) / 255.0),  # Edge strength
        ])
        
        # Histogram features
        hist_b = cv2.calcHist([frame], [0], None, [32], [0, 256])
        hist_g = cv2.calcHist([frame], [1], None, [32], [0, 256])
        hist_r = cv2.calcHist([frame], [2], None, [32], [0, 256])
        
        # Normalize histograms
        hist_b = hist_b.flatten() / (frame.shape[0] * frame.shape[1])
        hist_g = hist_g.flatten() / (frame.shape[0] * frame.shape[1])
        hist_r = hist_r.flatten() / (frame.shape[0] * frame.shape[1])
        
        # Add histogram statistics
        features.extend([
            float(np.std(hist_r)),  # Color distribution variance
            float(np.std(hist_g)),
            float(np.std(hist_b)),
        ])
        
        # Vignette detection
        h, w = gray.shape
        center_y, center_x = h // 2, w // 2
        
        # Create distance map from center
        y, x = np.ogrid[:h, :w]
        distance = np.sqrt((x - center_x)**2 + (y - center_y)**2)
        max_distance = np.sqrt(center_x**2 + center_y**2)
        normalized_distance = distance / max_distance
        
        # Calculate correlation between distance and brightness
        vignette_correlation = np.corrcoef(normalized_distance.flatten(), gray.flatten())[0, 1]
        features.append(float(vignette_correlation if not np.isnan(vignette_correlation) else 0.0))
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _analyze_specific_filter(self, frame: np.ndarray, filter_type: str) -> Dict[str, float]:
        """Analyze specific characteristics of a detected filter."""
        features = {}
        
        if filter_type == FilterType.BRIGHTNESS.value:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            features['brightness_level'] = float(np.mean(gray) / 255.0)
            features['brightness_variance'] = float(np.std(gray) / 255.0)
        
        elif filter_type == FilterType.CONTRAST.value:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            features['contrast_level'] = float(np.std(gray) / 255.0)
            features['dynamic_range'] = float((np.max(gray) - np.min(gray)) / 255.0)
        
        elif filter_type == FilterType.SATURATION.value:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            features['saturation_level'] = float(np.mean(hsv[:, :, 1]) / 255.0)
            features['saturation_variance'] = float(np.std(hsv[:, :, 1]) / 255.0)
        
        elif filter_type == FilterType.WARMTH.value:
            b_mean = np.mean(frame[:, :, 0])
            r_mean = np.mean(frame[:, :, 2])
            features['warmth_level'] = float((r_mean - b_mean) / 255.0)
        
        elif filter_type == FilterType.VINTAGE.value:
            # Vintage typically has desaturated colors and warmth
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            features['vintage_saturation'] = float(np.mean(hsv[:, :, 1]) / 255.0)
            features['vintage_warmth'] = float((np.mean(frame[:, :, 2]) - np.mean(frame[:, :, 0])) / 255.0)
        
        elif filter_type == FilterType.SHARP.value:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            laplacian = cv2.Laplacian(gray, cv2.CV_64F)
            features['sharpness_level'] = float(np.var(laplacian) / 1000.0)
        
        elif filter_type == FilterType.VIGNETTE.value:
            features.update(self._analyze_vignette_effect(frame))
        
        return features
    
    def _analyze_vignette_effect(self, frame: np.ndarray) -> Dict[str, float]:
        """Analyze vignette effect characteristics."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        center_y, center_x = h // 2, w // 2
        
        # Create radial distance map
        y, x = np.ogrid[:h, :w]
        distance = np.sqrt((x - center_x)**2 + (y - center_y)**2)
        max_distance = np.sqrt(center_x**2 + center_y**2)
        normalized_distance = distance / max_distance
        
        # Analyze brightness vs distance relationship
        center_brightness = np.mean(gray[center_y-20:center_y+20, center_x-20:center_x+20])
        edge_brightness = np.mean([
            np.mean(gray[:20, :]),     # Top edge
            np.mean(gray[-20:, :]),    # Bottom edge
            np.mean(gray[:, :20]),     # Left edge
            np.mean(gray[:, -20:])     # Right edge
        ])
        
        vignette_strength = (center_brightness - edge_brightness) / 255.0
        
        return {
            'vignette_strength': float(vignette_strength),
            'center_brightness': float(center_brightness / 255.0),
            'edge_brightness': float(edge_brightness / 255.0)
        }
    
    def _analyze_filter_combinations(self, detected_filters: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Analyze combinations of filters applied together."""
        combinations = []
        
        # Group filters by frame
        frame_filters = defaultdict(list)
        for filter_data in detected_filters:
            frame_index = filter_data['frame_index']
            frame_filters[frame_index].append(filter_data)
        
        # Analyze combinations within each frame
        for frame_index, filters in frame_filters.items():
            if len(filters) > 1:
                # Create combination signature
                filter_types = sorted([f['filter_type'] for f in filters])
                combination_signature = '+'.join(filter_types)
                
                # Calculate combined intensity
                combined_intensity = np.mean([f['intensity'] for f in filters])
                
                combinations.append({
                    'frame_index': frame_index,
                    'combination_signature': combination_signature,
                    'filter_types': filter_types,
                    'combined_intensity': float(combined_intensity),
                    'num_filters': len(filters),
                    'individual_filters': filters
                })
        
        return combinations
    
    def _calculate_filter_effectiveness(self, detected_filters: List[Dict[str, Any]],
                                      filter_combinations: List[Dict[str, Any]],
                                      platform: str) -> Dict[str, Any]:
        """Calculate effectiveness scores for detected filters."""
        effectiveness = {
            'individual_filters': {},
            'filter_combinations': {},
            'overall_effectiveness': 0.0,
            'platform_alignment': 0.0
        }
        
        # Individual filter effectiveness
        filter_counts = defaultdict(int)
        filter_intensities = defaultdict(list)
        
        for filter_data in detected_filters:
            filter_type = filter_data['filter_type']
            intensity = filter_data['intensity']
            
            filter_counts[filter_type] += 1
            filter_intensities[filter_type].append(intensity)
        
        for filter_type, count in filter_counts.items():
            avg_intensity = np.mean(filter_intensities[filter_type])
            historical_effectiveness = self._get_historical_filter_effectiveness(filter_type, platform)
            
            # Combine intensity and historical performance
            filter_effectiveness = (avg_intensity * 0.4 + historical_effectiveness * 0.6)
            effectiveness['individual_filters'][filter_type] = float(filter_effectiveness)
        
        # Filter combination effectiveness
        combination_counts = defaultdict(int)
        for combo in filter_combinations:
            signature = combo['combination_signature']
            combination_counts[signature] += 1
        
        for signature, count in combination_counts.items():
            combo_effectiveness = self._get_historical_combination_effectiveness(signature, platform)
            effectiveness['filter_combinations'][signature] = float(combo_effectiveness)
        
        # Overall effectiveness
        if effectiveness['individual_filters']:
            effectiveness['overall_effectiveness'] = float(
                np.mean(list(effectiveness['individual_filters'].values()))
            )
        
        # Platform alignment
        effectiveness['platform_alignment'] = self._calculate_platform_filter_alignment(
            detected_filters, platform
        )
        
        return effectiveness
    
    def _get_historical_filter_effectiveness(self, filter_type: str, platform: str) -> float:
        """Get historical effectiveness for filter type."""
        key = f"{platform}_{filter_type}"
        performance_data = self.filter_performance.get(key, [])
        
        if performance_data:
            recent_data = performance_data[-10:]  # Use recent data
            return float(np.mean([entry['engagement'] for entry in recent_data]))
        
        # Default effectiveness scores
        default_scores = {
            FilterType.BRIGHTNESS.value: 0.6,
            FilterType.CONTRAST.value: 0.7,
            FilterType.SATURATION.value: 0.8,
            FilterType.WARMTH.value: 0.6,
            FilterType.VINTAGE.value: 0.5,
            FilterType.DRAMATIC.value: 0.7,
            FilterType.SOFT.value: 0.5,
            FilterType.SHARP.value: 0.6,
            FilterType.VIGNETTE.value: 0.4,
            FilterType.COLOR_POP.value: 0.8
        }
        
        return default_scores.get(filter_type, 0.5)
    
    def _get_historical_combination_effectiveness(self, signature: str, platform: str) -> float:
        """Get historical effectiveness for filter combination."""
        key = f"{platform}_{signature}"
        combo_data = self.filter_combinations.get(key, [])
        
        if combo_data:
            recent_data = combo_data[-5:]
            return float(np.mean([entry['engagement'] for entry in recent_data]))
        
        # Estimate based on individual filter effectiveness
        filter_types = signature.split('+')
        individual_scores = [
            self._get_historical_filter_effectiveness(ft, platform) 
            for ft in filter_types
        ]
        
        if individual_scores:
            # Combination penalty (too many filters can be overwhelming)
            penalty = 1.0 - (len(filter_types) - 1) * 0.1
            return float(np.mean(individual_scores) * max(0.5, penalty))
        
        return 0.5
    
    def _calculate_platform_filter_alignment(self, detected_filters: List[Dict[str, Any]], 
                                           platform: str) -> float:
        """Calculate how well filters align with platform preferences."""
        platform_preferences = {
            'tiktok': {
                'preferred': [FilterType.SATURATION.value, FilterType.DRAMATIC.value, FilterType.COLOR_POP.value],
                'discouraged': [FilterType.VINTAGE.value, FilterType.SOFT.value]
            },
            'instagram': {
                'preferred': [FilterType.WARMTH.value, FilterType.VINTAGE.value, FilterType.SOFT.value],
                'discouraged': [FilterType.DRAMATIC.value, FilterType.SHARP.value]
            },
            'youtube': {
                'preferred': [FilterType.CONTRAST.value, FilterType.SHARP.value, FilterType.BRIGHTNESS.value],
                'discouraged': [FilterType.VINTAGE.value, FilterType.VIGNETTE.value]
            }
        }
        
        prefs = platform_preferences.get(platform, platform_preferences['youtube'])
        
        if not detected_filters:
            return 0.5
        
        alignment_score = 0.0
        total_weight = 0.0
        
        for filter_data in detected_filters:
            filter_type = filter_data['filter_type']
            intensity = filter_data['intensity']
            
            if filter_type in prefs['preferred']:
                alignment_score += intensity * 1.0
            elif filter_type in prefs['discouraged']:
                alignment_score += intensity * 0.2
            else:
                alignment_score += intensity * 0.6
            
            total_weight += intensity
        
        return float(alignment_score / total_weight) if total_weight > 0 else 0.5
    
    def _calculate_engagement_correlation(self, detected_filters: List[Dict[str, Any]], 
                                        platform: str) -> float:
        """Calculate correlation between detected filters and engagement."""
        if not detected_filters:
            return 0.5
        
        # Get weighted average effectiveness
        total_effectiveness = 0.0
        total_weight = 0.0
        
        for filter_data in detected_filters:
            filter_type = filter_data['filter_type']
            intensity = filter_data['intensity']
            effectiveness = self._get_historical_filter_effectiveness(filter_type, platform)
            
            total_effectiveness += effectiveness * intensity
            total_weight += intensity
        
        return float(total_effectiveness / total_weight) if total_weight > 0 else 0.5
    
    def _generate_filter_recommendations(self, analysis: Dict[str, Any], 
                                       platform: str) -> List[Dict[str, Any]]:
        """Generate filter optimization recommendations."""
        recommendations = []
        
        effectiveness_scores = analysis.get('effectiveness_scores', {})
        platform_optimization = analysis.get('platform_optimization', {})
        
        # Overall effectiveness recommendations
        overall_effectiveness = effectiveness_scores.get('overall_effectiveness', 0.5)
        if overall_effectiveness < 0.6:
            recommendations.append({
                'category': 'filter_effectiveness',
                'priority': 'high',
                'suggestion': 'Improve filter selection for better engagement',
                'specific_actions': [
                    'Use more effective filter types',
                    'Adjust filter intensity',
                    'Consider platform preferences'
                ],
                'expected_improvement': 0.2
            })
        
        # Platform alignment recommendations
        platform_alignment = effectiveness_scores.get('platform_alignment', 0.5)
        if platform_alignment < 0.7:
            platform_recs = self._get_platform_filter_recommendations(platform)
            recommendations.extend(platform_recs)
        
        # Individual filter recommendations
        individual_filters = effectiveness_scores.get('individual_filters', {})
        low_performing_filters = [
            filter_type for filter_type, score in individual_filters.items()
            if score < 0.4
        ]
        
        if low_performing_filters:
            recommendations.append({
                'category': 'individual_filters',
                'priority': 'medium',
                'suggestion': f'Replace underperforming filters: {", ".join(low_performing_filters)}',
                'specific_actions': [
                    'Remove low-effectiveness filters',
                    'Use platform-preferred filters',
                    'Test alternative filter combinations'
                ],
                'expected_improvement': 0.15
            })
        
        return recommendations
    
    def _get_platform_filter_recommendations(self, platform: str) -> List[Dict[str, Any]]:
        """Get platform-specific filter recommendations."""
        recommendations = []
        
        platform_guidance = {
            'tiktok': {
                'recommended_filters': [FilterType.SATURATION.value, FilterType.DRAMATIC.value, FilterType.COLOR_POP.value],
                'avoid_filters': [FilterType.VINTAGE.value, FilterType.SOFT.value],
                'description': 'Use vibrant, eye-catching filters for TikTok'
            },
            'instagram': {
                'recommended_filters': [FilterType.WARMTH.value, FilterType.VINTAGE.value, FilterType.SOFT.value],
                'avoid_filters': [FilterType.DRAMATIC.value, FilterType.SHARP.value],
                'description': 'Use aesthetic, warm filters for Instagram'
            },
            'youtube': {
                'recommended_filters': [FilterType.CONTRAST.value, FilterType.SHARP.value, FilterType.BRIGHTNESS.value],
                'avoid_filters': [FilterType.VINTAGE.value, FilterType.VIGNETTE.value],
                'description': 'Use professional, clear filters for YouTube'
            }
        }
        
        guidance = platform_guidance.get(platform, platform_guidance['youtube'])
        
        recommendations.append({
            'category': f'platform_{platform}',
            'priority': 'medium',
            'suggestion': guidance['description'],
            'specific_actions': [
                f"Recommended: {', '.join(guidance['recommended_filters'])}",
                f"Avoid: {', '.join(guidance['avoid_filters'])}"
            ],
            'expected_improvement': 0.15
        })
        
        return recommendations
    
    def _learn_from_engagement(self, analysis: Dict[str, Any],
                             engagement_data: Dict[str, float],
                             platform: str):
        """Learn from engagement data to improve filter effectiveness predictions."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            
            # Learn from individual filters
            detected_filters = analysis.get('detected_filters', [])
            for filter_data in detected_filters:
                filter_type = filter_data['filter_type']
                intensity = filter_data['intensity']
                
                learning_entry = {
                    'engagement': engagement_score,
                    'intensity': intensity,
                    'timestamp': np.datetime64('now')
                }
                
                key = f"{platform}_{filter_type}"
                self.filter_performance[key].append(learning_entry)
            
            # Learn from filter combinations
            filter_combinations = analysis.get('filter_combinations', [])
            for combo in filter_combinations:
                signature = combo['combination_signature']
                combined_intensity = combo['combined_intensity']
                
                learning_entry = {
                    'engagement': engagement_score,
                    'intensity': combined_intensity,
                    'num_filters': combo['num_filters'],
                    'timestamp': np.datetime64('now')
                }
                
                key = f"{platform}_{signature}"
                self.filter_combinations[key].append(learning_entry)
            
            # Update platform preferences
            self._update_platform_filter_preferences(platform, engagement_score, detected_filters)
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")
    
    def _update_platform_filter_preferences(self, platform: str, 
                                           engagement_score: float,
                                           detected_filters: List[Dict[str, Any]]):
        """Update platform-specific filter preferences."""
        if platform not in self.platform_preferences:
            self.platform_preferences[platform] = defaultdict(list)
        
        for filter_data in detected_filters:
            filter_type = filter_data['filter_type']
            intensity = filter_data['intensity']
            
            self.platform_preferences[platform][filter_type].append({
                'engagement': engagement_score,
                'intensity': intensity,
                'timestamp': np.datetime64('now')
            })


class FilterClassificationNet(nn.Module):
    """Neural network for filter classification."""
    
    def __init__(self, input_dim: int = 32, num_filters: int = 15):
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
            
            nn.Linear(16, num_filters)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class FilterDetector:
    """Detects presence and characteristics of filters."""
    
    def detect_filter_presence(self, frame: np.ndarray) -> Dict[str, float]:
        """Detect presence of various filters in frame."""
        detections = {}
        
        # Brightness/Exposure detection
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        brightness = np.mean(gray) / 255.0
        
        if brightness > 0.7:
            detections['brightness_boost'] = min(1.0, (brightness - 0.5) * 2)
        elif brightness < 0.3:
            detections['brightness_reduction'] = min(1.0, (0.5 - brightness) * 2)
        
        # Saturation detection
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        saturation = np.mean(hsv[:, :, 1]) / 255.0
        
        if saturation > 0.6:
            detections['saturation_boost'] = min(1.0, (saturation - 0.4) * 1.67)
        
        # Contrast detection
        contrast = np.std(gray) / 255.0
        if contrast > 0.3:
            detections['contrast_boost'] = min(1.0, contrast * 2)
        
        return detections


class FilterEffectivenessPredictor:
    """Predicts effectiveness of filter applications."""
    
    def predict_filter_effectiveness(self, filter_type: str, intensity: float,
                                   content_features: Dict[str, float],
                                   platform: str) -> float:
        """Predict effectiveness of applying a filter."""
        # Simple heuristic-based prediction
        base_effectiveness = {
            FilterType.SATURATION.value: 0.7,
            FilterType.CONTRAST.value: 0.6,
            FilterType.BRIGHTNESS.value: 0.5,
            FilterType.WARMTH.value: 0.6,
            FilterType.DRAMATIC.value: 0.8,
            FilterType.VINTAGE.value: 0.5,
            FilterType.SHARP.value: 0.6
        }.get(filter_type, 0.5)
        
        # Platform adjustments
        platform_multipliers = {
            'tiktok': {
                FilterType.SATURATION.value: 1.2,
                FilterType.DRAMATIC.value: 1.3,
                FilterType.VINTAGE.value: 0.7
            },
            'instagram': {
                FilterType.WARMTH.value: 1.2,
                FilterType.VINTAGE.value: 1.1,
                FilterType.DRAMATIC.value: 0.8
            },
            'youtube': {
                FilterType.CONTRAST.value: 1.1,
                FilterType.SHARP.value: 1.1,
                FilterType.VINTAGE.value: 0.8
            }
        }
        
        multiplier = platform_multipliers.get(platform, {}).get(filter_type, 1.0)
        
        # Intensity adjustment
        intensity_factor = 1.0 - abs(intensity - 0.6) * 0.5  # Optimal around 0.6 intensity
        
        effectiveness = base_effectiveness * multiplier * intensity_factor
        return float(min(1.0, effectiveness))


class PlatformFilterAnalyzer:
    """Analyzes filter compatibility with different platforms."""
    
    def analyze_platform_fit(self, detected_filters: List[Dict[str, Any]], 
                           platform: str) -> Dict[str, Any]:
        """Analyze how well filters fit platform preferences."""
        platform_fit = {
            'compatibility_score': 0.0,
            'preferred_filters_used': [],
            'discouraged_filters_used': [],
            'recommendations': []
        }
        
        platform_preferences = {
            'tiktok': {
                'preferred': [FilterType.SATURATION.value, FilterType.DRAMATIC.value, FilterType.COLOR_POP.value],
                'discouraged': [FilterType.VINTAGE.value, FilterType.SOFT.value, FilterType.SEPIA.value]
            },
            'instagram': {
                'preferred': [FilterType.WARMTH.value, FilterType.VINTAGE.value, FilterType.SOFT.value],
                'discouraged': [FilterType.DRAMATIC.value, FilterType.SHARP.value, FilterType.NOISE.value]
            },
            'youtube': {
                'preferred': [FilterType.CONTRAST.value, FilterType.SHARP.value, FilterType.BRIGHTNESS.value],
                'discouraged': [FilterType.VINTAGE.value, FilterType.VIGNETTE.value, FilterType.SEPIA.value]
            }
        }
        
        prefs = platform_preferences.get(platform, platform_preferences['youtube'])
        
        if not detected_filters:
            platform_fit['compatibility_score'] = 0.5
            return platform_fit
        
        # Analyze filter usage
        used_filters = [f['filter_type'] for f in detected_filters]
        
        preferred_used = [f for f in used_filters if f in prefs['preferred']]
        discouraged_used = [f for f in used_filters if f in prefs['discouraged']]
        
        platform_fit['preferred_filters_used'] = preferred_used
        platform_fit['discouraged_filters_used'] = discouraged_used
        
        # Calculate compatibility score
        total_filters = len(used_filters)
        preferred_ratio = len(preferred_used) / total_filters if total_filters > 0 else 0
        discouraged_ratio = len(discouraged_used) / total_filters if total_filters > 0 else 0
        
        compatibility_score = preferred_ratio * 1.0 - discouraged_ratio * 0.5
        platform_fit['compatibility_score'] = float(max(0.0, min(1.0, compatibility_score)))
        
        return platform_fit