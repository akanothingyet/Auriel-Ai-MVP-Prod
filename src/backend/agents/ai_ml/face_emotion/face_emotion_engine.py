"""
Face Emotion Engine - Main orchestrator for advanced face and emotion analysis
Combines InsightFace, DeepFace, landmarks, 3D reconstruction, and mask detection
Checkpoint 9.5: Complete face emotion intelligence system
"""

import numpy as np
import cv2
import logging
from typing import List, Dict, Any, Optional, Tuple, Union
import time
import asyncio
from datetime import datetime
from pathlib import Path

from .face_emotion_models import (
    FaceEmotionRequest,
    FaceEmotionResult,
    BatchFaceEmotionResult,
    FaceDetection,
    EmotionAnalysis,
    FaceLandmarks,
    Face3DReconstruction,
    EmotionCategory,
    FaceQuality
)

from .face_detection_engine import FaceDetectionEngine
from .emotion_analysis_engine import EmotionAnalysisEngine  
from .landmarks_extractor import FaceLandmarksExtractor
from .face_3d_reconstructor import Face3DReconstructor
from .mask_detector import MaskDetector

# Import GPU configuration
from ....core.config.gpu_config import get_gpu_config_manager, get_ai_system_config

logger = logging.getLogger(__name__)

class FaceEmotionEngine:
    """
    Complete face and emotion analysis system
    
    Integrates:
    - InsightFace for 99.83% accuracy face detection
    - DeepFace for 7-category emotion analysis
    - 68/106 point facial landmarks extraction
    - 3D face reconstruction capability
    - Mask detection support
    - Real-time emotion tracking
    """
    
    def __init__(
        self,
        face_model: str = "buffalo_l",
        emotion_model: str = "VGG-Face", 
        landmarks_model: str = "dlib_68",
        use_gpu: bool = True,
        enable_3d_reconstruction: bool = False,
        enable_mask_detection: bool = True,
        real_time_mode: bool = False
    ):
        """
        Initialize complete face emotion analysis engine
        
        Args:
            face_model: InsightFace model variant
            emotion_model: DeepFace model variant
            landmarks_model: Landmarks extraction model
            use_gpu: Whether to use GPU acceleration
            enable_3d_reconstruction: Enable 3D face reconstruction
            enable_mask_detection: Enable mask detection
            real_time_mode: Optimize for real-time processing
        """
        
        self.face_model = face_model
        self.emotion_model = emotion_model
        self.landmarks_model = landmarks_model
        self.enable_3d_reconstruction = enable_3d_reconstruction
        self.enable_mask_detection = enable_mask_detection
        self.real_time_mode = real_time_mode
        
        # GPU configuration management
        self.gpu_manager = get_gpu_config_manager()
        self.gpu_config = get_ai_system_config('face_detection')
        self.use_gpu = use_gpu and self.gpu_manager.is_gpu_available()
        
        if self.use_gpu:
            logger.info(f"Face emotion engine using GPU: {self.gpu_manager.get_device()}")
        else:
            logger.info("Face emotion engine using CPU")
            
        # Apply GPU memory optimizations
        if self.use_gpu:
            self.gpu_manager.apply_memory_optimizations()
        
        # Core engines
        self.face_detector = None
        self.emotion_analyzer = None
        self.landmarks_extractor = None
        self.face_3d_reconstructor = None
        self.mask_detector = None
        
        # Performance tracking
        self.processing_times = []
        self.total_processed = 0
        self.initialization_time = 0.0
        
        # Real-time tracking
        self.face_tracking_data = {}  # Track faces across frames
        self.emotion_history = {}     # Track emotion stability
        
        logger.info(f"Initialized FaceEmotionEngine - Face: {face_model}, "
                   f"Emotion: {emotion_model}, Real-time: {real_time_mode}")
    
    async def initialize(self) -> None:
        """Initialize all sub-engines"""
        
        try:
            init_start = time.time()
            logger.info("Initializing Face & Emotion Analysis Engine...")
            
            # Initialize core engines in parallel for faster startup
            init_tasks = []
            
            # Face detection engine (required)
            self.face_detector = FaceDetectionEngine(
                model_name=self.face_model,
                use_gpu=self.use_gpu,
                det_thresh=0.5 if self.real_time_mode else 0.3
            )
            init_tasks.append(self.face_detector.initialize())
            
            # Emotion analysis engine (required)
            self.emotion_analyzer = EmotionAnalysisEngine(
                model_name=self.emotion_model,
                use_gpu=self.use_gpu,
                batch_size=16 if self.real_time_mode else 8
            )
            init_tasks.append(self.emotion_analyzer.initialize())
            
            # Landmarks extractor (required)
            self.landmarks_extractor = FaceLandmarksExtractor(
                model_type=self.landmarks_model,
                use_gpu=self.use_gpu
            )
            init_tasks.append(self.landmarks_extractor.initialize())
            
            # Optional components
            if self.enable_3d_reconstruction:
                self.face_3d_reconstructor = Face3DReconstructor(
                    use_gpu=self.use_gpu,
                    detail_level="basic" if self.real_time_mode else "standard"
                )
                init_tasks.append(self.face_3d_reconstructor.initialize())
            
            if self.enable_mask_detection:
                self.mask_detector = MaskDetector(
                    use_gpu=self.use_gpu,
                    confidence_threshold=0.6 if self.real_time_mode else 0.5
                )
                init_tasks.append(self.mask_detector.initialize())
            
            # Initialize all engines in parallel
            await asyncio.gather(*init_tasks)
            
            self.initialization_time = time.time() - init_start
            logger.info(f"Face & Emotion Engine initialized in {self.initialization_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Failed to initialize Face & Emotion Engine: {e}")
            raise
    
    async def analyze_face_emotion(
        self,
        request: FaceEmotionRequest
    ) -> Union[FaceEmotionResult, List[FaceEmotionResult], BatchFaceEmotionResult]:
        """
        Comprehensive face and emotion analysis
        
        Args:
            request: Analysis configuration and input data
            
        Returns:
            Analysis results based on input type
        """
        
        start_time = time.time()
        
        try:
            # Validate engines are initialized
            if not self._engines_ready():
                raise RuntimeError("Engines not initialized. Call initialize() first.")
            
            # Route to appropriate analysis method
            if request.video_path:
                return await self._analyze_video(request)
            elif request.image_path:
                return await self._analyze_image_file(request)
            elif request.frame_data is not None:
                return await self._analyze_frame(request)
            else:
                raise ValueError("No valid input provided in request")
                
        except Exception as e:
            logger.error(f"Face emotion analysis failed: {e}")
            raise
    
    async def _analyze_frame(self, request: FaceEmotionRequest) -> List[FaceEmotionResult]:
        """Analyze single frame for faces and emotions"""
        
        try:
            frame = request.frame_data
            
            # Step 1: Detect faces
            face_detections = await self.face_detector.detect_faces(
                frame,
                min_face_size=request.min_face_size,
                max_faces=request.max_faces_per_frame
            )
            
            if not face_detections:
                logger.debug("No faces detected in frame")
                return []
            
            # Step 2: Process each detected face
            results = []
            
            for face_detection in face_detections:
                try:
                    result = await self._analyze_single_face(
                        frame, face_detection, request
                    )
                    if result:
                        results.append(result)
                        
                except Exception as e:
                    logger.error(f"Failed to analyze face {face_detection.face_id}: {e}")
                    continue
            
            # Update performance tracking
            processing_time = time.time() - time.time()  # Will be set properly in calling function
            self.total_processed += len(results)
            
            return results
            
        except Exception as e:
            logger.error(f"Frame analysis failed: {e}")
            return []
    
    async def _analyze_single_face(
        self,
        frame: np.ndarray,
        face_detection: FaceDetection,
        request: FaceEmotionRequest
    ) -> Optional[FaceEmotionResult]:
        """Analyze a single detected face comprehensively"""
        
        try:
            # Extract face region
            x1, y1, x2, y2 = face_detection.bbox
            face_crop = frame[y1:y2, x1:x2]
            
            if face_crop.size == 0:
                logger.warning(f"Empty face crop for {face_detection.face_id}")
                return None
            
            # Initialize analysis components
            emotion_analysis = None
            landmarks = None
            reconstruction_3d = None
            mask_detection = None
            
            # Step 1: Emotion analysis (required)
            if request.detect_emotions:
                # Track emotion stability if in real-time mode
                previous_emotions = None
                if self.real_time_mode and face_detection.face_id in self.emotion_history:
                    previous_emotions = self.emotion_history[face_detection.face_id]
                
                emotion_analysis = await self.emotion_analyzer.analyze_emotion(
                    face_crop,
                    track_stability=self.real_time_mode,
                    previous_emotions=previous_emotions
                )
                
                # Update emotion history for tracking
                if self.real_time_mode and emotion_analysis:
                    self.emotion_history[face_detection.face_id] = emotion_analysis.emotions
            
            # Step 2: Landmarks extraction
            if request.extract_landmarks:
                landmarks = await self.landmarks_extractor.extract_landmarks(
                    frame, face_detection.bbox
                )
            
            # Step 3: 3D reconstruction (if enabled and landmarks available)
            if (request.enable_3d_reconstruction and 
                self.enable_3d_reconstruction and 
                self.face_3d_reconstructor and
                landmarks):
                
                reconstruction_3d = await self.face_3d_reconstructor.reconstruct_face_3d(
                    face_crop, landmarks, face_detection.bbox
                )
            
            # Step 4: Mask detection (if enabled)
            if request.detect_masks and self.enable_mask_detection and self.mask_detector:
                mask_scores = await self.mask_detector.detect_mask(face_crop, landmarks)
                mask_detection = mask_scores
            
            # Create comprehensive result
            result = FaceEmotionResult(
                face_detection=face_detection,
                emotion_analysis=emotion_analysis or self._create_default_emotion_analysis(),
                landmarks=landmarks,
                reconstruction_3d=reconstruction_3d,
                mask_detection=mask_detection,
                frame_width=frame.shape[1],
                frame_height=frame.shape[0],
                processing_time=0.0,  # Will be updated by caller
                total_faces_in_frame=1  # Will be updated by caller
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Single face analysis failed: {e}")
            return None
    
    async def _analyze_image_file(self, request: FaceEmotionRequest) -> List[FaceEmotionResult]:
        """Analyze faces in image file"""
        
        try:
            # Load image
            if not Path(request.image_path).exists():
                raise FileNotFoundError(f"Image file not found: {request.image_path}")
            
            image = cv2.imread(request.image_path)
            if image is None:
                raise ValueError(f"Could not load image: {request.image_path}")
            
            # Create frame request
            frame_request = FaceEmotionRequest(
                frame_data=image,
                detect_faces=request.detect_faces,
                detect_emotions=request.detect_emotions,
                extract_landmarks=request.extract_landmarks,
                enable_3d_reconstruction=request.enable_3d_reconstruction,
                detect_masks=request.detect_masks,
                min_face_size=request.min_face_size,
                min_confidence=request.min_confidence,
                max_faces_per_frame=request.max_faces_per_frame
            )
            
            # Analyze frame
            results = await self._analyze_frame(frame_request)
            
            return results
            
        except Exception as e:
            logger.error(f"Image file analysis failed: {e}")
            return []
    
    async def _analyze_video(self, request: FaceEmotionRequest) -> BatchFaceEmotionResult:
        """Analyze faces in video file"""
        
        try:
            if not Path(request.video_path).exists():
                raise FileNotFoundError(f"Video file not found: {request.video_path}")
            
            # Open video
            cap = cv2.VideoCapture(request.video_path)
            if not cap.isOpened():
                raise ValueError(f"Could not open video: {request.video_path}")
            
            # Get video properties
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = cap.get(cv2.CAP_PROP_FPS)
            
            # Process video frames
            frame_results = []
            frame_number = 0
            total_faces_detected = 0
            
            logger.info(f"Processing video with {total_frames} frames at {fps} FPS")
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                
                try:
                    # Create frame request
                    frame_request = FaceEmotionRequest(
                        frame_data=frame,
                        detect_faces=request.detect_faces,
                        detect_emotions=request.detect_emotions,
                        extract_landmarks=request.extract_landmarks,
                        enable_3d_reconstruction=request.enable_3d_reconstruction,
                        detect_masks=request.detect_masks,
                        min_face_size=request.min_face_size,
                        min_confidence=request.min_confidence,
                        max_faces_per_frame=request.max_faces_per_frame
                    )
                    
                    # Analyze frame
                    frame_start = time.time()
                    face_results = await self._analyze_frame(frame_request)
                    frame_time = time.time() - frame_start
                    
                    # Update frame metadata
                    for result in face_results:
                        result.frame_number = frame_number
                        result.timestamp = frame_number / fps
                        result.processing_time = frame_time / len(face_results) if face_results else 0
                        result.total_faces_in_frame = len(face_results)
                    
                    frame_results.append(face_results)
                    total_faces_detected += len(face_results)
                    
                    # Progress logging
                    if frame_number % 100 == 0:
                        logger.info(f"Processed {frame_number}/{total_frames} frames, "
                                   f"found {total_faces_detected} faces")
                    
                    frame_number += 1
                    
                except Exception as e:
                    logger.error(f"Failed to process frame {frame_number}: {e}")
                    frame_results.append([])  # Empty result for failed frame
                    frame_number += 1
                    continue
            
            cap.release()
            
            # Calculate aggregated statistics
            processing_time = sum(self.processing_times[-frame_number:]) if self.processing_times else 0
            fps_processed = frame_number / processing_time if processing_time > 0 else 0
            
            # Create batch result
            batch_result = BatchFaceEmotionResult(
                video_path=request.video_path,
                total_frames=frame_number,
                total_faces_detected=total_faces_detected,
                frame_results=frame_results,
                processing_time=processing_time,
                fps_processed=fps_processed,
                model_versions=self._get_model_versions()
            )
            
            # Calculate aggregated metrics
            batch_result.average_confidence = self._calculate_average_confidence(frame_results)
            batch_result.emotion_distribution = self._calculate_emotion_distribution(frame_results)
            batch_result.quality_distribution = self._calculate_quality_distribution(frame_results)
            
            logger.info(f"Video analysis completed: {total_faces_detected} faces in {frame_number} frames")
            
            return batch_result
            
        except Exception as e:
            logger.error(f"Video analysis failed: {e}")
            raise
    
    def _engines_ready(self) -> bool:
        """Check if required engines are initialized"""
        
        required_ready = (
            self.face_detector is not None and
            self.emotion_analyzer is not None and
            self.landmarks_extractor is not None
        )
        
        optional_ready = True
        if self.enable_3d_reconstruction:
            optional_ready &= self.face_3d_reconstructor is not None
        
        if self.enable_mask_detection:
            optional_ready &= self.mask_detector is not None
        
        return required_ready and optional_ready
    
    def _create_default_emotion_analysis(self) -> EmotionAnalysis:
        """Create default emotion analysis"""
        
        emotions = {cat: 0.0 for cat in EmotionCategory}
        emotions[EmotionCategory.NEUTRAL] = 1.0
        
        return EmotionAnalysis(
            emotions=emotions,
            dominant_emotion=EmotionCategory.NEUTRAL,
            emotion_confidence=1.0,
            emotion_stability=0.0,
            emotion_intensity=0.0,
            analysis_model="default",
            analysis_time=0.0
        )
    
    def _get_model_versions(self) -> Dict[str, str]:
        """Get version information for all models"""
        
        versions = {
            'face_detector': self.face_model,
            'emotion_analyzer': self.emotion_model,
            'landmarks_extractor': self.landmarks_model
        }
        
        if self.enable_3d_reconstruction:
            versions['face_3d_reconstructor'] = 'custom_3dmm'
        
        if self.enable_mask_detection:
            versions['mask_detector'] = 'rule_based'
        
        return versions
    
    def _calculate_average_confidence(self, frame_results: List[List[FaceEmotionResult]]) -> float:
        """Calculate average detection confidence across all frames"""
        
        confidences = []
        for frame in frame_results:
            for result in frame:
                confidences.append(result.face_detection.confidence)
        
        return np.mean(confidences) if confidences else 0.0
    
    def _calculate_emotion_distribution(
        self, 
        frame_results: List[List[FaceEmotionResult]]
    ) -> Dict[EmotionCategory, float]:
        """Calculate emotion distribution across all detections"""
        
        emotion_counts = {cat: 0 for cat in EmotionCategory}
        total_detections = 0
        
        for frame in frame_results:
            for result in frame:
                if result.emotion_analysis:
                    emotion_counts[result.emotion_analysis.dominant_emotion] += 1
                    total_detections += 1
        
        if total_detections > 0:
            return {cat: count / total_detections for cat, count in emotion_counts.items()}
        else:
            return {cat: 0.0 for cat in EmotionCategory}
    
    def _calculate_quality_distribution(
        self, 
        frame_results: List[List[FaceEmotionResult]]
    ) -> Dict[FaceQuality, int]:
        """Calculate face quality distribution"""
        
        quality_counts = {qual: 0 for qual in FaceQuality}
        
        for frame in frame_results:
            for result in frame:
                quality_counts[result.face_detection.quality_level] += 1
        
        return quality_counts
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get comprehensive performance metrics"""
        
        metrics = {
            'engine_config': {
                'face_model': self.face_model,
                'emotion_model': self.emotion_model,
                'landmarks_model': self.landmarks_model,
                'use_gpu': self.use_gpu,
                'real_time_mode': self.real_time_mode,
                'enable_3d_reconstruction': self.enable_3d_reconstruction,
                'enable_mask_detection': self.enable_mask_detection
            },
            'initialization_time': self.initialization_time,
            'total_processed': self.total_processed
        }
        
        # Add individual engine metrics
        if self.face_detector:
            metrics['face_detection'] = self.face_detector.get_performance_metrics()
        
        if self.emotion_analyzer:
            metrics['emotion_analysis'] = self.emotion_analyzer.get_performance_metrics()
        
        if self.landmarks_extractor:
            metrics['landmarks_extraction'] = self.landmarks_extractor.get_performance_metrics()
        
        if self.face_3d_reconstructor:
            metrics['face_3d_reconstruction'] = self.face_3d_reconstructor.get_performance_metrics()
        
        if self.mask_detector:
            metrics['mask_detection'] = self.mask_detector.get_performance_metrics()
        
        # Calculate overall performance
        if self.processing_times:
            avg_processing_time = np.mean(self.processing_times)
            metrics['overall_fps'] = 1.0 / avg_processing_time if avg_processing_time > 0 else 0
            metrics['average_processing_time'] = avg_processing_time
        
        return metrics
    
    def reset_performance_tracking(self) -> None:
        """Reset performance tracking for all engines"""
        
        self.processing_times = []
        self.total_processed = 0
        
        if self.face_detector:
            self.face_detector.reset_performance_tracking()
        
        if self.emotion_analyzer:
            self.emotion_analyzer.reset_performance_tracking()
        
        if self.landmarks_extractor:
            self.landmarks_extractor.reset_performance_tracking()
        
        if self.face_3d_reconstructor:
            self.face_3d_reconstructor.reset_performance_tracking()
        
        if self.mask_detector:
            self.mask_detector.reset_performance_tracking()
        
        logger.info("All performance tracking reset")
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        
        return {
            'version': '1.0.0',
            'checkpoint': '9.5',
            'engines_initialized': self._engines_ready(),
            'capabilities': {
                'face_detection': True,
                'emotion_analysis': True, 
                'landmarks_extraction': True,
                '3d_reconstruction': self.enable_3d_reconstruction,
                'mask_detection': self.enable_mask_detection,
                'real_time_processing': self.real_time_mode
            },
            'model_info': {
                'face_detector': self.face_detector.get_model_info() if self.face_detector else None,
                'emotion_analyzer': self.emotion_analyzer.get_model_info() if self.emotion_analyzer else None,
                'landmarks_extractor': self.landmarks_extractor.model_config if self.landmarks_extractor else None
            }
        }
    
    def __del__(self):
        """Cleanup resources"""
        
        try:
            # Clear tracking data
            self.face_tracking_data.clear()
            self.emotion_history.clear()
            
            logger.info("FaceEmotionEngine cleanup completed")
        except Exception:
            pass