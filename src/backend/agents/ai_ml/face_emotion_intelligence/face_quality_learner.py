"""
Face Quality Learning System

This module learns optimal face framing patterns and quality metrics that
correlate with higher engagement and viral success.
"""

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import logging
from datetime import datetime
import cv2
from collections import defaultdict

from ..core.base_model import BaseModel
from ..patterns.pattern_database import PatternDatabase


logger = logging.getLogger(__name__)


@dataclass
class FaceQualityMetrics:
    """Comprehensive face quality metrics"""
    bbox: Tuple[int, int, int, int]  # x, y, w, h
    size_ratio: float  # Face size relative to frame
    position_x: float  # Normalized x position (0-1)
    position_y: float  # Normalized y position (0-1)
    brightness: float  # Average face brightness
    contrast: float  # Face contrast
    sharpness: float  # Face sharpness/blur
    face_angle: Dict[str, float]  # yaw, pitch, roll
    expression_clarity: float  # How clear expressions are
    occlusion: float  # Amount of face occlusion
    lighting_uniformity: float  # Even lighting across face
    timestamp: float
    engagement_score: Optional[float] = None
    

@dataclass
class OptimalFramingPattern:
    """Represents an optimal face framing pattern"""
    name: str
    description: str
    ideal_size_ratio: Tuple[float, float]  # min, max
    ideal_position: Tuple[float, float, float, float]  # x_min, y_min, x_max, y_max
    angle_tolerance: Dict[str, float]
    success_rate: float
    platforms: List[str]
    content_types: List[str]


