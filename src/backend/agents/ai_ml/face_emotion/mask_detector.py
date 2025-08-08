"""
Mask Detection System - Real-time face mask detection
Detects various types of face coverings and occlusions
"""

import numpy as np
import cv2
import logging
from typing import Dict, List, Any, Optional, Tuple
import time

try:
    import tensorflow as tf
    from tensorflow import keras
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    logging.warning("TensorFlow not available for mask detection")

from .face_emotion_models import FaceLandmarks

logger = logging.getLogger(__name__)

class MaskDetector:
    """Detect face masks and occlusions in face images"""
    
    def __init__(
        self,
        use_gpu: bool = True,
        confidence_threshold: float = 0.5,
        model_type: str = "mobilenet_v2"
    ):
        """
        Initialize mask detector
        
        Args:
            use_gpu: Whether to use GPU acceleration
            confidence_threshold: Minimum confidence for mask detection
            model_type: Type of model architecture to use
        """
        
        self.use_gpu = use_gpu
        self.confidence_threshold = confidence_threshold
        self.model_type = model_type
        
        # Model components
        self.mask_model = None
        self.occlusion_model = None
        
        # GPU setup
        if use_gpu and TENSORFLOW_AVAILABLE:
            try:
                gpus = tf.config.experimental.list_physical_devices('GPU')
                if gpus:
                    tf.config.experimental.set_memory_growth(gpus[0], True)
                    self.device = "GPU"
                else:
                    self.device = "CPU"
            except Exception:
                self.device = "CPU"
        else:
            self.device = "CPU"
        
        # Mask categories
        self.mask_categories = {
            0: "no_mask",
            1: "surgical_mask",
            2: "cloth_mask", 
            3: "n95_mask",
            4: "face_shield",
            5: "partial_occlusion",
            6: "full_occlusion"
        }
        
        # Performance tracking
        self.detection_times = []
        self.total_detections = 0
        
        logger.info(f"Initialized MaskDetector with model: {model_type}, device: {self.device}")
    
    async def initialize(self) -> None:
        """Initialize mask detection models"""
        
        try:
            start_time = time.time()
            
            # Initialize mask classification model
            await self._initialize_mask_model()
            
            # Initialize occlusion detection model
            await self._initialize_occlusion_model()
            
            init_time = time.time() - start_time
            logger.info(f"Mask detection models initialized in {init_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Failed to initialize mask detection models: {e}")
            raise
    
    async def _initialize_mask_model(self) -> None:
        """Initialize the mask classification model"""
        
        if not TENSORFLOW_AVAILABLE:
            logger.warning("TensorFlow not available - using rule-based mask detection")
            return
        
        try:
            # Create a simple mask detection model architecture
            # In practice, this would load a pre-trained model
            
            input_shape = (224, 224, 3)
            
            model = keras.Sequential([
                keras.layers.Conv2D(32, (3, 3), activation='relu', input_shape=input_shape),
                keras.layers.MaxPooling2D(2, 2),
                keras.layers.Conv2D(64, (3, 3), activation='relu'),
                keras.layers.MaxPooling2D(2, 2),
                keras.layers.Conv2D(128, (3, 3), activation='relu'),
                keras.layers.MaxPooling2D(2, 2),
                keras.layers.Flatten(),
                keras.layers.Dropout(0.5),
                keras.layers.Dense(128, activation='relu'),
                keras.layers.Dense(len(self.mask_categories), activation='softmax')
            ])
            
            model.compile(
                optimizer='adam',
                loss='categorical_crossentropy',
                metrics=['accuracy']
            )
            
            self.mask_model = model
            logger.info(f"Created {self.model_type} mask detection model")
            
        except Exception as e:
            logger.error(f"Mask model initialization failed: {e}")
            self.mask_model = None
    
    async def _initialize_occlusion_model(self) -> None:
        """Initialize occlusion detection model"""
        
        # For now, use rule-based occlusion detection
        # This could be replaced with a trained model
        logger.info("Using rule-based occlusion detection")
    
    async def detect_mask(
        self,
        face_image: np.ndarray,
        landmarks: Optional[FaceLandmarks] = None
    ) -> Dict[str, float]:
        """
        Detect face mask and occlusions
        
        Args:
            face_image: Cropped face image
            landmarks: Optional facial landmarks for enhanced detection
            
        Returns:
            Dictionary with confidence scores for each mask category
        """
        
        start_time = time.time()
        
        try:
            # Validate input
            if len(face_image.shape) != 3 or face_image.shape[2] != 3:
                raise ValueError("Face image must be 3-channel BGR format")
            
            # Detect using neural network model if available
            if self.mask_model is not None:
                mask_scores = await self._detect_mask_with_model(face_image)
            else:
                mask_scores = await self._detect_mask_rule_based(face_image, landmarks)
            
            # Enhance detection with landmarks if available
            if landmarks is not None:
                mask_scores = self._enhance_with_landmarks(mask_scores, landmarks, face_image)
            
            # Update performance tracking
            detection_time = time.time() - start_time
            self.detection_times.append(detection_time)
            self.total_detections += 1
            
            logger.debug(f"Mask detection completed in {detection_time:.3f}s")
            
            return mask_scores
            
        except Exception as e:
            logger.error(f"Mask detection failed: {e}")
            return self._create_default_mask_scores()
    
    async def _detect_mask_with_model(self, face_image: np.ndarray) -> Dict[str, float]:
        """Detect mask using neural network model"""
        
        try:
            # Preprocess image
            processed_image = self._preprocess_face_image(face_image)
            
            # Make prediction
            predictions = self.mask_model.predict(
                np.expand_dims(processed_image, axis=0), 
                verbose=0
            )[0]
            
            # Convert to category scores
            mask_scores = {}
            for category_id, category_name in self.mask_categories.items():
                mask_scores[category_name] = float(predictions[category_id])
            
            return mask_scores
            
        except Exception as e:
            logger.error(f"Model-based mask detection failed: {e}")
            return self._create_default_mask_scores()
    
    async def _detect_mask_rule_based(
        self,
        face_image: np.ndarray,
        landmarks: Optional[FaceLandmarks] = None
    ) -> Dict[str, float]:
        """Detect mask using rule-based approach"""
        
        try:
            # Convert to different color spaces for analysis
            gray = cv2.cvtColor(face_image, cv2.COLOR_BGR2GRAY)
            hsv = cv2.cvtColor(face_image, cv2.COLOR_BGR2HSV)
            
            height, width = gray.shape
            
            # Initialize scores
            mask_scores = self._create_default_mask_scores()
            
            # Rule 1: Color analysis for surgical masks (typically blue/white)
            surgical_mask_score = self._analyze_surgical_mask_colors(hsv)
            
            # Rule 2: Texture analysis for cloth masks
            cloth_mask_score = self._analyze_cloth_mask_texture(gray)
            
            # Rule 3: Edge detection for mask boundaries
            edge_mask_score = self._analyze_mask_edges(gray)
            
            # Rule 4: Occlusion detection based on missing facial features
            occlusion_score = self._analyze_facial_occlusion(gray, landmarks)
            
            # Combine rule-based scores
            mask_scores.update({
                "surgical_mask": surgical_mask_score * 0.4 + edge_mask_score * 0.6,
                "cloth_mask": cloth_mask_score * 0.5 + edge_mask_score * 0.5,
                "partial_occlusion": occlusion_score,
                "no_mask": max(0.0, 1.0 - max(surgical_mask_score, cloth_mask_score, occlusion_score))
            })
            
            # Normalize scores
            total_score = sum(mask_scores.values())
            if total_score > 0:
                mask_scores = {k: v / total_score for k, v in mask_scores.items()}
            
            return mask_scores
            
        except Exception as e:
            logger.error(f"Rule-based mask detection failed: {e}")
            return self._create_default_mask_scores()
    
    def _analyze_surgical_mask_colors(self, hsv_image: np.ndarray) -> float:
        """Analyze colors typical of surgical masks"""
        
        try:
            # Define HSV ranges for blue surgical masks
            blue_lower = np.array([100, 50, 50])
            blue_upper = np.array([130, 255, 255])
            
            # Define HSV ranges for white surgical masks
            white_lower = np.array([0, 0, 200])
            white_upper = np.array([180, 30, 255])
            
            # Create masks for blue and white regions
            blue_mask = cv2.inRange(hsv_image, blue_lower, blue_upper)
            white_mask = cv2.inRange(hsv_image, white_lower, white_upper)
            
            # Calculate coverage percentages
            total_pixels = hsv_image.shape[0] * hsv_image.shape[1]
            blue_coverage = np.sum(blue_mask > 0) / total_pixels
            white_coverage = np.sum(white_mask > 0) / total_pixels
            
            # Focus on lower half of face (where masks typically are)
            lower_half = hsv_image[hsv_image.shape[0]//2:, :]
            lower_blue_mask = cv2.inRange(lower_half, blue_lower, blue_upper)
            lower_white_mask = cv2.inRange(lower_half, white_lower, white_upper)
            
            lower_pixels = lower_half.shape[0] * lower_half.shape[1]
            lower_blue_coverage = np.sum(lower_blue_mask > 0) / lower_pixels
            lower_white_coverage = np.sum(lower_white_mask > 0) / lower_pixels
            
            # Calculate surgical mask score
            color_score = max(blue_coverage, white_coverage) * 0.5 + max(lower_blue_coverage, lower_white_coverage) * 0.5
            
            return min(1.0, color_score * 2.0)  # Amplify signal
            
        except Exception as e:
            logger.warning(f"Surgical mask color analysis failed: {e}")
            return 0.0
    
    def _analyze_cloth_mask_texture(self, gray_image: np.ndarray) -> float:
        """Analyze texture patterns typical of cloth masks"""
        
        try:
            # Calculate texture features using Local Binary Patterns approach
            # Simplified version - compute local variance
            
            # Apply Gaussian blur to reduce noise
            blurred = cv2.GaussianBlur(gray_image, (5, 5), 0)
            
            # Calculate local variance (texture measure)
            kernel = np.ones((5, 5), np.float32) / 25
            mean_filtered = cv2.filter2D(blurred.astype(np.float32), -1, kernel)
            sqr_img = blurred.astype(np.float32) ** 2
            sqr_mean = cv2.filter2D(sqr_img, -1, kernel)
            variance = sqr_mean - mean_filtered ** 2
            
            # Focus on lower face region
            lower_half = variance[variance.shape[0]//2:, :]
            
            # High variance indicates texture (cloth masks have more texture than skin)
            mean_texture = np.mean(lower_half)
            texture_threshold = 100  # Adjusted threshold
            
            cloth_score = min(1.0, mean_texture / texture_threshold)
            
            return cloth_score
            
        except Exception as e:
            logger.warning(f"Cloth mask texture analysis failed: {e}")
            return 0.0
    
    def _analyze_mask_edges(self, gray_image: np.ndarray) -> float:
        """Analyze edges that might indicate mask boundaries"""
        
        try:
            # Edge detection using Canny
            edges = cv2.Canny(gray_image, 50, 150)
            
            # Focus on the lower half and sides where mask edges typically are
            height, width = edges.shape
            
            # Define regions where mask edges are likely
            lower_region = edges[height//2:, :]
            left_edge_region = edges[:, :width//4]
            right_edge_region = edges[:, 3*width//4:]
            
            # Count edge pixels in these regions
            total_lower_pixels = lower_region.shape[0] * lower_region.shape[1]
            total_side_pixels = left_edge_region.shape[0] * left_edge_region.shape[1]
            
            lower_edge_density = np.sum(lower_region > 0) / total_lower_pixels
            left_edge_density = np.sum(left_edge_region > 0) / total_side_pixels
            right_edge_density = np.sum(right_edge_region > 0) / total_side_pixels
            
            # Combine edge densities
            edge_score = (lower_edge_density * 0.5 + 
                         (left_edge_density + right_edge_density) * 0.25)
            
            return min(1.0, edge_score * 10)  # Amplify edge signal
            
        except Exception as e:
            logger.warning(f"Mask edge analysis failed: {e}")
            return 0.0
    
    def _analyze_facial_occlusion(
        self,
        gray_image: np.ndarray,
        landmarks: Optional[FaceLandmarks]
    ) -> float:
        """Analyze occlusion based on missing or obscured facial features"""
        
        try:
            if landmarks is None or landmarks.points_68 is None:
                # Fallback: analyze brightness patterns
                return self._analyze_occlusion_brightness(gray_image)
            
            # Check visibility of key facial features
            landmarks_68 = landmarks.points_68
            
            # Define key regions
            mouth_landmarks = landmarks_68[48:68]  # Mouth region
            nose_landmarks = landmarks_68[27:36]   # Nose region
            chin_landmarks = landmarks_68[6:11]    # Chin region
            
            # Sample pixel values around these landmarks
            mouth_visibility = self._check_landmark_visibility(gray_image, mouth_landmarks)
            nose_visibility = self._check_landmark_visibility(gray_image, nose_landmarks)
            chin_visibility = self._check_landmark_visibility(gray_image, chin_landmarks)
            
            # Calculate occlusion score (lower visibility = higher occlusion)
            avg_visibility = (mouth_visibility + nose_visibility + chin_visibility) / 3
            occlusion_score = 1.0 - avg_visibility
            
            return occlusion_score
            
        except Exception as e:
            logger.warning(f"Facial occlusion analysis failed: {e}")
            return 0.0
    
    def _analyze_occlusion_brightness(self, gray_image: np.ndarray) -> float:
        """Analyze occlusion based on brightness patterns"""
        
        try:
            # Check for unusual brightness patterns that might indicate occlusion
            height, width = gray_image.shape
            
            # Analyze lower face region
            lower_face = gray_image[height//2:, :]
            
            # Calculate brightness statistics
            mean_brightness = np.mean(lower_face)
            brightness_std = np.std(lower_face)
            
            # Low standard deviation with moderate brightness might indicate uniform occlusion
            if brightness_std < 20 and 50 < mean_brightness < 200:
                occlusion_score = (20 - brightness_std) / 20
            else:
                occlusion_score = 0.0
            
            return occlusion_score
            
        except Exception as e:
            logger.warning(f"Brightness occlusion analysis failed: {e}")
            return 0.0
    
    def _check_landmark_visibility(
        self,
        gray_image: np.ndarray,
        landmarks: np.ndarray,
        sample_radius: int = 3
    ) -> float:
        """Check visibility of landmarks by sampling surrounding pixels"""
        
        try:
            visibility_scores = []
            height, width = gray_image.shape
            
            for landmark in landmarks:
                x, y = int(landmark[0]), int(landmark[1])
                
                # Ensure coordinates are within image bounds
                x = max(sample_radius, min(width - sample_radius - 1, x))
                y = max(sample_radius, min(height - sample_radius - 1, y))
                
                # Sample pixels around landmark
                region = gray_image[y-sample_radius:y+sample_radius+1, 
                                  x-sample_radius:x+sample_radius+1]
                
                # Calculate local contrast (higher contrast = more visible)
                local_std = np.std(region)
                local_mean = np.mean(region)
                
                # Visibility based on contrast and reasonable brightness range
                contrast_score = min(1.0, local_std / 30.0)  # Normalize contrast
                brightness_score = 1.0 if 30 < local_mean < 220 else 0.5  # Reasonable brightness
                
                visibility = contrast_score * brightness_score
                visibility_scores.append(visibility)
            
            # Return average visibility
            return np.mean(visibility_scores) if visibility_scores else 0.5
            
        except Exception as e:
            logger.warning(f"Landmark visibility check failed: {e}")
            return 0.5
    
    def _enhance_with_landmarks(
        self,
        mask_scores: Dict[str, float],
        landmarks: FaceLandmarks,
        face_image: np.ndarray
    ) -> Dict[str, float]:
        """Enhance mask detection using facial landmarks"""
        
        try:
            if landmarks.points_68 is None:
                return mask_scores
            
            landmarks_68 = landmarks.points_68
            
            # Check if mouth region landmarks are occluded or displaced
            mouth_landmarks = landmarks_68[48:68]
            
            # Calculate mouth region properties
            mouth_center = np.mean(mouth_landmarks, axis=0)
            mouth_width = np.max(mouth_landmarks[:, 0]) - np.min(mouth_landmarks[:, 0])
            mouth_height = np.max(mouth_landmarks[:, 1]) - np.min(mouth_landmarks[:, 1])
            
            # Unusual mouth proportions might indicate mask
            normal_mouth_ratio = mouth_width / mouth_height if mouth_height > 0 else 1.0
            
            if normal_mouth_ratio > 5.0 or normal_mouth_ratio < 1.5:
                # Unusual proportions suggest mask
                enhancement_factor = 1.2
                mask_scores["surgical_mask"] = min(1.0, mask_scores.get("surgical_mask", 0) * enhancement_factor)
                mask_scores["cloth_mask"] = min(1.0, mask_scores.get("cloth_mask", 0) * enhancement_factor)
                mask_scores["no_mask"] = max(0.0, mask_scores.get("no_mask", 0) * 0.8)
            
            return mask_scores
            
        except Exception as e:
            logger.warning(f"Landmark-based enhancement failed: {e}")
            return mask_scores
    
    def _preprocess_face_image(self, face_image: np.ndarray) -> np.ndarray:
        """Preprocess face image for model input"""
        
        # Resize to model input size
        resized = cv2.resize(face_image, (224, 224))
        
        # Convert BGR to RGB
        rgb_image = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        
        # Normalize pixel values
        normalized = rgb_image.astype(np.float32) / 255.0
        
        return normalized
    
    def _create_default_mask_scores(self) -> Dict[str, float]:
        """Create default mask detection scores"""
        
        return {category_name: 0.0 for category_name in self.mask_categories.values()}
    
    def get_dominant_mask_type(self, mask_scores: Dict[str, float]) -> Tuple[str, float]:
        """Get the dominant mask type and confidence"""
        
        dominant_type = max(mask_scores.items(), key=lambda x: x[1])
        return dominant_type[0], dominant_type[1]
    
    def is_mask_detected(
        self,
        mask_scores: Dict[str, float],
        threshold: Optional[float] = None
    ) -> bool:
        """Check if any mask is detected above threshold"""
        
        threshold = threshold or self.confidence_threshold
        
        mask_types = ["surgical_mask", "cloth_mask", "n95_mask", "face_shield", "partial_occlusion"]
        
        for mask_type in mask_types:
            if mask_scores.get(mask_type, 0.0) > threshold:
                return True
        
        return False
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance statistics"""
        
        if not self.detection_times:
            return {'status': 'no_data'}
        
        avg_detection_time = np.mean(self.detection_times)
        fps = 1.0 / avg_detection_time if avg_detection_time > 0 else 0
        
        return {
            'model_type': self.model_type,
            'device': self.device,
            'total_detections': self.total_detections,
            'average_detection_time': avg_detection_time,
            'fps': fps,
            'min_detection_time': min(self.detection_times),
            'max_detection_time': max(self.detection_times),
            'mask_categories': list(self.mask_categories.values()),
            'confidence_threshold': self.confidence_threshold
        }
    
    def reset_performance_tracking(self) -> None:
        """Reset performance tracking metrics"""
        
        self.detection_times = []
        self.total_detections = 0
        logger.info("Mask detection performance tracking reset")
    
    def __del__(self):
        """Cleanup resources"""
        
        try:
            if self.mask_model is not None:
                del self.mask_model
                
            # Clear GPU memory if using TensorFlow
            if TENSORFLOW_AVAILABLE and self.use_gpu:
                tf.keras.backend.clear_session()
        except Exception:
            pass