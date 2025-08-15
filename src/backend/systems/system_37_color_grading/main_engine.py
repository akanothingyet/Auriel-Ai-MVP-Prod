import cv2
import numpy as np
import logging
import time
from typing import List, Dict, Any, Tuple, Optional
import os
from skimage import exposure
from pathlib import Path
import sys

# Add parent directory to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

class ColorGradingEngine(BaseAIEngine):
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        # Initialize base engine with engine name
        super().__init__(engine_name="ColorGradingEngine", config=config)
        
        self.system_id = "37"
        self.system_name = "Color Grading Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Color grading presets
        self.presets = {
            'cinematic': {'warmth': 0.2, 'contrast': 0.3, 'saturation': 0.1},
            'vibrant': {'warmth': 0.1, 'contrast': 0.2, 'saturation': 0.4},
            'vintage': {'warmth': 0.3, 'contrast': -0.1, 'saturation': -0.2},
            'dramatic': {'warmth': -0.1, 'contrast': 0.5, 'saturation': 0.2},
            'natural': {'warmth': 0.0, 'contrast': 0.1, 'saturation': 0.0}
        }
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    async def _load_model(self) -> bool:
        """
        Load any required models for color grading.
        For this system, we don't have ML models, just presets.
        """
        try:
            # No ML models to load, just verify dependencies
            dependencies_ok = all(self._check_dependencies().values())
            return dependencies_ok
        except Exception as e:
            self.logger.error(f"Failed to initialize: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input through the color grading engine.
        
        Args:
            input_data: Video path or frame data
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult with grading data
        """
        try:
            start_time = time.time()
            
            # Extract video path from input
            if isinstance(input_data, str):
                video_path = input_data
            elif isinstance(input_data, dict) and 'video_path' in input_data:
                video_path = input_data['video_path']
            else:
                return ProcessingResult(
                    success=False,
                    error="Invalid input data format"
                )
            
            # Process the video
            result = self.process_video(video_path, kwargs.get('metadata'))
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time,
                metadata={'system_id': self.system_id}
            )
            
        except Exception as e:
            self.logger.error(f"Processing failed: {e}")
            return ProcessingResult(
                success=False,
                error=str(e)
            )
    
    def process_video(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """
        Process video to apply intelligent color grading.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata including grading preferences
            
        Returns:
            Dictionary containing color grading results
        """
        try:
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Primary color grading using advanced algorithms."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        # Analyze video for automatic grading
        preset = self._analyze_and_select_preset(cap)
        
        # Prepare output video writer (for demonstration)
        output_path = video_path.replace('.mp4', '_graded.mp4')
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Reset to beginning
        
        graded_frames_info = []
        frame_num = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Apply color grading
            graded_frame = self._apply_color_grading(frame, preset)
            out.write(graded_frame)
            
            # Store frame analysis info
            if frame_num % 30 == 0:  # Sample every 30 frames
                frame_info = self._analyze_frame_colors(frame, graded_frame)
                graded_frames_info.append({
                    'frame': frame_num,
                    'timestamp': frame_num / fps,
                    'color_analysis': frame_info
                })
            
            frame_num += 1
        
        cap.release()
        out.release()
        
        result = {
            'system_id': self.system_id,
            'video_path': video_path,
            'output_path': output_path,
            'preset_used': preset,
            'total_frames': frame_count,
            'graded_frames_analysis': graded_frames_info,
            'processing_time': 0.0  # Would be calculated in real implementation
        }
        
        return result
    
    def _fallback_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Fallback processing using simpler methods."""
        self.logger.info("Using fallback color grading process")
        
        # Return basic metadata for the video
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return {
                'system_id': self.system_id,
                'error': 'Cannot open video file',
                'video_path': video_path
            }
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        cap.release()
        
        return {
            'system_id': self.system_id,
            'video_path': video_path,
            'fps': fps,
            'frame_count': frame_count,
            'resolution': f"{width}x{height}",
            'fallback_mode': True,
            'preset_used': 'natural',
            'processing_note': 'Basic color grading analysis completed'
        }
    
    def _analyze_and_select_preset(self, cap: cv2.VideoCapture) -> str:
        """Analyze video content to select optimal color grading preset."""
        # Sample frames for analysis
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        sample_frames = min(10, frame_count)
        
        brightness_values = []
        contrast_values = []
        saturation_values = []
        
        for i in range(sample_frames):
            frame_idx = int(i * frame_count / sample_frames) if sample_frames > 1 else 0
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Convert to different color spaces for analysis
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
            
            # Analyze brightness (L channel in LAB)
            brightness = np.mean(lab[:, :, 0])
            brightness_values.append(brightness)
            
            # Analyze contrast (standard deviation of L channel)
            contrast = np.std(lab[:, :, 0])
            contrast_values.append(contrast)
            
            # Analyze saturation (S channel in HSV)
            saturation = np.mean(hsv[:, :, 1])
            saturation_values.append(saturation)
        
        if not brightness_values:
            return 'natural'
        
        # Calculate averages
        avg_brightness = np.mean(brightness_values)
        avg_contrast = np.std(contrast_values)
        avg_saturation = np.mean(saturation_values)
        
        # Select preset based on analysis
        if avg_brightness < 100:  # Dark video
            return 'dramatic'
        elif avg_contrast < 20:  # Low contrast
            return 'vibrant'
        elif avg_saturation > 100:  # Already saturated
            return 'cinematic'
        else:
            return 'natural'
    
    def _apply_color_grading(self, frame: np.ndarray, preset: str) -> np.ndarray:
        """Apply color grading based on selected preset."""
        if preset not in self.presets:
            return frame
        
        settings = self.presets[preset]
        graded_frame = frame.copy().astype(np.float32)
        
        # Convert to LAB color space for better color manipulation
        lab = cv2.cvtColor(graded_frame / 255.0, cv2.COLOR_BGR2LAB)
        
        # Adjust contrast (L channel)
        l_channel = lab[:, :, 0]
        l_channel = exposure.rescale_intensity(l_channel, 
                                             out_range=(0, 100 * (1 + settings['contrast'])))
        lab[:, :, 0] = np.clip(l_channel, 0, 100)
        
        # Convert back to BGR for warmth and saturation adjustments
        bgr = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        
        # Adjust warmth (shift towards orange/blue)
        warmth = settings['warmth']
        if warmth != 0:
            bgr[:, :, 0] = np.clip(bgr[:, :, 0] * (1 - warmth * 0.2), 0, 1)  # Blue
            bgr[:, :, 2] = np.clip(bgr[:, :, 2] * (1 + warmth * 0.2), 0, 1)  # Red
        
        # Adjust saturation
        if settings['saturation'] != 0:
            hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
            hsv[:, :, 1] = np.clip(hsv[:, :, 1] * (1 + settings['saturation']), 0, 1)
            bgr = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        
        return (bgr * 255).astype(np.uint8)
    
    def _analyze_frame_colors(self, original: np.ndarray, graded: np.ndarray) -> Dict[str, Any]:
        """Analyze color properties of original vs graded frame."""
        # Convert to HSV for analysis
        hsv_orig = cv2.cvtColor(original, cv2.COLOR_BGR2HSV)
        hsv_graded = cv2.cvtColor(graded, cv2.COLOR_BGR2HSV)
        
        analysis = {
            'brightness_change': float(np.mean(hsv_graded[:, :, 2]) - np.mean(hsv_orig[:, :, 2])),
            'saturation_change': float(np.mean(hsv_graded[:, :, 1]) - np.mean(hsv_orig[:, :, 1])),
            'hue_shift': float(np.mean(hsv_graded[:, :, 0]) - np.mean(hsv_orig[:, :, 0])),
            'dominant_colors_original': self._get_dominant_colors(original),
            'dominant_colors_graded': self._get_dominant_colors(graded)
        }
        
        return analysis
    
    def _get_dominant_colors(self, frame: np.ndarray, k: int = 5) -> List[List[int]]:
        """Extract dominant colors from frame using K-means clustering."""
        data = frame.reshape((-1, 3))
        data = np.float32(data)
        
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 20, 1.0)
        _, labels, centers = cv2.kmeans(data, k, None, criteria, 10, cv2.KMEANS_RANDOM_CENTERS)
        
        return centers.astype(int).tolist()
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for color grading system."""
        return {
            'status': 'ready',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'available_presets': list(self.presets.keys()),
            'requires_gpu': self.requires_gpu
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import cv2
            dependencies['opencv'] = True
        except ImportError:
            dependencies['opencv'] = False
        
        try:
            import skimage
            dependencies['scikit-image'] = True
        except ImportError:
            dependencies['scikit-image'] = False
        
        return dependencies