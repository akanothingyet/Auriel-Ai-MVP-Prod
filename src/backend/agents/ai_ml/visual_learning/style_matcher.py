"""
Style Matcher
=============

Matches video content with optimal visual styles based on learned patterns.
Automatically identifies the best style combinations for specific content types,
audiences, and platforms using machine learning and historical performance data.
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


class ContentType(Enum):
    """Content type categories for style matching."""
    GENERAL = "general"
    BEAUTY = "beauty"
    FASHION = "fashion"
    FOOD = "food"
    TRAVEL = "travel"
    FITNESS = "fitness"
    TECH = "tech"
    GAMING = "gaming"
    MUSIC = "music"
    DANCE = "dance"
    COMEDY = "comedy"
    EDUCATION = "education"
    LIFESTYLE = "lifestyle"
    BUSINESS = "business"


class StyleMatcher:
    """Matches content with optimal visual styles."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize style matcher."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize components
        self.style_matching_model = self._init_style_matching_model(model_path)
        self.content_analyzer = ContentAnalyzer()
        self.style_recommender = StyleRecommender()
        self.performance_evaluator = StylePerformanceEvaluator()
        
        # Learning data
        self.style_performance = defaultdict(list)
        self.content_style_mappings = defaultdict(dict)
        self.audience_preferences = {}
        
        # Style databases
        self.style_templates = self._init_style_templates()
        
    def _init_style_matching_model(self, model_path: Optional[str]) -> nn.Module:
        """Initialize style matching prediction model."""
        model = StyleMatchingNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded style matching model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def _init_style_templates(self) -> Dict[str, Dict[str, Any]]:
        """Initialize style templates database."""
        return {
            'vibrant_modern': {
                'saturation': 0.8,
                'contrast': 0.7,
                'brightness': 0.6,
                'warmth': 0.1,
                'filters': ['saturation', 'contrast'],
                'color_palette': 'bright',
                'best_for': ['tiktok', 'gaming', 'dance']
            },
            'aesthetic_soft': {
                'saturation': 0.5,
                'contrast': 0.4,
                'brightness': 0.7,
                'warmth': 0.2,
                'filters': ['warmth', 'soft'],
                'color_palette': 'warm',
                'best_for': ['instagram', 'beauty', 'lifestyle']
            },
            'professional_clean': {
                'saturation': 0.5,
                'contrast': 0.6,
                'brightness': 0.6,
                'warmth': 0.0,
                'filters': ['contrast', 'sharp'],
                'color_palette': 'neutral',
                'best_for': ['youtube', 'business', 'education']
            },
            'cinematic_dramatic': {
                'saturation': 0.6,
                'contrast': 0.8,
                'brightness': 0.5,
                'warmth': -0.1,
                'filters': ['dramatic', 'vignette'],
                'color_palette': 'moody',
                'best_for': ['youtube', 'music', 'travel']
            },
            'vintage_film': {
                'saturation': 0.4,
                'contrast': 0.5,
                'brightness': 0.5,
                'warmth': 0.3,
                'filters': ['vintage', 'grain'],
                'color_palette': 'sepia',
                'best_for': ['instagram', 'fashion', 'lifestyle']
            },
            'fresh_natural': {
                'saturation': 0.6,
                'contrast': 0.5,
                'brightness': 0.7,
                'warmth': 0.1,
                'filters': ['brightness', 'clarity'],
                'color_palette': 'natural',
                'best_for': ['food', 'travel', 'fitness']
            }
        }
    
    def match_optimal_style(self, frames: List[np.ndarray],
                          content_type: str = 'general',
                          platform: str = 'general',
                          audience_data: Optional[Dict[str, Any]] = None,
                          engagement_data: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """Match optimal visual style for content."""
        matching_result = {
            'content_analysis': {},
            'style_recommendations': [],
            'optimal_style': {},
            'style_parameters': {},
            'confidence_score': 0.0,
            'expected_performance': 0.0
        }
        
        try:
            if not frames:
                logger.warning("No frames provided for style matching")
                return matching_result
            
            # Analyze content characteristics
            content_analysis = self.content_analyzer.analyze_content(frames, content_type)
            matching_result['content_analysis'] = content_analysis
            
            # Generate style recommendations
            style_recommendations = self._generate_style_recommendations(
                content_analysis, content_type, platform, audience_data
            )
            matching_result['style_recommendations'] = style_recommendations
            
            # Select optimal style
            optimal_style = self._select_optimal_style(
                style_recommendations, content_analysis, platform
            )
            matching_result['optimal_style'] = optimal_style
            
            # Calculate style parameters
            style_parameters = self._calculate_style_parameters(
                optimal_style, content_analysis, platform
            )
            matching_result['style_parameters'] = style_parameters
            
            # Predict performance
            confidence_score, expected_performance = self._predict_style_performance(
                optimal_style, content_analysis, platform, content_type
            )
            matching_result['confidence_score'] = confidence_score
            matching_result['expected_performance'] = expected_performance
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(matching_result, engagement_data, platform, content_type)
            
        except Exception as e:
            logger.error(f"Error in style matching: {e}")
            matching_result['error'] = str(e)
        
        return matching_result
    
    def _generate_style_recommendations(self, content_analysis: Dict[str, Any],
                                      content_type: str, platform: str,
                                      audience_data: Optional[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate style recommendations based on content analysis."""
        recommendations = []
        
        # Get content features for style matching
        content_features = content_analysis.get('visual_features', {})
        content_mood = content_analysis.get('mood', 'neutral')
        content_complexity = content_analysis.get('complexity', 0.5)
        
        # Score each style template
        for style_name, style_template in self.style_templates.items():
            compatibility_score = self._calculate_style_compatibility(
                style_template, content_features, content_type, platform
            )
            
            # Adjust score based on historical performance
            historical_score = self._get_historical_style_performance(
                style_name, content_type, platform
            )
            
            # Combine scores
            final_score = compatibility_score * 0.6 + historical_score * 0.4
            
            recommendations.append({
                'style_name': style_name,
                'compatibility_score': float(compatibility_score),
                'historical_performance': float(historical_score),
                'final_score': float(final_score),
                'style_template': style_template.copy(),
                'reasons': self._generate_style_reasons(style_template, content_analysis, platform)
            })
        
        # Sort by final score
        recommendations.sort(key=lambda x: x['final_score'], reverse=True)
        
        # Add audience-based adjustments
        if audience_data:
            recommendations = self._adjust_for_audience(recommendations, audience_data, platform)
        
        return recommendations[:5]  # Return top 5 recommendations
    
    def _calculate_style_compatibility(self, style_template: Dict[str, Any],
                                     content_features: Dict[str, Any],
                                     content_type: str, platform: str) -> float:
        """Calculate compatibility between style and content."""
        compatibility_factors = []
        
        # Platform compatibility
        if platform in style_template.get('best_for', []):
            compatibility_factors.append(1.0)
        elif platform == 'general':
            compatibility_factors.append(0.7)
        else:
            compatibility_factors.append(0.3)
        
        # Content type compatibility
        if content_type in style_template.get('best_for', []):
            compatibility_factors.append(1.0)
        else:
            # Calculate content type similarity
            type_similarity = self._calculate_content_type_similarity(content_type, style_template)
            compatibility_factors.append(type_similarity)
        
        # Visual feature compatibility
        visual_compatibility = self._calculate_visual_compatibility(
            style_template, content_features
        )
        compatibility_factors.append(visual_compatibility)
        
        # Color palette compatibility
        color_compatibility = self._calculate_color_compatibility(
            style_template, content_features
        )
        compatibility_factors.append(color_compatibility)
        
        # Calculate weighted average
        weights = [0.3, 0.3, 0.25, 0.15]
        compatibility = sum(factor * weight for factor, weight in zip(compatibility_factors, weights))
        
        return float(compatibility)
    
    def _calculate_content_type_similarity(self, content_type: str, 
                                         style_template: Dict[str, Any]) -> float:
        """Calculate similarity between content type and style template."""
        content_type_groups = {
            'visual_heavy': ['beauty', 'fashion', 'food', 'travel'],
            'performance': ['music', 'dance', 'gaming'],
            'educational': ['education', 'tech', 'business'],
            'entertainment': ['comedy', 'lifestyle']
        }
        
        # Find content type group
        content_group = None
        for group, types in content_type_groups.items():
            if content_type in types:
                content_group = group
                break
        
        if not content_group:
            return 0.5
        
        # Check if style template has compatible content types
        template_best_for = style_template.get('best_for', [])
        
        for template_type in template_best_for:
            for group, types in content_type_groups.items():
                if template_type in types and group == content_group:
                    return 0.8
        
        return 0.4
    
    def _calculate_visual_compatibility(self, style_template: Dict[str, Any],
                                      content_features: Dict[str, Any]) -> float:
        """Calculate visual compatibility between style and content."""
        compatibility_scores = []
        
        # Brightness compatibility
        content_brightness = content_features.get('brightness', 0.5)
        style_brightness = style_template.get('brightness', 0.5)
        brightness_diff = abs(content_brightness - style_brightness)
        brightness_score = max(0.0, 1.0 - brightness_diff * 2)
        compatibility_scores.append(brightness_score)
        
        # Contrast compatibility
        content_contrast = content_features.get('contrast', 0.5)
        style_contrast = style_template.get('contrast', 0.5)
        contrast_diff = abs(content_contrast - style_contrast)
        contrast_score = max(0.0, 1.0 - contrast_diff * 2)
        compatibility_scores.append(contrast_score)
        
        # Saturation compatibility
        content_saturation = content_features.get('saturation', 0.5)
        style_saturation = style_template.get('saturation', 0.5)
        saturation_diff = abs(content_saturation - style_saturation)
        saturation_score = max(0.0, 1.0 - saturation_diff * 1.5)
        compatibility_scores.append(saturation_score)
        
        return float(np.mean(compatibility_scores))
    
    def _calculate_color_compatibility(self, style_template: Dict[str, Any],
                                     content_features: Dict[str, Any]) -> float:
        """Calculate color palette compatibility."""
        content_palette = content_features.get('dominant_colors', [])
        style_palette = style_template.get('color_palette', 'neutral')
        
        palette_compatibility = {
            'bright': 0.8 if any(self._is_bright_color(color) for color in content_palette) else 0.4,
            'warm': 0.8 if any(self._is_warm_color(color) for color in content_palette) else 0.5,
            'neutral': 0.7,  # Always decent compatibility
            'moody': 0.8 if any(self._is_dark_color(color) for color in content_palette) else 0.3,
            'sepia': 0.6,  # Moderate compatibility with most content
            'natural': 0.7 if any(self._is_natural_color(color) for color in content_palette) else 0.5
        }
        
        return palette_compatibility.get(style_palette, 0.5)
    
    def _is_bright_color(self, color: Tuple[int, int, int]) -> bool:
        """Check if color is bright."""
        r, g, b = color
        brightness = (r + g + b) / 3
        saturation = (max(r, g, b) - min(r, g, b)) / max(1, max(r, g, b))
        return brightness > 150 and saturation > 0.3
    
    def _is_warm_color(self, color: Tuple[int, int, int]) -> bool:
        """Check if color is warm."""
        r, g, b = color
        return r > g and r > b and (r - b) > 30
    
    def _is_dark_color(self, color: Tuple[int, int, int]) -> bool:
        """Check if color is dark."""
        r, g, b = color
        brightness = (r + g + b) / 3
        return brightness < 100
    
    def _is_natural_color(self, color: Tuple[int, int, int]) -> bool:
        """Check if color is natural (greens, browns, earth tones)."""
        r, g, b = color
        # Check for green dominance
        if g > r and g > b and (g - r) > 20:
            return True
        # Check for brown/earth tones
        if abs(r - g) < 30 and abs(r - b) < 50 and r > 80 and g > 60:
            return True
        return False
    
    def _get_historical_style_performance(self, style_name: str, 
                                        content_type: str, platform: str) -> float:
        """Get historical performance for style combination."""
        key = f"{platform}_{content_type}_{style_name}"
        performance_data = self.style_performance.get(key, [])
        
        if performance_data:
            recent_data = performance_data[-10:]  # Use recent performance
            return float(np.mean([entry['engagement'] for entry in recent_data]))
        
        # Default performance scores based on style characteristics
        default_scores = {
            'vibrant_modern': 0.7,
            'aesthetic_soft': 0.6,
            'professional_clean': 0.6,
            'cinematic_dramatic': 0.7,
            'vintage_film': 0.5,
            'fresh_natural': 0.6
        }
        
        return default_scores.get(style_name, 0.5)
    
    def _generate_style_reasons(self, style_template: Dict[str, Any],
                              content_analysis: Dict[str, Any], platform: str) -> List[str]:
        """Generate reasons for style recommendation."""
        reasons = []
        
        # Platform-specific reasons
        if platform in style_template.get('best_for', []):
            reasons.append(f"Optimized for {platform} platform")
        
        # Visual characteristic reasons
        content_features = content_analysis.get('visual_features', {})
        
        if style_template.get('saturation', 0.5) > 0.7 and content_features.get('saturation', 0.5) < 0.6:
            reasons.append("Boosts color vibrancy for better engagement")
        
        if style_template.get('contrast', 0.5) > 0.6 and content_features.get('contrast', 0.5) < 0.5:
            reasons.append("Enhances visual impact with increased contrast")
        
        if style_template.get('brightness', 0.5) > 0.6:
            reasons.append("Creates bright, appealing visuals")
        
        # Style-specific reasons
        style_benefits = {
            'vibrant_modern': "Creates energetic, attention-grabbing visuals",
            'aesthetic_soft': "Provides pleasing, Instagram-friendly aesthetics",
            'professional_clean': "Maintains professional, polished appearance",
            'cinematic_dramatic': "Adds dramatic flair and emotional impact",
            'vintage_film': "Creates nostalgic, artistic atmosphere",
            'fresh_natural': "Enhances natural beauty and authenticity"
        }
        
        if hasattr(style_template, 'get') and 'style_name' in style_template:
            style_name = style_template['style_name']
            if style_name in style_benefits:
                reasons.append(style_benefits[style_name])
        
        return reasons[:3]  # Return top 3 reasons
    
    def _select_optimal_style(self, style_recommendations: List[Dict[str, Any]],
                            content_analysis: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Select the optimal style from recommendations."""
        if not style_recommendations:
            return {}
        
        # Get top recommendation
        optimal_style = style_recommendations[0].copy()
        
        # Apply additional optimization based on content analysis
        content_features = content_analysis.get('visual_features', {})
        
        # Adjust style parameters based on content
        if content_features.get('complexity', 0.5) > 0.7:
            # Simplify style for complex content
            optimal_style['style_template']['saturation'] *= 0.9
            optimal_style['style_template']['contrast'] *= 0.9
        
        if content_features.get('motion_level', 0.0) > 0.6:
            # Reduce visual noise for high-motion content
            optimal_style['style_template']['saturation'] *= 0.95
        
        return optimal_style
    
    def _calculate_style_parameters(self, optimal_style: Dict[str, Any],
                                  content_analysis: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """Calculate specific parameters for applying the optimal style."""
        if not optimal_style:
            return {}
        
        style_template = optimal_style.get('style_template', {})
        content_features = content_analysis.get('visual_features', {})
        
        # Base parameters from style template
        parameters = {
            'saturation_adjustment': style_template.get('saturation', 0.5) - content_features.get('saturation', 0.5),
            'contrast_adjustment': style_template.get('contrast', 0.5) - content_features.get('contrast', 0.5),
            'brightness_adjustment': style_template.get('brightness', 0.5) - content_features.get('brightness', 0.5),
            'warmth_adjustment': style_template.get('warmth', 0.0),
            'filters_to_apply': style_template.get('filters', []),
            'color_palette': style_template.get('color_palette', 'neutral')
        }
        
        # Platform-specific adjustments
        platform_multipliers = {
            'tiktok': {'saturation': 1.1, 'contrast': 1.1, 'brightness': 1.0},
            'instagram': {'saturation': 1.0, 'contrast': 0.9, 'brightness': 1.1},
            'youtube': {'saturation': 0.9, 'contrast': 1.0, 'brightness': 1.0}
        }
        
        multipliers = platform_multipliers.get(platform, {'saturation': 1.0, 'contrast': 1.0, 'brightness': 1.0})
        
        parameters['saturation_adjustment'] *= multipliers['saturation']
        parameters['contrast_adjustment'] *= multipliers['contrast']
        parameters['brightness_adjustment'] *= multipliers['brightness']
        
        # Clamp adjustments to reasonable ranges
        parameters['saturation_adjustment'] = max(-0.3, min(0.5, parameters['saturation_adjustment']))
        parameters['contrast_adjustment'] = max(-0.3, min(0.4, parameters['contrast_adjustment']))
        parameters['brightness_adjustment'] = max(-0.3, min(0.3, parameters['brightness_adjustment']))
        parameters['warmth_adjustment'] = max(-0.3, min(0.3, parameters['warmth_adjustment']))
        
        return parameters
    
    def _predict_style_performance(self, optimal_style: Dict[str, Any],
                                 content_analysis: Dict[str, Any],
                                 platform: str, content_type: str) -> Tuple[float, float]:
        """Predict performance of the optimal style."""
        if not optimal_style:
            return 0.5, 0.5
        
        # Extract features for prediction
        features = self._extract_performance_features(
            optimal_style, content_analysis, platform, content_type
        )
        features_tensor = torch.FloatTensor(features).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            prediction = self.style_matching_model(features_tensor)
            performance_pred = torch.sigmoid(prediction).squeeze().cpu().numpy()
        
        if len(performance_pred) >= 2:
            confidence_score = float(performance_pred[0])
            expected_performance = float(performance_pred[1])
        else:
            # Fallback calculation
            final_score = optimal_style.get('final_score', 0.5)
            confidence_score = min(1.0, final_score * 1.2)
            expected_performance = final_score
        
        return confidence_score, expected_performance
    
    def _extract_performance_features(self, optimal_style: Dict[str, Any],
                                    content_analysis: Dict[str, Any],
                                    platform: str, content_type: str) -> List[float]:
        """Extract features for performance prediction."""
        features = []
        
        # Style compatibility features
        features.append(optimal_style.get('compatibility_score', 0.5))
        features.append(optimal_style.get('historical_performance', 0.5))
        features.append(optimal_style.get('final_score', 0.5))
        
        # Content features
        content_features = content_analysis.get('visual_features', {})
        features.extend([
            content_features.get('brightness', 0.5),
            content_features.get('contrast', 0.5),
            content_features.get('saturation', 0.5),
            content_features.get('complexity', 0.5),
            content_features.get('motion_level', 0.0)
        ])
        
        # Platform encoding
        platform_encoding = [0.0, 0.0, 0.0]
        if platform == 'tiktok':
            platform_encoding[0] = 1.0
        elif platform == 'instagram':
            platform_encoding[1] = 1.0
        elif platform == 'youtube':
            platform_encoding[2] = 1.0
        features.extend(platform_encoding)
        
        # Content type encoding
        content_types = ['general', 'beauty', 'fashion', 'food', 'travel', 'fitness']
        content_encoding = [1.0 if content_type == ct else 0.0 for ct in content_types]
        features.extend(content_encoding)
        
        # Pad to expected dimension
        target_dim = 32
        if len(features) < target_dim:
            features.extend([0.0] * (target_dim - len(features)))
        
        return features[:target_dim]
    
    def _adjust_for_audience(self, recommendations: List[Dict[str, Any]],
                           audience_data: Dict[str, Any], platform: str) -> List[Dict[str, Any]]:
        """Adjust recommendations based on audience preferences."""
        # This would use audience demographics, preferences, etc.
        # For now, implement basic adjustments
        
        age_group = audience_data.get('age_group', 'mixed')
        interests = audience_data.get('interests', [])
        
        for rec in recommendations:
            style_name = rec['style_name']
            
            # Age-based adjustments
            if age_group in ['gen_z', 'young']:
                if style_name == 'vibrant_modern':
                    rec['final_score'] *= 1.1
                elif style_name == 'vintage_film':
                    rec['final_score'] *= 0.9
            
            elif age_group in ['millennial', 'adult']:
                if style_name == 'aesthetic_soft':
                    rec['final_score'] *= 1.1
                elif style_name == 'professional_clean':
                    rec['final_score'] *= 1.05
            
            # Interest-based adjustments
            if 'fashion' in interests and style_name in ['aesthetic_soft', 'vintage_film']:
                rec['final_score'] *= 1.05
            
            if 'tech' in interests and style_name == 'professional_clean':
                rec['final_score'] *= 1.1
        
        # Re-sort by adjusted scores
        recommendations.sort(key=lambda x: x['final_score'], reverse=True)
        return recommendations
    
    def _learn_from_engagement(self, matching_result: Dict[str, Any],
                             engagement_data: Dict[str, float],
                             platform: str, content_type: str):
        """Learn from engagement data to improve style matching."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            optimal_style = matching_result.get('optimal_style', {})
            
            if not optimal_style:
                return
            
            style_name = optimal_style.get('style_name', 'unknown')
            
            learning_entry = {
                'engagement': engagement_score,
                'confidence_score': matching_result['confidence_score'],
                'expected_performance': matching_result['expected_performance'],
                'style_parameters': matching_result['style_parameters'],
                'timestamp': np.datetime64('now')
            }
            
            key = f"{platform}_{content_type}_{style_name}"
            self.style_performance[key].append(learning_entry)
            
            # Update content-style mappings
            if content_type not in self.content_style_mappings:
                self.content_style_mappings[content_type] = {}
            
            if style_name not in self.content_style_mappings[content_type]:
                self.content_style_mappings[content_type][style_name] = []
            
            self.content_style_mappings[content_type][style_name].append({
                'engagement': engagement_score,
                'platform': platform,
                'timestamp': np.datetime64('now')
            })
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")


class StyleMatchingNet(nn.Module):
    """Neural network for style matching prediction."""
    
    def __init__(self, input_dim: int = 32, output_dim: int = 2):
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
            
            nn.Linear(16, output_dim)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class ContentAnalyzer:
    """Analyzes content characteristics for style matching."""
    
    def analyze_content(self, frames: List[np.ndarray], content_type: str) -> Dict[str, Any]:
        """Analyze content to determine optimal styling approach."""
        analysis = {
            'visual_features': {},
            'content_characteristics': {},
            'mood': 'neutral',
            'complexity': 0.5,
            'style_suitability': {}
        }
        
        if not frames:
            return analysis
        
        # Analyze representative frame
        frame = frames[len(frames) // 2]
        
        # Extract visual features
        visual_features = self._extract_visual_features(frame)
        analysis['visual_features'] = visual_features
        
        # Analyze content characteristics
        content_characteristics = self._analyze_content_characteristics(frames, content_type)
        analysis['content_characteristics'] = content_characteristics
        
        # Determine mood
        mood = self._determine_content_mood(frame, visual_features)
        analysis['mood'] = mood
        
        # Calculate complexity
        complexity = self._calculate_content_complexity(frame)
        analysis['complexity'] = complexity
        
        return analysis
    
    def _extract_visual_features(self, frame: np.ndarray) -> Dict[str, Any]:
        """Extract visual features from frame."""
        features = {}
        
        # Color analysis
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        features['brightness'] = float(np.mean(hsv[:, :, 2]) / 255.0)
        features['saturation'] = float(np.mean(hsv[:, :, 1]) / 255.0)
        
        # Contrast analysis
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        features['contrast'] = float(np.std(gray) / 255.0)
        
        # Dominant colors
        features['dominant_colors'] = self._extract_dominant_colors(frame)
        
        # Texture analysis
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        features['texture_variance'] = float(np.var(laplacian) / 1000.0)
        
        return features
    
    def _extract_dominant_colors(self, frame: np.ndarray, k: int = 5) -> List[Tuple[int, int, int]]:
        """Extract dominant colors from frame."""
        from sklearn.cluster import KMeans
        
        # Resize for faster processing
        small_frame = cv2.resize(frame, (100, 100))
        pixels = small_frame.reshape(-1, 3)
        
        try:
            kmeans = KMeans(n_clusters=k, random_state=42, n_init=10)
            kmeans.fit(pixels)
            colors = kmeans.cluster_centers_.astype(int)
            return [tuple(color) for color in colors]
        except Exception:
            # Fallback: return mean color
            mean_color = np.mean(pixels, axis=0).astype(int)
            return [tuple(mean_color)]
    
    def _analyze_content_characteristics(self, frames: List[np.ndarray], 
                                       content_type: str) -> Dict[str, Any]:
        """Analyze content-type specific characteristics."""
        characteristics = {
            'motion_level': 0.0,
            'scene_changes': 0,
            'face_presence': False,
            'object_density': 0.5
        }
        
        # Motion analysis
        if len(frames) > 1:
            motion_scores = []
            for i in range(1, min(len(frames), 10)):  # Sample up to 10 frames
                prev_gray = cv2.cvtColor(frames[i-1], cv2.COLOR_BGR2GRAY)
                curr_gray = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
                diff = cv2.absdiff(prev_gray, curr_gray)
                motion_score = np.mean(diff) / 255.0
                motion_scores.append(motion_score)
            
            characteristics['motion_level'] = float(np.mean(motion_scores))
        
        # Simple face detection (using basic skin color detection as proxy)
        frame = frames[len(frames) // 2]
        characteristics['face_presence'] = self._detect_face_presence(frame)
        
        return characteristics
    
    def _detect_face_presence(self, frame: np.ndarray) -> bool:
        """Simple face presence detection using skin color."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Skin color range in HSV
        lower_skin = np.array([0, 20, 70])
        upper_skin = np.array([20, 255, 255])
        
        skin_mask = cv2.inRange(hsv, lower_skin, upper_skin)
        skin_ratio = np.sum(skin_mask > 0) / skin_mask.size
        
        return skin_ratio > 0.1  # Threshold for face presence
    
    def _determine_content_mood(self, frame: np.ndarray, 
                              visual_features: Dict[str, Any]) -> str:
        """Determine content mood based on visual features."""
        brightness = visual_features.get('brightness', 0.5)
        saturation = visual_features.get('saturation', 0.5)
        contrast = visual_features.get('contrast', 0.5)
        
        if brightness > 0.7 and saturation > 0.6:
            return 'energetic'
        elif brightness < 0.4 and contrast > 0.6:
            return 'dramatic'
        elif saturation < 0.4 and brightness > 0.5:
            return 'calm'
        elif saturation > 0.7:
            return 'vibrant'
        else:
            return 'neutral'
    
    def _calculate_content_complexity(self, frame: np.ndarray) -> float:
        """Calculate visual complexity of content."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Edge density
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        # Texture variance
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        texture_variance = np.var(laplacian) / 1000.0
        
        # Color diversity
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        color_variance = np.var(hsv) / 255.0
        
        # Combine measures
        complexity = (edge_density * 0.4 + min(1.0, texture_variance) * 0.3 + color_variance * 0.3)
        return float(complexity)


class StyleRecommender:
    """Recommends styles based on analysis."""
    
    def recommend_styles(self, content_analysis: Dict[str, Any], 
                        platform: str) -> List[str]:
        """Recommend suitable styles based on content analysis."""
        recommendations = []
        
        mood = content_analysis.get('mood', 'neutral')
        complexity = content_analysis.get('complexity', 0.5)
        
        # Mood-based recommendations
        mood_styles = {
            'energetic': ['vibrant_modern', 'fresh_natural'],
            'dramatic': ['cinematic_dramatic', 'professional_clean'],
            'calm': ['aesthetic_soft', 'vintage_film'],
            'vibrant': ['vibrant_modern', 'fresh_natural'],
            'neutral': ['professional_clean', 'aesthetic_soft']
        }
        
        recommendations.extend(mood_styles.get(mood, ['professional_clean']))
        
        # Platform-based recommendations
        platform_styles = {
            'tiktok': ['vibrant_modern', 'fresh_natural'],
            'instagram': ['aesthetic_soft', 'vintage_film'],
            'youtube': ['professional_clean', 'cinematic_dramatic']
        }
        
        recommendations.extend(platform_styles.get(platform, ['professional_clean']))
        
        # Remove duplicates while preserving order
        unique_recommendations = []
        for style in recommendations:
            if style not in unique_recommendations:
                unique_recommendations.append(style)
        
        return unique_recommendations[:3]


class StylePerformanceEvaluator:
    """Evaluates style performance and effectiveness."""
    
    def evaluate_style_performance(self, style_name: str, 
                                 engagement_data: Dict[str, float],
                                 content_type: str, platform: str) -> Dict[str, float]:
        """Evaluate how well a style performed."""
        evaluation = {
            'engagement_score': 0.0,
            'style_effectiveness': 0.0,
            'platform_fit': 0.0,
            'overall_performance': 0.0
        }
        
        # Extract engagement metrics
        engagement_score = engagement_data.get('overall_engagement', 0.5)
        evaluation['engagement_score'] = float(engagement_score)
        
        # Calculate style effectiveness (based on engagement vs expected)
        expected_engagement = 0.5  # Baseline expectation
        effectiveness = min(1.0, engagement_score / expected_engagement)
        evaluation['style_effectiveness'] = float(effectiveness)
        
        # Platform fit score (simplified)
        platform_fit_scores = {
            'tiktok': {'vibrant_modern': 0.9, 'aesthetic_soft': 0.6, 'professional_clean': 0.5},
            'instagram': {'aesthetic_soft': 0.9, 'vintage_film': 0.8, 'vibrant_modern': 0.7},
            'youtube': {'professional_clean': 0.9, 'cinematic_dramatic': 0.8, 'fresh_natural': 0.7}
        }
        
        platform_scores = platform_fit_scores.get(platform, {})
        platform_fit = platform_scores.get(style_name, 0.6)
        evaluation['platform_fit'] = float(platform_fit)
        
        # Overall performance
        overall = (engagement_score * 0.5 + effectiveness * 0.3 + platform_fit * 0.2)
        evaluation['overall_performance'] = float(overall)
        
        return evaluation