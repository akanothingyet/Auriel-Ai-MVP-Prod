"""
DeepFace Emotion Analysis Engine - 7-category emotion recognition
High-accuracy emotion detection with real-time processing capability
"""

import numpy as np
import torch
import cv2
import logging
from typing import List, Dict, Any, Optional, Tuple
import time
from datetime import datetime
from pathlib import Path

# DeepFace imports
try:
    from deepface import DeepFace
    import tensorflow as tf
    DEEPFACE_AVAILABLE = True
except ImportError:
    DEEPFACE_AVAILABLE = False
    logging.warning("DeepFace not available. Install with: pip install deepface")

from .face_emotion_models import (
    EmotionAnalysis,
    EmotionCategory,
    DEEPFACE_MODELS
)

logger = logging.getLogger(__name__)

class EmotionAnalysisEngine:
    """High-accuracy emotion analysis using DeepFace"""
    
    def __init__(
        self,
        model_name: str = "VGG-Face",
        use_gpu: bool = True,
        confidence_threshold: float = 0.5,
        batch_size: int = 8
    ):
        """
        Initialize DeepFace emotion analysis engine
        
        Args:
            model_name: DeepFace model variant (VGG-Face, Facenet, OpenFace, etc.)
            use_gpu: Whether to use GPU acceleration
            confidence_threshold: Minimum confidence for emotion predictions
            batch_size: Batch size for processing multiple faces
        """
        
        if not DEEPFACE_AVAILABLE:
            raise ImportError("DeepFace not available. Install with: pip install deepface")
        
        self.model_name = model_name
        self.use_gpu = use_gpu
        self.confidence_threshold = confidence_threshold
        self.batch_size = batch_size
        
        # Model configuration
        self.model_config = DEEPFACE_MODELS.get(
            model_name.lower().replace('-', '_'), 
            DEEPFACE_MODELS["vgg_face"]
        )
        
        # GPU setup
        if use_gpu and torch.cuda.is_available():
            self.device = "cuda"
            # Configure TensorFlow for GPU
            gpus = tf.config.experimental.list_physical_devices('GPU')
            if gpus:
                try:
                    tf.config.experimental.set_memory_growth(gpus[0], True)
                except RuntimeError as e:
                    logger.warning(f"GPU configuration failed: {e}")
        else:
            self.device = "cpu"
        
        # Performance tracking
        self.analysis_times = []
        self.total_analyses = 0
        
        # Emotion category mapping
        self.emotion_mapping = {
            'angry': EmotionCategory.ANGRY,
            'disgust': EmotionCategory.DISGUST,
            'fear': EmotionCategory.FEAR,
            'happy': EmotionCategory.HAPPY,
            'sad': EmotionCategory.SAD,
            'surprise': EmotionCategory.SURPRISE,
            'neutral': EmotionCategory.NEUTRAL
        }
        
        logger.info(f"Initialized EmotionAnalysisEngine with model: {model_name}, device: {self.device}")
    
    async def initialize(self) -> None:
        """Initialize the DeepFace model"""
        
        try:
            start_time = time.time()
            
            # Warm up the model with a test analysis
            await self._warmup_model()
            
            init_time = time.time() - start_time
            logger.info(f"DeepFace emotion model initialized in {init_time:.2f}s")
            
        except Exception as e:
            logger.error(f"Failed to initialize DeepFace model: {e}")
            raise
    
    async def _warmup_model(self) -> None:
        """Warm up the model with a test emotion analysis"""
        
        try:
            # Create a dummy face image for warmup
            test_image = np.random.randint(0, 255, (224, 224, 3), dtype=np.uint8)
            
            # Perform test emotion analysis
            _ = DeepFace.analyze(
                img_path=test_image,
                actions=['emotion'],
                models={'emotion': self.model_name},
                enforce_detection=False,
                silent=True
            )
            
            logger.info("Emotion model warmup completed")
            
        except Exception as e:
            logger.warning(f"Emotion model warmup failed: {e}")
    
    async def analyze_emotion(
        self,
        face_image: np.ndarray,
        track_stability: bool = False,
        previous_emotions: Optional[Dict[EmotionCategory, float]] = None
    ) -> EmotionAnalysis:
        """
        Analyze emotion in face image
        
        Args:
            face_image: Cropped face image as numpy array (BGR format)
            track_stability: Whether to calculate emotion stability
            previous_emotions: Previous frame emotions for stability calculation
            
        Returns:
            EmotionAnalysis object with detailed emotion information
        """
        
        start_time = time.time()
        
        try:
            # Validate input image
            if len(face_image.shape) != 3 or face_image.shape[2] != 3:
                raise ValueError("Face image must be 3-channel BGR format")
            
            # Resize face to standard size for better accuracy
            face_resized = cv2.resize(face_image, (224, 224))
            
            # Convert BGR to RGB for DeepFace
            face_rgb = cv2.cvtColor(face_resized, cv2.COLOR_BGR2RGB)
            
            # Perform emotion analysis
            result = DeepFace.analyze(
                img_path=face_rgb,
                actions=['emotion'],
                models={'emotion': self.model_name},
                enforce_detection=False,
                silent=True
            )
            
            # Extract emotion scores
            if isinstance(result, list):
                emotion_data = result[0]['emotion']
            else:
                emotion_data = result['emotion']
            
            # Convert to our emotion categories
            emotions = {}
            max_emotion = None
            max_score = 0.0
            
            for emotion_str, score in emotion_data.items():
                emotion_category = self.emotion_mapping.get(emotion_str.lower())
                if emotion_category:
                    confidence = score / 100.0  # Convert percentage to 0-1
                    emotions[emotion_category] = confidence
                    
                    if confidence > max_score:
                        max_score = confidence
                        max_emotion = emotion_category
            
            # Calculate emotion intensity (sum of non-neutral emotions)
            non_neutral_emotions = [v for k, v in emotions.items() if k != EmotionCategory.NEUTRAL]
            emotion_intensity = sum(non_neutral_emotions) if non_neutral_emotions else 0.0
            
            # Calculate emotion stability if requested
            emotion_stability = 0.0
            if track_stability and previous_emotions:
                emotion_stability = self._calculate_emotion_stability(emotions, previous_emotions)
            
            # Analysis time
            analysis_time = time.time() - start_time
            
            # Create EmotionAnalysis object
            analysis = EmotionAnalysis(
                emotions=emotions,
                dominant_emotion=max_emotion or EmotionCategory.NEUTRAL,
                emotion_confidence=max_score,
                emotion_stability=emotion_stability,
                emotion_intensity=min(1.0, emotion_intensity),  # Cap at 1.0
                analysis_model=f"deepface_{self.model_name.lower().replace('-', '_')}",
                analysis_time=analysis_time
            )
            
            # Update performance tracking
            self.analysis_times.append(analysis_time)
            self.total_analyses += 1
            
            logger.debug(f"Emotion analysis completed in {analysis_time:.3f}s - "
                        f"Dominant: {analysis.dominant_emotion.value} ({max_score:.2f})")
            
            return analysis
            
        except Exception as e:
            logger.error(f"Emotion analysis failed: {e}")
            # Return default neutral analysis
            return self._create_default_analysis()
    
    def _calculate_emotion_stability(
        self,
        current_emotions: Dict[EmotionCategory, float],
        previous_emotions: Dict[EmotionCategory, float]
    ) -> float:
        """Calculate emotion stability between frames"""
        
        try:
            # Calculate cosine similarity between emotion vectors
            current_vector = np.array([current_emotions.get(cat, 0.0) for cat in EmotionCategory])
            previous_vector = np.array([previous_emotions.get(cat, 0.0) for cat in EmotionCategory])
            
            # Compute cosine similarity
            norm_current = np.linalg.norm(current_vector)
            norm_previous = np.linalg.norm(previous_vector)
            
            if norm_current == 0 or norm_previous == 0:
                return 0.0
            
            similarity = np.dot(current_vector, previous_vector) / (norm_current * norm_previous)
            
            # Convert to stability score (0-1 range)
            stability = (similarity + 1.0) / 2.0
            
            return stability
            
        except Exception as e:
            logger.warning(f"Emotion stability calculation failed: {e}")
            return 0.0
    
    def _create_default_analysis(self) -> EmotionAnalysis:
        """Create default neutral emotion analysis"""
        
        emotions = {cat: 0.0 for cat in EmotionCategory}
        emotions[EmotionCategory.NEUTRAL] = 1.0
        
        return EmotionAnalysis(
            emotions=emotions,
            dominant_emotion=EmotionCategory.NEUTRAL,
            emotion_confidence=1.0,
            emotion_stability=0.0,
            emotion_intensity=0.0,
            analysis_model=f"deepface_{self.model_name.lower().replace('-', '_')}_default",
            analysis_time=0.0
        )
    
    async def analyze_emotions_batch(
        self,
        face_images: List[np.ndarray],
        track_stability: bool = False
    ) -> List[EmotionAnalysis]:
        """
        Batch emotion analysis for multiple face images
        
        Args:
            face_images: List of cropped face images
            track_stability: Whether to track emotion stability across batch
            
        Returns:
            List of EmotionAnalysis objects
        """
        
        results = []
        previous_emotions = None
        
        # Process images in batches
        for i in range(0, len(face_images), self.batch_size):
            batch_end = min(i + self.batch_size, len(face_images))
            batch_images = face_images[i:batch_end]
            
            # Process each image in batch
            for face_image in batch_images:
                try:
                    analysis = await self.analyze_emotion(
                        face_image, 
                        track_stability=track_stability,
                        previous_emotions=previous_emotions
                    )
                    
                    results.append(analysis)
                    
                    # Update previous emotions for stability tracking
                    if track_stability:
                        previous_emotions = analysis.emotions
                        
                except Exception as e:
                    logger.error(f"Batch emotion analysis failed: {e}")
                    results.append(self._create_default_analysis())
        
        return results
    
    def get_emotion_statistics(
        self, 
        analyses: List[EmotionAnalysis]
    ) -> Dict[str, Any]:
        """Calculate emotion statistics from multiple analyses"""
        
        if not analyses:
            return {'status': 'no_data'}
        
        # Aggregate emotion scores
        emotion_totals = {cat: 0.0 for cat in EmotionCategory}
        intensity_scores = []
        stability_scores = []
        
        for analysis in analyses:
            for emotion, score in analysis.emotions.items():
                emotion_totals[emotion] += score
            
            intensity_scores.append(analysis.emotion_intensity)
            
            if analysis.emotion_stability > 0:
                stability_scores.append(analysis.emotion_stability)
        
        # Calculate averages
        num_analyses = len(analyses)
        emotion_averages = {cat.value: score / num_analyses for cat, score in emotion_totals.items()}
        
        # Find dominant emotion overall
        dominant_emotion = max(emotion_averages.items(), key=lambda x: x[1])
        
        # Calculate metrics
        avg_intensity = np.mean(intensity_scores) if intensity_scores else 0.0
        avg_stability = np.mean(stability_scores) if stability_scores else 0.0
        
        return {
            'total_analyses': num_analyses,
            'emotion_distribution': emotion_averages,
            'dominant_emotion': dominant_emotion[0],
            'dominant_confidence': dominant_emotion[1],
            'average_intensity': avg_intensity,
            'average_stability': avg_stability,
            'intensity_variance': np.std(intensity_scores) if len(intensity_scores) > 1 else 0.0
        }
    
    def get_performance_metrics(self) -> Dict[str, Any]:
        """Get performance statistics"""
        
        if not self.analysis_times:
            return {'status': 'no_data'}
        
        avg_analysis_time = np.mean(self.analysis_times)
        fps = 1.0 / avg_analysis_time if avg_analysis_time > 0 else 0
        
        return {
            'model_name': self.model_name,
            'model_accuracy': self.model_config['accuracy'],
            'device': self.device,
            'total_analyses': self.total_analyses,
            'average_analysis_time': avg_analysis_time,
            'fps': fps,
            'min_analysis_time': min(self.analysis_times),
            'max_analysis_time': max(self.analysis_times),
            'emotion_categories': len(EmotionCategory)
        }
    
    def reset_performance_tracking(self) -> None:
        """Reset performance tracking metrics"""
        
        self.analysis_times = []
        self.total_analyses = 0
        logger.info("Emotion analysis performance tracking reset")
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get model information and capabilities"""
        
        return {
            'model_name': self.model_name,
            'model_config': self.model_config,
            'confidence_threshold': self.confidence_threshold,
            'batch_size': self.batch_size,
            'device': self.device,
            'emotion_categories': [cat.value for cat in EmotionCategory],
            'supports_real_time': True
        }
    
    def __del__(self):
        """Cleanup resources"""
        
        try:
            # Clear TensorFlow GPU memory if using GPU
            if self.use_gpu and torch.cuda.is_available():
                torch.cuda.empty_cache()
                
            # Clear TensorFlow session
            tf.keras.backend.clear_session()
        except Exception:
            pass