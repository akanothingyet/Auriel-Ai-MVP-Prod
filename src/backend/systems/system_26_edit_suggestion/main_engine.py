import cv2
import numpy as np
import logging
from typing import List, Dict, Any, Optional
import yaml
import os
import sys
from pathlib import Path
from sklearn.cluster import KMeans

# Import base engine
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

class EditSuggestionEngine(BaseAIEngine):
    def __init__(self):
        # Load configuration first
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
        else:
            config = self._get_default_config()
        
        super().__init__(
            engine_name="Edit Suggestion Engine",
            config=config,
            enable_metrics=True
        )
        
        self.system_id = "26"
        self.system_name = "Edit Suggestion Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def _get_default_config(self) -> Dict:
        """Return default configuration if config.yaml is missing."""
        return {
            'processing': {
                'motion_threshold': 0.3,
                'scene_change_threshold': 0.7,
                'min_segment_duration': 2.0,
                'batch_size': 1,
                'timeout': 300,
                'max_retries': 3
            }
        }
    
    async def _load_model(self) -> bool:
        """
        Load the AI model(s) for this engine.
        For edit suggestions, we primarily use computer vision libraries.
        """
        try:
            # Verify dependencies are available
            import cv2
            import numpy as np
            import sklearn
            
            self.logger.info("All required dependencies loaded successfully")
            return True
        except ImportError as e:
            self.logger.error(f"Failed to load dependencies: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process input data through the AI system.
        
        Args:
            input_data: Video path or data to process
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult: Standardized processing result
        """
        import time
        start_time = time.time()
        
        try:
            # Extract video path and metadata
            if isinstance(input_data, str):
                video_path = input_data
                metadata = kwargs.get('metadata', {})
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path'))
                metadata = input_data.get('metadata', {})
            else:
                raise ValueError(f"Unsupported input type: {type(input_data)}")
            
            # Process using existing sync method
            result = self.process_video(video_path, metadata)
            
            processing_time = time.time() - start_time
            result['processing_time'] = processing_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time,
                metadata={
                    'system_id': self.system_id,
                    'system_name': self.system_name,
                    'version': self.version
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            self.logger.error(f"Processing failed: {e}")
            
            return ProcessingResult(
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    def process_video(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Main processing method for generating edit suggestions."""
        try:
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Generate AI-powered editing suggestions."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        
        suggestions = []
        
        # Analyze pacing
        pacing_suggestions = self._analyze_pacing(cap, fps)
        suggestions.extend(pacing_suggestions)
        
        # Analyze transitions
        transition_suggestions = self._analyze_transitions(cap, fps)
        suggestions.extend(transition_suggestions)
        
        # Analyze content flow
        flow_suggestions = self._analyze_content_flow(cap, fps, duration)
        suggestions.extend(flow_suggestions)
        
        # Analyze visual composition
        composition_suggestions = self._analyze_composition(cap, fps)
        suggestions.extend(composition_suggestions)
        
        cap.release()
        
        # Sort suggestions by timestamp
        suggestions.sort(key=lambda x: x.get('timestamp', 0))
        
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'duration': duration,
            'total_suggestions': len(suggestions),
            'suggestions': suggestions,
            'summary': self._generate_summary(suggestions),
            'processing_method': 'primary',
            'metadata': metadata
        }
    
    def _analyze_pacing(self, cap: cv2.VideoCapture, fps: float) -> List[Dict]:
        """Analyze video pacing and suggest improvements."""
        suggestions = []
        
        if fps <= 0:
            return suggestions
        
        # Sample frames for motion analysis
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        motion_scores = []
        timestamps = []
        
        prev_frame = None
        sample_interval = max(1, int(fps))  # Sample every second
        
        for i in range(0, frame_count, sample_interval):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            
            if not ret:
                continue
                
            if prev_frame is not None:
                # Calculate motion between frames
                motion = self._calculate_motion(prev_frame, frame)
                motion_scores.append(motion)
                timestamps.append(i / fps)
            
            prev_frame = frame
        
        if not motion_scores:
            return suggestions
        
        # Identify slow sections
        avg_motion = np.mean(motion_scores)
        std_motion = np.std(motion_scores)
        motion_threshold = self.config['processing']['motion_threshold']
        
        for i, (motion, timestamp) in enumerate(zip(motion_scores, timestamps)):
            if motion < avg_motion * motion_threshold:  # Very low motion
                suggestions.append({
                    'type': 'pacing',
                    'timestamp': timestamp,
                    'duration': 1.0,
                    'suggestion': 'Consider speeding up this section or adding cuts',
                    'confidence': min(0.9, 1.0 - (motion / avg_motion)),
                    'reason': 'Low motion detected',
                    'metrics': {
                        'motion_score': float(motion),
                        'avg_motion': float(avg_motion)
                    }
                })
            elif motion > avg_motion + (2 * std_motion):  # Very high motion
                suggestions.append({
                    'type': 'pacing',
                    'timestamp': timestamp,
                    'duration': 1.0,
                    'suggestion': 'Consider slowing down to improve viewer comprehension',
                    'confidence': 0.7,
                    'reason': 'High motion detected',
                    'metrics': {
                        'motion_score': float(motion),
                        'avg_motion': float(avg_motion)
                    }
                })
        
        return suggestions
    
    def _analyze_transitions(self, cap: cv2.VideoCapture, fps: float) -> List[Dict]:
        """Analyze transitions between scenes."""
        suggestions = []
        
        if fps <= 0:
            return suggestions
        
        # Detect scene changes and suggest transitions
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        scene_changes = []
        
        prev_hist = None
        sample_interval = max(1, int(fps / 4))  # Sample 4 times per second
        
        for i in range(0, frame_count, sample_interval):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                continue
            
            # Calculate histogram for scene detection
            hist = cv2.calcHist([frame], [0, 1, 2], None, [8, 8, 8], [0, 256, 0, 256, 0, 256])
            hist = cv2.normalize(hist, hist).flatten()
            
            if prev_hist is not None:
                correlation = cv2.compareHist(prev_hist, hist, cv2.HISTCMP_CORREL)
                threshold = self.config['processing']['scene_change_threshold']
                
                if correlation < threshold:  # Scene change detected
                    timestamp = i / fps
                    scene_changes.append({
                        'timestamp': timestamp,
                        'correlation': float(correlation)
                    })
            
            prev_hist = hist
        
        # Suggest transitions for scene changes
        for change in scene_changes:
            suggestions.append({
                'type': 'transition',
                'timestamp': change['timestamp'],
                'duration': 0.5,
                'suggestion': 'Add smooth transition effect here (fade, wipe, or cut)',
                'confidence': min(0.9, 1.0 - change['correlation']),
                'reason': 'Scene change detected',
                'metrics': {
                    'correlation': change['correlation']
                }
            })
        
        return suggestions
    
    def _analyze_content_flow(self, cap: cv2.VideoCapture, fps: float, duration: float) -> List[Dict]:
        """Analyze overall content flow and structure."""
        suggestions = []
        
        # Suggest intro/outro based on video length
        if duration > 30:
            suggestions.append({
                'type': 'structure',
                'timestamp': 0,
                'duration': 3.0,
                'suggestion': 'Add an engaging hook or title card in the first 3 seconds',
                'confidence': 0.9,
                'reason': 'Video longer than 30 seconds needs strong opening',
                'metrics': {
                    'video_duration': duration
                }
            })
            
            suggestions.append({
                'type': 'structure', 
                'timestamp': max(0, duration - 5),
                'duration': 5.0,
                'suggestion': 'Add call-to-action, subscribe reminder, or end screen',
                'confidence': 0.85,
                'reason': 'End of video needs clear closure',
                'metrics': {
                    'video_duration': duration
                }
            })
        
        # Suggest mid-roll elements for longer videos
        if duration > 120:  # Videos longer than 2 minutes
            mid_point = duration / 2
            suggestions.append({
                'type': 'structure',
                'timestamp': mid_point,
                'duration': 2.0,
                'suggestion': 'Consider adding a chapter marker or visual break',
                'confidence': 0.7,
                'reason': 'Long-form content benefits from clear sections',
                'metrics': {
                    'video_duration': duration,
                    'suggested_position': 'midpoint'
                }
            })
        
        return suggestions
    
    def _analyze_composition(self, cap: cv2.VideoCapture, fps: float) -> List[Dict]:
        """Analyze visual composition and framing."""
        suggestions = []
        
        if fps <= 0:
            return suggestions
        
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        sample_interval = max(1, int(fps * 5))  # Sample every 5 seconds
        
        for i in range(0, frame_count, sample_interval):
            cap.set(cv2.CAP_PROP_POS_FRAMES, i)
            ret, frame = cap.read()
            if not ret:
                continue
            
            timestamp = i / fps
            
            # Check for common composition issues
            brightness = np.mean(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY))
            
            if brightness < 50:  # Very dark
                suggestions.append({
                    'type': 'composition',
                    'timestamp': timestamp,
                    'duration': 1.0,
                    'suggestion': 'Consider brightening this section or adding color correction',
                    'confidence': 0.8,
                    'reason': 'Low brightness detected',
                    'metrics': {
                        'brightness': float(brightness)
                    }
                })
            elif brightness > 200:  # Very bright
                suggestions.append({
                    'type': 'composition',
                    'timestamp': timestamp,
                    'duration': 1.0,
                    'suggestion': 'Consider reducing exposure or adding contrast',
                    'confidence': 0.8,
                    'reason': 'High brightness detected',
                    'metrics': {
                        'brightness': float(brightness)
                    }
                })
        
        return suggestions
    
    def _calculate_motion(self, frame1: np.ndarray, frame2: np.ndarray) -> float:
        """Calculate motion between two frames."""
        try:
            gray1 = cv2.cvtColor(frame1, cv2.COLOR_BGR2GRAY)
            gray2 = cv2.cvtColor(frame2, cv2.COLOR_BGR2GRAY)
            
            # Resize for faster computation
            scale = 0.25
            gray1 = cv2.resize(gray1, None, fx=scale, fy=scale)
            gray2 = cv2.resize(gray2, None, fx=scale, fy=scale)
            
            diff = cv2.absdiff(gray1, gray2)
            motion = np.mean(diff)
            
            return float(motion)
        except Exception as e:
            self.logger.error(f"Motion calculation error: {e}")
            return 0.0
    
    def _generate_summary(self, suggestions: List[Dict]) -> Dict[str, Any]:
        """Generate a summary of all suggestions."""
        if not suggestions:
            return {
                'total': 0,
                'by_type': {},
                'priority_actions': []
            }
        
        # Count suggestions by type
        by_type = {}
        for s in suggestions:
            stype = s.get('type', 'unknown')
            by_type[stype] = by_type.get(stype, 0) + 1
        
        # Identify high-priority actions
        priority_actions = [
            s for s in suggestions 
            if s.get('confidence', 0) >= 0.8
        ][:3]  # Top 3 high-confidence suggestions
        
        return {
            'total': len(suggestions),
            'by_type': by_type,
            'priority_actions': priority_actions,
            'average_confidence': np.mean([s.get('confidence', 0.5) for s in suggestions])
        }
    
    def _fallback_process(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Fallback processing with basic suggestions."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'suggestions': [
                {
                    'type': 'general',
                    'timestamp': 0,
                    'suggestion': 'Review video pacing and add engaging elements',
                    'confidence': 0.5,
                    'reason': 'Fallback mode - full analysis unavailable'
                },
                {
                    'type': 'general',
                    'timestamp': 0,
                    'suggestion': 'Consider adding transitions between major sections',
                    'confidence': 0.5,
                    'reason': 'Standard editing recommendation'
                }
            ],
            'processing_method': 'fallback',
            'metadata': metadata
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Check system health and dependencies."""
        return {
            'status': 'ready',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'requires_gpu': self.requires_gpu,
            'dependencies': self._check_dependencies()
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
            import sklearn
            dependencies['scikit-learn'] = True
        except ImportError:
            dependencies['scikit-learn'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        try:
            import yaml
            dependencies['yaml'] = True
        except ImportError:
            dependencies['yaml'] = False
        
        return dependencies