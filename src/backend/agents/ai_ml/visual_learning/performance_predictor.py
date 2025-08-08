"""
Performance Predictor
====================

Predicts content performance and engagement based on visual characteristics.
Uses machine learning to forecast how visual optimizations will impact
engagement metrics across different platforms and audiences.
"""

from typing import Dict, List, Any, Optional, Tuple, Union
import numpy as np
import torch
import torch.nn as nn
import cv2
import logging
from collections import defaultdict
from datetime import datetime, timedelta
import pickle

logger = logging.getLogger(__name__)


class PerformancePredictor:
    """Predicts content performance based on visual characteristics."""
    
    def __init__(self, model_path: Optional[str] = None):
        """Initialize performance predictor."""
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Initialize models
        self.engagement_predictor = self._init_engagement_model(model_path)
        self.platform_performance_models = self._init_platform_models()
        self.trend_impact_predictor = TrendImpactPredictor()
        self.audience_matcher = AudienceMatchPredictor()
        
        # Performance tracking
        self.prediction_history = defaultdict(list)
        self.accuracy_metrics = {}
        self.feature_importance = {}
        
        # Prediction confidence thresholds
        self.confidence_thresholds = {
            'high': 0.8,
            'medium': 0.6,
            'low': 0.4
        }
        
    def _init_engagement_model(self, model_path: Optional[str]) -> nn.Module:
        """Initialize engagement prediction model."""
        model = EngagementPredictionNet()
        
        if model_path:
            try:
                model.load_state_dict(torch.load(model_path, map_location=self.device))
                logger.info(f"Loaded engagement model from {model_path}")
            except Exception as e:
                logger.warning(f"Could not load model from {model_path}: {e}")
        
        model.to(self.device)
        model.eval()
        return model
    
    def _init_platform_models(self) -> Dict[str, nn.Module]:
        """Initialize platform-specific performance models."""
        platforms = ['tiktok', 'instagram', 'youtube']
        models = {}
        
        for platform in platforms:
            model = PlatformPerformanceNet()
            model.to(self.device)
            model.eval()
            models[platform] = model
        
        return models
    
    def predict_performance(self, 
                          frames: List[np.ndarray],
                          platform: str = 'general',
                          content_type: str = 'general',
                          audience_data: Optional[Dict[str, Any]] = None,
                          optimization_data: Optional[Dict[str, Any]] = None,
                          historical_data: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Predict content performance based on visual characteristics."""
        
        prediction_result = {
            'engagement_prediction': {},
            'platform_performance': {},
            'audience_match_score': 0.0,
            'trend_alignment_impact': 0.0,
            'optimization_impact': {},
            'confidence_scores': {},
            'performance_factors': {},
            'recommendations': []
        }
        
        try:
            if not frames:
                logger.warning("No frames provided for performance prediction")
                return prediction_result
            
            # Extract visual features
            visual_features = self._extract_comprehensive_features(frames)
            
            # Predict general engagement
            engagement_pred = self._predict_engagement(
                visual_features, platform, content_type, audience_data
            )
            prediction_result['engagement_prediction'] = engagement_pred
            
            # Platform-specific performance prediction
            platform_perf = self._predict_platform_performance(
                visual_features, platform, content_type
            )
            prediction_result['platform_performance'] = platform_perf
            
            # Audience matching score
            if audience_data:
                audience_score = self.audience_matcher.predict_audience_match(
                    visual_features, audience_data, platform
                )
                prediction_result['audience_match_score'] = audience_score
            
            # Trend alignment impact
            trend_impact = self.trend_impact_predictor.predict_trend_impact(
                visual_features, platform
            )
            prediction_result['trend_alignment_impact'] = trend_impact
            
            # Optimization impact prediction
            if optimization_data:
                opt_impact = self._predict_optimization_impact(
                    visual_features, optimization_data, platform
                )
                prediction_result['optimization_impact'] = opt_impact
            
            # Calculate confidence scores
            confidence_scores = self._calculate_confidence_scores(
                prediction_result, historical_data
            )
            prediction_result['confidence_scores'] = confidence_scores
            
            # Identify performance factors
            performance_factors = self._analyze_performance_factors(
                visual_features, prediction_result, platform
            )
            prediction_result['performance_factors'] = performance_factors
            
            # Generate recommendations
            recommendations = self._generate_performance_recommendations(
                prediction_result, visual_features, platform
            )
            prediction_result['recommendations'] = recommendations
            
        except Exception as e:
            logger.error(f"Error in performance prediction: {e}")
            prediction_result['error'] = str(e)
        
        return prediction_result
    
    def _extract_comprehensive_features(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Extract comprehensive visual features for prediction."""
        features = {
            'basic_stats': {},
            'color_features': {},
            'composition_features': {},
            'motion_features': {},
            'quality_features': {},
            'aesthetic_features': {}
        }
        
        # Sample frames for analysis
        sample_frames = self._sample_frames(frames, max_frames=10)
        
        # Basic statistics
        features['basic_stats'] = self._extract_basic_stats(sample_frames)
        
        # Color features
        features['color_features'] = self._extract_color_features(sample_frames)
        
        # Composition features
        features['composition_features'] = self._extract_composition_features(sample_frames)
        
        # Motion features
        if len(frames) > 1:
            features['motion_features'] = self._extract_motion_features(frames)
        else:
            features['motion_features'] = {'motion_level': 0.0}
        
        # Quality features
        features['quality_features'] = self._extract_quality_features(sample_frames)
        
        # Aesthetic features
        features['aesthetic_features'] = self._extract_aesthetic_features(sample_frames)
        
        return features
    
    def _sample_frames(self, frames: List[np.ndarray], max_frames: int = 10) -> List[np.ndarray]:
        """Sample frames for feature extraction."""
        if len(frames) <= max_frames:
            return frames
        
        # Sample evenly throughout the video
        indices = np.linspace(0, len(frames) - 1, max_frames, dtype=int)
        return [frames[i] for i in indices]
    
    def _extract_basic_stats(self, frames: List[np.ndarray]) -> Dict[str, float]:
        """Extract basic statistical features."""
        if not frames:
            return {}
        
        # Calculate statistics across all frames
        all_pixels = []
        for frame in frames:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            all_pixels.extend(gray.flatten())
        
        all_pixels = np.array(all_pixels)
        
        return {
            'mean_brightness': float(np.mean(all_pixels) / 255.0),
            'std_brightness': float(np.std(all_pixels) / 255.0),
            'min_brightness': float(np.min(all_pixels) / 255.0),
            'max_brightness': float(np.max(all_pixels) / 255.0),
            'frame_count': len(frames)
        }
    
    def _extract_color_features(self, frames: List[np.ndarray]) -> Dict[str, Any]:
        """Extract color-related features."""
        color_features = {
            'dominant_colors': [],
            'color_diversity': 0.0,
            'saturation_mean': 0.0,
            'saturation_std': 0.0,
            'color_temperature': 0.0,
            'color_harmony': 0.0
        }
        
        if not frames:
            return color_features
        
        # Analyze representative frame
        frame = frames[len(frames) // 2]
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        
        # Saturation statistics
        color_features['saturation_mean'] = float(np.mean(hsv[:, :, 1]) / 255.0)
        color_features['saturation_std'] = float(np.std(hsv[:, :, 1]) / 255.0)
        
        # Color temperature
        b_mean = np.mean(frame[:, :, 0])
        r_mean = np.mean(frame[:, :, 2])
        color_features['color_temperature'] = float((r_mean - b_mean) / 255.0)
        
        # Color diversity (using hue histogram)
        hue_hist = cv2.calcHist([hsv], [0], None, [180], [0, 180])
        non_zero_bins = np.count_nonzero(hue_hist)
        color_features['color_diversity'] = float(non_zero_bins / 180.0)
        
        # Dominant colors
        dominant_colors = self._extract_dominant_colors(frame)
        color_features['dominant_colors'] = dominant_colors
        
        # Color harmony (simplified)
        color_features['color_harmony'] = self._calculate_color_harmony(dominant_colors)
        
        return color_features
    
    def _extract_composition_features(self, frames: List[np.ndarray]) -> Dict[str, float]:
        """Extract composition-related features."""
        composition_features = {
            'rule_of_thirds_score': 0.0,
            'symmetry_score': 0.0,
            'balance_score': 0.0,
            'visual_weight_distribution': 0.0,
            'edge_density': 0.0
        }
        
        if not frames:
            return composition_features
        
        # Analyze representative frame
        frame = frames[len(frames) // 2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Rule of thirds
        composition_features['rule_of_thirds_score'] = self._calculate_rule_of_thirds(gray)
        
        # Symmetry
        composition_features['symmetry_score'] = self._calculate_symmetry(gray)
        
        # Visual balance
        composition_features['balance_score'] = self._calculate_visual_balance(gray)
        
        # Edge density
        edges = cv2.Canny(gray, 50, 150)
        composition_features['edge_density'] = float(np.sum(edges > 0) / edges.size)
        
        return composition_features
    
    def _extract_motion_features(self, frames: List[np.ndarray]) -> Dict[str, float]:
        """Extract motion-related features."""
        motion_features = {
            'motion_level': 0.0,
            'motion_consistency': 0.0,
            'camera_movement': 0.0,
            'scene_changes': 0
        }
        
        if len(frames) < 2:
            return motion_features
        
        motion_scores = []
        
        # Analyze motion between consecutive frames
        for i in range(1, min(len(frames), 20)):  # Analyze first 20 frames
            prev_gray = cv2.cvtColor(frames[i-1], cv2.COLOR_BGR2GRAY)
            curr_gray = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
            
            # Calculate optical flow
            diff = cv2.absdiff(prev_gray, curr_gray)
            motion_score = np.mean(diff) / 255.0
            motion_scores.append(motion_score)
        
        if motion_scores:
            motion_features['motion_level'] = float(np.mean(motion_scores))
            motion_features['motion_consistency'] = float(1.0 - np.std(motion_scores))
        
        return motion_features
    
    def _extract_quality_features(self, frames: List[np.ndarray]) -> Dict[str, float]:
        """Extract quality-related features."""
        quality_features = {
            'sharpness': 0.0,
            'noise_level': 0.0,
            'contrast': 0.0,
            'exposure_quality': 0.0
        }
        
        if not frames:
            return quality_features
        
        # Analyze representative frame
        frame = frames[len(frames) // 2]
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Sharpness (Laplacian variance)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        quality_features['sharpness'] = float(np.var(laplacian) / 1000.0)
        
        # Contrast (RMS)
        quality_features['contrast'] = float(np.std(gray) / 255.0)
        
        # Noise level estimation
        blurred = cv2.GaussianBlur(gray, (5, 5), 0)
        noise = cv2.absdiff(gray, blurred)
        quality_features['noise_level'] = float(1.0 - min(1.0, np.mean(noise) / 50.0))
        
        # Exposure quality
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        hist_norm = hist.flatten() / np.sum(hist)
        
        # Penalize clipping
        shadow_clip = np.sum(hist_norm[:5])
        highlight_clip = np.sum(hist_norm[-5:])
        quality_features['exposure_quality'] = float(1.0 - (shadow_clip + highlight_clip))
        
        return quality_features
    
    def _extract_aesthetic_features(self, frames: List[np.ndarray]) -> Dict[str, float]:
        """Extract aesthetic-related features."""
        aesthetic_features = {
            'visual_appeal': 0.0,
            'complexity': 0.0,
            'elegance': 0.0,
            'mood_score': 0.0
        }
        
        if not frames:
            return aesthetic_features
        
        # Analyze representative frame
        frame = frames[len(frames) // 2]
        
        # Visual complexity
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        aesthetic_features['complexity'] = float(np.sum(edges > 0) / edges.size)
        
        # Simple aesthetic appeal (combination of factors)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        saturation = np.mean(hsv[:, :, 1]) / 255.0
        brightness = np.mean(hsv[:, :, 2]) / 255.0
        contrast = np.std(gray) / 255.0
        
        # Simple heuristic for visual appeal
        appeal = (saturation * 0.3 + brightness * 0.3 + contrast * 0.4)
        aesthetic_features['visual_appeal'] = float(min(1.0, appeal))
        
        return aesthetic_features
    
    def _predict_engagement(self, visual_features: Dict[str, Any],
                          platform: str, content_type: str,
                          audience_data: Optional[Dict[str, Any]]) -> Dict[str, float]:
        """Predict engagement metrics."""
        
        # Flatten features for neural network
        feature_vector = self._flatten_features(visual_features)
        
        # Add platform and content type encoding
        feature_vector.extend(self._encode_platform(platform))
        feature_vector.extend(self._encode_content_type(content_type))
        
        # Add audience features if available
        if audience_data:
            feature_vector.extend(self._encode_audience(audience_data))
        else:
            feature_vector.extend([0.0] * 5)  # Placeholder for audience features
        
        # Ensure consistent feature vector size
        target_size = 64
        if len(feature_vector) < target_size:
            feature_vector.extend([0.0] * (target_size - len(feature_vector)))
        feature_vector = feature_vector[:target_size]
        
        # Predict using neural network
        features_tensor = torch.FloatTensor(feature_vector).unsqueeze(0).to(self.device)
        
        with torch.no_grad():
            predictions = self.engagement_predictor(features_tensor)
            predictions = torch.sigmoid(predictions).squeeze().cpu().numpy()
        
        # Map predictions to engagement metrics
        engagement_metrics = {
            'overall_engagement': float(predictions[0]) if len(predictions) > 0 else 0.5,
            'likes_rate': float(predictions[1]) if len(predictions) > 1 else 0.5,
            'shares_rate': float(predictions[2]) if len(predictions) > 2 else 0.5,
            'comments_rate': float(predictions[3]) if len(predictions) > 3 else 0.5,
            'retention_rate': float(predictions[4]) if len(predictions) > 4 else 0.5
        }
        
        return engagement_metrics
    
    def _predict_platform_performance(self, visual_features: Dict[str, Any],
                                    platform: str, content_type: str) -> Dict[str, Any]:
        """Predict platform-specific performance."""
        
        performance_prediction = {
            'platform_compatibility': 0.0,
            'expected_reach': 0.0,
            'algorithmic_boost': 0.0,
            'audience_retention': 0.0
        }
        
        if platform in self.platform_performance_models:
            # Flatten features
            feature_vector = self._flatten_features(visual_features)
            feature_vector.extend(self._encode_content_type(content_type))
            
            # Ensure consistent size
            target_size = 48
            if len(feature_vector) < target_size:
                feature_vector.extend([0.0] * (target_size - len(feature_vector)))
            feature_vector = feature_vector[:target_size]
            
            # Predict using platform-specific model
            features_tensor = torch.FloatTensor(feature_vector).unsqueeze(0).to(self.device)
            
            with torch.no_grad():
                model = self.platform_performance_models[platform]
                predictions = model(features_tensor)
                predictions = torch.sigmoid(predictions).squeeze().cpu().numpy()
            
            # Map predictions
            performance_prediction['platform_compatibility'] = float(predictions[0]) if len(predictions) > 0 else 0.5
            performance_prediction['expected_reach'] = float(predictions[1]) if len(predictions) > 1 else 0.5
            performance_prediction['algorithmic_boost'] = float(predictions[2]) if len(predictions) > 2 else 0.5
            performance_prediction['audience_retention'] = float(predictions[3]) if len(predictions) > 3 else 0.5
        
        return performance_prediction
    
    def _predict_optimization_impact(self, visual_features: Dict[str, Any],
                                   optimization_data: Dict[str, Any],
                                   platform: str) -> Dict[str, float]:
        """Predict impact of proposed optimizations."""
        
        impact_prediction = {
            'engagement_lift': 0.0,
            'reach_improvement': 0.0,
            'quality_boost': 0.0,
            'platform_alignment_gain': 0.0
        }
        
        # Simple heuristic-based prediction
        # In a real implementation, this would use a trained model
        
        optimizations = optimization_data.get('optimization_recommendations', [])
        total_expected_improvement = sum(
            opt.get('expected_improvement', 0.0) for opt in optimizations
        )
        
        # Convert optimization impact to engagement metrics
        impact_prediction['engagement_lift'] = float(min(0.3, total_expected_improvement * 0.8))
        impact_prediction['reach_improvement'] = float(min(0.25, total_expected_improvement * 0.6))
        impact_prediction['quality_boost'] = float(min(0.4, total_expected_improvement))
        impact_prediction['platform_alignment_gain'] = float(min(0.2, total_expected_improvement * 0.5))
        
        return impact_prediction
    
    def _calculate_confidence_scores(self, prediction_result: Dict[str, Any],
                                   historical_data: Optional[List[Dict[str, Any]]]) -> Dict[str, float]:
        """Calculate confidence scores for predictions."""
        
        confidence_scores = {
            'overall_confidence': 0.6,  # Default medium confidence
            'engagement_confidence': 0.6,
            'platform_confidence': 0.6,
            'optimization_confidence': 0.6
        }
        
        # Increase confidence based on historical data availability
        if historical_data and len(historical_data) > 5:
            confidence_boost = min(0.2, len(historical_data) / 50.0)
            for key in confidence_scores:
                confidence_scores[key] += confidence_boost
        
        # Adjust confidence based on prediction consistency
        engagement_pred = prediction_result.get('engagement_prediction', {})
        platform_perf = prediction_result.get('platform_performance', {})
        
        # Check for reasonable prediction ranges
        engagement_values = list(engagement_pred.values())
        if engagement_values:
            engagement_std = np.std(engagement_values)
            if engagement_std < 0.1:  # Very similar predictions might indicate uncertainty
                confidence_scores['engagement_confidence'] *= 0.8
        
        # Overall confidence is average of component confidences
        confidence_scores['overall_confidence'] = float(np.mean([
            confidence_scores['engagement_confidence'],
            confidence_scores['platform_confidence'],
            confidence_scores['optimization_confidence']
        ]))
        
        return confidence_scores
    
    def _analyze_performance_factors(self, visual_features: Dict[str, Any],
                                   prediction_result: Dict[str, Any],
                                   platform: str) -> Dict[str, Any]:
        """Analyze factors that impact performance."""
        
        factors = {
            'positive_factors': [],
            'negative_factors': [],
            'neutral_factors': [],
            'improvement_opportunities': []
        }
        
        # Analyze visual features
        color_features = visual_features.get('color_features', {})
        quality_features = visual_features.get('quality_features', {})
        composition_features = visual_features.get('composition_features', {})
        
        # Color factors
        saturation = color_features.get('saturation_mean', 0.5)
        if saturation > 0.7:
            factors['positive_factors'].append({
                'factor': 'High color saturation',
                'impact': 'Increases visual appeal and engagement',
                'strength': float(saturation)
            })
        elif saturation < 0.3:
            factors['negative_factors'].append({
                'factor': 'Low color saturation',
                'impact': 'May reduce visual impact',
                'strength': float(1.0 - saturation)
            })
        
        # Quality factors
        sharpness = quality_features.get('sharpness', 0.5)
        if sharpness > 0.6:
            factors['positive_factors'].append({
                'factor': 'Good image sharpness',
                'impact': 'Enhances professional appearance',
                'strength': float(sharpness)
            })
        elif sharpness < 0.3:
            factors['negative_factors'].append({
                'factor': 'Poor image sharpness',
                'impact': 'Reduces perceived quality',
                'strength': float(1.0 - sharpness)
            })
            factors['improvement_opportunities'].append({
                'opportunity': 'Enhance image sharpness',
                'potential_impact': 0.15,
                'implementation': 'Apply sharpening filters'
            })
        
        # Composition factors
        rule_of_thirds = composition_features.get('rule_of_thirds_score', 0.5)
        if rule_of_thirds > 0.6:
            factors['positive_factors'].append({
                'factor': 'Good composition (rule of thirds)',
                'impact': 'Improves visual appeal',
                'strength': float(rule_of_thirds)
            })
        
        return factors
    
    def _generate_performance_recommendations(self, prediction_result: Dict[str, Any],
                                            visual_features: Dict[str, Any],
                                            platform: str) -> List[Dict[str, Any]]:
        """Generate recommendations to improve predicted performance."""
        
        recommendations = []
        
        engagement_pred = prediction_result.get('engagement_prediction', {})
        overall_engagement = engagement_pred.get('overall_engagement', 0.5)
        
        # Low engagement recommendations
        if overall_engagement < 0.6:
            recommendations.append({
                'category': 'engagement_improvement',
                'priority': 'high',
                'recommendation': 'Improve visual appeal to boost engagement',
                'specific_actions': [
                    'Increase color saturation',
                    'Enhance image sharpness',
                    'Improve composition'
                ],
                'expected_impact': 0.2
            })
        
        # Platform-specific recommendations
        platform_perf = prediction_result.get('platform_performance', {})
        platform_compatibility = platform_perf.get('platform_compatibility', 0.5)
        
        if platform_compatibility < 0.7:
            platform_actions = {
                'tiktok': ['Use vertical aspect ratio', 'Increase visual energy', 'Add trending effects'],
                'instagram': ['Enhance aesthetic appeal', 'Use warm color tones', 'Improve composition'],
                'youtube': ['Ensure professional quality', 'Optimize for thumbnails', 'Maintain consistency']
            }
            
            actions = platform_actions.get(platform, ['Optimize for platform requirements'])
            
            recommendations.append({
                'category': 'platform_optimization',
                'priority': 'medium',
                'recommendation': f'Improve {platform} compatibility',
                'specific_actions': actions,
                'expected_impact': 0.15
            })
        
        # Quality-based recommendations
        quality_features = visual_features.get('quality_features', {})
        if quality_features.get('sharpness', 1.0) < 0.4:
            recommendations.append({
                'category': 'quality_improvement',
                'priority': 'medium',
                'recommendation': 'Enhance image quality',
                'specific_actions': [
                    'Apply sharpening filters',
                    'Reduce noise',
                    'Improve focus'
                ],
                'expected_impact': 0.12
            })
        
        return recommendations
    
    def track_prediction_accuracy(self, prediction_id: str, 
                                actual_performance: Dict[str, float]):
        """Track accuracy of predictions for model improvement."""
        
        if prediction_id in self.prediction_history:
            prediction_data = self.prediction_history[prediction_id][-1]
            
            # Calculate accuracy metrics
            predicted_engagement = prediction_data['engagement_prediction']['overall_engagement']
            actual_engagement = actual_performance.get('overall_engagement', 0.5)
            
            accuracy = 1.0 - abs(predicted_engagement - actual_engagement)
            
            # Update accuracy tracking
            platform = prediction_data.get('platform', 'general')
            if platform not in self.accuracy_metrics:
                self.accuracy_metrics[platform] = []
            
            self.accuracy_metrics[platform].append({
                'prediction_id': prediction_id,
                'accuracy': accuracy,
                'predicted': predicted_engagement,
                'actual': actual_engagement,
                'timestamp': datetime.now()
            })
            
            logger.info(f"Tracked prediction accuracy for {prediction_id}: {accuracy:.3f}")
    
    def get_model_performance_report(self) -> Dict[str, Any]:
        """Get report on prediction model performance."""
        
        report = {
            'overall_accuracy': 0.0,
            'platform_accuracy': {},
            'total_predictions': 0,
            'recent_performance': {},
            'model_confidence': 'medium'
        }
        
        all_accuracies = []
        
        for platform, accuracies in self.accuracy_metrics.items():
            if accuracies:
                platform_acc = [acc['accuracy'] for acc in accuracies]
                report['platform_accuracy'][platform] = {
                    'mean_accuracy': float(np.mean(platform_acc)),
                    'prediction_count': len(platform_acc),
                    'recent_accuracy': float(np.mean(platform_acc[-10:])) if len(platform_acc) >= 10 else float(np.mean(platform_acc))
                }
                all_accuracies.extend(platform_acc)
        
        if all_accuracies:
            report['overall_accuracy'] = float(np.mean(all_accuracies))
            report['total_predictions'] = len(all_accuracies)
            
            # Determine model confidence based on accuracy
            if report['overall_accuracy'] > 0.8:
                report['model_confidence'] = 'high'
            elif report['overall_accuracy'] > 0.6:
                report['model_confidence'] = 'medium'
            else:
                report['model_confidence'] = 'low'
        
        return report
    
    # Helper methods
    def _flatten_features(self, features: Dict[str, Any]) -> List[float]:
        """Flatten nested feature dictionary into a list."""
        flattened = []
        
        for category, feature_dict in features.items():
            if isinstance(feature_dict, dict):
                for key, value in feature_dict.items():
                    if isinstance(value, (int, float)):
                        flattened.append(float(value))
                    elif isinstance(value, list) and len(value) <= 5:  # Limit list features
                        flattened.extend([float(v) for v in value[:5]])
        
        return flattened
    
    def _encode_platform(self, platform: str) -> List[float]:
        """Encode platform as one-hot vector."""
        platforms = ['tiktok', 'instagram', 'youtube', 'general']
        encoding = [0.0] * len(platforms)
        
        if platform in platforms:
            encoding[platforms.index(platform)] = 1.0
        else:
            encoding[-1] = 1.0  # Default to 'general'
        
        return encoding
    
    def _encode_content_type(self, content_type: str) -> List[float]:
        """Encode content type as one-hot vector."""
        content_types = ['general', 'beauty', 'food', 'travel', 'fitness', 'tech']
        encoding = [0.0] * len(content_types)
        
        if content_type in content_types:
            encoding[content_types.index(content_type)] = 1.0
        else:
            encoding[0] = 1.0  # Default to 'general'
        
        return encoding
    
    def _encode_audience(self, audience_data: Dict[str, Any]) -> List[float]:
        """Encode audience data as feature vector."""
        # Simple encoding of audience characteristics
        age_group = audience_data.get('age_group', 'mixed')
        interests = audience_data.get('interests', [])
        
        # Age group encoding
        age_encoding = {
            'gen_z': [1.0, 0.0, 0.0],
            'millennial': [0.0, 1.0, 0.0], 
            'gen_x': [0.0, 0.0, 1.0],
            'mixed': [0.33, 0.33, 0.33]
        }
        
        features = age_encoding.get(age_group, [0.33, 0.33, 0.33])
        
        # Interest encoding (simplified)
        tech_interest = 1.0 if 'tech' in interests else 0.0
        fashion_interest = 1.0 if 'fashion' in interests else 0.0
        
        features.extend([tech_interest, fashion_interest])
        
        return features
    
    def _extract_dominant_colors(self, frame: np.ndarray, k: int = 3) -> List[Tuple[int, int, int]]:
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
            # Fallback
            return [(128, 128, 128)] * k
    
    def _calculate_color_harmony(self, colors: List[Tuple[int, int, int]]) -> float:
        """Calculate color harmony score."""
        if len(colors) < 2:
            return 0.5
        
        # Simple harmony calculation based on color distance
        total_distance = 0
        pairs = 0
        
        for i in range(len(colors)):
            for j in range(i + 1, len(colors)):
                r1, g1, b1 = colors[i]
                r2, g2, b2 = colors[j]
                distance = np.sqrt((r1-r2)**2 + (g1-g2)**2 + (b1-b2)**2)
                total_distance += distance
                pairs += 1
        
        if pairs > 0:
            avg_distance = total_distance / pairs
            # Normalize and convert to harmony score
            harmony = 1.0 - min(1.0, avg_distance / 442.0)  # Max distance in RGB
            return float(harmony)
        
        return 0.5
    
    def _calculate_rule_of_thirds(self, gray: np.ndarray) -> float:
        """Calculate rule of thirds adherence score."""
        h, w = gray.shape
        
        # Define thirds lines
        v_lines = [w // 3, 2 * w // 3]
        h_lines = [h // 3, 2 * h // 3]
        
        # Edge detection
        edges = cv2.Canny(gray, 50, 150)
        
        # Check content near thirds lines
        line_width = 10
        scores = []
        
        for v_line in v_lines:
            x1, x2 = max(0, v_line - line_width // 2), min(w, v_line + line_width // 2)
            region = edges[:, x1:x2]
            if region.size > 0:
                scores.append(np.sum(region > 0) / region.size)
        
        for h_line in h_lines:
            y1, y2 = max(0, h_line - line_width // 2), min(h, h_line + line_width // 2)
            region = edges[y1:y2, :]
            if region.size > 0:
                scores.append(np.sum(region > 0) / region.size)
        
        return float(np.mean(scores)) if scores else 0.0
    
    def _calculate_symmetry(self, gray: np.ndarray) -> float:
        """Calculate symmetry score."""
        h, w = gray.shape
        
        # Vertical symmetry
        left_half = gray[:, :w//2]
        right_half = cv2.flip(gray[:, w//2:], 1)
        
        # Resize to same size
        min_width = min(left_half.shape[1], right_half.shape[1])
        left_half = left_half[:, :min_width]
        right_half = right_half[:, :min_width]
        
        # Calculate similarity
        diff = cv2.absdiff(left_half, right_half)
        symmetry_score = 1.0 - (np.mean(diff) / 255.0)
        
        return float(max(0.0, symmetry_score))
    
    def _calculate_visual_balance(self, gray: np.ndarray) -> float:
        """Calculate visual balance score."""
        h, w = gray.shape
        
        # Divide into quadrants
        q1 = gray[:h//2, :w//2]
        q2 = gray[:h//2, w//2:]
        q3 = gray[h//2:, :w//2]
        q4 = gray[h//2:, w//2:]
        
        # Calculate mean brightness of each quadrant
        means = [np.mean(q) for q in [q1, q2, q3, q4]]
        
        # Balance is inverse of variance
        balance = 1.0 - (np.var(means) / (255.0 ** 2))
        
        return float(max(0.0, balance))


class EngagementPredictionNet(nn.Module):
    """Neural network for engagement prediction."""
    
    def __init__(self, input_dim: int = 64, output_dim: int = 5):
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
            
            nn.Linear(32, output_dim)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class PlatformPerformanceNet(nn.Module):
    """Neural network for platform-specific performance prediction."""
    
    def __init__(self, input_dim: int = 48, output_dim: int = 4):
        super().__init__()
        
        self.network = nn.Sequential(
            nn.Linear(input_dim, 96),
            nn.BatchNorm1d(96),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(96, 48),
            nn.BatchNorm1d(48),
            nn.ReLU(),
            nn.Dropout(0.3),
            
            nn.Linear(48, 24),
            nn.BatchNorm1d(24),
            nn.ReLU(),
            
            nn.Linear(24, output_dim)
        )
    
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.network(x)


class TrendImpactPredictor:
    """Predicts impact of trend alignment on performance."""
    
    def predict_trend_impact(self, visual_features: Dict[str, Any], platform: str) -> float:
        """Predict impact of trend alignment."""
        # Simplified trend impact calculation
        # In reality, this would use trend data and ML models
        
        color_features = visual_features.get('color_features', {})
        saturation = color_features.get('saturation_mean', 0.5)
        
        # High saturation is currently trending
        if saturation > 0.7:
            return 0.15  # Positive trend impact
        elif saturation < 0.3:
            return -0.1  # Negative trend impact
        else:
            return 0.05  # Neutral trend impact


class AudienceMatchPredictor:
    """Predicts audience match based on visual characteristics."""
    
    def predict_audience_match(self, visual_features: Dict[str, Any],
                             audience_data: Dict[str, Any], platform: str) -> float:
        """Predict audience match score."""
        # Simplified audience matching
        
        age_group = audience_data.get('age_group', 'mixed')
        color_features = visual_features.get('color_features', {})
        
        saturation = color_features.get('saturation_mean', 0.5)
        
        # Gen Z typically prefers high saturation
        if age_group == 'gen_z' and saturation > 0.7:
            return 0.8
        elif age_group == 'gen_z' and saturation < 0.4:
            return 0.3
        # Older audiences might prefer moderate saturation
        elif age_group in ['gen_x', 'boomer'] and 0.4 < saturation < 0.7:
            return 0.7
        else:
            return 0.5  # Neutral match