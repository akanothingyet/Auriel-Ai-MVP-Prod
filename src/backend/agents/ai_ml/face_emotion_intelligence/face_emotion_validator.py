"""
Face & Emotion Data Validator

Provides comprehensive validation for face detection data, emotion analysis results,
and related inputs to prevent malformed data and potential security issues.
"""

import re
import logging
from typing import Dict, List, Any, Tuple, Optional
import numpy as np

logger = logging.getLogger(__name__)


class FaceEmotionValidator:
    """Validator for face and emotion analysis data"""
    
    # Valid emotion types
    VALID_EMOTIONS = {
        'joy', 'sadness', 'anger', 'fear', 'surprise', 'disgust',
        'contempt', 'neutral', 'trust', 'anticipation', 'excitement',
        'hope', 'curiosity', 'satisfaction', 'inspiration', 'aesthetic_pleasure'
    }
    
    # Bounding box constraints
    MIN_FACE_SIZE = 20  # pixels
    MAX_FACE_SIZE = 5000  # pixels
    
    # Score constraints
    MIN_CONFIDENCE = 0.0
    MAX_CONFIDENCE = 1.0
    
    # Face detection limits
    MAX_FACES_PER_FRAME = 50
    MAX_FACE_COORDINATES = 10000  # prevent coordinate overflow
    
    def validate_face_data(self, face_data: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate face detection data"""
        try:
            # Check required fields
            required_fields = ['bbox']
            for field in required_fields:
                if field not in face_data:
                    return False, f"Missing required field: {field}"
            
            # Validate bounding box
            is_valid, msg = self._validate_bbox(face_data['bbox'])
            if not is_valid:
                return False, f"Invalid bounding box: {msg}"
            
            # Validate confidence if present
            if 'confidence' in face_data:
                confidence = face_data['confidence']
                if not isinstance(confidence, (int, float)):
                    return False, "Confidence must be a number"
                if not self.MIN_CONFIDENCE <= confidence <= self.MAX_CONFIDENCE:
                    return False, f"Confidence {confidence} out of range [0, 1]"
            
            # Validate pose if present
            if 'pose' in face_data:
                is_valid, msg = self._validate_pose(face_data['pose'])
                if not is_valid:
                    return False, f"Invalid pose: {msg}"
            
            # Validate frame dimensions if present
            if 'frame_width' in face_data and 'frame_height' in face_data:
                if not self._validate_dimensions(face_data['frame_width'], face_data['frame_height']):
                    return False, "Invalid frame dimensions"
            
            # Check for suspicious patterns
            if self._has_suspicious_face_pattern(face_data):
                return False, "Suspicious face data pattern detected"
            
            return True, "Valid"
            
        except Exception as e:
            logger.error(f"Face data validation error: {str(e)}")
            return False, f"Validation error: {str(e)}"
    
    def validate_emotion_data(self, emotion_data: Dict[str, float]) -> Tuple[bool, str]:
        """Validate emotion detection data"""
        try:
            if not isinstance(emotion_data, dict):
                return False, "Emotion data must be a dictionary"
            
            if len(emotion_data) == 0:
                return False, "Emotion data cannot be empty"
            
            if len(emotion_data) > len(self.VALID_EMOTIONS):
                return False, "Too many emotion types"
            
            total_score = 0.0
            
            for emotion, score in emotion_data.items():
                # Validate emotion type
                if emotion not in self.VALID_EMOTIONS:
                    return False, f"Invalid emotion type: {emotion}"
                
                # Validate score
                if not isinstance(score, (int, float)):
                    return False, f"Emotion score must be a number, got {type(score)}"
                
                if not 0 <= score <= 1:
                    return False, f"Emotion score {score} out of range [0, 1]"
                
                total_score += score
            
            # Check if scores are reasonable (don't have to sum to 1, but shouldn't be too high)
            if total_score > len(emotion_data):
                return False, f"Total emotion score {total_score} is suspiciously high"
            
            # Check for impossible emotion combinations
            if self._has_impossible_emotions(emotion_data):
                return False, "Impossible emotion combination detected"
            
            return True, "Valid"
            
        except Exception as e:
            logger.error(f"Emotion data validation error: {str(e)}")
            return False, f"Validation error: {str(e)}"
    
    def validate_emotion_sequence(self, emotion_sequence: List[Dict[str, Any]]) -> Tuple[bool, str]:
        """Validate a sequence of emotion data over time"""
        try:
            if not isinstance(emotion_sequence, list):
                return False, "Emotion sequence must be a list"
            
            if len(emotion_sequence) == 0:
                return False, "Emotion sequence cannot be empty"
            
            if len(emotion_sequence) > 10000:  # Prevent DoS
                return False, "Emotion sequence too long"
            
            previous_timestamp = -1
            
            for i, frame_data in enumerate(emotion_sequence):
                # Check structure
                if not isinstance(frame_data, dict):
                    return False, f"Frame {i} must be a dictionary"
                
                # Validate timestamp
                if 'timestamp' in frame_data:
                    timestamp = frame_data['timestamp']
                    if not isinstance(timestamp, (int, float)):
                        return False, f"Frame {i} timestamp must be a number"
                    
                    if timestamp < 0:
                        return False, f"Frame {i} has negative timestamp"
                    
                    if timestamp <= previous_timestamp:
                        return False, f"Frame {i} timestamp not increasing"
                    
                    previous_timestamp = timestamp
                
                # Validate emotions
                if 'emotions' in frame_data:
                    is_valid, msg = self.validate_emotion_data(frame_data['emotions'])
                    if not is_valid:
                        return False, f"Frame {i} emotions invalid: {msg}"
            
            return True, "Valid"
            
        except Exception as e:
            logger.error(f"Emotion sequence validation error: {str(e)}")
            return False, f"Validation error: {str(e)}"
    
    def validate_face_quality_metrics(self, metrics: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate face quality metrics"""
        try:
            # Check metric ranges
            numeric_metrics = [
                'brightness', 'contrast', 'sharpness', 'size_ratio',
                'position_x', 'position_y', 'expression_clarity',
                'occlusion', 'lighting_uniformity'
            ]
            
            for metric in numeric_metrics:
                if metric in metrics:
                    value = metrics[metric]
                    if not isinstance(value, (int, float)):
                        return False, f"{metric} must be a number"
                    if not 0 <= value <= 1:
                        return False, f"{metric} value {value} out of range [0, 1]"
            
            # Validate face angle if present
            if 'face_angle' in metrics:
                is_valid, msg = self._validate_pose(metrics['face_angle'])
                if not is_valid:
                    return False, f"Invalid face angle: {msg}"
            
            return True, "Valid"
            
        except Exception as e:
            logger.error(f"Face quality metrics validation error: {str(e)}")
            return False, f"Validation error: {str(e)}"
    
    def validate_analysis_result(self, result: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate complete analysis result"""
        try:
            # Check required fields
            required_fields = [
                'emotion_engagement_score', 'face_quality_score', 
                'viral_potential'
            ]
            
            for field in required_fields:
                if field not in result:
                    return False, f"Missing required field: {field}"
                
                value = result[field]
                if not isinstance(value, (int, float)):
                    return False, f"{field} must be a number"
                if not 0 <= value <= 1:
                    return False, f"{field} value {value} out of range [0, 1]"
            
            # Validate emotion peaks if present
            if 'emotion_peaks' in result:
                if not isinstance(result['emotion_peaks'], list):
                    return False, "emotion_peaks must be a list"
                
                for i, peak in enumerate(result['emotion_peaks']):
                    is_valid, msg = self._validate_emotion_peak(peak)
                    if not is_valid:
                        return False, f"Peak {i} invalid: {msg}"
            
            # Validate lists
            list_fields = ['optimization_suggestions', 'key_insights', 'platform_specific_advice']
            for field in list_fields:
                if field in result:
                    if not isinstance(result[field], list):
                        return False, f"{field} must be a list"
                    
                    # Check for injection attempts in text
                    for item in result[field]:
                        if not self._validate_text_content(str(item)):
                            return False, f"Suspicious content in {field}"
            
            return True, "Valid"
            
        except Exception as e:
            logger.error(f"Analysis result validation error: {str(e)}")
            return False, f"Validation error: {str(e)}"
    
    def _validate_bbox(self, bbox: Any) -> Tuple[bool, str]:
        """Validate bounding box coordinates"""
        if not isinstance(bbox, (list, tuple)):
            return False, "Bounding box must be a list or tuple"
        
        if len(bbox) != 4:
            return False, "Bounding box must have 4 coordinates"
        
        # Check coordinate types and ranges
        for coord in bbox:
            if not isinstance(coord, (int, float)):
                return False, "Coordinates must be numbers"
            if coord < 0 or coord > self.MAX_FACE_COORDINATES:
                return False, f"Coordinate {coord} out of valid range"
        
        x1, y1, x2, y2 = bbox
        
        # Check box validity
        if x2 <= x1 or y2 <= y1:
            return False, "Invalid box dimensions"
        
        width = x2 - x1
        height = y2 - y1
        
        if width < self.MIN_FACE_SIZE or height < self.MIN_FACE_SIZE:
            return False, f"Face too small: {width}x{height}"
        
        if width > self.MAX_FACE_SIZE or height > self.MAX_FACE_SIZE:
            return False, f"Face too large: {width}x{height}"
        
        # Check aspect ratio
        aspect_ratio = width / height
        if aspect_ratio < 0.3 or aspect_ratio > 3.0:
            return False, f"Suspicious aspect ratio: {aspect_ratio:.2f}"
        
        return True, "Valid"
    
    def _validate_pose(self, pose: Dict[str, float]) -> Tuple[bool, str]:
        """Validate face pose angles"""
        valid_angles = ['yaw', 'pitch', 'roll']
        
        for angle in valid_angles:
            if angle in pose:
                value = pose[angle]
                if not isinstance(value, (int, float)):
                    return False, f"{angle} must be a number"
                if not -180 <= value <= 180:
                    return False, f"{angle} value {value} out of range [-180, 180]"
        
        return True, "Valid"
    
    def _validate_dimensions(self, width: Any, height: Any) -> bool:
        """Validate frame dimensions"""
        if not isinstance(width, (int, float)) or not isinstance(height, (int, float)):
            return False
        
        # Common video dimensions
        if width < 100 or width > 8192 or height < 100 or height > 8192:
            return False
        
        return True
    
    def _has_suspicious_face_pattern(self, face_data: Dict[str, Any]) -> bool:
        """Check for suspicious patterns in face data"""
        # Check for perfectly aligned coordinates (might indicate synthetic data)
        if 'bbox' in face_data:
            bbox = face_data['bbox']
            if all(coord % 100 == 0 for coord in bbox):
                return True
        
        # Check for unrealistic precision
        if 'confidence' in face_data:
            conf_str = str(face_data['confidence'])
            if '.' in conf_str and len(conf_str.split('.')[1]) > 10:
                return True
        
        return False
    
    def _has_impossible_emotions(self, emotion_data: Dict[str, float]) -> bool:
        """Check for impossible emotion combinations"""
        # High contradictory emotions
        contradictory_pairs = [
            ('joy', 'sadness'),
            ('anger', 'joy'),
            ('fear', 'excitement')
        ]
        
        for emotion1, emotion2 in contradictory_pairs:
            if emotion1 in emotion_data and emotion2 in emotion_data:
                if emotion_data[emotion1] > 0.8 and emotion_data[emotion2] > 0.8:
                    return True
        
        # All emotions at maximum
        if all(score > 0.9 for score in emotion_data.values()):
            return True
        
        return False
    
    def _validate_emotion_peak(self, peak: Dict[str, Any]) -> Tuple[bool, str]:
        """Validate emotion peak data"""
        if not isinstance(peak, dict):
            return False, "Peak must be a dictionary"
        
        # Validate intensity
        if 'intensity' in peak:
            intensity = peak['intensity']
            if not isinstance(intensity, (int, float)):
                return False, "Intensity must be a number"
            if not 0 <= intensity <= 1:
                return False, f"Intensity {intensity} out of range"
        
        # Validate timestamp
        if 'timestamp' in peak:
            if not isinstance(peak['timestamp'], (int, float)):
                return False, "Timestamp must be a number"
            if peak['timestamp'] < 0:
                return False, "Negative timestamp"
        
        return True, "Valid"
    
    def _validate_text_content(self, text: str) -> bool:
        """Validate text content for injection attempts"""
        if len(text) > 1000:  # Prevent large text
            return False
        
        # Check for script injection patterns
        dangerous_patterns = [
            r'<script', r'javascript:', r'onclick=', r'onload=',
            r'onerror=', r'<iframe', r'<object', r'<embed'
        ]
        
        text_lower = text.lower()
        for pattern in dangerous_patterns:
            if re.search(pattern, text_lower):
                return False
        
        return True
    
    def sanitize_face_data(self, face_data: Dict[str, Any]) -> Dict[str, Any]:
        """Sanitize face data to ensure safety"""
        sanitized = {}
        
        # Sanitize bbox
        if 'bbox' in face_data and isinstance(face_data['bbox'], (list, tuple)):
            sanitized['bbox'] = [
                max(0, min(self.MAX_FACE_COORDINATES, float(coord)))
                for coord in face_data['bbox'][:4]
            ]
        
        # Sanitize confidence
        if 'confidence' in face_data:
            try:
                conf = float(face_data['confidence'])
                sanitized['confidence'] = max(0, min(1, conf))
            except:
                sanitized['confidence'] = 0.5
        
        # Sanitize other fields
        safe_fields = ['frame_width', 'frame_height', 'timestamp']
        for field in safe_fields:
            if field in face_data:
                try:
                    sanitized[field] = float(face_data[field])
                except:
                    pass
        
        return sanitized
    
    def sanitize_emotion_data(self, emotion_data: Dict[str, float]) -> Dict[str, float]:
        """Sanitize emotion data to ensure safety"""
        sanitized = {}
        
        for emotion, score in emotion_data.items():
            # Only include valid emotions
            if emotion in self.VALID_EMOTIONS:
                try:
                    # Clamp score to valid range
                    score_val = float(score)
                    sanitized[emotion] = max(0, min(1, score_val))
                except:
                    pass
        
        return sanitized