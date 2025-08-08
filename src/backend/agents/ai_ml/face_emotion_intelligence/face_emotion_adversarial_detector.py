"""
Face & Emotion Adversarial Attack Detector

Specialized adversarial detection for face recognition and emotion analysis systems.
Detects attacks specific to facial manipulation and emotion spoofing.
"""

import numpy as np
import torch
from typing import Dict, List, Any, Optional, Tuple, Union
import logging
import cv2
from scipy import signal, stats

from ..security.adversarial_detector import AdversarialDetector
from .face_emotion_validator import FaceEmotionValidator

logger = logging.getLogger(__name__)


class FaceEmotionAdversarialDetector(AdversarialDetector):
    """Specialized adversarial detector for face and emotion systems"""
    
    def __init__(self, 
                 sensitivity: float = 0.85,
                 face_specific_checks: bool = True,
                 emotion_specific_checks: bool = True):
        """
        Initialize face/emotion adversarial detector.
        
        Args:
            sensitivity: Detection sensitivity (0-1)
            face_specific_checks: Enable face-specific attack detection
            emotion_specific_checks: Enable emotion-specific attack detection
        """
        super().__init__(sensitivity=sensitivity)
        
        self.face_specific_checks = face_specific_checks
        self.emotion_specific_checks = emotion_specific_checks
        self.validator = FaceEmotionValidator()
        
        # Face-specific attack patterns
        self.face_attack_patterns = {
            'face_swap': self._detect_face_swap,
            'deepfake': self._detect_deepfake_artifacts,
            'facial_landmark_manipulation': self._detect_landmark_manipulation,
            'skin_texture_attack': self._detect_skin_texture_anomaly,
            'lighting_manipulation': self._detect_lighting_manipulation
        }
        
        # Emotion-specific attack patterns
        self.emotion_attack_patterns = {
            'emotion_injection': self._detect_emotion_injection,
            'micro_expression_manipulation': self._detect_micro_expression_attack,
            'temporal_emotion_spoofing': self._detect_temporal_emotion_spoofing,
            'emotion_amplification': self._detect_emotion_amplification
        }
        
        # Known deepfake indicators
        self.deepfake_indicators = {
            'blink_rate': {'min': 0.1, 'max': 0.4},  # Normal blink rate
            'aspect_ratio_variance': 0.15,  # Normal face aspect ratio variance
            'color_consistency': 0.9,  # Minimum color consistency score
            'temporal_coherence': 0.85  # Minimum temporal coherence
        }
    
    def detect_face_adversarial(
        self,
        face_image: np.ndarray,
        face_landmarks: Optional[Dict[str, Any]] = None,
        previous_frame: Optional[np.ndarray] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Detect adversarial attacks on face images.
        
        Args:
            face_image: Face image array (H, W, C)
            face_landmarks: Optional facial landmarks
            previous_frame: Previous frame for temporal analysis
            
        Returns:
            Tuple of (is_adversarial, detection_report)
        """
        report = {
            'is_adversarial': False,
            'confidence': 0.0,
            'detected_attacks': [],
            'face_quality_score': 1.0,
            'recommendations': []
        }
        
        if not self.face_specific_checks:
            return False, report
        
        try:
            # Basic image validation
            if not self._validate_face_image(face_image):
                report['is_adversarial'] = True
                report['detected_attacks'].append('invalid_face_image')
                return True, report
            
            # Run face-specific detections
            for attack_type, detector_func in self.face_attack_patterns.items():
                is_detected, confidence = detector_func(
                    face_image, face_landmarks, previous_frame
                )
                
                if is_detected and confidence > (1 - self.sensitivity):
                    report['detected_attacks'].append(attack_type)
                    report['confidence'] = max(report['confidence'], confidence)
            
            # Update adversarial status
            if report['detected_attacks']:
                report['is_adversarial'] = True
                report['recommendations'] = self._generate_face_recommendations(
                    report['detected_attacks']
                )
            
            # Calculate face quality score
            report['face_quality_score'] = self._calculate_face_quality_score(
                face_image, report['detected_attacks']
            )
            
            return report['is_adversarial'], report
            
        except Exception as e:
            logger.error(f"Face adversarial detection error: {e}")
            report['is_adversarial'] = True
            report['detected_attacks'].append('detection_error')
            return True, report
    
    def detect_emotion_adversarial(
        self,
        emotion_sequence: List[Dict[str, float]],
        face_regions: Optional[List[np.ndarray]] = None,
        video_metadata: Optional[Dict[str, Any]] = None
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Detect adversarial attacks on emotion data.
        
        Args:
            emotion_sequence: Sequence of emotion predictions
            face_regions: Optional face regions for each emotion
            video_metadata: Optional video metadata
            
        Returns:
            Tuple of (is_adversarial, detection_report)
        """
        report = {
            'is_adversarial': False,
            'confidence': 0.0,
            'detected_attacks': [],
            'emotion_consistency_score': 1.0,
            'recommendations': []
        }
        
        if not self.emotion_specific_checks:
            return False, report
        
        try:
            # Validate emotion sequence
            is_valid, msg = self.validator.validate_emotion_sequence(emotion_sequence)
            if not is_valid:
                report['is_adversarial'] = True
                report['detected_attacks'].append('invalid_emotion_sequence')
                return True, report
            
            # Run emotion-specific detections
            for attack_type, detector_func in self.emotion_attack_patterns.items():
                is_detected, confidence = detector_func(
                    emotion_sequence, face_regions, video_metadata
                )
                
                if is_detected and confidence > (1 - self.sensitivity):
                    report['detected_attacks'].append(attack_type)
                    report['confidence'] = max(report['confidence'], confidence)
            
            # Update adversarial status
            if report['detected_attacks']:
                report['is_adversarial'] = True
                report['recommendations'] = self._generate_emotion_recommendations(
                    report['detected_attacks']
                )
            
            # Calculate emotion consistency score
            report['emotion_consistency_score'] = self._calculate_emotion_consistency(
                emotion_sequence
            )
            
            return report['is_adversarial'], report
            
        except Exception as e:
            logger.error(f"Emotion adversarial detection error: {e}")
            report['is_adversarial'] = True
            report['detected_attacks'].append('detection_error')
            return True, report
    
    def _validate_face_image(self, face_image: np.ndarray) -> bool:
        """Validate face image array"""
        if face_image is None or face_image.size == 0:
            return False
        
        if len(face_image.shape) != 3:
            return False
        
        h, w, c = face_image.shape
        if h < 20 or w < 20 or h > 2000 or w > 2000:
            return False
        
        if c not in [1, 3, 4]:  # Grayscale, RGB, or RGBA
            return False
        
        return True
    
    def _detect_face_swap(
        self,
        face_image: np.ndarray,
        landmarks: Optional[Dict[str, Any]],
        previous_frame: Optional[np.ndarray]
    ) -> Tuple[bool, float]:
        """Detect face swap attacks"""
        try:
            # Check color distribution consistency
            if face_image.shape[2] >= 3:
                # Analyze skin tone consistency
                skin_mask = self._create_skin_mask(face_image)
                skin_pixels = face_image[skin_mask > 0]
                
                if len(skin_pixels) > 100:
                    # Check for unnatural color boundaries
                    color_variance = np.std(skin_pixels, axis=0)
                    mean_variance = np.mean(color_variance)
                    
                    if mean_variance > 50:  # High variance indicates potential swap
                        return True, 0.7
            
            # Check facial geometry if landmarks available
            if landmarks:
                geometry_score = self._analyze_facial_geometry(landmarks)
                if geometry_score < 0.6:  # Abnormal geometry
                    return True, 0.8
            
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Face swap detection failed: {e}")
            return False, 0.0
    
    def _detect_deepfake_artifacts(
        self,
        face_image: np.ndarray,
        landmarks: Optional[Dict[str, Any]],
        previous_frame: Optional[np.ndarray]
    ) -> Tuple[bool, float]:
        """Detect deepfake-specific artifacts"""
        try:
            artifacts_found = []
            
            # 1. Check for blending artifacts around face boundary
            edge_score = self._check_face_boundary_artifacts(face_image)
            if edge_score > 0.7:
                artifacts_found.append('boundary_artifacts')
            
            # 2. Frequency domain analysis
            freq_score = self._analyze_frequency_domain(face_image)
            if freq_score > 0.6:
                artifacts_found.append('frequency_anomaly')
            
            # 3. Temporal flickering (if previous frame available)
            if previous_frame is not None:
                flicker_score = self._detect_temporal_flickering(face_image, previous_frame)
                if flicker_score > 0.5:
                    artifacts_found.append('temporal_flickering')
            
            # 4. Eye and mouth region consistency
            if landmarks:
                consistency_score = self._check_feature_consistency(face_image, landmarks)
                if consistency_score < 0.7:
                    artifacts_found.append('feature_inconsistency')
            
            # Calculate overall confidence
            if len(artifacts_found) >= 2:
                confidence = min(0.9, 0.3 * len(artifacts_found))
                return True, confidence
            
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Deepfake detection failed: {e}")
            return False, 0.0
    
    def _detect_landmark_manipulation(
        self,
        face_image: np.ndarray,
        landmarks: Optional[Dict[str, Any]],
        previous_frame: Optional[np.ndarray]
    ) -> Tuple[bool, float]:
        """Detect facial landmark manipulation"""
        if not landmarks:
            return False, 0.0
        
        try:
            # Check for impossible landmark configurations
            if 'points' in landmarks:
                points = np.array(landmarks['points'])
                
                # Check symmetry
                if len(points) >= 68:  # Standard 68-point landmarks
                    left_eye = points[36:42].mean(axis=0)
                    right_eye = points[42:48].mean(axis=0)
                    nose = points[30]
                    
                    # Check eye alignment
                    eye_line = right_eye - left_eye
                    eye_angle = np.arctan2(eye_line[1], eye_line[0])
                    
                    if abs(eye_angle) > 0.5:  # More than ~30 degrees
                        return True, 0.8
                    
                    # Check facial proportions
                    eye_distance = np.linalg.norm(right_eye - left_eye)
                    nose_to_eyes = np.linalg.norm(nose - (left_eye + right_eye) / 2)
                    
                    ratio = nose_to_eyes / eye_distance
                    if ratio < 0.3 or ratio > 0.8:  # Abnormal proportions
                        return True, 0.7
            
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Landmark manipulation detection failed: {e}")
            return False, 0.0
    
    def _detect_skin_texture_anomaly(
        self,
        face_image: np.ndarray,
        landmarks: Optional[Dict[str, Any]],
        previous_frame: Optional[np.ndarray]
    ) -> Tuple[bool, float]:
        """Detect skin texture anomalies indicating generation/manipulation"""
        try:
            # Convert to grayscale for texture analysis
            if len(face_image.shape) == 3:
                gray = cv2.cvtColor(face_image, cv2.COLOR_RGB2GRAY)
            else:
                gray = face_image
            
            # Analyze local texture patterns
            # Use Local Binary Patterns (simplified)
            texture_score = self._analyze_texture_patterns(gray)
            
            # Check for overly smooth regions (common in generated faces)
            smooth_ratio = self._detect_oversmoothing(gray)
            
            if texture_score < 0.4 or smooth_ratio > 0.6:
                confidence = max(1 - texture_score, smooth_ratio)
                return True, confidence
            
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Skin texture analysis failed: {e}")
            return False, 0.0
    
    def _detect_lighting_manipulation(
        self,
        face_image: np.ndarray,
        landmarks: Optional[Dict[str, Any]],
        previous_frame: Optional[np.ndarray]
    ) -> Tuple[bool, float]:
        """Detect unnatural lighting indicating manipulation"""
        try:
            # Analyze lighting consistency across face
            lighting_map = self._compute_lighting_map(face_image)
            
            # Check for inconsistent shadows
            shadow_consistency = self._analyze_shadow_consistency(lighting_map)
            
            # Check for impossible lighting directions
            if landmarks:
                lighting_direction = self._estimate_lighting_direction(face_image, landmarks)
                if self._is_impossible_lighting(lighting_direction):
                    return True, 0.8
            
            if shadow_consistency < 0.6:
                return True, 1 - shadow_consistency
            
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Lighting manipulation detection failed: {e}")
            return False, 0.0
    
    def _detect_emotion_injection(
        self,
        emotion_sequence: List[Dict[str, float]],
        face_regions: Optional[List[np.ndarray]],
        video_metadata: Optional[Dict[str, Any]]
    ) -> Tuple[bool, float]:
        """Detect injected/synthetic emotion patterns"""
        try:
            if len(emotion_sequence) < 2:
                return False, 0.0
            
            # Check for perfectly repeated patterns
            pattern_hash = []
            for emotions in emotion_sequence:
                # Create hash of emotion state
                hash_val = sum(emotions.get(e, 0) * (i + 1) 
                              for i, e in enumerate(sorted(emotions.keys())))
                pattern_hash.append(round(hash_val, 3))
            
            # Check for exact repetitions
            unique_patterns = len(set(pattern_hash))
            repetition_ratio = 1 - (unique_patterns / len(pattern_hash))
            
            if repetition_ratio > 0.5:
                return True, repetition_ratio
            
            # Check for mathematical patterns
            if len(emotion_sequence) > 10:
                # Analyze one dominant emotion
                dominant_emotions = []
                for emotions in emotion_sequence:
                    if emotions:
                        dominant = max(emotions.items(), key=lambda x: x[1])
                        dominant_emotions.append(dominant[1])
                
                # Check if following mathematical function
                if self._follows_mathematical_pattern(dominant_emotions):
                    return True, 0.7
            
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Emotion injection detection failed: {e}")
            return False, 0.0
    
    def _detect_micro_expression_attack(
        self,
        emotion_sequence: List[Dict[str, float]],
        face_regions: Optional[List[np.ndarray]],
        video_metadata: Optional[Dict[str, Any]]
    ) -> Tuple[bool, float]:
        """Detect attacks on micro-expression recognition"""
        try:
            if len(emotion_sequence) < 5:
                return False, 0.0
            
            # Check for impossible micro-expression timings
            rapid_changes = 0
            for i in range(1, len(emotion_sequence)):
                prev_emotions = emotion_sequence[i-1]
                curr_emotions = emotion_sequence[i]
                
                # Calculate emotion change magnitude
                change = sum(abs(curr_emotions.get(e, 0) - prev_emotions.get(e, 0)) 
                           for e in set(prev_emotions.keys()) | set(curr_emotions.keys()))
                
                # Micro-expressions typically last 1/25 to 1/5 second
                # If sampling at 30fps, should see gradual changes
                if change > 1.5:  # Very rapid change
                    rapid_changes += 1
            
            rapid_ratio = rapid_changes / (len(emotion_sequence) - 1)
            if rapid_ratio > 0.3:
                return True, rapid_ratio
            
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Micro-expression attack detection failed: {e}")
            return False, 0.0
    
    def _detect_temporal_emotion_spoofing(
        self,
        emotion_sequence: List[Dict[str, float]],
        face_regions: Optional[List[np.ndarray]],
        video_metadata: Optional[Dict[str, Any]]
    ) -> Tuple[bool, float]:
        """Detect temporal inconsistencies in emotion sequences"""
        try:
            if len(emotion_sequence) < 10:
                return False, 0.0
            
            # Check for impossible emotion transitions
            impossible_transitions = 0
            
            for i in range(1, len(emotion_sequence)):
                prev = emotion_sequence[i-1]
                curr = emotion_sequence[i]
                
                # Direct transition from high joy to high sadness is suspicious
                if (prev.get('joy', 0) > 0.8 and curr.get('sadness', 0) > 0.8 and 
                    curr.get('joy', 0) < 0.2):
                    impossible_transitions += 1
                
                # Similar for other contradictory pairs
                if (prev.get('anger', 0) > 0.8 and curr.get('joy', 0) > 0.8 and 
                    curr.get('anger', 0) < 0.2):
                    impossible_transitions += 1
            
            if impossible_transitions > 2:
                confidence = min(0.9, impossible_transitions * 0.2)
                return True, confidence
            
            # Check for unnatural emotion stability
            emotion_variances = {}
            for emotion in ['joy', 'sadness', 'anger', 'fear', 'surprise']:
                values = [e.get(emotion, 0) for e in emotion_sequence]
                emotion_variances[emotion] = np.var(values)
            
            # All emotions having nearly identical variance is suspicious
            var_values = list(emotion_variances.values())
            if np.std(var_values) < 0.01 and np.mean(var_values) > 0.01:
                return True, 0.6
            
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Temporal emotion spoofing detection failed: {e}")
            return False, 0.0
    
    def _detect_emotion_amplification(
        self,
        emotion_sequence: List[Dict[str, float]],
        face_regions: Optional[List[np.ndarray]],
        video_metadata: Optional[Dict[str, Any]]
    ) -> Tuple[bool, float]:
        """Detect artificial emotion amplification"""
        try:
            # Check if emotions are unnaturally amplified
            max_scores = []
            for emotions in emotion_sequence:
                if emotions:
                    max_scores.append(max(emotions.values()))
            
            if not max_scores:
                return False, 0.0
            
            # Check if too many frames have maximum emotions
            extreme_frames = sum(1 for score in max_scores if score > 0.95)
            extreme_ratio = extreme_frames / len(max_scores)
            
            if extreme_ratio > 0.5:
                return True, extreme_ratio
            
            # Check for artificial boosting patterns
            if len(max_scores) > 20:
                # Look for sudden jumps in emotion intensity
                diffs = np.diff(max_scores)
                sudden_jumps = sum(1 for d in diffs if d > 0.5)
                
                if sudden_jumps > len(diffs) * 0.3:
                    return True, 0.7
            
            return False, 0.0
            
        except Exception as e:
            logger.warning(f"Emotion amplification detection failed: {e}")
            return False, 0.0
    
    # Helper methods
    def _create_skin_mask(self, image: np.ndarray) -> np.ndarray:
        """Create skin region mask"""
        # Simple HSV-based skin detection
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)
        lower_skin = np.array([0, 20, 70], dtype=np.uint8)
        upper_skin = np.array([20, 255, 255], dtype=np.uint8)
        mask = cv2.inRange(hsv, lower_skin, upper_skin)
        return mask
    
    def _analyze_facial_geometry(self, landmarks: Dict[str, Any]) -> float:
        """Analyze facial geometry for abnormalities"""
        # Simplified geometry analysis
        return 0.8  # Placeholder
    
    def _check_face_boundary_artifacts(self, face_image: np.ndarray) -> float:
        """Check for artifacts at face boundaries"""
        # Edge detection and analysis
        edges = cv2.Canny(face_image, 100, 200)
        edge_density = np.sum(edges > 0) / edges.size
        return edge_density
    
    def _analyze_frequency_domain(self, face_image: np.ndarray) -> float:
        """Analyze frequency domain for generation artifacts"""
        gray = cv2.cvtColor(face_image, cv2.COLOR_RGB2GRAY) if len(face_image.shape) == 3 else face_image
        f_transform = np.fft.fft2(gray)
        f_shift = np.fft.fftshift(f_transform)
        magnitude_spectrum = np.log(np.abs(f_shift) + 1)
        
        # Check for unusual patterns in frequency domain
        center = np.array(magnitude_spectrum.shape) // 2
        radius = min(center) // 3
        
        # Analyze radial profile
        radial_profile = []
        for r in range(radius):
            mask = np.zeros_like(magnitude_spectrum)
            cv2.circle(mask, tuple(center), r, 1, -1)
            radial_profile.append(np.mean(magnitude_spectrum[mask > 0]))
        
        # Check for artificial patterns
        if len(radial_profile) > 10:
            profile_smooth = signal.savgol_filter(radial_profile, 5, 2)
            deviation = np.mean(np.abs(np.array(radial_profile) - profile_smooth))
            return deviation / np.mean(radial_profile)
        
        return 0.0
    
    def _detect_temporal_flickering(self, current: np.ndarray, previous: np.ndarray) -> float:
        """Detect temporal flickering between frames"""
        diff = cv2.absdiff(current, previous)
        flicker_score = np.mean(diff) / 255.0
        return flicker_score
    
    def _check_feature_consistency(self, face_image: np.ndarray, landmarks: Dict[str, Any]) -> float:
        """Check consistency of facial features"""
        # Placeholder for feature consistency check
        return 0.8
    
    def _analyze_texture_patterns(self, gray_image: np.ndarray) -> float:
        """Analyze texture patterns in image"""
        # Compute texture features
        texture_var = np.var(gray_image)
        texture_entropy = stats.entropy(np.histogram(gray_image, bins=256)[0] + 1e-10)
        
        # Normalize scores
        var_score = min(1.0, texture_var / 1000)
        entropy_score = texture_entropy / np.log(256)
        
        return (var_score + entropy_score) / 2
    
    def _detect_oversmoothing(self, gray_image: np.ndarray) -> float:
        """Detect oversmoothed regions"""
        # Compute local variance
        kernel_size = 5
        kernel = np.ones((kernel_size, kernel_size)) / (kernel_size ** 2)
        local_mean = cv2.filter2D(gray_image, -1, kernel)
        local_var = cv2.filter2D(gray_image ** 2, -1, kernel) - local_mean ** 2
        
        # Count smooth regions
        smooth_threshold = 10
        smooth_pixels = np.sum(local_var < smooth_threshold)
        smooth_ratio = smooth_pixels / local_var.size
        
        return smooth_ratio
    
    def _compute_lighting_map(self, face_image: np.ndarray) -> np.ndarray:
        """Compute lighting intensity map"""
        gray = cv2.cvtColor(face_image, cv2.COLOR_RGB2GRAY) if len(face_image.shape) == 3 else face_image
        return gray.astype(np.float32) / 255.0
    
    def _analyze_shadow_consistency(self, lighting_map: np.ndarray) -> float:
        """Analyze shadow consistency"""
        # Simplified shadow analysis
        gradient_x = cv2.Sobel(lighting_map, cv2.CV_32F, 1, 0, ksize=3)
        gradient_y = cv2.Sobel(lighting_map, cv2.CV_32F, 0, 1, ksize=3)
        
        # Check gradient consistency
        gradient_mag = np.sqrt(gradient_x**2 + gradient_y**2)
        consistency = 1.0 - np.std(gradient_mag)
        
        return max(0, min(1, consistency))
    
    def _estimate_lighting_direction(self, face_image: np.ndarray, landmarks: Dict[str, Any]) -> np.ndarray:
        """Estimate lighting direction from face"""
        # Placeholder - would use shape-from-shading techniques
        return np.array([0, 0, 1])  # Default: frontal lighting
    
    def _is_impossible_lighting(self, direction: np.ndarray) -> bool:
        """Check if lighting direction is impossible"""
        # Placeholder
        return False
    
    def _follows_mathematical_pattern(self, values: List[float]) -> bool:
        """Check if values follow a mathematical pattern"""
        if len(values) < 5:
            return False
        
        # Check for linear pattern
        x = np.arange(len(values))
        correlation = abs(np.corrcoef(x, values)[0, 1])
        
        if correlation > 0.95:
            return True
        
        # Check for sinusoidal pattern
        # Simplified: check for regular oscillation
        diffs = np.diff(values)
        sign_changes = np.sum(np.diff(np.sign(diffs)) != 0)
        expected_changes = len(diffs) * 0.3  # Expect some variation
        
        if sign_changes > expected_changes:
            # Check if oscillations are regular
            peak_distances = []
            for i in range(1, len(values)-1):
                if values[i] > values[i-1] and values[i] > values[i+1]:
                    peak_distances.append(i)
            
            if len(peak_distances) > 2:
                distances = np.diff(peak_distances)
                if np.std(distances) < 1:  # Very regular
                    return True
        
        return False
    
    def _calculate_face_quality_score(self, face_image: np.ndarray, detected_attacks: List[str]) -> float:
        """Calculate face quality score considering attacks"""
        base_score = 1.0
        
        # Reduce score based on detected attacks
        attack_penalties = {
            'face_swap': 0.5,
            'deepfake': 0.6,
            'facial_landmark_manipulation': 0.4,
            'skin_texture_attack': 0.3,
            'lighting_manipulation': 0.3
        }
        
        for attack in detected_attacks:
            if attack in attack_penalties:
                base_score *= (1 - attack_penalties[attack])
        
        return max(0.1, base_score)
    
    def _calculate_emotion_consistency(self, emotion_sequence: List[Dict[str, float]]) -> float:
        """Calculate emotion consistency score"""
        if len(emotion_sequence) < 2:
            return 1.0
        
        # Calculate consistency across sequence
        consistency_scores = []
        
        for i in range(1, len(emotion_sequence)):
            prev = emotion_sequence[i-1]
            curr = emotion_sequence[i]
            
            # Calculate similarity
            common_emotions = set(prev.keys()) & set(curr.keys())
            if common_emotions:
                diffs = [abs(prev[e] - curr[e]) for e in common_emotions]
                similarity = 1 - np.mean(diffs)
                consistency_scores.append(similarity)
        
        return np.mean(consistency_scores) if consistency_scores else 1.0
    
    def _generate_face_recommendations(self, detected_attacks: List[str]) -> List[str]:
        """Generate recommendations for face attacks"""
        recommendations = []
        
        if 'face_swap' in detected_attacks:
            recommendations.append("Verify face identity with additional biometric checks")
        
        if 'deepfake' in detected_attacks:
            recommendations.append("Request live video verification or use liveness detection")
        
        if 'facial_landmark_manipulation' in detected_attacks:
            recommendations.append("Cross-verify facial geometry with known good samples")
        
        if 'skin_texture_attack' in detected_attacks:
            recommendations.append("Enhance texture analysis resolution")
        
        if 'lighting_manipulation' in detected_attacks:
            recommendations.append("Verify lighting conditions match environment")
        
        return recommendations
    
    def _generate_emotion_recommendations(self, detected_attacks: List[str]) -> List[str]:
        """Generate recommendations for emotion attacks"""
        recommendations = []
        
        if 'emotion_injection' in detected_attacks:
            recommendations.append("Cross-reference emotions with facial muscle movements")
        
        if 'micro_expression_attack' in detected_attacks:
            recommendations.append("Increase temporal resolution for micro-expression analysis")
        
        if 'temporal_emotion_spoofing' in detected_attacks:
            recommendations.append("Verify emotion transitions with psychological models")
        
        if 'emotion_amplification' in detected_attacks:
            recommendations.append("Apply emotion normalization and outlier detection")
        
        return recommendations