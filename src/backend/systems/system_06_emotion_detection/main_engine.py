"""
Emotion Detection Engine (System 06) - New Modular Architecture
==============================================================

Advanced emotion detection system using DeepFace with comprehensive
facial expression analysis, viral content scoring, and emotion tracking.

Features:
- DeepFace integration for accurate emotion detection
- Support for 7 basic emotions: angry, disgust, fear, happy, sad, surprise, neutral
- Frame-by-frame video processing with configurable skipping
- Emotion summaries and viral content analysis
- CPU and GPU support with graceful fallbacks
- Comprehensive error handling and monitoring
"""

import cv2
import numpy as np
import logging
import time
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
import yaml
import statistics
from collections import defaultdict, Counter

# Import base engine and models
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult
# Import models with absolute path fallback
import importlib.util
import sys
from pathlib import Path

try:
    from .models import (
        EmotionResult, DetectedEmotion, EmotionSummary, VideoEmotionResult, 
        EmotionConfig, FaceCoordinates, EmotionProbabilities, EmotionType,
        calculate_emotion_transitions, analyze_emotion_peaks
    )
except ImportError:
    # Direct module loading fallback
    models_path = Path(__file__).parent / "models.py"
    spec = importlib.util.spec_from_file_location("system_06_models", models_path)
    models_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(models_module)
    
    EmotionResult = models_module.EmotionResult
    DetectedEmotion = models_module.DetectedEmotion
    EmotionSummary = models_module.EmotionSummary
    VideoEmotionResult = models_module.VideoEmotionResult
    EmotionConfig = models_module.EmotionConfig
    FaceCoordinates = models_module.FaceCoordinates
    EmotionProbabilities = models_module.EmotionProbabilities
    EmotionType = models_module.EmotionType
    calculate_emotion_transitions = models_module.calculate_emotion_transitions
    analyze_emotion_peaks = models_module.analyze_emotion_peaks

logger = logging.getLogger(__name__)


