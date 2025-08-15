import numpy as np
import cv2
import logging
from typing import List, Dict, Any
import yaml
import os
from sklearn.ensemble import RandomForestRegressor
# Import base engine
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine

class QualityScoringEngine(BaseAIEngine):
    def __init__(self):
        super().__init__(engine_name="Quality Scoring Engine")
        self.system_id = "25"
        self.system_name = "Quality Scoring Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        self.model = None  # No ML model needed for quality scoring
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def _get_default_config(self) -> Dict:
        """Return default configuration if config.yaml doesn't exist."""
        return {
            'scoring': {
                'weights': {
                    'technical': 0.4,
                    'visual': 0.3,
                    'clarity': 0.3
                },
                'thresholds': {
                    'excellent': 0.8,
                    'good': 0.6,
                    'poor': 0.4
                }
            },
            'processing': {
                'sample_frames': 30,
                'max_analysis_time': 120,
                'batch_size': 1,
                'timeout': 300,
                'max_retries': 3
            }
        }
    
    async def _load_model(self) -> bool:
        """
        Load the AI model(s) for this engine
        Note: Quality scoring uses algorithmic methods, not ML models
        
        Returns:
            bool: True since no model loading is needed
        """
        return True
    
    async def process(self, input_data: Any, **kwargs):
        """
        Process video to calculate comprehensive quality scores.
        
        Args:
            input_data: Path to the video file or video data
            **kwargs: Additional parameters
            
        Returns:
            ProcessingResult containing quality scoring results
        """
        from agents.ai_ml.base_engine import ProcessingResult
        
        # Handle different input types
        if isinstance(input_data, str):
            video_path = input_data
        elif hasattr(input_data, 'path'):
            video_path = input_data.path
        else:
            video_path = str(input_data)
        
        try:
            result = self._primary_process(video_path, kwargs.get('metadata'))
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=result.get('processing_time', 0.0)
            )
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            fallback_result = self._fallback_process(video_path, kwargs.get('metadata'))
            return ProcessingResult(
                success=True,
                data=fallback_result,
                processing_time=fallback_result.get('processing_time', 0.0)
            )
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary quality scoring using multiple metrics."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        
        # Initialize quality metrics
        quality_metrics = {
            'technical_quality': 0.0,
            'visual_appeal': 0.0,
            'engagement_potential': 0.0,
            'content_clarity': 0.0,
            'audio_quality': 0.0
        }
        
        # Sample frames for analysis
        sample_indices = np.linspace(0, frame_count-1, min(30, frame_count), dtype=int)
        
        technical_scores = []
        visual_scores = []
        
        for i, frame_idx in enumerate(sample_indices):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Technical quality metrics
            tech_score = self._calculate_technical_quality(frame)
            technical_scores.append(tech_score)
            
            # Visual appeal metrics
            visual_score = self._calculate_visual_appeal(frame)
            visual_scores.append(visual_score)
        
        cap.release()
        
        # Aggregate scores
        quality_metrics['technical_quality'] = np.mean(technical_scores) if technical_scores else 0.0
        quality_metrics['visual_appeal'] = np.mean(visual_scores) if visual_scores else 0.0
        quality_metrics['content_clarity'] = self._assess_content_clarity(video_path)
        
        # Overall quality score
        weights = self.config['scoring']['weights']
        overall_score = (
            quality_metrics['technical_quality'] * weights['technical'] +
            quality_metrics['visual_appeal'] * weights['visual'] +
            quality_metrics['content_clarity'] * weights['clarity']
        )
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'overall_score': overall_score,
            'quality_metrics': quality_metrics,
            'recommendations': self._generate_recommendations(quality_metrics),
            'processing_time': 0.0  # Will be calculated by base class
        }
        
        return result
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback quality scoring using basic metrics."""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video file: {video_path}")
            
            # Get basic video properties
            fps = cap.get(cv2.CAP_PROP_FPS)
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
            
            # Basic quality score based on resolution and fps
            resolution_score = min((width * height) / (1920 * 1080), 1.0)
            fps_score = min(fps / 30.0, 1.0)
            
            # Sample a few frames for basic analysis
            basic_scores = []
            for i in range(min(10, frame_count)):
                cap.set(cv2.CAP_PROP_POS_FRAMES, i * (frame_count // 10))
                ret, frame = cap.read()
                if ret:
                    # Basic brightness check
                    brightness = np.mean(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
                    brightness_score = 1.0 - abs(brightness - 128) / 128.0
                    basic_scores.append(brightness_score)
            
            cap.release()
            
            overall_score = (resolution_score * 0.4 + fps_score * 0.3 + 
                           np.mean(basic_scores) * 0.3 if basic_scores else 0.5)
            
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'overall_score': overall_score,
                'quality_metrics': {
                    'resolution_score': resolution_score,
                    'fps_score': fps_score,
                    'brightness_score': np.mean(basic_scores) if basic_scores else 0.5
                },
                'recommendations': ['Fallback mode: Limited analysis performed'],
                'processing_time': 0.0
            }
        except Exception as e:
            self.logger.error(f"Fallback processing also failed: {e}")
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'error': str(e),
                'overall_score': 0.0,
                'quality_metrics': {},
                'recommendations': ['Unable to process video']
            }
    
    def _calculate_technical_quality(self, frame: np.ndarray) -> float:
        """Calculate technical quality metrics for a frame."""
        # Convert to grayscale for analysis
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Sharpness (Laplacian variance)
        sharpness = cv2.Laplacian(gray, cv2.CV_64F).var()
        
        # Brightness
        brightness = np.mean(gray)
        
        # Contrast (standard deviation)
        contrast = np.std(gray)
        
        # Normalize scores
        sharpness_score = min(sharpness / 1000.0, 1.0)
        brightness_score = 1.0 - abs(brightness - 128) / 128.0
        contrast_score = min(contrast / 64.0, 1.0)
        
        # Weighted technical score
        tech_score = (sharpness_score * 0.4 + brightness_score * 0.3 + contrast_score * 0.3)
        
        return tech_score
    
    def _calculate_visual_appeal(self, frame: np.ndarray) -> float:
        """Calculate visual appeal metrics for a frame."""
        # Color distribution
        colors = cv2.split(frame)
        color_variance = np.mean([np.var(color) for color in colors])
        
        # Edge density (composition complexity)
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges > 0) / edges.size
        
        # Rule of thirds composition
        thirds_score = self._calculate_rule_of_thirds(gray)
        
        # Normalize and combine
        color_score = min(color_variance / 2000.0, 1.0)
        edge_score = min(edge_density * 10, 1.0)
        
        visual_score = (color_score * 0.4 + edge_score * 0.3 + thirds_score * 0.3)
        
        return visual_score
    
    def _calculate_rule_of_thirds(self, gray: np.ndarray) -> float:
        """Calculate rule of thirds composition score."""
        h, w = gray.shape
        
        # Define thirds grid
        third_h, third_w = h // 3, w // 3
        
        # Interest points at intersections
        intersections = [
            (third_h, third_w), (third_h, 2 * third_w),
            (2 * third_h, third_w), (2 * third_h, 2 * third_w)
        ]
        
        # Calculate interest at each intersection
        total_interest = 0
        for y, x in intersections:
            region = gray[max(0, y-20):min(h, y+20), max(0, x-20):min(w, x+20)]
            if region.size > 0:
                interest = np.std(region)
                total_interest += interest
        
        # Normalize
        return min(total_interest / 400.0, 1.0)
    
    def _assess_content_clarity(self, video_path: str) -> float:
        """Assess content clarity using motion and focus metrics."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return 0.5
        
        ret, prev_frame = cap.read()
        if not ret:
            cap.release()
            return 0.5
        
        prev_gray = cv2.cvtColor(prev_frame, cv2.COLOR_BGR2GRAY)
        motion_scores = []
        
        frame_count = 0
        while frame_count < 50:  # Analyze first 50 frames
            ret, frame = cap.read()
            if not ret:
                break
            
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Calculate optical flow (simplified)
            try:
                flow = cv2.calcOpticalFlowPyrLK(prev_gray, gray, 
                                              np.array([[100, 100]], dtype=np.float32),
                                              None)[0]
                
                # Motion stability (less motion = more clarity)
                motion = np.linalg.norm(flow) if flow is not None else 0
                motion_score = max(0, 1.0 - motion / 50.0)
                motion_scores.append(motion_score)
            except:
                motion_scores.append(0.5)
            
            prev_gray = gray
            frame_count += 1
        
        cap.release()
        
        return np.mean(motion_scores) if motion_scores else 0.5
    
    def _generate_recommendations(self, quality_metrics: Dict[str, float]) -> List[str]:
        """Generate improvement recommendations based on quality scores."""
        recommendations = []
        
        if quality_metrics.get('technical_quality', 0) < 0.6:
            recommendations.append("Consider improving lighting and camera stability")
        
        if quality_metrics.get('visual_appeal', 0) < 0.6:
            recommendations.append("Enhance composition and color balance")
        
        if quality_metrics.get('content_clarity', 0) < 0.6:
            recommendations.append("Reduce camera movement and improve focus")
        
        if not recommendations:
            recommendations.append("Video quality looks good!")
        
        return recommendations
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for quality scoring system."""
        return {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'config_loaded': hasattr(self, 'config')
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import sklearn
            dependencies['sklearn'] = True
        except ImportError:
            dependencies['sklearn'] = False
        
        try:
            import cv2
            dependencies['opencv'] = True
        except ImportError:
            dependencies['opencv'] = False
        
        return dependencies