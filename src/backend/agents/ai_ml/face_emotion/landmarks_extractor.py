"""
Face Landmarks Extractor - 68/106 point landmark detection
High-precision facial feature point extraction for detailed analysis
"""

import numpy as np
import cv2
import logging
from typing import Optional, Dict, Any, Tuple
import time

# Dlib imports for landmarks
try:
    import dlib
    DLIB_AVAILABLE = True
except ImportError:
    DLIB_AVAILABLE = False
    logging.warning("Dlib not available. Install with: pip install dlib")

# MediaPipe imports as alternative
try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    logging.warning("MediaPipe not available. Install with: pip install mediapipe")

from .face_emotion_models import FaceLandmarks, LANDMARKS_MODELS

logger = logging.getLogger(__name__)

class FaceLandmarksExtractor:
    """Extract 68 or 106 point facial landmarks"""
    
    def __init__(
        self,
        model_type: str = "dlib_68",
        use_gpu: bool = True,
        model_path: Optional[str] = None
    ):
        """
        Initialize landmarks extractor
        
        Args:
            model_type: Type of landmarks model (dlib_68, dlib_106, mediapipe)
            use_gpu: Whether to use GPU acceleration (MediaPipe only)
            model_path: Custom path to landmarks model file
        """
        
        self.model_type = model_type
        self.use_gpu = use_gpu
        self.model_path = model_path
        
        # Model configuration
        self.model_config = LANDMARKS_MODELS.get(model_type, LANDMARKS_MODELS["dlib_68"])
        
        # Initialize model components
        self.detector = None
        self.predictor = None
        self.mp_face_mesh = None
        self.mp_drawing = None
        
        # Performance tracking
        self.extraction_times = []
        self.total_extractions = 0
        
        logger.info(f"Initialized FaceLandmarksExtractor with model: {model_type}")
    
    async def initialize(self) -> None:
        """Initialize the landmarks detection model"""
        
        try:
            start_time = time.time()
            
            if self.model_type.startswith("dlib"):
                await self._initialize_dlib_model()
            elif self.model_type == "mediapipe":
                await self._initialize_mediapipe_model()
            else:
                raise ValueError(f"Unsupported model type: {self.model_type}")
            
            init_time = time.time() - start_time
            logger.info(f"Landmarks model initialized in {init_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Failed to initialize landmarks model: {e}")
            raise
    
    async def _initialize_dlib_model(self) -> None:
        """Initialize Dlib landmarks model"""
        
        if not DLIB_AVAILABLE:
            raise ImportError("Dlib not available. Install with: pip install dlib")
        
        # Initialize face detector
        self.detector = dlib.get_frontal_face_detector()
        
        # Initialize landmarks predictor
        if self.model_path:
            predictor_path = self.model_path
        else:
            # Default model paths
            if self.model_type == "dlib_68":
                predictor_path = "models/shape_predictor_68_face_landmarks.dat"
            else:  # dlib_106
                predictor_path = "models/shape_predictor_106_face_landmarks.dat"
        
        try:
            self.predictor = dlib.shape_predictor(predictor_path)
            logger.info(f"Loaded Dlib predictor from: {predictor_path}")
        except Exception as e:
            logger.warning(f"Could not load Dlib model from {predictor_path}: {e}")
            logger.info("Using default Dlib face detector only")
    
    async def _initialize_mediapipe_model(self) -> None:
        """Initialize MediaPipe face mesh model"""
        
        if not MEDIAPIPE_AVAILABLE:
            raise ImportError("MediaPipe not available. Install with: pip install mediapipe")
        
        # Initialize MediaPipe Face Mesh
        mp_face_mesh_module = mp.solutions.face_mesh
        self.mp_face_mesh = mp_face_mesh_module.FaceMesh(
            static_image_mode=True,
            max_num_faces=1,
            refine_landmarks=True,  # Get 468 landmarks
            min_detection_confidence=0.5,
            min_tracking_confidence=0.5
        )
        
        self.mp_drawing = mp.solutions.drawing_utils
        
        logger.info("MediaPipe Face Mesh initialized")
    
    async def extract_landmarks(
        self,
        image: np.ndarray,
        face_bbox: Optional[Tuple[int, int, int, int]] = None
    ) -> Optional[FaceLandmarks]:
        """
        Extract facial landmarks from image
        
        Args:
            image: Input image as numpy array (BGR format)
            face_bbox: Optional face bounding box (x1, y1, x2, y2)
            
        Returns:
            FaceLandmarks object or None if extraction fails
        """
        
        start_time = time.time()
        
        try:
            if self.model_type.startswith("dlib"):
                landmarks = await self._extract_dlib_landmarks(image, face_bbox)
            elif self.model_type == "mediapipe":
                landmarks = await self._extract_mediapipe_landmarks(image)
            else:
                raise ValueError(f"Unsupported model type: {self.model_type}")
            
            # Update performance tracking
            extraction_time = time.time() - start_time
            self.extraction_times.append(extraction_time)
            self.total_extractions += 1
            
            if landmarks:
                logger.debug(f"Landmarks extracted in {extraction_time:.3f}s")
            
            return landmarks
            
        except Exception as e:
            logger.error(f"Landmarks extraction failed: {e}")
            return None
    
    async def _extract_dlib_landmarks(
        self,
        image: np.ndarray,
        face_bbox: Optional[Tuple[int, int, int, int]] = None
    ) -> Optional[FaceLandmarks]:
        """Extract landmarks using Dlib"""
        
        if not self.detector or not self.predictor:
            logger.warning("Dlib model not properly initialized")
            return None
        
        try:
            # Convert to grayscale for Dlib
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            
            # Detect faces if no bbox provided
            if face_bbox is None:
                faces = self.detector(gray)
                if len(faces) == 0:
                    return None
                # Use first detected face
                face_rect = faces[0]
            else:
                # Convert bbox to dlib rectangle
                x1, y1, x2, y2 = face_bbox
                face_rect = dlib.rectangle(x1, y1, x2, y2)
            
            # Extract landmarks
            landmarks = self.predictor(gray, face_rect)
            
            # Convert to numpy array
            points = np.array([[p.x, p.y] for p in landmarks.parts()])
            
            # Determine landmarks type and confidence
            num_points = len(points)
            if num_points == 68:
                landmarks_type = "68"
            elif num_points == 106:
                landmarks_type = "106"
            else:
                logger.warning(f"Unexpected number of landmarks: {num_points}")
                return None
            
            # Calculate confidence based on landmark quality
            confidence = self._calculate_landmarks_confidence(points, image.shape[:2])
            
            # Create FaceLandmarks object
            face_landmarks = FaceLandmarks(
                landmarks_type=landmarks_type,
                confidence=confidence
            )
            
            if landmarks_type == "68":
                face_landmarks.points_68 = points
            else:
                face_landmarks.points_106 = points
            
            return face_landmarks
            
        except Exception as e:
            logger.error(f"Dlib landmarks extraction failed: {e}")
            return None
    
    async def _extract_mediapipe_landmarks(
        self,
        image: np.ndarray
    ) -> Optional[FaceLandmarks]:
        """Extract landmarks using MediaPipe"""
        
        if not self.mp_face_mesh:
            logger.warning("MediaPipe model not properly initialized")
            return None
        
        try:
            # Convert BGR to RGB for MediaPipe
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Process image
            results = self.mp_face_mesh.process(rgb_image)
            
            if not results.multi_face_landmarks:
                return None
            
            # Get first face landmarks (468 points total)
            face_landmarks_mp = results.multi_face_landmarks[0]
            
            # Convert to numpy array and scale to image coordinates
            height, width = image.shape[:2]
            landmarks_468 = np.array([
                [lm.x * width, lm.y * height] 
                for lm in face_landmarks_mp.landmark
            ])
            
            # Convert 468 points to 68 standard points (subset mapping)
            landmarks_68 = self._map_468_to_68_landmarks(landmarks_468)
            
            # Calculate confidence
            confidence = self._calculate_landmarks_confidence(landmarks_68, (height, width))
            
            # Create FaceLandmarks object
            face_landmarks = FaceLandmarks(
                points_68=landmarks_68,
                landmarks_type="68",
                confidence=confidence
            )
            
            return face_landmarks
            
        except Exception as e:
            logger.error(f"MediaPipe landmarks extraction failed: {e}")
            return None
    
    def _map_468_to_68_landmarks(self, landmarks_468: np.ndarray) -> np.ndarray:
        """Map 468 MediaPipe landmarks to standard 68 landmarks"""
        
        # MediaPipe to 68-point landmark mapping
        # This is a simplified mapping - in practice, a more sophisticated mapping would be used
        mp_to_68_mapping = [
            # Jaw line (17 points: 0-16)
            172, 136, 150, 149, 176, 148, 152, 377, 400, 378, 379, 365, 397, 288, 361, 323, 454,
            
            # Right eyebrow (5 points: 17-21) 
            46, 53, 52, 65, 55,
            
            # Left eyebrow (5 points: 22-26)
            276, 283, 282, 295, 285,
            
            # Nose (9 points: 27-35)
            168, 8, 9, 10, 151, 195, 197, 196, 3,
            
            # Right eye (6 points: 36-41)
            33, 7, 163, 144, 145, 153,
            
            # Left eye (6 points: 42-47) 
            362, 398, 384, 385, 386, 387,
            
            # Mouth outer (12 points: 48-59)
            61, 146, 91, 181, 84, 17, 314, 405, 320, 307, 375, 321,
            
            # Mouth inner (8 points: 60-67)
            78, 95, 88, 178, 87, 14, 317, 402
        ]
        
        # Extract corresponding landmarks
        landmarks_68 = np.array([landmarks_468[idx] for idx in mp_to_68_mapping])
        
        return landmarks_68
    
    def _calculate_landmarks_confidence(
        self, 
        landmarks: np.ndarray, 
        image_shape: Tuple[int, int]
    ) -> float:
        """Calculate confidence score for extracted landmarks"""
        
        try:
            height, width = image_shape
            
            # Check if landmarks are within image bounds
            x_coords = landmarks[:, 0]
            y_coords = landmarks[:, 1]
            
            x_valid = np.all((x_coords >= 0) & (x_coords <= width))
            y_valid = np.all((y_coords >= 0) & (y_coords <= height))
            
            if not (x_valid and y_valid):
                return 0.0
            
            # Calculate landmark spread (higher spread = more confident detection)
            x_range = np.max(x_coords) - np.min(x_coords)
            y_range = np.max(y_coords) - np.min(y_coords)
            
            # Normalize by image size
            x_spread = x_range / width
            y_spread = y_range / height
            
            # Overall spread score
            spread_score = min(1.0, (x_spread + y_spread) / 0.5)  # Target 0.25 spread each
            
            # Check landmark consistency (detect obvious errors)
            consistency_score = self._check_landmark_consistency(landmarks)
            
            # Combine scores
            confidence = (spread_score * 0.6 + consistency_score * 0.4)
            
            return confidence
            
        except Exception as e:
            logger.warning(f"Confidence calculation failed: {e}")
            return 0.5  # Default medium confidence
    
    def _check_landmark_consistency(self, landmarks: np.ndarray) -> float:
        """Check if landmarks form a consistent face structure"""
        
        try:
            if len(landmarks) < 68:
                return 0.5
            
            # Check basic face structure constraints
            # (This is a simplified check - more sophisticated validation could be added)
            
            # Eyes should be horizontally aligned (roughly)
            if len(landmarks) >= 68:
                left_eye_center = np.mean(landmarks[36:42], axis=0)  # Left eye
                right_eye_center = np.mean(landmarks[42:48], axis=0)  # Right eye
                
                # Check if eyes are roughly at same height
                eye_height_diff = abs(left_eye_center[1] - right_eye_center[1])
                eye_distance = np.linalg.norm(left_eye_center - right_eye_center)
                
                if eye_distance > 0:
                    height_consistency = 1.0 - min(1.0, eye_height_diff / (eye_distance * 0.3))
                else:
                    height_consistency = 0.0
                
                # Nose should be between eyes (roughly)
                nose_tip = landmarks[30] if len(landmarks) > 30 else landmarks[0]  # Nose tip or fallback
                nose_x_ratio = (nose_tip[0] - right_eye_center[0]) / (left_eye_center[0] - right_eye_center[0])
                
                # Nose should be roughly in the middle (0.3 to 0.7 is reasonable)
                nose_consistency = 1.0 - min(1.0, abs(nose_x_ratio - 0.5) / 0.5)
                
                return (height_consistency + nose_consistency) / 2.0
            
            return 0.7  # Default good consistency if can't check
            
        except Exception as e:
            logger.warning(f"Consistency check failed: {e}")
            return 0.5
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance statistics"""
        
        if not self.extraction_times:
            return {'status': 'no_data'}
        
        avg_extraction_time = np.mean(self.extraction_times)
        fps = 1.0 / avg_extraction_time if avg_extraction_time > 0 else 0
        
        return {
            'model_type': self.model_type,
            'model_config': self.model_config,
            'total_extractions': self.total_extractions,
            'average_extraction_time': avg_extraction_time,
            'fps': fps,
            'min_extraction_time': min(self.extraction_times),
            'max_extraction_time': max(self.extraction_times),
            'landmarks_points': self.model_config['points']
        }
    
    def reset_performance_tracking(self) -> None:
        """Reset performance tracking metrics"""
        
        self.extraction_times = []
        self.total_extractions = 0
        logger.info("Landmarks extraction performance tracking reset")
    
    def visualize_landmarks(
        self,
        image: np.ndarray,
        landmarks: FaceLandmarks,
        color: Tuple[int, int, int] = (0, 255, 0)
    ) -> np.ndarray:
        """
        Visualize landmarks on image
        
        Args:
            image: Input image
            landmarks: FaceLandmarks object
            color: Color for landmarks (BGR format)
            
        Returns:
            Image with landmarks drawn
        """
        
        try:
            result_image = image.copy()
            
            # Get landmarks points
            if landmarks.points_68 is not None:
                points = landmarks.points_68
            elif landmarks.points_106 is not None:
                points = landmarks.points_106
            else:
                return result_image
            
            # Draw landmarks
            for point in points:
                x, y = int(point[0]), int(point[1])
                cv2.circle(result_image, (x, y), 2, color, -1)
            
            # Draw connections for 68-point landmarks
            if landmarks.landmarks_type == "68" and landmarks.points_68 is not None:
                self._draw_68_landmark_connections(result_image, landmarks.points_68, color)
            
            return result_image
            
        except Exception as e:
            logger.error(f"Landmarks visualization failed: {e}")
            return image
    
    def _draw_68_landmark_connections(
        self,
        image: np.ndarray,
        landmarks: np.ndarray,
        color: Tuple[int, int, int]
    ) -> None:
        """Draw connections between 68 landmarks"""
        
        # Define connections for different face parts
        connections = [
            # Jaw line
            list(range(0, 16)),
            # Right eyebrow
            list(range(17, 21)),
            # Left eyebrow  
            list(range(22, 26)),
            # Nose bridge
            list(range(27, 30)),
            # Nose base
            list(range(31, 35)),
            # Right eye
            list(range(36, 41)) + [36],  # Close the loop
            # Left eye
            list(range(42, 47)) + [42],  # Close the loop
            # Outer mouth
            list(range(48, 59)) + [48],  # Close the loop
            # Inner mouth
            list(range(60, 67)) + [60]   # Close the loop
        ]
        
        # Draw connections
        for connection_group in connections:
            for i in range(len(connection_group) - 1):
                pt1 = tuple(landmarks[connection_group[i]].astype(int))
                pt2 = tuple(landmarks[connection_group[i + 1]].astype(int))
                cv2.line(image, pt1, pt2, color, 1)
    
    def __del__(self):
        """Cleanup resources"""
        
        try:
            # Cleanup MediaPipe resources
            if self.mp_face_mesh:
                self.mp_face_mesh.close()
        except Exception:
            pass