class EmotionDetectionEngine(BaseAIEngine):
    """
    System 06: Emotion Detection Engine
    
    Advanced emotion detection using DeepFace with comprehensive analysis
    of facial expressions in video content. Provides emotion tracking,
    viral content scoring, and detailed emotion analytics.
    
    Features:
    - DeepFace emotion detection with fallback modes
    - Real-time video processing with configurable frame skipping
    - Viral content analysis and scoring
    - Emotion transition tracking
    - Peak emotion detection
    - Comprehensive error handling
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Emotion Detection Engine
        
        Args:
            config: Optional configuration dictionary
        """
        # Load system configuration
        config_path = Path(__file__).parent / 'system_config.yaml'
        if config_path.exists():
            with open(config_path, 'r') as f:
                system_config = yaml.safe_load(f)
        else:
            system_config = {}
        
        # Merge with provided config
        if config:
            system_config.update(config)
        
        # Initialize base engine
        super().__init__(
            engine_name="Emotion Detection Engine",
            config=system_config,
            enable_metrics=True
        )
        
        # System identification
        self.system_id = "06"
        self.system_name = "Emotion Detection Engine"
        self.version = "1.0.0"
        self.system_type = "emotion_analysis"
        
        # Emotion detection parameters
        self.confidence_threshold = self.get_config('processing.confidence_threshold', 0.5)
        self.frame_skip = self.get_config('processing.frame_skip', 5)
        self.max_faces_per_frame = self.get_config('processing.max_faces_per_frame', 10)
        
        # DeepFace configuration
        self.detector_backend = self.get_config('emotions.face_detection.detector_backend', 'opencv')
        self.model_name = self.get_config('models.primary.model_name', 'VGG-Face')
        self.enforce_detection = self.get_config('emotions.face_detection.enforce_detection', False)
        
        # Viral analysis configuration
        self.viral_weights = self.get_config('emotions.viral_weights', {
            'happy': 0.8, 'surprise': 0.9, 'fear': 0.6, 'angry': 0.7,
            'sad': 0.3, 'disgust': 0.5, 'neutral': 0.1
        })
        
        # Model references
        self.deepface_available = False
        self.fallback_cascade = None
        
        # Performance settings
        self.performance_config = self.get_config('performance', {})
        self.resize_width = self.performance_config.get('frame_resize_width', 640)
        self.max_frames = self.performance_config.get('max_frames_to_process', 300)
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
    
    async def _load_model(self) -> bool:
        """Load DeepFace model and initialize fallback systems"""
        try:
            # Try to load DeepFace
            try:
                from deepface import DeepFace
                
                # Test DeepFace with a dummy image to ensure it's working
                dummy_img = np.zeros((100, 100, 3), dtype=np.uint8)
                dummy_img.fill(128)  # Gray image
                
                # Perform a test analysis to load models
                test_result = DeepFace.analyze(
                    img_path=dummy_img,
                    actions=['emotion'],
                    detector_backend=self.detector_backend,
                    enforce_detection=False,
                    silent=True
                )
                
                self.deepface_available = True
                self.model = DeepFace  # Store reference to DeepFace
                logger.info("DeepFace emotion detection model loaded successfully")
                
                return True
                
            except ImportError as e:
                logger.warning(f"DeepFace not available: {e}")
                return await self._load_fallback_model()
            except Exception as e:
                logger.warning(f"DeepFace initialization failed: {e}")
                return await self._load_fallback_model()
        
        except Exception as e:
            logger.error(f"Failed to load emotion detection models: {e}")
            return False
    
    async def _load_fallback_model(self) -> bool:
        """Load fallback emotion detection using OpenCV"""
        try:
            # Load Haar cascade for face detection
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.fallback_cascade = cv2.CascadeClassifier(cascade_path)
            
            if self.fallback_cascade.empty():
                logger.error("Failed to load Haar cascade classifier")
                return False
            
            self.model = self.fallback_cascade
            logger.info("Fallback emotion detection (OpenCV cascade) loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to load fallback model: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input through emotion detection
        
        Args:
            input_data: Video path or configuration dictionary
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult with emotion analysis results
        """
        start_time = time.time()
        
        try:
            # Parse input data
            if isinstance(input_data, str):
                video_path = input_data
                config = EmotionConfig()
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path')
                if not video_path:
                    return ProcessingResult(
                        success=False,
                        error="No video_path provided in input_data"
                    )
                
                # Create emotion config from input
                config = EmotionConfig(
                    confidence_threshold=input_data.get('confidence_threshold', self.confidence_threshold),
                    frame_skip=input_data.get('frame_skip', self.frame_skip),
                    max_faces_per_frame=input_data.get('max_faces_per_frame', self.max_faces_per_frame),
                    detector_backend=input_data.get('detector_backend', self.detector_backend),
                    model_name=input_data.get('model_name', self.model_name),
                    include_probabilities=input_data.get('include_probabilities', True),
                    include_coordinates=input_data.get('include_coordinates', True),
                    include_viral_score=input_data.get('include_viral_score', True),
                    resize_width=input_data.get('resize_width', self.resize_width),
                    max_frames_to_process=input_data.get('max_frames_to_process', self.max_frames)
                )
            else:
                return ProcessingResult(
                    success=False,
                    error=f"Unsupported input type: {type(input_data)}"
                )
            
            # Validate video file
            if not Path(video_path).exists():
                return ProcessingResult(
                    success=False,
                    error=f"Video file not found: {video_path}"
                )
            
            # Process video based on available model
            if self.deepface_available:
                result = await self._process_with_deepface(video_path, config)
            else:
                result = await self._process_with_fallback(video_path, config)
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                success=True,
                data=result.to_dict(),
                processing_time=processing_time,
                metadata={
                    'system_id': self.system_id,
                    'model_used': 'deepface' if self.deepface_available else 'fallback_cascade',
                    'config': config.to_dict()
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Emotion detection processing failed: {e}")
            
            return ProcessingResult(
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    async def _process_with_deepface(self, video_path: str, config: EmotionConfig) -> VideoEmotionResult:
        """Process video using DeepFace emotion detection"""
        from deepface import DeepFace
        
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        frame_results = []
        frame_count = 0
        processed_frames = 0
        
        logger.info(f"Processing video with DeepFace: {total_frames} frames at {fps:.2f} FPS")
        logger.info(f"Frame skip: {config.frame_skip}, Max frames: {config.max_frames_to_process}")
        
        while processed_frames < config.max_frames_to_process:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Skip frames for efficiency
            if frame_count % config.frame_skip != 0:
                frame_count += 1
                continue
            
            frame_start_time = time.time()
            
            # Resize frame if needed
            height, width = frame.shape[:2]
            scale_factor = 1.0
            
            if width > config.resize_width:
                scale_factor = config.resize_width / width
                new_width = config.resize_width
                new_height = int(height * scale_factor)
                frame_resized = cv2.resize(frame, (new_width, new_height))
            else:
                frame_resized = frame
            
            # Analyze emotions with DeepFace
            detected_emotions = []
            total_faces = 0
            
            try:
                # Analyze frame for emotions
                results = DeepFace.analyze(
                    img_path=frame_resized,
                    actions=['emotion'],
                    detector_backend=config.detector_backend,
                    enforce_detection=config.enforce_detection,
                    silent=True
                )
                
                # Handle both single result and list of results
                if not isinstance(results, list):
                    results = [results]
                
                face_id = 0
                for result in results[:config.max_faces_per_frame]:
                    # Extract emotion data
                    emotions_dict = result['emotion']
                    face_region = result['region']
                    
                    # Create emotion probabilities
                    emotion_probs = EmotionProbabilities(
                        angry=emotions_dict.get('angry', 0.0) / 100.0,
                        disgust=emotions_dict.get('disgust', 0.0) / 100.0,
                        fear=emotions_dict.get('fear', 0.0) / 100.0,
                        happy=emotions_dict.get('happy', 0.0) / 100.0,
                        sad=emotions_dict.get('sad', 0.0) / 100.0,
                        surprise=emotions_dict.get('surprise', 0.0) / 100.0,
                        neutral=emotions_dict.get('neutral', 0.0) / 100.0
                    )
                    
                    dominant_emotion, confidence = emotion_probs.get_dominant_emotion()
                    
                    # Only include if confidence meets threshold
                    if confidence < config.confidence_threshold:
                        continue
                    
                    # Scale face coordinates back to original frame size
                    face_coords = FaceCoordinates(
                        x=(face_region['x'] / scale_factor) / width,
                        y=(face_region['y'] / scale_factor) / height,
                        width=(face_region['w'] / scale_factor) / width,
                        height=(face_region['h'] / scale_factor) / height
                    )
                    
                    # Calculate face area and quality
                    face_area = face_coords.width * face_coords.height
                    face_quality = min(1.0, (face_region['w'] * face_region['h']) / (64 * 64))  # Quality based on size
                    
                    detected_emotion = DetectedEmotion(
                        face_id=face_id,
                        face_coordinates=face_coords,
                        emotion_probabilities=emotion_probs,
                        dominant_emotion=dominant_emotion,
                        confidence=confidence,
                        face_area=face_area,
                        face_quality_score=face_quality
                    )
                    
                    detected_emotions.append(detected_emotion)
                    face_id += 1
                    total_faces += 1
                
            except Exception as e:
                logger.warning(f"DeepFace analysis failed for frame {frame_count}: {e}")
                # Continue with empty results for this frame
                pass
            
            frame_processing_time = time.time() - frame_start_time
            
            # Calculate frame quality (simple brightness-based metric)
            gray = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2GRAY)
            frame_quality = np.mean(gray) / 255.0
            
            # Create frame result
            frame_result = EmotionResult(
                success=True,
                frame_index=frame_count,
                timestamp=frame_count / fps,
                detected_emotions=detected_emotions,
                total_faces=total_faces,
                processing_time=frame_processing_time,
                model_used='deepface',
                image_dimensions=(width, height),
                frame_quality=frame_quality
            )
            
            frame_results.append(frame_result)
            frame_count += 1
            processed_frames += 1
            
            # Progress logging
            if processed_frames % 10 == 0:
                progress = (processed_frames / config.max_frames_to_process) * 100
                total_emotions = sum(len(r.detected_emotions) for r in frame_results)
                logger.info(f"Progress: {progress:.1f}% ({processed_frames}/{config.max_frames_to_process} frames, {total_emotions} emotions detected)")
        
        cap.release()
        
        # Generate comprehensive summary
        summary = self._generate_emotion_summary(frame_results, fps)
        
        # Create video result
        video_result = VideoEmotionResult(
            success=True,
            video_path=video_path,
            total_frames=total_frames,
            processed_frames=processed_frames,
            frame_skip=config.frame_skip,
            frame_results=frame_results,
            summary=summary,
            metadata={
                'model_used': 'deepface',
                'detector_backend': config.detector_backend,
                'model_name': config.model_name,
                'scale_factor': scale_factor,
                'processing_fps': fps
            }
        )
        
        logger.info(f"DeepFace processing complete: {len(frame_results)} frames, "
                   f"{sum(len(r.detected_emotions) for r in frame_results)} total emotions detected")
        
        return video_result
    
    async def _process_with_fallback(self, video_path: str, config: EmotionConfig) -> VideoEmotionResult:
        """Process video using fallback method (basic face detection only)"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        frame_results = []
        frame_count = 0
        processed_frames = 0
        max_frames = min(50, config.max_frames_to_process)  # Limit for fallback
        
        logger.info(f"Using fallback processing for {video_path}")
        
        while processed_frames < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Process every Nth frame
            if frame_count % (config.frame_skip * 2) != 0:  # Skip more frames in fallback
                frame_count += 1
                continue
            
            frame_start_time = time.time()
            
            height, width = frame.shape[:2]
            
            # Convert to grayscale for cascade detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces using cascade
            faces = self.fallback_cascade.detectMultiScale(gray, 1.1, 4)
            
            detected_emotions = []
            face_id = 0
            
            for (x, y, w, h) in faces[:config.max_faces_per_frame]:
                # Create fallback emotion (neutral with low confidence)
                emotion_probs = EmotionProbabilities(neutral=0.6, happy=0.2, sad=0.2)
                
                face_coords = FaceCoordinates(
                    x=x / width,
                    y=y / height,
                    width=w / width,
                    height=h / height
                )
                
                face_area = (w * h) / (width * height)
                face_quality = min(1.0, (w * h) / (64 * 64))
                
                detected_emotion = DetectedEmotion(
                    face_id=face_id,
                    face_coordinates=face_coords,
                    emotion_probabilities=emotion_probs,
                    dominant_emotion='neutral',
                    confidence=0.6,  # Fixed confidence for fallback
                    face_area=face_area,
                    face_quality_score=face_quality
                )
                
                detected_emotions.append(detected_emotion)
                face_id += 1
            
            frame_processing_time = time.time() - frame_start_time
            frame_quality = np.mean(gray) / 255.0
            
            # Create frame result
            frame_result = EmotionResult(
                success=True,
                frame_index=frame_count,
                timestamp=frame_count / fps,
                detected_emotions=detected_emotions,
                total_faces=len(faces),
                processing_time=frame_processing_time,
                model_used='fallback_cascade',
                image_dimensions=(width, height),
                frame_quality=frame_quality
            )
            
            frame_results.append(frame_result)
            frame_count += 1
            processed_frames += 1
        
        cap.release()
        
        # Generate basic summary for fallback
        summary = self._generate_emotion_summary(frame_results, fps)
        
        video_result = VideoEmotionResult(
            success=True,
            video_path=video_path,
            total_frames=total_frames,
            processed_frames=processed_frames,
            frame_skip=config.frame_skip * 2,
            frame_results=frame_results,
            summary=summary,
            metadata={
                'model_used': 'fallback_cascade',
                'processing_method': 'basic_face_detection',
                'note': 'Limited emotion detection using fallback method'
            }
        )
        
        logger.info(f"Fallback processing complete: {len(frame_results)} frames processed")
        
        return video_result
    
    def _generate_emotion_summary(self, frame_results: List[EmotionResult], fps: float) -> EmotionSummary:
        """Generate comprehensive emotion summary from frame results"""
        if not frame_results:
            return EmotionSummary(
                total_frames_processed=0,
                total_faces_detected=0,
                average_faces_per_frame=0,
                processing_time_total=0,
                processing_time_per_frame=0,
                emotion_counts={},
                emotion_percentages={},
                emotion_durations={},
                overall_viral_score=0,
                viral_moments=[],
                peak_emotions=[],
                average_face_quality=0,
                average_frame_quality=0,
                frames_with_faces=0,
                frames_without_faces=0
            )
        
        # Basic statistics
        total_frames_processed = len(frame_results)
        total_faces_detected = sum(r.total_faces for r in frame_results)
        average_faces_per_frame = total_faces_detected / total_frames_processed if total_frames_processed > 0 else 0
        processing_time_total = sum(r.processing_time for r in frame_results)
        processing_time_per_frame = processing_time_total / total_frames_processed if total_frames_processed > 0 else 0
        
        # Emotion analysis
        emotion_counts = Counter()
        emotion_durations = defaultdict(float)
        viral_moments = []
        
        frames_with_faces = 0
        frames_without_faces = 0
        
        for frame_result in frame_results:
            if frame_result.detected_emotions:
                frames_with_faces += 1
                
                # Count emotions in this frame
                frame_emotions = frame_result.get_dominant_emotions()
                for emotion in frame_emotions:
                    emotion_counts[emotion] += 1
                    emotion_durations[emotion] += 1.0 / fps  # Duration based on FPS
                
                # Calculate viral score for this frame
                viral_score = frame_result.calculate_frame_viral_score(self.viral_weights)
                if viral_score > 0.5:  # Threshold for viral moments
                    viral_moments.append((frame_result.timestamp, viral_score))
            else:
                frames_without_faces += 1
        
        # Calculate percentages
        total_emotion_detections = sum(emotion_counts.values())
        emotion_percentages = {}
        if total_emotion_detections > 0:
            for emotion, count in emotion_counts.items():
                emotion_percentages[emotion] = (count / total_emotion_detections) * 100.0
        
        # Calculate quality metrics
        all_face_qualities = []
        all_frame_qualities = []
        
        for frame_result in frame_results:
            all_frame_qualities.append(frame_result.frame_quality)
            for emotion in frame_result.detected_emotions:
                all_face_qualities.append(emotion.face_quality_score)
        
        average_face_quality = statistics.mean(all_face_qualities) if all_face_qualities else 0
        average_frame_quality = statistics.mean(all_frame_qualities) if all_frame_qualities else 0
        
        # Calculate overall viral score
        viral_scores = [moment[1] for moment in viral_moments]
        overall_viral_score = statistics.mean(viral_scores) if viral_scores else 0
        
        # Analyze emotion peaks
        peak_emotions = analyze_emotion_peaks(frame_results, window_size=10)
        
        return EmotionSummary(
            total_frames_processed=total_frames_processed,
            total_faces_detected=total_faces_detected,
            average_faces_per_frame=average_faces_per_frame,
            processing_time_total=processing_time_total,
            processing_time_per_frame=processing_time_per_frame,
            emotion_counts=dict(emotion_counts),
            emotion_percentages=emotion_percentages,
            emotion_durations=dict(emotion_durations),
            overall_viral_score=overall_viral_score,
            viral_moments=viral_moments,
            peak_emotions=peak_emotions,
            average_face_quality=average_face_quality,
            average_frame_quality=average_frame_quality,
            frames_with_faces=frames_with_faces,
            frames_without_faces=frames_without_faces
        )
    
    async def _engine_health_check(self) -> bool:
        """Engine-specific health check"""
        try:
            if self.deepface_available:
                # Test DeepFace with a small dummy image
                try:
                    from deepface import DeepFace
                    dummy_img = np.zeros((64, 64, 3), dtype=np.uint8)
                    dummy_img.fill(128)
                    
                    result = DeepFace.analyze(
                        img_path=dummy_img,
                        actions=['emotion'],
                        detector_backend=self.detector_backend,
                        enforce_detection=False,
                        silent=True
                    )
                    
                    return True
                except Exception as e:
                    logger.warning(f"DeepFace health check failed: {e}")
                    return False
            
            # Check fallback cascade
            if self.fallback_cascade is not None:
                return not self.fallback_cascade.empty()
            
            return False
            
        except Exception as e:
            logger.error(f"Emotion detection health check failed: {e}")
            return False
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'system_type': self.system_type,
            'deepface_available': self.deepface_available,
            'detector_backend': self.detector_backend,
            'model_name': self.model_name,
            'viral_weights': self.viral_weights,
            'performance_config': self.performance_config,
            'processing_config': {
                'confidence_threshold': self.confidence_threshold,
                'frame_skip': self.frame_skip,
                'max_faces_per_frame': self.max_faces_per_frame,
                'resize_width': self.resize_width,
                'max_frames': self.max_frames
            },
            'dependencies': self._check_dependencies(),
            'status': self.get_status()
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check dependency availability"""
        dependencies = {}
        
        try:
            import deepface
            dependencies['deepface'] = True
        except ImportError:
            dependencies['deepface'] = False
        
        try:
            import cv2
            dependencies['opencv'] = True
        except ImportError:
            dependencies['opencv'] = False
        
        try:
            import tensorflow
            dependencies['tensorflow'] = True
        except ImportError:
            dependencies['tensorflow'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        return dependencies
    
    async def _cleanup_resources(self):
        """Clean up system resources"""
        try:
            if self.deepface_available:
                # Clear any cached models
                pass
            
            if self.fallback_cascade is not None:
                self.fallback_cascade = None
            
            self.model = None
            
            logger.info("Emotion Detection Engine resources cleaned up")
            
        except Exception as e:
            logger.error(f"Error cleaning up resources: {e}")


# Legacy compatibility function
def analyze_video_emotions(video_path: str, config: Dict = None) -> Dict[str, Any]:
    """
    Legacy compatibility function for existing integrations
    
    Args:
        video_path: Path to video file
        config: Optional configuration dictionary
        
    Returns:
        Dictionary with emotion analysis results
    """
    try:
        # Create engine instance
        engine = EmotionDetectionEngine(config)
        
        # Run synchronously for compatibility
        import asyncio
        
        async def _async_process():
            await engine.initialize()
            result = await engine.process_with_monitoring(video_path)
            return result
        
        # Get or create event loop
        try:
            loop = asyncio.get_event_loop()
        except RuntimeError:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
        
        processing_result = loop.run_until_complete(_async_process())
        
        if processing_result.success:
            # Convert to legacy format
            emotion_data = processing_result.data
            
            return {
                'system_id': '06',
                'system_name': 'Emotion Detection Engine',
                'video_path': video_path,
                'success': True,
                'total_frames': emotion_data.get('total_frames', 0),
                'processed_frames': emotion_data.get('processed_frames', 0),
                'emotions_detected': emotion_data.get('summary', {}).get('total_faces_detected', 0),
                'emotion_summary': emotion_data.get('summary', {}),
                'viral_score': emotion_data.get('summary', {}).get('overall_viral_score', 0),
                'dominant_emotion': emotion_data.get('summary', {}).get('emotion_percentages', {}),
                'processing_time': processing_result.processing_time,
                'model_used': processing_result.metadata.get('model_used', 'unknown')
            }
        else:
            return {
                'system_id': '06',
                'success': False,
                'error': processing_result.error,
                'emotions_detected': 0
            }
    
    except Exception as e:
        logger.error(f"Legacy emotion analysis function failed: {e}")
        return {
            'system_id': '06',
            'success': False,
            'error': str(e),
            'emotions_detected': 0
        }