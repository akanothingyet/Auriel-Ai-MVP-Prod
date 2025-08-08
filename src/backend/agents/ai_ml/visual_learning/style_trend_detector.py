"""
Style Trend Detector
===================

Detects and analyzes current visual style trends using machine learning.
Identifies trending visual styles, aesthetics, and patterns that drive engagement
across different platforms and content types.
"""

from typing import Dict, List, Any, Optional, Tuple
import numpy as np
import torch
import torch.nn as nn
import cv2
from sklearn.cluster import DBSCAN
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
import logging
from collections import defaultdict, Counter
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class StyleTrendDetector:
    """Detects and analyzes current visual style trends."""
    
    def __init__(self, model_path: Optional[str] = None):
        """
        Initialize style trend detector.
        
        Args:
            model_path: Path to pre-trained style detection model
        """
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize style analysis models
        self.style_classifier = self._init_style_classifier(model_path)
        self.trend_analyzer = TrendAnalyzer()
        self.style_feature_extractor = StyleFeatureExtractor()
        self.engagement_correlator = StyleEngagementCorrelator()
        
        # Style trend data
        self.trend_database = defaultdict(list)
        self.current_trends = {}
        self.style_patterns = {}
        
        # Analysis parameters
        self.trend_window_days = 30
        self.min_samples_for_trend = 5
        self.trend_threshold = 0.7
    
    def _init_style_classifier(self, model_path: Optional[str]) -> nn.Module:
        """Initialize style classification model."""
        model = StyleClassificationNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded style model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def detect_style_trends(self, frames: List[np.ndarray], 
                          engagement_data: Optional[Dict[str, float]] = None,
                          platform: str = 'general') -> Dict[str, Any]:
        """
        Detect style trends in video frames.
        
        Args:
            frames: List of video frames
            engagement_data: Historical engagement metrics
            platform: Target platform
            
        Returns:
            Dictionary with detected style trends and analysis
        """
        analysis = {
            'detected_styles': [],
            'trend_alignment': 0.0,
            'trending_elements': [],
            'style_predictions': {},
            'engagement_potential': 0.0,
            'recommendations': []
        }
        
        try:
            # Extract style features from frames
            style_features = self.style_feature_extractor.extract_features(frames)
            
            # Classify styles
            detected_styles = self._classify_styles(style_features, frames)
            analysis['detected_styles'] = detected_styles
            
            # Analyze trend alignment
            trend_alignment = self.trend_analyzer.analyze_trend_alignment(
                detected_styles, platform
            )
            analysis['trend_alignment'] = float(trend_alignment)
            
            # Identify trending elements
            trending_elements = self._identify_trending_elements(detected_styles, platform)
            analysis['trending_elements'] = trending_elements
            
            # Predict style performance
            style_predictions = self._predict_style_performance(
                detected_styles, platform
            )
            analysis['style_predictions'] = style_predictions
            
            # Calculate engagement potential
            engagement_potential = self._calculate_engagement_potential(
                detected_styles, trend_alignment, platform
            )
            analysis['engagement_potential'] = float(engagement_potential)
            
            # Generate style recommendations
            recommendations = self._generate_style_recommendations(
                detected_styles, trend_alignment, platform, engagement_potential
            )
            analysis['recommendations'] = recommendations
            
            # Learn from engagement data
            if engagement_data:
                self._learn_from_engagement(detected_styles, engagement_data, platform)
            
        except Exception as e:
            logger.error(f"Error in style trend detection: {e}")
            analysis['error'] = str(e)
        
        return analysis
    
    def _classify_styles(self, style_features: Dict[str, np.ndarray], 
                        frames: List[np.ndarray]) -> List[Dict[str, Any]]:
        """Classify visual styles in the content."""
        styles = []
        
        try:
            # Process each frame's features
            for i, frame in enumerate(frames):
                frame_features = {}
                for feature_type, features in style_features.items():
                    if i < len(features):
                        frame_features[feature_type] = features[i]
                
                # Extract style vector for classification
                style_vector = self._create_style_vector(frame_features)
                style_vector_tensor = torch.FloatTensor(style_vector).unsqueeze(0).to(self.device)
                
                # Classify style
                with torch.no_grad():
                    style_predictions = self.style_classifier(style_vector_tensor)
                    style_probs = torch.softmax(style_predictions, dim=1)
                    
                    # Get top predicted styles
                    top_styles = self._decode_style_predictions(style_probs)
                
                # Analyze specific style characteristics
                style_characteristics = self._analyze_style_characteristics(frame, frame_features)
                
                styles.append({
                    'frame_index': i,
                    'predicted_styles': top_styles,
                    'characteristics': style_characteristics,
                    'confidence': float(torch.max(style_probs).item()),
                    'feature_vector': style_vector
                })
        
        except Exception as e:
            logger.error(f"Error classifying styles: {e}")
        
        return styles
    
    def _create_style_vector(self, frame_features: Dict[str, Any]) -> List[float]:
        """Create style feature vector for classification."""
        vector = []
        
        # Color features
        color_features = frame_features.get('color', {})
        vector.extend([
            color_features.get('saturation_mean', 0.5),
            color_features.get('brightness_mean', 0.5),
            color_features.get('contrast', 0.5),
            color_features.get('color_diversity', 0.5)
        ])
        
        # Composition features
        composition_features = frame_features.get('composition', {})
        vector.extend([
            composition_features.get('rule_of_thirds', 0.5),
            composition_features.get('symmetry', 0.5),
            composition_features.get('balance', 0.5),
            composition_features.get('depth', 0.5)
        ])
        
        # Texture features
        texture_features = frame_features.get('texture', {})
        vector.extend([
            texture_features.get('smoothness', 0.5),
            texture_features.get('roughness', 0.5),
            texture_features.get('detail_level', 0.5),
            texture_features.get('pattern_strength', 0.5)
        ])
        
        # Lighting features
        lighting_features = frame_features.get('lighting', {})
        vector.extend([
            lighting_features.get('exposure', 0.5),
            lighting_features.get('shadow_detail', 0.5),
            lighting_features.get('highlight_detail', 0.5),
            lighting_features.get('dynamic_range', 0.5)
        ])
        
        # Pad to expected dimension
        target_dim = 64
        if len(vector) < target_dim:
            vector.extend([0.0] * (target_dim - len(vector)))
        
        return vector[:target_dim]
    
    def _decode_style_predictions(self, style_probs: torch.Tensor) -> List[Dict[str, float]]:
        """Decode style predictions into readable format."""
        style_categories = [
            'minimal', 'cinematic', 'vintage', 'modern', 'artistic',
            'documentary', 'commercial', 'aesthetic', 'dark', 'bright',
            'warm', 'cool', 'high_contrast', 'soft', 'dramatic'
        ]
        
        probs = style_probs.squeeze().cpu().numpy()
        
        # Get top 3 predicted styles
        top_indices = np.argsort(probs)[-3:][::-1]
        top_styles = []
        
        for idx in top_indices:
            if idx < len(style_categories):
                top_styles.append({
                    'style': style_categories[idx],
                    'confidence': float(probs[idx])
                })
        
        return top_styles
    
    def _analyze_style_characteristics(self, frame: np.ndarray, 
                                     frame_features: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze specific style characteristics of a frame."""
        characteristics = {}
        
        # Color characteristics
        characteristics['color_style'] = self._analyze_color_style(frame)
        
        # Composition style
        characteristics['composition_style'] = self._analyze_composition_style(frame_features)
        
        # Lighting style
        characteristics['lighting_style'] = self._analyze_lighting_style(frame)
        
        # Texture style
        characteristics['texture_style'] = self._analyze_texture_style(frame)
        
        # Overall aesthetic
        characteristics['aesthetic_category'] = self._categorize_aesthetic(characteristics)
        
        return characteristics
    
    def _analyze_color_style(self, frame: np.ndarray) -> Dict[str, float]:
        """Analyze color style characteristics."""
        # Convert to different color spaces for analysis
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        
        # Calculate color metrics
        saturation_mean = np.mean(hsv[:, :, 1]) / 255.0
        brightness_mean = np.mean(hsv[:, :, 2]) / 255.0
        
        # Color temperature estimation
        b_mean = np.mean(frame[:, :, 0])
        r_mean = np.mean(frame[:, :, 2])
        temperature = (r_mean - b_mean) / 255.0  # Simplified temperature
        
        # Color diversity
        hist = cv2.calcHist([frame], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
        color_diversity = np.count_nonzero(hist) / hist.size
        
        return {
            'saturation': float(saturation_mean),
            'brightness': float(brightness_mean),
            'temperature': float(temperature),
            'diversity': float(color_diversity),
            'style_score': float((saturation_mean + brightness_mean + color_diversity) / 3)
        }
    
    def _analyze_composition_style(self, frame_features: Dict[str, Any]) -> Dict[str, float]:
        """Analyze composition style characteristics."""
        composition = frame_features.get('composition', {})
        
        return {
            'rule_of_thirds': composition.get('rule_of_thirds', 0.5),
            'symmetry': composition.get('symmetry', 0.5),
            'balance': composition.get('balance', 0.5),
            'dynamic_score': 1.0 - composition.get('symmetry', 0.5)  # Inverse of symmetry
        }
    
    def _analyze_lighting_style(self, frame: np.ndarray) -> Dict[str, float]:
        """Analyze lighting style characteristics."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Exposure analysis
        mean_brightness = np.mean(gray) / 255.0
        
        # Contrast analysis
        contrast = np.std(gray) / 255.0
        
        # Shadow and highlight analysis
        shadows = np.mean(gray[gray < 85]) / 255.0 if np.any(gray < 85) else 0.0
        highlights = np.mean(gray[gray > 170]) / 255.0 if np.any(gray > 170) else 1.0
        
        # Dynamic range
        dynamic_range = (np.max(gray) - np.min(gray)) / 255.0
        
        return {
            'exposure': float(mean_brightness),
            'contrast': float(contrast),
            'shadows': float(shadows),
            'highlights': float(highlights),
            'dynamic_range': float(dynamic_range)
        }
    
    def _analyze_texture_style(self, frame: np.ndarray) -> Dict[str, float]:
        """Analyze texture style characteristics."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Texture analysis using Laplacian
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        texture_variance = np.var(laplacian)
        
        # Edge density
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        # Smoothness (inverse of texture)
        smoothness = 1.0 / (1.0 + texture_variance / 1000.0)
        
        return {
            'texture_strength': float(min(1.0, texture_variance / 1000.0)),
            'edge_density': float(edge_density),
            'smoothness': float(smoothness),
            'detail_level': float(edge_density)
        }
    
    def _categorize_aesthetic(self, characteristics: Dict[str, Any]) -> str:
        """Categorize overall aesthetic based on characteristics."""
        color_style = characteristics.get('color_style', {})
        lighting_style = characteristics.get('lighting_style', {})
        
        saturation = color_style.get('saturation', 0.5)
        brightness = lighting_style.get('exposure', 0.5)
        contrast = lighting_style.get('contrast', 0.5)
        
        # Simple aesthetic categorization
        if saturation > 0.7 and brightness > 0.6:
            return 'vibrant'
        elif saturation < 0.3 and contrast > 0.5:
            return 'dramatic'
        elif brightness < 0.3:
            return 'dark'
        elif saturation < 0.4 and brightness > 0.7:
            return 'minimal'
        elif contrast > 0.7:
            return 'high_contrast'
        else:
            return 'balanced'
    
    def _identify_trending_elements(self, detected_styles: List[Dict[str, Any]], 
                                  platform: str) -> List[Dict[str, Any]]:
        """Identify specific trending elements in the styles."""
        trending_elements = []
        
        # Analyze current trends for the platform
        current_trends = self.current_trends.get(platform, {})
        
        # Count style occurrences
        style_counter = Counter()
        characteristic_patterns = defaultdict(list)
        
        for style_data in detected_styles:
            # Count predicted styles
            for style_pred in style_data['predicted_styles']:
                style_counter[style_pred['style']] += style_pred['confidence']
            
            # Collect characteristics
            characteristics = style_data['characteristics']
            for category, values in characteristics.items():
                if isinstance(values, dict):
                    for key, value in values.items():
                        characteristic_patterns[f"{category}_{key}"].append(value)
        
        # Find trending styles
        for style, score in style_counter.most_common(5):
            trend_score = current_trends.get(style, 0.0)
            if trend_score > self.trend_threshold:
                trending_elements.append({
                    'type': 'style',
                    'element': style,
                    'occurrence_score': float(score),
                    'trend_score': float(trend_score),
                    'confidence': min(1.0, score * trend_score)
                })
        
        # Find trending characteristics
        for pattern, values in characteristic_patterns.items():
            if len(values) >= 3:  # Need enough samples
                avg_value = np.mean(values)
                consistency = 1.0 - np.std(values)
                
                if consistency > 0.7:  # Consistent pattern
                    trending_elements.append({
                        'type': 'characteristic',
                        'element': pattern,
                        'average_value': float(avg_value),
                        'consistency': float(consistency),
                        'confidence': float(consistency)
                    })
        
        return trending_elements
    
    def _predict_style_performance(self, detected_styles: List[Dict[str, Any]], 
                                 platform: str) -> Dict[str, float]:
        """Predict performance of detected styles."""
        predictions = {}
        
        # Get engagement correlation data
        correlations = self.engagement_correlator.get_correlations(platform)
        
        for style_data in detected_styles:
            frame_predictions = {}
            
            for style_pred in style_data['predicted_styles']:
                style_name = style_pred['style']
                confidence = style_pred['confidence']
                
                # Get historical performance for this style
                historical_performance = correlations.get(style_name, 0.5)
                
                # Combine with current confidence
                predicted_performance = (historical_performance * 0.7 + 
                                       confidence * 0.3)
                
                frame_predictions[style_name] = float(predicted_performance)
            
            predictions[f"frame_{style_data['frame_index']}"] = frame_predictions
        
        # Calculate overall predictions
        if detected_styles:
            all_styles = {}
            for frame_preds in predictions.values():
                for style, perf in frame_preds.items():
                    if style not in all_styles:
                        all_styles[style] = []
                    all_styles[style].append(perf)
            
            predictions['overall'] = {
                style: float(np.mean(performances))
                for style, performances in all_styles.items()
            }
        
        return predictions
    
    def _calculate_engagement_potential(self, detected_styles: List[Dict[str, Any]], 
                                      trend_alignment: float,
                                      platform: str) -> float:
        """Calculate overall engagement potential based on styles."""
        if not detected_styles:
            return 0.5
        
        factors = []
        
        # Style confidence factor
        avg_confidence = np.mean([
            style_data['confidence'] for style_data in detected_styles
        ])
        factors.append(avg_confidence * 0.3)
        
        # Trend alignment factor
        factors.append(trend_alignment * 0.4)
        
        # Style diversity factor
        unique_styles = set()
        for style_data in detected_styles:
            for style_pred in style_data['predicted_styles']:
                unique_styles.add(style_pred['style'])
        
        diversity_score = min(1.0, len(unique_styles) / 5.0)  # Normalize to max 5 styles
        factors.append(diversity_score * 0.2)
        
        # Platform optimization factor
        platform_score = self._calculate_platform_style_score(detected_styles, platform)
        factors.append(platform_score * 0.1)
        
        return float(sum(factors))
    
    def _calculate_platform_style_score(self, detected_styles: List[Dict[str, Any]], 
                                       platform: str) -> float:
        """Calculate how well styles match platform preferences."""
        platform_preferences = {
            'tiktok': ['vibrant', 'dramatic', 'high_contrast', 'modern'],
            'instagram': ['aesthetic', 'minimal', 'warm', 'artistic'],
            'youtube': ['cinematic', 'balanced', 'documentary', 'commercial']
        }
        
        preferred_styles = platform_preferences.get(platform, [])
        if not preferred_styles:
            return 0.5
        
        matches = 0
        total_predictions = 0
        
        for style_data in detected_styles:
            for style_pred in style_data['predicted_styles']:
                total_predictions += 1
                if style_pred['style'] in preferred_styles:
                    matches += style_pred['confidence']
        
        return float(matches / max(1, total_predictions))
    
    def _generate_style_recommendations(self, detected_styles: List[Dict[str, Any]], 
                                      trend_alignment: float,
                                      platform: str,
                                      engagement_potential: float) -> List[Dict[str, Any]]:
        """Generate style improvement recommendations."""
        recommendations = []
        
        # Low engagement potential recommendations
        if engagement_potential < 0.6:
            recommendations.append({
                'type': 'engagement_boost',
                'priority': 'high',
                'suggestion': 'Consider adopting more trending visual styles',
                'confidence': 0.8,
                'expected_improvement': 0.25
            })
        
        # Trend alignment recommendations
        if trend_alignment < 0.5:
            current_trends = self.current_trends.get(platform, {})
            top_trends = sorted(current_trends.items(), key=lambda x: x[1], reverse=True)[:3]
            
            if top_trends:
                trending_styles = [trend[0] for trend in top_trends]
                recommendations.append({
                    'type': 'trend_alignment',
                    'priority': 'medium',
                    'suggestion': f'Incorporate trending styles: {", ".join(trending_styles)}',
                    'confidence': 0.7,
                    'expected_improvement': 0.2,
                    'trending_styles': trending_styles
                })
        
        # Platform-specific recommendations
        platform_score = self._calculate_platform_style_score(detected_styles, platform)
        if platform_score < 0.6:
            recommendations.append({
                'type': 'platform_optimization',
                'priority': 'medium',
                'suggestion': f'Optimize visual style for {platform} audience',
                'confidence': 0.6,
                'expected_improvement': 0.15
            })
        
        # Style consistency recommendations
        style_consistency = self._calculate_style_consistency(detected_styles)
        if style_consistency < 0.5:
            recommendations.append({
                'type': 'style_consistency',
                'priority': 'low',
                'suggestion': 'Maintain more consistent visual style throughout',
                'confidence': 0.5,
                'expected_improvement': 0.1
            })
        
        return recommendations
    
    def _calculate_style_consistency(self, detected_styles: List[Dict[str, Any]]) -> float:
        """Calculate style consistency across frames."""
        if len(detected_styles) <= 1:
            return 1.0
        
        # Compare style predictions across frames
        style_vectors = []
        for style_data in detected_styles:
            # Create style vector from predictions
            style_vector = [0.0] * 15  # Assuming 15 style categories
            for style_pred in style_data['predicted_styles']:
                style_name = style_pred['style']
                # Map style to index (simplified)
                style_idx = hash(style_name) % 15
                style_vector[style_idx] = style_pred['confidence']
            style_vectors.append(style_vector)
        
        # Calculate pairwise similarities
        similarities = []
        for i in range(len(style_vectors)):
            for j in range(i + 1, len(style_vectors)):
                similarity = np.dot(style_vectors[i], style_vectors[j])
                similarities.append(similarity)
        
        return float(np.mean(similarities)) if similarities else 1.0
    
    def _learn_from_engagement(self, detected_styles: List[Dict[str, Any]], 
                             engagement_data: Dict[str, float],
                             platform: str):
        """Learn from engagement data to improve trend detection."""
        try:
            engagement_score = engagement_data.get('overall_engagement', 0.5)
            timestamp = datetime.now()
            
            # Update trend database
            for style_data in detected_styles:
                for style_pred in style_data['predicted_styles']:
                    style_name = style_pred['style']
                    confidence = style_pred['confidence']
                    
                    self.trend_database[f"{platform}_{style_name}"].append({
                        'engagement': engagement_score,
                        'confidence': confidence,
                        'timestamp': timestamp,
                        'characteristics': style_data['characteristics']
                    })
            
            # Update current trends
            self._update_current_trends(platform)
            
            # Update engagement correlations
            self.engagement_correlator.update_correlations(
                detected_styles, engagement_data, platform
            )
            
        except Exception as e:
            logger.error(f"Error learning from engagement data: {e}")
    
    def _update_current_trends(self, platform: str):
        """Update current trending styles for platform."""
        cutoff_date = datetime.now() - timedelta(days=self.trend_window_days)
        
        style_scores = defaultdict(list)
        
        # Collect recent data
        for key, entries in self.trend_database.items():
            if key.startswith(f"{platform}_"):
                style_name = key.replace(f"{platform}_", "")
                recent_entries = [e for e in entries if e['timestamp'] > cutoff_date]
                
                if len(recent_entries) >= self.min_samples_for_trend:
                    # Calculate trend score based on engagement and frequency
                    avg_engagement = np.mean([e['engagement'] for e in recent_entries])
                    frequency = len(recent_entries)
                    trend_score = avg_engagement * min(1.0, frequency / 10.0)
                    style_scores[style_name] = trend_score
        
        # Update current trends
        if platform not in self.current_trends:
            self.current_trends[platform] = {}
        
        self.current_trends[platform].update(style_scores)
        
        # Keep only high-scoring trends
        self.current_trends[platform] = {
            style: score for style, score in self.current_trends[platform].items()
            if score > self.trend_threshold
        }


class StyleClassificationNet(nn.Module):
    """Neural network for style classification."""
    
    def __init__(self, input_dim: int = 64, num_styles: int = 15):
        super().__init__()
        
        self.network = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(128, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(64, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            
            nn.Linear(32, num_styles)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class TrendAnalyzer:
    """Analyzes trend alignment and patterns."""
    
    def __init__(self):
        self.trend_patterns = defaultdict(list)
        self.engagement_trends = {}
    
    def analyze_trend_alignment(self, detected_styles: List[Dict[str, Any]], 
                              platform: str) -> float:
        """Analyze how well styles align with current trends."""
        if not detected_styles:
            return 0.5
        
        # Get current trends for platform
        current_trends = self.engagement_trends.get(platform, {})
        if not current_trends:
            return 0.5
        
        alignment_scores = []
        
        for style_data in detected_styles:
            frame_alignment = 0.0
            total_confidence = 0.0
            
            for style_pred in style_data['predicted_styles']:
                style_name = style_pred['style']
                confidence = style_pred['confidence']
                trend_score = current_trends.get(style_name, 0.0)
                
                frame_alignment += confidence * trend_score
                total_confidence += confidence
            
            if total_confidence > 0:
                alignment_scores.append(frame_alignment / total_confidence)
        
        return float(np.mean(alignment_scores)) if alignment_scores else 0.5


class StyleFeatureExtractor:
    """Extracts style-relevant features from video frames."""
    
    def extract_features(self, frames: List[np.ndarray]) -> Dict[str, List[Dict[str, float]]]:
        """Extract comprehensive style features from frames."""
        features = {
            'color': [],
            'composition': [],
            'texture': [],
            'lighting': []
        }
        
        for frame in frames:
            # Color features
            color_features = self._extract_color_features(frame)
            features['color'].append(color_features)
            
            # Composition features
            composition_features = self._extract_composition_features(frame)
            features['composition'].append(composition_features)
            
            # Texture features
            texture_features = self._extract_texture_features(frame)
            features['texture'].append(texture_features)
            
            # Lighting features
            lighting_features = self._extract_lighting_features(frame)
            features['lighting'].append(lighting_features)
        
        return features
    
    def _extract_color_features(self, frame: np.ndarray) -> Dict[str, float]:
        """Extract color-related features."""
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        return {
            'saturation_mean': float(np.mean(hsv[:, :, 1]) / 255.0),
            'saturation_std': float(np.std(hsv[:, :, 1]) / 255.0),
            'brightness_mean': float(np.mean(hsv[:, :, 2]) / 255.0),
            'brightness_std': float(np.std(hsv[:, :, 2]) / 255.0),
            'hue_diversity': float(len(np.unique(hsv[:, :, 0])) / 180.0),
            'contrast': float(np.std(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)) / 255.0)
        }
    
    def _extract_composition_features(self, frame: np.ndarray) -> Dict[str, float]:
        """Extract composition-related features."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        
        # Rule of thirds analysis
        thirds_score = self._analyze_rule_of_thirds(gray)
        
        # Symmetry analysis
        symmetry_score = self._analyze_symmetry(gray)
        
        # Balance analysis
        balance_score = self._analyze_balance(gray)
        
        return {
            'rule_of_thirds': float(thirds_score),
            'symmetry': float(symmetry_score),
            'balance': float(balance_score),
            'aspect_ratio': float(w / h),
            'center_weight': float(np.mean(gray[h//4:3*h//4, w//4:3*w//4]) / 255.0)
        }
    
    def _extract_texture_features(self, frame: np.ndarray) -> Dict[str, float]:
        """Extract texture-related features."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Texture analysis using Laplacian
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        texture_variance = np.var(laplacian)
        
        # Edge detection
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        return {
            'texture_strength': float(min(1.0, texture_variance / 1000.0)),
            'edge_density': float(edge_density),
            'smoothness': float(1.0 / (1.0 + texture_variance / 1000.0)),
            'detail_level': float(edge_density)
        }
    
    def _extract_lighting_features(self, frame: np.ndarray) -> Dict[str, float]:
        """Extract lighting-related features."""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        return {
            'exposure': float(np.mean(gray) / 255.0),
            'contrast': float(np.std(gray) / 255.0),
            'shadow_detail': float(np.mean(gray[gray < 85]) / 255.0) if np.any(gray < 85) else 0.0,
            'highlight_detail': float(np.mean(gray[gray > 170]) / 255.0) if np.any(gray > 170) else 1.0,
            'dynamic_range': float((np.max(gray) - np.min(gray)) / 255.0)
        }
    
    def _analyze_rule_of_thirds(self, gray: np.ndarray) -> float:
        """Analyze adherence to rule of thirds."""
        h, w = gray.shape
        
        # Define thirds lines
        v_third_1, v_third_2 = w // 3, 2 * w // 3
        h_third_1, h_third_2 = h // 3, 2 * h // 3
        
        # Edge detection
        edges = cv2.Canny(gray, 50, 150)
        
        # Check edge density near thirds lines
        thirds_regions = [
            edges[:, max(0, v_third_1-5):min(w, v_third_1+5)],
            edges[:, max(0, v_third_2-5):min(w, v_third_2+5)],
            edges[max(0, h_third_1-5):min(h, h_third_1+5), :],
            edges[max(0, h_third_2-5):min(h, h_third_2+5), :]
        ]
        
        scores = []
        for region in thirds_regions:
            if region.size > 0:
                density = np.sum(region > 0) / region.size
                scores.append(density)
        
        return np.mean(scores) if scores else 0.0
    
    def _analyze_symmetry(self, gray: np.ndarray) -> float:
        """Analyze visual symmetry."""
        h, w = gray.shape
        
        # Vertical symmetry
        left_half = gray[:, :w//2]
        right_half = cv2.flip(gray[:, w//2:], 1)
        
        min_width = min(left_half.shape[1], right_half.shape[1])
        if min_width > 0:
            left_half = left_half[:, :min_width]
            right_half = right_half[:, :min_width]
            
            diff = cv2.absdiff(left_half, right_half)
            v_symmetry = 1.0 - (np.mean(diff) / 255.0)
        else:
            v_symmetry = 0.0
        
        return max(0.0, v_symmetry)
    
    def _analyze_balance(self, gray: np.ndarray) -> float:
        """Analyze visual balance."""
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
        
        return float(1.0 - (weight_std / 127.5))


class StyleEngagementCorrelator:
    """Correlates style patterns with engagement metrics."""
    
    def __init__(self):
        self.correlations = defaultdict(list)
        self.style_performance = {}
    
    def get_correlations(self, platform: str) -> Dict[str, float]:
        """Get style-engagement correlations for platform."""
        return self.style_performance.get(platform, {})
    
    def update_correlations(self, detected_styles: List[Dict[str, Any]], 
                          engagement_data: Dict[str, float],
                          platform: str):
        """Update correlations with new data."""
        engagement_score = engagement_data.get('overall_engagement', 0.5)
        
        for style_data in detected_styles:
            for style_pred in style_data['predicted_styles']:
                style_name = style_pred['style']
                confidence = style_pred['confidence']
                
                correlation_key = f"{platform}_{style_name}"
                self.correlations[correlation_key].append({
                    'engagement': engagement_score,
                    'confidence': confidence,
                    'timestamp': datetime.now()
                })
        
        # Update performance metrics
        self._update_performance_metrics(platform)
    
    def _update_performance_metrics(self, platform: str):
        """Update performance metrics for styles."""
        if platform not in self.style_performance:
            self.style_performance[platform] = {}
        
        # Calculate average performance for each style
        for key, entries in self.correlations.items():
            if key.startswith(f"{platform}_") and len(entries) >= 3:
                style_name = key.replace(f"{platform}_", "")
                
                # Weight by confidence and recency
                weighted_scores = []
                total_weight = 0.0
                
                for entry in entries[-20:]:  # Use recent entries
                    weight = entry['confidence']
                    weighted_scores.append(entry['engagement'] * weight)
                    total_weight += weight
                
                if total_weight > 0:
                    avg_performance = sum(weighted_scores) / total_weight
                    self.style_performance[platform][style_name] = float(avg_performance)