class FaceQualityNetwork(nn.Module):
    """Neural network for face quality prediction"""
    
    def __init__(self, input_dim: int = 64, hidden_dim: int = 128):
        super().__init__()
        
        # Feature extraction layers
        self.feature_net = nn.Sequential(
            nn.Linear(input_dim, hidden_dim),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim),
            nn.Dropout(0.3),
            nn.Linear(hidden_dim, hidden_dim // 2),
            nn.ReLU(),
            nn.BatchNorm1d(hidden_dim // 2)
        )
        
        # Quality prediction head
        self.quality_head = nn.Sequential(
            nn.Linear(hidden_dim // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Engagement prediction head
        self.engagement_head = nn.Sequential(
            nn.Linear(hidden_dim // 2, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Platform-specific heads
        self.platform_heads = nn.ModuleDict({
            'tiktok': nn.Linear(hidden_dim // 2, 1),
            'youtube': nn.Linear(hidden_dim // 2, 1),
            'instagram': nn.Linear(hidden_dim // 2, 1),
            'twitter': nn.Linear(hidden_dim // 2, 1)
        })
        
    def forward(self, x: torch.Tensor, platform: Optional[str] = None) -> Dict[str, torch.Tensor]:
        features = self.feature_net(x)
        
        quality = self.quality_head(features)
        engagement = self.engagement_head(features)
        
        outputs = {
            'quality': quality,
            'engagement': engagement
        }
        
        # Platform-specific prediction if requested
        if platform and platform in self.platform_heads:
            platform_score = torch.sigmoid(self.platform_heads[platform](features))
            outputs['platform_score'] = platform_score
        
        return outputs


class FaceQualityLearner(BaseModel):
    """Learns optimal face quality and framing patterns"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        
        # Optimal framing patterns
        self.framing_patterns = {
            'closeup_centered': OptimalFramingPattern(
                name='Closeup Centered',
                description='Face fills 30-50% of frame, centered',
                ideal_size_ratio=(0.3, 0.5),
                ideal_position=(0.3, 0.2, 0.7, 0.8),
                angle_tolerance={'yaw': 15, 'pitch': 10, 'roll': 5},
                success_rate=0.92,
                platforms=['tiktok', 'instagram'],
                content_types=['beauty', 'reaction', 'tutorial']
            ),
            'rule_of_thirds': OptimalFramingPattern(
                name='Rule of Thirds',
                description='Face at intersection points, medium size',
                ideal_size_ratio=(0.15, 0.3),
                ideal_position=(0.25, 0.25, 0.45, 0.45),  # Or (0.55, 0.25, 0.75, 0.45)
                angle_tolerance={'yaw': 30, 'pitch': 15, 'roll': 10},
                success_rate=0.88,
                platforms=['youtube', 'instagram'],
                content_types=['vlog', 'educational', 'lifestyle']
            ),
            'dynamic_movement': OptimalFramingPattern(
                name='Dynamic Movement',
                description='Face moves through frame, varying sizes',
                ideal_size_ratio=(0.1, 0.4),
                ideal_position=(0.0, 0.0, 1.0, 1.0),  # Full frame movement
                angle_tolerance={'yaw': 45, 'pitch': 30, 'roll': 20},
                success_rate=0.85,
                platforms=['tiktok', 'youtube'],
                content_types=['dance', 'sports', 'action']
            ),
            'professional_interview': OptimalFramingPattern(
                name='Professional Interview',
                description='Upper third, slight angle, consistent position',
                ideal_size_ratio=(0.2, 0.35),
                ideal_position=(0.3, 0.1, 0.7, 0.5),
                angle_tolerance={'yaw': 20, 'pitch': 5, 'roll': 3},
                success_rate=0.9,
                platforms=['youtube', 'twitter'],
                content_types=['interview', 'news', 'professional']
            )
        }
        
        # Platform-specific preferences
        self.platform_preferences = {
            'tiktok': {
                'preferred_size_ratio': 0.4,  # Larger faces
                'vertical_bias': 0.3,  # Upper portion of frame
                'movement_tolerance': 'high',
                'lighting_importance': 0.8
            },
            'youtube': {
                'preferred_size_ratio': 0.25,  # Medium faces
                'vertical_bias': 0.5,  # Center
                'movement_tolerance': 'medium',
                'lighting_importance': 0.9
            },
            'instagram': {
                'preferred_size_ratio': 0.35,  # Medium-large faces
                'vertical_bias': 0.4,  # Slightly upper
                'movement_tolerance': 'low',
                'lighting_importance': 0.95  # High quality expected
            }
        }
        
        # Neural network
        self.model = FaceQualityNetwork()
        self.optimizer = torch.optim.Adam(self.model.parameters(), lr=0.001)
        
        # Pattern database
        self.pattern_db = PatternDatabase()
        
        # Quality history for learning
        self.quality_history: List[FaceQualityMetrics] = []
        
        # Learned patterns by platform
        self.learned_patterns: Dict[str, List[OptimalFramingPattern]] = defaultdict(list)
        
        # Quality thresholds
        self.quality_thresholds = {
            'excellent': 0.9,
            'good': 0.7,
            'acceptable': 0.5,
            'poor': 0.3
        }
        
    def analyze_face_quality(
        self,
        face_data: Dict[str, Any],
        frame_data: Optional[np.ndarray] = None,
        platform: str = 'default',
        content_type: str = 'general'
    ) -> Dict[str, Any]:
        """Analyze face quality and framing"""
        
        try:
            # Extract quality metrics
            metrics = self._extract_quality_metrics(face_data, frame_data)
            
            # Evaluate against known patterns
            pattern_matches = self._match_framing_patterns(metrics, platform, content_type)
            
            # Calculate quality scores
            quality_scores = self._calculate_quality_scores(metrics, platform)
            
            # Get engagement prediction
            engagement_prediction = self._predict_engagement(metrics, platform)
            
            # Generate optimization suggestions
            suggestions = self._generate_quality_suggestions(
                metrics, quality_scores, pattern_matches, platform
            )
            
            # Identify issues
            issues = self._identify_quality_issues(metrics, quality_scores)
            
            return {
                'metrics': metrics,
                'quality_scores': quality_scores,
                'overall_quality': quality_scores['overall'],
                'pattern_matches': pattern_matches,
                'engagement_prediction': engagement_prediction,
                'suggestions': suggestions,
                'issues': issues,
                'platform_alignment': self._calculate_platform_alignment(metrics, platform),
                'optimal_adjustments': self._calculate_optimal_adjustments(metrics, platform)
            }
            
        except Exception as e:
            logger.error(f"Error analyzing face quality: {str(e)}")
            return {
                'error': str(e),
                'overall_quality': 0.0
            }
    
    def _extract_quality_metrics(
        self,
        face_data: Dict[str, Any],
        frame_data: Optional[np.ndarray]
    ) -> FaceQualityMetrics:
        """Extract comprehensive quality metrics from face data"""
        
        bbox = face_data.get('bbox', [0, 0, 100, 100])
        frame_height = face_data.get('frame_height', 1080)
        frame_width = face_data.get('frame_width', 1920)
        
        # Calculate size ratio
        face_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
        frame_area = frame_width * frame_height
        size_ratio = face_area / frame_area if frame_area > 0 else 0.0
        
        # Calculate normalized position
        center_x = (bbox[0] + bbox[2]) / 2
        center_y = (bbox[1] + bbox[3]) / 2
        position_x = center_x / frame_width if frame_width > 0 else 0.5
        position_y = center_y / frame_height if frame_height > 0 else 0.5
        
        # Face angles
        face_angle = face_data.get('pose', {'yaw': 0, 'pitch': 0, 'roll': 0})
        
        # Image quality metrics
        brightness = self._calculate_brightness(face_data, frame_data)
        contrast = self._calculate_contrast(face_data, frame_data)
        sharpness = self._calculate_sharpness(face_data, frame_data)
        
        # Expression clarity (based on landmark confidence if available)
        expression_clarity = face_data.get('landmark_confidence', 0.8)
        
        # Occlusion detection
        occlusion = self._detect_occlusion(face_data)
        
        # Lighting uniformity
        lighting_uniformity = self._calculate_lighting_uniformity(face_data, frame_data)
        
        return FaceQualityMetrics(
            bbox=tuple(bbox),
            size_ratio=size_ratio,
            position_x=position_x,
            position_y=position_y,
            brightness=brightness,
            contrast=contrast,
            sharpness=sharpness,
            face_angle=face_angle,
            expression_clarity=expression_clarity,
            occlusion=occlusion,
            lighting_uniformity=lighting_uniformity,
            timestamp=face_data.get('timestamp', 0.0)
        )
    
    def _calculate_brightness(
        self,
        face_data: Dict[str, Any],
        frame_data: Optional[np.ndarray]
    ) -> float:
        """Calculate face brightness"""
        
        # Use provided brightness if available
        if 'brightness' in face_data:
            return face_data['brightness']
        
        # Calculate from frame if available
        if frame_data is not None and 'bbox' in face_data:
            bbox = face_data['bbox']
            face_region = frame_data[bbox[1]:bbox[3], bbox[0]:bbox[2]]
            if face_region.size > 0:
                # Convert to grayscale if needed
                if len(face_region.shape) == 3:
                    gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
                else:
                    gray = face_region
                return np.mean(gray) / 255.0
        
        return 0.5  # Default middle brightness
    
    def _calculate_contrast(
        self,
        face_data: Dict[str, Any],
        frame_data: Optional[np.ndarray]
    ) -> float:
        """Calculate face contrast"""
        
        if frame_data is not None and 'bbox' in face_data:
            bbox = face_data['bbox']
            face_region = frame_data[bbox[1]:bbox[3], bbox[0]:bbox[2]]
            if face_region.size > 0:
                if len(face_region.shape) == 3:
                    gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
                else:
                    gray = face_region
                # Normalize contrast to 0-1
                return np.std(gray) / 128.0
        
        return 0.5
    
    def _calculate_sharpness(
        self,
        face_data: Dict[str, Any],
        frame_data: Optional[np.ndarray]
    ) -> float:
        """Calculate face sharpness (inverse of blur)"""
        
        if frame_data is not None and 'bbox' in face_data:
            bbox = face_data['bbox']
            face_region = frame_data[bbox[1]:bbox[3], bbox[0]:bbox[2]]
            if face_region.size > 0:
                if len(face_region.shape) == 3:
                    gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
                else:
                    gray = face_region
                # Laplacian variance method for blur detection
                laplacian = cv2.Laplacian(gray, cv2.CV_64F)
                variance = laplacian.var()
                # Normalize to 0-1 (higher is sharper)
                return min(1.0, variance / 1000.0)
        
        return 0.7
    
    def _detect_occlusion(self, face_data: Dict[str, Any]) -> float:
        """Detect face occlusion level"""
        
        # Simple occlusion detection based on landmark visibility
        if 'landmarks' in face_data:
            landmarks = face_data['landmarks']
            visible_landmarks = sum(1 for lm in landmarks if lm.get('visible', True))
            total_landmarks = len(landmarks)
            if total_landmarks > 0:
                return 1.0 - (visible_landmarks / total_landmarks)
        
        # Check confidence as proxy for occlusion
        confidence = face_data.get('confidence', 1.0)
        return max(0.0, 1.0 - confidence)
    
    def _calculate_lighting_uniformity(
        self,
        face_data: Dict[str, Any],
        frame_data: Optional[np.ndarray]
    ) -> float:
        """Calculate lighting uniformity across face"""
        
        if frame_data is not None and 'bbox' in face_data:
            bbox = face_data['bbox']
            face_region = frame_data[bbox[1]:bbox[3], bbox[0]:bbox[2]]
            if face_region.size > 0:
                if len(face_region.shape) == 3:
                    gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY)
                else:
                    gray = face_region
                
                # Divide face into quadrants
                h, w = gray.shape
                quadrants = [
                    gray[:h//2, :w//2],      # Top-left
                    gray[:h//2, w//2:],      # Top-right
                    gray[h//2:, :w//2],      # Bottom-left
                    gray[h//2:, w//2:]       # Bottom-right
                ]
                
                # Calculate brightness variance across quadrants
                quadrant_means = [np.mean(q) for q in quadrants if q.size > 0]
                if len(quadrant_means) > 1:
                    uniformity = 1.0 - (np.std(quadrant_means) / np.mean(quadrant_means))
                    return max(0.0, uniformity)
        
        return 0.8
    
    def _match_framing_patterns(
        self,
        metrics: FaceQualityMetrics,
        platform: str,
        content_type: str
    ) -> List[Dict[str, Any]]:
        """Match current framing to known patterns"""
        
        matches = []
        
        for pattern_name, pattern in self.framing_patterns.items():
            # Check platform and content type compatibility
            if (platform in pattern.platforms or 'default' in pattern.platforms) and \
               (content_type in pattern.content_types or 'general' in pattern.content_types):
                
                # Calculate match score
                match_score = self._calculate_pattern_match(metrics, pattern)
                
                if match_score > 0.6:  # Threshold for considering a match
                    matches.append({
                        'pattern': pattern_name,
                        'description': pattern.description,
                        'match_score': match_score,
                        'success_rate': pattern.success_rate
                    })
        
        # Sort by match score
        matches.sort(key=lambda x: x['match_score'], reverse=True)
        
        return matches
    
    def _calculate_pattern_match(
        self,
        metrics: FaceQualityMetrics,
        pattern: OptimalFramingPattern
    ) -> float:
        """Calculate how well metrics match a pattern"""
        
        scores = []
        
        # Size ratio match
        if pattern.ideal_size_ratio[0] <= metrics.size_ratio <= pattern.ideal_size_ratio[1]:
            size_score = 1.0
        else:
            # Calculate distance from ideal range
            if metrics.size_ratio < pattern.ideal_size_ratio[0]:
                distance = pattern.ideal_size_ratio[0] - metrics.size_ratio
            else:
                distance = metrics.size_ratio - pattern.ideal_size_ratio[1]
            size_score = max(0, 1.0 - distance * 2)
        scores.append(size_score)
        
        # Position match
        x_min, y_min, x_max, y_max = pattern.ideal_position
        if x_min <= metrics.position_x <= x_max and y_min <= metrics.position_y <= y_max:
            position_score = 1.0
        else:
            # Calculate distance from ideal region
            x_distance = max(0, x_min - metrics.position_x, metrics.position_x - x_max)
            y_distance = max(0, y_min - metrics.position_y, metrics.position_y - y_max)
            position_score = max(0, 1.0 - (x_distance + y_distance))
        scores.append(position_score)
        
        # Angle tolerance match
        angle_score = 1.0
        for angle_type, tolerance in pattern.angle_tolerance.items():
            actual_angle = abs(metrics.face_angle.get(angle_type, 0))
            if actual_angle > tolerance:
                angle_score *= max(0, 1.0 - (actual_angle - tolerance) / tolerance)
        scores.append(angle_score)
        
        # Return weighted average
        return np.mean(scores)
    
    def _calculate_quality_scores(
        self,
        metrics: FaceQualityMetrics,
        platform: str
    ) -> Dict[str, float]:
        """Calculate various quality scores"""
        
        scores = {}
        
        # Technical quality
        scores['brightness'] = self._score_brightness(metrics.brightness)
        scores['contrast'] = self._score_contrast(metrics.contrast)
        scores['sharpness'] = metrics.sharpness
        scores['lighting'] = metrics.lighting_uniformity
        
        # Framing quality
        scores['size'] = self._score_size(metrics.size_ratio, platform)
        scores['position'] = self._score_position(metrics.position_x, metrics.position_y)
        scores['angle'] = self._score_angles(metrics.face_angle)
        
        # Expression quality
        scores['expression_clarity'] = metrics.expression_clarity
        scores['occlusion'] = 1.0 - metrics.occlusion
        
        # Overall quality
        weights = {
            'brightness': 0.15,
            'contrast': 0.1,
            'sharpness': 0.15,
            'lighting': 0.1,
            'size': 0.15,
            'position': 0.1,
            'angle': 0.1,
            'expression_clarity': 0.1,
            'occlusion': 0.05
        }
        
        scores['overall'] = sum(scores[k] * weights[k] for k in weights)
        
        # Platform-specific adjustments
        if platform in self.platform_preferences:
            prefs = self.platform_preferences[platform]
            if prefs['lighting_importance'] > 0.9:
                scores['overall'] = scores['overall'] * 0.8 + scores['lighting'] * 0.2
        
        return scores
    
    def _score_brightness(self, brightness: float) -> float:
        """Score brightness (optimal around 0.5-0.7)"""
        
        if 0.5 <= brightness <= 0.7:
            return 1.0
        elif brightness < 0.5:
            return brightness * 2  # Linear from 0 to 1
        else:
            return max(0, 1.0 - (brightness - 0.7) * 3)  # Penalize overexposure
    
    def _score_contrast(self, contrast: float) -> float:
        """Score contrast (optimal around 0.3-0.7)"""
        
        if 0.3 <= contrast <= 0.7:
            return 1.0
        elif contrast < 0.3:
            return contrast / 0.3
        else:
            return max(0, 1.0 - (contrast - 0.7) * 2)
    
    def _score_size(self, size_ratio: float, platform: str) -> float:
        """Score face size based on platform preferences"""
        
        if platform in self.platform_preferences:
            ideal_size = self.platform_preferences[platform]['preferred_size_ratio']
            deviation = abs(size_ratio - ideal_size) / ideal_size
            return max(0, 1.0 - deviation)
        
        # Default scoring
        if 0.15 <= size_ratio <= 0.5:
            return 1.0
        elif size_ratio < 0.15:
            return size_ratio / 0.15
        else:
            return max(0, 1.0 - (size_ratio - 0.5) * 2)
    
    def _score_position(self, x: float, y: float) -> float:
        """Score face position (favor center and rule of thirds)"""
        
        # Center score
        center_distance = np.sqrt((x - 0.5)**2 + (y - 0.5)**2)
        center_score = max(0, 1.0 - center_distance * 2)
        
        # Rule of thirds score
        thirds_x = min(abs(x - 1/3), abs(x - 2/3))
        thirds_y = min(abs(y - 1/3), abs(y - 2/3))
        thirds_score = max(0, 1.0 - (thirds_x + thirds_y) * 3)
        
        # Return best score
        return max(center_score, thirds_score)
    
    def _score_angles(self, angles: Dict[str, float]) -> float:
        """Score face angles (prefer frontal)"""
        
        yaw = abs(angles.get('yaw', 0))
        pitch = abs(angles.get('pitch', 0))
        roll = abs(angles.get('roll', 0))
        
        # Penalize based on angle deviation
        yaw_score = max(0, 1.0 - yaw / 45)  # 45 degrees max
        pitch_score = max(0, 1.0 - pitch / 30)  # 30 degrees max
        roll_score = max(0, 1.0 - roll / 15)  # 15 degrees max
        
        return (yaw_score + pitch_score + roll_score) / 3
    
    def _predict_engagement(
        self,
        metrics: FaceQualityMetrics,
        platform: str
    ) -> Dict[str, float]:
        """Predict engagement based on face quality"""
        
        # Create feature vector
        features = self._create_feature_vector(metrics, platform)
        features_tensor = torch.FloatTensor(features).unsqueeze(0)
        
        # Get model predictions
        self.model.eval()
        with torch.no_grad():
            outputs = self.model(features_tensor, platform)
            
        prediction = {
            'quality_score': outputs['quality'].item(),
            'engagement_prediction': outputs['engagement'].item(),
            'confidence': min(outputs['quality'].item(), outputs['engagement'].item())
        }
        
        # Add platform-specific score if available
        if 'platform_score' in outputs:
            prediction['platform_score'] = outputs['platform_score'].item()
        
        return prediction
    
    def _create_feature_vector(
        self,
        metrics: FaceQualityMetrics,
        platform: str
    ) -> np.ndarray:
        """Create feature vector for neural network"""
        
        features = [
            metrics.size_ratio,
            metrics.position_x,
            metrics.position_y,
            metrics.brightness,
            metrics.contrast,
            metrics.sharpness,
            metrics.face_angle.get('yaw', 0) / 90,  # Normalize
            metrics.face_angle.get('pitch', 0) / 90,
            metrics.face_angle.get('roll', 0) / 90,
            metrics.expression_clarity,
            metrics.occlusion,
            metrics.lighting_uniformity
        ]
        
        # Add platform encoding
        platforms = ['tiktok', 'youtube', 'instagram', 'twitter', 'default']
        platform_features = [1.0 if p == platform else 0.0 for p in platforms]
        features.extend(platform_features)
        
        # Pad to fixed size
        feature_vector = np.zeros(64)
        feature_vector[:len(features)] = features
        
        return feature_vector
    
    def _generate_quality_suggestions(
        self,
        metrics: FaceQualityMetrics,
        quality_scores: Dict[str, float],
        pattern_matches: List[Dict[str, Any]],
        platform: str
    ) -> List[str]:
        """Generate suggestions for improving face quality"""
        
        suggestions = []
        
        # Technical quality suggestions
        if quality_scores['brightness'] < 0.6:
            if metrics.brightness < 0.5:
                suggestions.append("Increase lighting - face is too dark")
            else:
                suggestions.append("Reduce exposure - face is overexposed")
        
        if quality_scores['sharpness'] < 0.6:
            suggestions.append("Improve focus or reduce motion blur for clearer facial expressions")
        
        if quality_scores['lighting'] < 0.7:
            suggestions.append("Use more uniform lighting to avoid harsh shadows on face")
        
        # Framing suggestions
        if quality_scores['size'] < 0.7:
            if platform in self.platform_preferences:
                ideal_size = self.platform_preferences[platform]['preferred_size_ratio']
                if metrics.size_ratio < ideal_size * 0.8:
                    suggestions.append(f"Move closer - {platform} performs better with larger faces")
                else:
                    suggestions.append(f"Move back slightly - face is too close for {platform}")
        
        if quality_scores['position'] < 0.7:
            suggestions.append("Center face in frame or use rule of thirds for better composition")
        
        if quality_scores['angle'] < 0.7:
            suggestions.append("Face camera more directly for clearer emotion detection")
        
        # Pattern-based suggestions
        if pattern_matches:
            best_match = pattern_matches[0]
            if best_match['match_score'] < 0.9:
                suggestions.append(f"Adjust framing to better match '{best_match['pattern']}' pattern")
        else:
            suggestions.append("Consider using proven framing patterns like 'Closeup Centered' or 'Rule of Thirds'")
        
        return suggestions[:5]  # Top 5 suggestions
    
    def _identify_quality_issues(
        self,
        metrics: FaceQualityMetrics,
        quality_scores: Dict[str, float]
    ) -> List[Dict[str, Any]]:
        """Identify specific quality issues"""
        
        issues = []
        
        # Check each quality aspect
        for aspect, score in quality_scores.items():
            if aspect == 'overall':
                continue
                
            if score < 0.3:
                severity = 'critical'
            elif score < 0.5:
                severity = 'major'
            elif score < 0.7:
                severity = 'minor'
            else:
                continue
            
            issues.append({
                'aspect': aspect,
                'score': score,
                'severity': severity,
                'impact': self._get_issue_impact(aspect)
            })
        
        # Sort by severity and impact
        severity_order = {'critical': 0, 'major': 1, 'minor': 2}
        issues.sort(key=lambda x: (severity_order[x['severity']], -x['impact']))
        
        return issues
    
    def _get_issue_impact(self, aspect: str) -> float:
        """Get the impact factor of a quality issue"""
        
        impact_factors = {
            'sharpness': 0.9,      # Critical for emotion detection
            'occlusion': 0.85,     # Blocks emotion reading
            'brightness': 0.8,     # Affects visibility
            'expression_clarity': 0.75,
            'size': 0.7,
            'angle': 0.65,
            'lighting': 0.6,
            'position': 0.5,
            'contrast': 0.4
        }
        
        return impact_factors.get(aspect, 0.5)
    
    def _calculate_platform_alignment(
        self,
        metrics: FaceQualityMetrics,
        platform: str
    ) -> float:
        """Calculate how well the face quality aligns with platform preferences"""
        
        if platform not in self.platform_preferences:
            return 0.5
        
        prefs = self.platform_preferences[platform]
        alignment_scores = []
        
        # Size alignment
        ideal_size = prefs['preferred_size_ratio']
        size_deviation = abs(metrics.size_ratio - ideal_size) / ideal_size
        alignment_scores.append(max(0, 1.0 - size_deviation))
        
        # Position alignment (vertical bias)
        vertical_bias = prefs['vertical_bias']
        position_deviation = abs(metrics.position_y - vertical_bias)
        alignment_scores.append(max(0, 1.0 - position_deviation * 2))
        
        # Movement tolerance (based on sharpness as proxy)
        if prefs['movement_tolerance'] == 'high':
            # More forgiving of blur
            movement_score = min(1.0, metrics.sharpness + 0.3)
        elif prefs['movement_tolerance'] == 'low':
            # Requires sharp images
            movement_score = metrics.sharpness
        else:
            movement_score = min(1.0, metrics.sharpness + 0.1)
        alignment_scores.append(movement_score)
        
        # Lighting importance
        lighting_weight = prefs['lighting_importance']
        lighting_score = metrics.lighting_uniformity * lighting_weight + (1 - lighting_weight) * 0.5
        alignment_scores.append(lighting_score)
        
        return np.mean(alignment_scores)
    
    def _calculate_optimal_adjustments(
        self,
        metrics: FaceQualityMetrics,
        platform: str
    ) -> Dict[str, Any]:
        """Calculate optimal adjustments for current framing"""
        
        adjustments = {}
        
        if platform in self.platform_preferences:
            prefs = self.platform_preferences[platform]
            
            # Size adjustment
            ideal_size = prefs['preferred_size_ratio']
            size_diff = ideal_size - metrics.size_ratio
            if abs(size_diff) > 0.05:
                if size_diff > 0:
                    adjustments['zoom'] = f"Zoom in by {size_diff/metrics.size_ratio*100:.0f}%"
                else:
                    adjustments['zoom'] = f"Zoom out by {-size_diff/metrics.size_ratio*100:.0f}%"
            
            # Position adjustment
            ideal_y = prefs['vertical_bias']
            y_diff = ideal_y - metrics.position_y
            if abs(y_diff) > 0.1:
                if y_diff > 0:
                    adjustments['vertical'] = f"Move camera up by {y_diff*100:.0f}%"
                else:
                    adjustments['vertical'] = f"Move camera down by {-y_diff*100:.0f}%"
            
            # Center horizontally if off-center
            x_diff = 0.5 - metrics.position_x
            if abs(x_diff) > 0.15:
                if x_diff > 0:
                    adjustments['horizontal'] = f"Move right by {x_diff*100:.0f}%"
                else:
                    adjustments['horizontal'] = f"Move left by {-x_diff*100:.0f}%"
        
        # Angle adjustments
        if abs(metrics.face_angle.get('yaw', 0)) > 20:
            adjustments['rotation'] = "Face camera more directly"
        
        # Lighting adjustments
        if metrics.brightness < 0.4:
            adjustments['lighting'] = "Add more light to face"
        elif metrics.brightness > 0.8:
            adjustments['lighting'] = "Reduce lighting or exposure"
        
        return adjustments
    
    def learn_from_performance(
        self,
        quality_metrics: FaceQualityMetrics,
        actual_engagement: float,
        platform: str,
        content_type: str
    ):
        """Learn from actual performance data"""
        
        # Store metrics with engagement
        quality_metrics.engagement_score = actual_engagement
        self.quality_history.append(quality_metrics)
        
        # Update neural network
        features = self._create_feature_vector(quality_metrics, platform)
        features_tensor = torch.FloatTensor(features).unsqueeze(0)
        target_tensor = torch.FloatTensor([actual_engagement]).unsqueeze(0)
        
        self.model.train()
        self.optimizer.zero_grad()
        
        outputs = self.model(features_tensor, platform)
        loss = F.mse_loss(outputs['engagement'], target_tensor)
        
        loss.backward()
        self.optimizer.step()
        
        # Learn new patterns if high engagement
        if actual_engagement > 0.8:
            self._learn_new_pattern(quality_metrics, platform, content_type)
    
    def _learn_new_pattern(
        self,
        metrics: FaceQualityMetrics,
        platform: str,
        content_type: str
    ):
        """Learn new successful framing pattern"""
        
        # Check if similar pattern exists
        for pattern in self.learned_patterns[platform]:
            if self._is_similar_pattern(metrics, pattern):
                # Update existing pattern
                pattern.success_rate = pattern.success_rate * 0.9 + metrics.engagement_score * 0.1
                return
        
        # Create new pattern
        new_pattern = OptimalFramingPattern(
            name=f"Learned_{platform}_{len(self.learned_patterns[platform])}",
            description=f"Discovered pattern for {content_type} on {platform}",
            ideal_size_ratio=(metrics.size_ratio * 0.8, metrics.size_ratio * 1.2),
            ideal_position=(
                max(0, metrics.position_x - 0.1),
                max(0, metrics.position_y - 0.1),
                min(1, metrics.position_x + 0.1),
                min(1, metrics.position_y + 0.1)
            ),
            angle_tolerance={
                'yaw': abs(metrics.face_angle.get('yaw', 0)) + 10,
                'pitch': abs(metrics.face_angle.get('pitch', 0)) + 5,
                'roll': abs(metrics.face_angle.get('roll', 0)) + 5
            },
            success_rate=metrics.engagement_score,
            platforms=[platform],
            content_types=[content_type]
        )
        
        self.learned_patterns[platform].append(new_pattern)
        
        # Store in pattern database
        self.pattern_db.add_pattern(
            'face_framing',
            {
                'pattern': new_pattern,
                'metrics': metrics,
                'platform': platform
            }
        )
    
    def _is_similar_pattern(
        self,
        metrics: FaceQualityMetrics,
        pattern: OptimalFramingPattern
    ) -> bool:
        """Check if metrics match an existing pattern"""
        
        # Check size ratio
        if not (pattern.ideal_size_ratio[0] <= metrics.size_ratio <= pattern.ideal_size_ratio[1]):
            return False
        
        # Check position
        x_min, y_min, x_max, y_max = pattern.ideal_position
        if not (x_min <= metrics.position_x <= x_max and y_min <= metrics.position_y <= y_max):
            return False
        
        # Check angles
        for angle_type, tolerance in pattern.angle_tolerance.items():
            if abs(metrics.face_angle.get(angle_type, 0)) > tolerance:
                return False
        
        return True