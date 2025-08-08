"""
Face Prominence Optimizer using MediaPipe
Optimizes thumbnail composition to maximize face prominence and emotional impact
"""

import cv2
import numpy as np
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import mediapipe as mp
import math

logger = logging.getLogger(__name__)

@dataclass
class FaceDetection:
    """Face detection result"""
    bbox: Tuple[int, int, int, int]  # x, y, width, height
    landmarks: List[Tuple[int, int]]
    confidence: float
    prominence_score: float
    emotion_scores: Dict[str, float]
    face_quality: float
    
@dataclass 
class OptimizationResult:
    """Face prominence optimization result"""
    optimized_image: np.ndarray
    original_prominence: float
    optimized_prominence: float
    improvement_score: float
    applied_transforms: List[str]
    face_regions: List[FaceDetection]
    metadata: Dict[str, Any]

class FaceProminenceOptimizer:
    """Advanced face prominence optimization system using MediaPipe"""
    
    def __init__(self, config: Dict = None):
        self.config = config or {}
        self.setup_mediapipe()
        self.setup_optimization_parameters()
        
    def setup_mediapipe(self):
        """Initialize MediaPipe face detection and mesh models"""
        try:
            # Face detection
            self.mp_face_detection = mp.solutions.face_detection
            self.mp_drawing = mp.solutions.drawing_utils
            self.face_detection = self.mp_face_detection.FaceDetection(
                model_selection=0,  # 0 for images within 2 meters
                min_detection_confidence=0.5
            )
            
            # Face mesh for detailed landmarks
            self.mp_face_mesh = mp.solutions.face_mesh
            self.face_mesh = self.mp_face_mesh.FaceMesh(
                static_image_mode=True,
                max_num_faces=5,
                refine_landmarks=True,
                min_detection_confidence=0.5,
                min_tracking_confidence=0.5
            )
            
            logger.info("MediaPipe models initialized successfully")
            
        except Exception as e:
            logger.error(f"MediaPipe initialization failed: {e}")
            self.face_detection = None
            self.face_mesh = None
    
    def setup_optimization_parameters(self):
        """Setup face prominence optimization parameters"""
        self.optimization_params = {
            'target_face_size_ratio': 0.15,  # Face should be 15% of image area
            'golden_ratio_weight': 0.3,      # Weight for golden ratio positioning
            'center_bias': 0.4,              # Bias towards center positioning
            'emotion_weight': 0.2,           # Weight for emotional expression
            'quality_threshold': 0.7,        # Minimum face quality score
            'max_crop_ratio': 0.3,           # Maximum crop allowed (30%)
            'brightness_adjustment_range': (-20, 30),  # Brightness adjustment range
            'contrast_adjustment_range': (0.8, 1.4),   # Contrast adjustment range
        }
    
    def optimize_face_prominence(self, image: np.ndarray, 
                               target_platform: str = "youtube") -> OptimizationResult:
        """Optimize face prominence in thumbnail image"""
        try:
            original_faces = self.detect_faces(image)
            
            if not original_faces:
                logger.warning("No faces detected in image")
                return OptimizationResult(
                    optimized_image=image,
                    original_prominence=0.0,
                    optimized_prominence=0.0,
                    improvement_score=0.0,
                    applied_transforms=[],
                    face_regions=[],
                    metadata={'error': 'No faces detected'}
                )
            
            # Calculate original prominence score
            original_prominence = self.calculate_overall_prominence(original_faces, image.shape[:2])
            
            # Apply optimization transformations
            optimized_image = image.copy()
            applied_transforms = []
            
            # 1. Optimize composition (crop/reframe)
            if self.should_optimize_composition(original_faces, image.shape[:2]):
                optimized_image = self.optimize_composition(optimized_image, original_faces)
                applied_transforms.append("composition_optimization")
            
            # 2. Enhance face lighting
            optimized_image = self.enhance_face_lighting(optimized_image, original_faces)
            applied_transforms.append("lighting_enhancement")
            
            # 3. Apply selective blur for focus
            optimized_image = self.apply_selective_focus(optimized_image, original_faces)
            applied_transforms.append("selective_focus")
            
            # 4. Platform-specific adjustments
            optimized_image = self.apply_platform_optimizations(
                optimized_image, original_faces, target_platform
            )
            applied_transforms.append(f"{target_platform}_optimization")
            
            # Calculate optimized prominence
            optimized_faces = self.detect_faces(optimized_image)
            optimized_prominence = self.calculate_overall_prominence(
                optimized_faces, optimized_image.shape[:2]
            ) if optimized_faces else original_prominence
            
            improvement_score = (optimized_prominence - original_prominence) / max(original_prominence, 0.01)
            
            return OptimizationResult(
                optimized_image=optimized_image,
                original_prominence=original_prominence,
                optimized_prominence=optimized_prominence,
                improvement_score=improvement_score,
                applied_transforms=applied_transforms,
                face_regions=optimized_faces or original_faces,
                metadata={
                    'original_faces_count': len(original_faces),
                    'optimization_method': 'mediapipe_based',
                    'target_platform': target_platform
                }
            )
            
        except Exception as e:
            logger.error(f"Face prominence optimization failed: {e}")
            return OptimizationResult(
                optimized_image=image,
                original_prominence=0.0,
                optimized_prominence=0.0,
                improvement_score=0.0,
                applied_transforms=[],
                face_regions=[],
                metadata={'error': str(e)}
            )
    
    def detect_faces(self, image: np.ndarray) -> List[FaceDetection]:
        """Detect faces using MediaPipe"""
        if self.face_detection is None:
            return []
        
        try:
            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Detect faces
            results = self.face_detection.process(rgb_image)
            
            faces = []
            if results.detections:
                h, w = image.shape[:2]
                
                for detection in results.detections:
                    # Extract bounding box
                    bbox_rel = detection.location_data.relative_bounding_box
                    x = int(bbox_rel.xmin * w)
                    y = int(bbox_rel.ymin * h)
                    width = int(bbox_rel.width * w)
                    height = int(bbox_rel.height * h)
                    
                    # Get face landmarks using face mesh
                    landmarks = self.get_face_landmarks(rgb_image, (x, y, width, height))
                    
                    # Calculate face metrics
                    prominence_score = self.calculate_face_prominence(
                        (x, y, width, height), image.shape[:2]
                    )
                    
                    emotion_scores = self.analyze_face_emotion(
                        image[y:y+height, x:x+width] if height > 0 and width > 0 else image
                    )
                    
                    face_quality = self.assess_face_quality(
                        image[y:y+height, x:x+width] if height > 0 and width > 0 else image
                    )
                    
                    face = FaceDetection(
                        bbox=(x, y, width, height),
                        landmarks=landmarks,
                        confidence=detection.score[0],
                        prominence_score=prominence_score,
                        emotion_scores=emotion_scores,
                        face_quality=face_quality
                    )
                    
                    faces.append(face)
            
            return sorted(faces, key=lambda f: f.prominence_score, reverse=True)
            
        except Exception as e:
            logger.error(f"Face detection failed: {e}")
            return []
    
    def get_face_landmarks(self, rgb_image: np.ndarray, 
                          bbox: Tuple[int, int, int, int]) -> List[Tuple[int, int]]:
        """Get detailed face landmarks using MediaPipe Face Mesh"""
        if self.face_mesh is None:
            return []
        
        try:
            # Extract face region
            x, y, w, h = bbox
            face_roi = rgb_image[y:y+h, x:x+w] if h > 0 and w > 0 else rgb_image
            
            if face_roi.size == 0:
                return []
            
            # Process with face mesh
            results = self.face_mesh.process(face_roi)
            
            landmarks = []
            if results.multi_face_landmarks:
                face_landmarks = results.multi_face_landmarks[0]  # Use first face
                
                # Convert normalized landmarks to pixel coordinates
                for landmark in face_landmarks.landmark:
                    landmark_x = int(landmark.x * w) + x
                    landmark_y = int(landmark.y * h) + y
                    landmarks.append((landmark_x, landmark_y))
            
            return landmarks
            
        except Exception as e:
            logger.error(f"Face landmarks extraction failed: {e}")
            return []
    
    def calculate_face_prominence(self, bbox: Tuple[int, int, int, int], 
                                image_shape: Tuple[int, int]) -> float:
        """Calculate face prominence score based on size and position"""
        try:
            x, y, width, height = bbox
            img_h, img_w = image_shape
            
            if width <= 0 or height <= 0:
                return 0.0
            
            # Size score (relative to image)
            face_area = width * height
            image_area = img_w * img_h
            size_ratio = face_area / image_area
            size_score = min(size_ratio / self.optimization_params['target_face_size_ratio'], 1.0)
            
            # Position score (rule of thirds)
            face_center_x = x + width // 2
            face_center_y = y + height // 2
            
            # Rule of thirds points
            thirds_x = [img_w // 3, 2 * img_w // 3]
            thirds_y = [img_h // 3, 2 * img_h // 3]
            
            # Distance to nearest rule of thirds intersection
            min_distance = float('inf')
            for tx in thirds_x:
                for ty in thirds_y:
                    distance = math.sqrt((face_center_x - tx)**2 + (face_center_y - ty)**2)
                    min_distance = min(min_distance, distance)
            
            # Normalize distance score
            max_distance = math.sqrt(img_w**2 + img_h**2)
            position_score = 1.0 - (min_distance / max_distance)
            
            # Center bias (faces near center are generally better)
            center_distance = math.sqrt(
                (face_center_x - img_w/2)**2 + (face_center_y - img_h/2)**2
            )
            center_score = 1.0 - (center_distance / max_distance)
            
            # Combine scores
            prominence = (
                size_score * 0.5 +
                position_score * self.optimization_params['golden_ratio_weight'] +
                center_score * self.optimization_params['center_bias']
            )
            
            return np.clip(prominence, 0.0, 1.0)
            
        except Exception as e:
            logger.error(f"Face prominence calculation failed: {e}")
            return 0.0
    
    def analyze_face_emotion(self, face_image: np.ndarray) -> Dict[str, float]:
        """Analyze facial emotion (simplified implementation)"""
        try:
            # This would use a proper emotion recognition model
            # For now, return placeholder scores based on image statistics
            
            if face_image.size == 0:
                return {'neutral': 1.0}
            
            # Simple heuristics based on image properties
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            
            # Brightness as happiness indicator (very simplified)
            brightness = np.mean(gray)
            happiness_score = np.clip(brightness / 255.0, 0.1, 0.9)
            
            # Edge density as excitement indicator
            edges = cv2.Canny(gray, 50, 150)
            edge_density = np.sum(edges > 0) / edges.size
            excitement_score = np.clip(edge_density * 10, 0.1, 0.9)
            
            # Contrast as surprise indicator
            contrast = np.std(gray)
            surprise_score = np.clip(contrast / 100.0, 0.1, 0.9)
            
            # Normalize scores
            total = happiness_score + excitement_score + surprise_score + 0.3  # neutral baseline
            
            return {
                'happiness': happiness_score / total,
                'excitement': excitement_score / total,
                'surprise': surprise_score / total,
                'neutral': 0.3 / total
            }
            
        except Exception as e:
            logger.error(f"Emotion analysis failed: {e}")
            return {'neutral': 1.0}
    
    def assess_face_quality(self, face_image: np.ndarray) -> float:
        """Assess face image quality"""
        try:
            if face_image.size == 0:
                return 0.0
            
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            
            # Sharpness (Laplacian variance)
            sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
            sharpness_score = min(sharpness / 1000.0, 1.0)  # Normalize
            
            # Brightness distribution
            brightness_std = np.std(gray)
            brightness_score = min(brightness_std / 50.0, 1.0)
            
            # Size factor
            size_score = min((face_image.shape[0] * face_image.shape[1]) / 10000.0, 1.0)
            
            quality = (sharpness_score * 0.5 + brightness_score * 0.3 + size_score * 0.2)
            return np.clip(quality, 0.0, 1.0)
            
        except Exception as e:
            logger.error(f"Face quality assessment failed: {e}")
            return 0.5
    
    def calculate_overall_prominence(self, faces: List[FaceDetection], 
                                   image_shape: Tuple[int, int]) -> float:
        """Calculate overall face prominence score"""
        if not faces:
            return 0.0
        
        try:
            # Weight by face quality and confidence
            weighted_scores = []
            total_weight = 0
            
            for face in faces:
                weight = face.confidence * face.face_quality
                weighted_score = face.prominence_score * weight
                weighted_scores.append(weighted_score)
                total_weight += weight
            
            if total_weight > 0:
                overall_score = sum(weighted_scores) / total_weight
            else:
                overall_score = sum(f.prominence_score for f in faces) / len(faces)
            
            # Bonus for multiple high-quality faces
            if len([f for f in faces if f.face_quality > 0.7]) > 1:
                overall_score *= 1.1  # 10% bonus
            
            return np.clip(overall_score, 0.0, 1.0)
            
        except Exception as e:
            logger.error(f"Overall prominence calculation failed: {e}")
            return 0.0
    
    def should_optimize_composition(self, faces: List[FaceDetection], 
                                  image_shape: Tuple[int, int]) -> bool:
        """Determine if composition optimization is beneficial"""
        if not faces:
            return False
        
        try:
            primary_face = faces[0]  # Highest prominence face
            
            # Check if face is too small
            x, y, w, h = primary_face.bbox
            face_area = w * h
            image_area = image_shape[0] * image_shape[1]
            size_ratio = face_area / image_area
            
            if size_ratio < self.optimization_params['target_face_size_ratio'] * 0.5:
                return True
            
            # Check if face is poorly positioned
            if primary_face.prominence_score < 0.4:
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Composition optimization check failed: {e}")
            return False
    
    def optimize_composition(self, image: np.ndarray, 
                           faces: List[FaceDetection]) -> np.ndarray:
        """Optimize image composition for better face prominence"""
        try:
            if not faces:
                return image
            
            primary_face = faces[0]
            x, y, w, h = primary_face.bbox
            img_h, img_w = image.shape[:2]
            
            # Calculate optimal crop region
            face_center_x = x + w // 2
            face_center_y = y + h // 2
            
            # Target face size (make it larger)
            target_face_width = int(img_w * 0.3)  # Face should be ~30% of width
            scale_factor = target_face_width / w if w > 0 else 1.0
            
            # Don't over-crop
            scale_factor = min(scale_factor, 1.0 / self.optimization_params['max_crop_ratio'])
            
            # Calculate crop dimensions
            crop_w = int(img_w / scale_factor)
            crop_h = int(img_h / scale_factor)
            
            # Center crop around face with rule of thirds adjustment
            optimal_x = face_center_x - crop_w // 3  # Place face at 1/3 point
            optimal_y = face_center_y - crop_h // 3
            
            # Ensure crop stays within image bounds
            crop_x = max(0, min(optimal_x, img_w - crop_w))
            crop_y = max(0, min(optimal_y, img_h - crop_h))
            crop_x2 = min(img_w, crop_x + crop_w)
            crop_y2 = min(img_h, crop_y + crop_h)
            
            # Apply crop
            cropped = image[crop_y:crop_y2, crop_x:crop_x2]
            
            # Resize back to original dimensions
            resized = cv2.resize(cropped, (img_w, img_h), interpolation=cv2.INTER_LANCZOS4)
            
            return resized
            
        except Exception as e:
            logger.error(f"Composition optimization failed: {e}")
            return image
    
    def enhance_face_lighting(self, image: np.ndarray, 
                            faces: List[FaceDetection]) -> np.ndarray:
        """Enhance lighting on face regions"""
        try:
            if not faces:
                return image
            
            enhanced = image.copy()
            
            for face in faces:
                x, y, w, h = face.bbox
                
                if w <= 0 or h <= 0:
                    continue
                
                # Extract face region with padding
                padding = 20
                x1 = max(0, x - padding)
                y1 = max(0, y - padding)
                x2 = min(image.shape[1], x + w + padding)
                y2 = min(image.shape[0], y + h + padding)
                
                face_region = enhanced[y1:y2, x1:x2]
                
                if face_region.size == 0:
                    continue
                
                # Convert to LAB color space for better lighting control
                lab = cv2.cvtColor(face_region, cv2.COLOR_BGR2LAB)
                l_channel = lab[:, :, 0]
                
                # Calculate current brightness
                current_brightness = np.mean(l_channel)
                target_brightness = 180  # Target bright face
                
                # Adjust brightness
                brightness_adjustment = target_brightness - current_brightness
                brightness_adjustment = np.clip(
                    brightness_adjustment,
                    *self.optimization_params['brightness_adjustment_range']
                )
                
                l_channel = np.clip(l_channel + brightness_adjustment, 0, 255).astype(np.uint8)
                lab[:, :, 0] = l_channel
                
                # Convert back to BGR
                enhanced_face = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
                
                # Apply with smooth blending
                mask = np.zeros(face_region.shape[:2], dtype=np.float32)
                cv2.ellipse(
                    mask,
                    (face_region.shape[1] // 2, face_region.shape[0] // 2),
                    (w // 2, h // 2),
                    0, 0, 360,
                    1.0, -1
                )
                
                # Gaussian blur for smooth transition
                mask = cv2.GaussianBlur(mask, (21, 21), 0)
                
                # Blend enhanced face with original
                mask_3d = np.stack([mask, mask, mask], axis=2)
                blended = enhanced_face * mask_3d + face_region * (1 - mask_3d)
                
                enhanced[y1:y2, x1:x2] = blended.astype(np.uint8)
            
            return enhanced
            
        except Exception as e:
            logger.error(f"Face lighting enhancement failed: {e}")
            return image
    
    def apply_selective_focus(self, image: np.ndarray, 
                            faces: List[FaceDetection]) -> np.ndarray:
        """Apply selective focus to emphasize faces"""
        try:
            if not faces:
                return image
            
            # Create focus mask
            h, w = image.shape[:2]
            mask = np.zeros((h, w), dtype=np.float32)
            
            for face in faces:
                x, y, face_w, face_h = face.bbox
                
                if face_w <= 0 or face_h <= 0:
                    continue
                
                # Create elliptical mask for face
                center_x = x + face_w // 2
                center_y = y + face_h // 2
                radius_x = int(face_w * 0.8)
                radius_y = int(face_h * 0.8)
                
                face_mask = np.zeros((h, w), dtype=np.float32)
                cv2.ellipse(
                    face_mask,
                    (center_x, center_y),
                    (radius_x, radius_y),
                    0, 0, 360,
                    1.0, -1
                )
                
                # Weight by face quality
                mask = np.maximum(mask, face_mask * face.face_quality)
            
            # Smooth the mask
            mask = cv2.GaussianBlur(mask, (51, 51), 0)
            
            # Create blurred background
            blurred = cv2.GaussianBlur(image, (15, 15), 0)
            
            # Blend focused and blurred regions
            mask_3d = np.stack([mask, mask, mask], axis=2)
            focused = image * mask_3d + blurred * (1 - mask_3d)
            
            return focused.astype(np.uint8)
            
        except Exception as e:
            logger.error(f"Selective focus application failed: {e}")
            return image
    
    def apply_platform_optimizations(self, image: np.ndarray, 
                                   faces: List[FaceDetection],
                                   platform: str) -> np.ndarray:
        """Apply platform-specific face prominence optimizations"""
        try:
            if platform == "youtube":
                return self.optimize_for_youtube(image, faces)
            elif platform == "tiktok":
                return self.optimize_for_tiktok(image, faces)
            elif platform == "instagram":
                return self.optimize_for_instagram(image, faces)
            else:
                return image
                
        except Exception as e:
            logger.error(f"Platform optimization failed: {e}")
            return image
    
    def optimize_for_youtube(self, image: np.ndarray, 
                           faces: List[FaceDetection]) -> np.ndarray:
        """YouTube-specific face prominence optimization"""
        try:
            # YouTube prefers high contrast and vibrant thumbnails
            enhanced = image.copy()
            
            # Increase overall contrast slightly
            enhanced = cv2.convertScaleAbs(enhanced, alpha=1.1, beta=5)
            
            # Enhance face regions more dramatically
            for face in faces:
                x, y, w, h = face.bbox
                if w > 0 and h > 0:
                    face_region = enhanced[y:y+h, x:x+w]
                    
                    # Increase saturation in face region
                    hsv = cv2.cvtColor(face_region, cv2.COLOR_BGR2HSV)
                    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.2, 0, 255)
                    enhanced_face = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
                    
                    enhanced[y:y+h, x:x+w] = enhanced_face
            
            return enhanced
            
        except Exception as e:
            logger.error(f"YouTube optimization failed: {e}")
            return image
    
    def optimize_for_tiktok(self, image: np.ndarray, 
                          faces: List[FaceDetection]) -> np.ndarray:
        """TikTok-specific face prominence optimization"""
        try:
            # TikTok is mobile-first, needs high contrast for small screens
            enhanced = image.copy()
            
            # Higher contrast and saturation for mobile viewing
            enhanced = cv2.convertScaleAbs(enhanced, alpha=1.3, beta=10)
            
            # Boost face brightness more aggressively
            for face in faces:
                x, y, w, h = face.bbox
                if w > 0 and h > 0:
                    face_region = enhanced[y:y+h, x:x+w]
                    
                    # Convert to LAB for brightness adjustment
                    lab = cv2.cvtColor(face_region, cv2.COLOR_BGR2LAB)
                    lab[:, :, 0] = np.clip(lab[:, :, 0] * 1.2, 0, 255)
                    enhanced_face = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
                    
                    enhanced[y:y+h, x:x+w] = enhanced_face
            
            return enhanced
            
        except Exception as e:
            logger.error(f"TikTok optimization failed: {e}")
            return image
    
    def optimize_for_instagram(self, image: np.ndarray, 
                             faces: List[FaceDetection]) -> np.ndarray:
        """Instagram-specific face prominence optimization"""
        try:
            # Instagram prefers aesthetic, slightly warm-toned images
            enhanced = image.copy()
            
            # Apply subtle warm filter
            # Increase red and decrease blue slightly
            enhanced[:, :, 2] = np.clip(enhanced[:, :, 2] * 1.05, 0, 255)  # Red
            enhanced[:, :, 0] = np.clip(enhanced[:, :, 0] * 0.98, 0, 255)  # Blue
            
            # Softer contrast adjustment
            enhanced = cv2.convertScaleAbs(enhanced, alpha=1.05, beta=3)
            
            return enhanced
            
        except Exception as e:
            logger.error(f"Instagram optimization failed: {e}")
            return image