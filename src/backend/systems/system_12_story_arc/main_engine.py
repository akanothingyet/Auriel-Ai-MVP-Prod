"""
System 12: Story Arc Detection
Analyzes narrative structure, story beats, and dramatic arcs in video content.
"""

import cv2
import numpy as np
import logging
from typing import List, Dict, Any, Optional
import os
import sys
from pathlib import Path
import yaml
import torch
from sklearn.cluster import KMeans

# Import base engine
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

class StoryArcEngine(BaseAIEngine):
    """
    Story Arc Detection System
    Identifies narrative patterns, story beats, and dramatic structure in videos.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """Initialize the Story Arc Detection engine."""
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
            engine_name="Story Arc Detection Engine",
            config=system_config,
            enable_metrics=True
        )
        
        # System identification
        self.system_id = "12"
        self.system_name = "Story Arc Detection"
        self.version = "1.0.0"
        self.system_type = "video_analysis"
        self.requires_gpu = torch.cuda.is_available()
        
        # Story arc parameters
        self.segment_duration = 5.0  # seconds
        self.min_arc_length = 3  # minimum segments for arc detection
        self.narrative_threshold = 0.3
        
        # Initialize models (simplified for production)
        self._initialize_models()
        
        # Story structure templates
        self.story_templates = self._initialize_story_templates()
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def _initialize_models(self):
        """Initialize models for narrative analysis."""
        try:
            # Check if transformers models can be loaded
            self.models_loaded = False
            
            # In production, we'd load transformer models here
            # For now, using fallback methods
            self.tokenizer = None
            self.text_model = None
            self.sentiment_analyzer = None
            
            # Try to import transformers
            try:
                from transformers import pipeline
                # Initialize sentiment analysis pipeline
                self.sentiment_analyzer = pipeline(
                    "sentiment-analysis",
                    model="distilbert-base-uncased-finetuned-sst-2-english",
                    device=0 if self.requires_gpu else -1
                )
                self.models_loaded = True
                self.logger.info("Transformer models loaded successfully")
            except Exception as e:
                self.logger.warning(f"Could not load transformer models: {e}")
                self.models_loaded = False
            
        except Exception as e:
            self.logger.error(f"Model initialization failed: {e}")
            self.models_loaded = False
    
    def _initialize_story_templates(self) -> Dict[str, List[str]]:
        """Initialize story arc templates based on common narrative structures."""
        return {
            'three_act': [
                'setup',
                'confrontation', 
                'resolution'
            ],
            'heros_journey': [
                'ordinary_world',
                'call_to_adventure',
                'refusal_of_call',
                'meeting_mentor',
                'crossing_threshold',
                'tests_allies_enemies',
                'approach_to_ordeal',
                'ordeal',
                'reward',
                'road_back',
                'resurrection',
                'return_with_elixir'
            ],
            'freytags_pyramid': [
                'exposition',
                'rising_action',
                'climax',
                'falling_action',
                'denouement'
            ],
            'viral_content': [
                'hook',
                'build_tension',
                'payoff',
                'call_to_action'
            ],
            'documentary': [
                'introduction',
                'context_setting',
                'deep_dive',
                'climax_revelation',
                'conclusion'
            ]
        }
    
    async def _load_model(self) -> bool:
        """
        Load the AI model(s) for this engine.
        For story arc detection, we use transformer models for sentiment analysis.
        """
        try:
            # Initialize models (reuse existing logic)
            self._initialize_models()
            return self.models_loaded
        except Exception as e:
            self.logger.error(f"Failed to load model: {e}")
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process video to detect story arc and narrative structure.
        
        Args:
            input_data: Path to the video file or video data
            **kwargs: Additional parameters
            
        Returns:
            ProcessingResult containing story arc analysis
        """
        try:
            # Extract video path from input
            if isinstance(input_data, str):
                video_path = input_data
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path', input_data.get('path', ''))
            else:
                video_path = str(input_data)
            
            metadata = kwargs.get('metadata', {})
            result = self._primary_process(video_path, metadata)
            
            return ProcessingResult(
                success=result.get('status') == 'success',
                data=result,
                processing_time=result.get('processing_time', 0.0)
            )
        except Exception as e:
            self.logger.error(f"Story arc processing failed: {e}")
            return ProcessingResult(
                success=False,
                error=str(e),
                data=self._create_error_response(str(e))
            )
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary story arc detection processing."""
        try:
            # Extract visual narrative features
            visual_segments = self._extract_visual_segments(video_path)
            
            if not visual_segments:
                return self._create_error_response("Could not extract visual segments")
            
            # Analyze narrative structure
            narrative_analysis = self._analyze_narrative_structure(visual_segments)
            
            # Detect story beats
            story_beats = self._detect_story_beats(visual_segments)
            
            # Match against story templates
            template_matches = self._match_story_templates(story_beats)
            
            # Calculate narrative engagement score
            engagement_score = self._calculate_narrative_engagement(
                narrative_analysis, story_beats, template_matches
            )
            
            # Generate clip suggestions based on story beats
            clip_suggestions = self._generate_clip_suggestions(story_beats, visual_segments)
            
            result = {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'visual_segments': len(visual_segments),
                'narrative_analysis': narrative_analysis,
                'story_beats': story_beats,
                'template_matches': template_matches,
                'engagement_score': float(engagement_score),
                'clip_suggestions': clip_suggestions,
                'processing_time': 0.0,
                'status': 'success'
            }
            
            self.logger.info(f"Analyzed story structure with {len(story_beats)} beats, engagement score: {engagement_score:.2f}")
            return result
            
        except Exception as e:
            self.logger.error(f"Primary processing error: {e}")
            return self._create_error_response(str(e))
    
    def _extract_visual_segments(self, video_path: str) -> List[Dict]:
        """Extract visual segments for narrative analysis."""
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                self.logger.error(f"Cannot open video: {video_path}")
                return []
            
            segments = []
            frame_count = 0
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            
            if fps <= 0:
                fps = 30  # Default FPS
            
            frames_per_segment = int(fps * self.segment_duration)
            
            current_segment_frames = []
            segment_start_time = 0
            
            # Sample frames for efficiency
            sample_rate = max(1, frames_per_segment // 10)  # Sample 10 frames per segment
            
            while frame_count < total_frames:
                ret, frame = cap.read()
                if not ret:
                    break
                
                # Sample frames
                if frame_count % sample_rate == 0:
                    current_segment_frames.append(frame)
                
                # Process segment when it's full
                if frame_count > 0 and frame_count % frames_per_segment == 0:
                    if current_segment_frames:
                        timestamp = segment_start_time
                        segment_features = self._analyze_visual_segment(
                            current_segment_frames, timestamp
                        )
                        
                        if segment_features:
                            segments.append(segment_features)
                        
                        # Start new segment
                        current_segment_frames = []
                        segment_start_time = frame_count / fps
                
                frame_count += 1
            
            # Process final segment if exists
            if current_segment_frames:
                timestamp = segment_start_time
                segment_features = self._analyze_visual_segment(
                    current_segment_frames, timestamp
                )
                if segment_features:
                    segments.append(segment_features)
            
            cap.release()
            self.logger.info(f"Extracted {len(segments)} visual segments")
            return segments
            
        except Exception as e:
            self.logger.error(f"Visual segment extraction error: {e}")
            return []
    
    def _analyze_visual_segment(self, frames: List[np.ndarray], timestamp: float) -> Optional[Dict]:
        """Analyze visual features of a segment for narrative content."""
        try:
            if not frames:
                return None
            
            # Calculate visual features
            brightness_values = []
            motion_values = []
            
            prev_gray = None
            for frame in frames:
                # Brightness analysis
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                brightness = np.mean(gray)
                brightness_values.append(brightness)
                
                # Motion detection
                if prev_gray is not None:
                    diff = cv2.absdiff(prev_gray, gray)
                    motion = np.mean(diff)
                    motion_values.append(motion)
                
                prev_gray = gray
            
            # Calculate segment statistics
            avg_brightness = float(np.mean(brightness_values))
            brightness_variance = float(np.var(brightness_values))
            avg_motion = float(np.mean(motion_values)) if motion_values else 0
            
            # Calculate visual intensity (for climax detection)
            visual_intensity = avg_motion * (1 + brightness_variance / 1000)
            
            # Detect scene changes within segment
            scene_changes = self._detect_scene_changes_in_segment(frames)
            
            return {
                'timestamp': timestamp,
                'duration': self.segment_duration,
                'avg_brightness': avg_brightness,
                'brightness_variance': brightness_variance,
                'motion_intensity': avg_motion,
                'visual_intensity': float(visual_intensity),
                'scene_changes': scene_changes,
                'complexity_score': float(brightness_variance + avg_motion)
            }
            
        except Exception as e:
            self.logger.error(f"Visual segment analysis error at {timestamp}s: {e}")
            return None
    
    def _detect_scene_changes_in_segment(self, frames: List[np.ndarray]) -> int:
        """Count scene changes within a segment."""
        if len(frames) < 2:
            return 0
        
        changes = 0
        
        for i in range(1, len(frames)):
            try:
                prev_gray = cv2.cvtColor(frames[i-1], cv2.COLOR_BGR2GRAY)
                curr_gray = cv2.cvtColor(frames[i], cv2.COLOR_BGR2GRAY)
                
                # Calculate histogram difference
                prev_hist = cv2.calcHist([prev_gray], [0], None, [256], [0, 256])
                curr_hist = cv2.calcHist([curr_gray], [0], None, [256], [0, 256])
                
                correlation = cv2.compareHist(prev_hist, curr_hist, cv2.HISTCMP_CORREL)
                
                if correlation < 0.7:  # Scene change threshold
                    changes += 1
            except:
                continue
        
        return changes
    
    def _analyze_narrative_structure(self, visual_segments: List[Dict]) -> Dict:
        """Analyze overall narrative structure."""
        if not visual_segments:
            return {'narrative_flow': 'static', 'intensity_curve': [], 'pacing': 'unknown'}
        
        # Extract intensity curve
        intensity_curve = [segment['visual_intensity'] for segment in visual_segments]
        
        # Analyze pacing
        motion_values = [segment['motion_intensity'] for segment in visual_segments]
        avg_motion = np.mean(motion_values)
        motion_variance = np.var(motion_values)
        
        if avg_motion > 15 and motion_variance > 50:
            pacing = 'dynamic'
        elif avg_motion > 8:
            pacing = 'moderate'
        else:
            pacing = 'slow'
        
        # Detect narrative flow pattern
        narrative_flow = self._detect_narrative_flow(intensity_curve)
        
        # Calculate narrative complexity
        complexity = self._calculate_narrative_complexity(visual_segments)
        
        return {
            'narrative_flow': narrative_flow,
            'intensity_curve': intensity_curve[:10],  # Limit for response size
            'pacing': pacing,
            'complexity': float(complexity),
            'total_segments': len(visual_segments),
            'avg_intensity': float(np.mean(intensity_curve))
        }
    
    def _detect_narrative_flow(self, intensity_curve: List[float]) -> str:
        """Detect the type of narrative flow from intensity curve."""
        if len(intensity_curve) < 3:
            return 'insufficient_data'
        
        # Smooth the curve
        smoothed = np.convolve(intensity_curve, np.ones(3)/3, mode='valid')
        
        # Find peaks
        peaks = []
        for i in range(1, len(smoothed) - 1):
            if smoothed[i] > smoothed[i-1] and smoothed[i] > smoothed[i+1]:
                peaks.append(i)
        
        # Classify narrative pattern
        if len(peaks) == 1 and peaks[0] > len(smoothed) * 0.6:
            return 'climax_ending'  # Build to climax at end
        elif len(peaks) == 1 and peaks[0] < len(smoothed) * 0.4:
            return 'hook_opening'  # Strong opening hook
        elif len(peaks) >= 2:
            return 'multi_peak'  # Multiple tension points
        elif len(smoothed) > 1 and np.all(np.diff(smoothed) > -0.1):
            return 'rising_action'  # Continuous build
        elif len(smoothed) > 1 and np.all(np.diff(smoothed) < 0.1):
            return 'falling_action'  # Continuous decline
        else:
            return 'fluctuating'
    
    def _calculate_narrative_complexity(self, visual_segments: List[Dict]) -> float:
        """Calculate narrative complexity score."""
        if not visual_segments:
            return 0.0
        
        # Factors contributing to complexity
        scene_changes = sum(segment['scene_changes'] for segment in visual_segments)
        motion_variance = np.var([segment['motion_intensity'] for segment in visual_segments])
        brightness_variance = np.var([segment['brightness_variance'] for segment in visual_segments])
        
        # Normalize and combine
        complexity = (scene_changes / len(visual_segments)) * 0.4 + \
                    min(motion_variance / 100, 1.0) * 0.3 + \
                    min(brightness_variance / 1000, 1.0) * 0.3
        
        return float(min(complexity, 1.0))
    
    def _detect_story_beats(self, visual_segments: List[Dict]) -> List[Dict]:
        """Detect story beats based on visual analysis."""
        beats = []
        
        if not visual_segments:
            return beats
        
        intensity_curve = [segment['visual_intensity'] for segment in visual_segments]
        
        if len(intensity_curve) < 2:
            return beats
        
        # Calculate statistics for beat detection
        mean_intensity = np.mean(intensity_curve)
        std_intensity = np.std(intensity_curve)
        
        # Find significant intensity changes
        for i in range(1, len(visual_segments)):
            current_intensity = intensity_curve[i]
            prev_intensity = intensity_curve[i-1]
            
            intensity_change = current_intensity - prev_intensity
            
            # Detect different types of beats
            beat_type = None
            confidence = 0.0
            
            if std_intensity > 0:
                if intensity_change > std_intensity * 1.5:
                    beat_type = 'tension_rise'
                    confidence = min(intensity_change / (std_intensity * 2), 1.0)
                elif intensity_change < -std_intensity * 1.5:
                    beat_type = 'tension_drop'
                    confidence = min(abs(intensity_change) / (std_intensity * 2), 1.0)
                elif current_intensity > mean_intensity + std_intensity:
                    beat_type = 'high_intensity'
                    confidence = 0.6
            
            if visual_segments[i]['scene_changes'] > 2:
                beat_type = 'scene_transition'
                confidence = 0.5
            
            if beat_type and confidence > 0.3:
                beats.append({
                    'timestamp': visual_segments[i]['timestamp'],
                    'type': beat_type,
                    'confidence': float(confidence),
                    'intensity': float(current_intensity),
                    'description': self._get_beat_description(beat_type)
                })
        
        # Limit beats for response size
        return beats[:20]
    
    def _get_beat_description(self, beat_type: str) -> str:
        """Get description for story beat type."""
        descriptions = {
            'tension_rise': 'Significant increase in visual intensity',
            'tension_drop': 'Sudden decrease in intensity - potential resolution',
            'high_intensity': 'Peak intensity moment - potential climax',
            'scene_transition': 'Major visual transition - narrative shift'
        }
        return descriptions.get(beat_type, 'Narrative beat detected')
    
    def _match_story_templates(self, story_beats: List[Dict]) -> Dict:
        """Match detected story beats against known story templates."""
        template_scores = {}
        
        for template_name, template_structure in self.story_templates.items():
            score = self._calculate_template_match_score(story_beats, template_structure)
            template_scores[template_name] = float(score)
        
        # Find best matching template
        if template_scores:
            best_template = max(template_scores.items(), key=lambda x: x[1])
        else:
            best_template = ('unknown', 0.0)
        
        return {
            'best_match': best_template[0],
            'match_score': float(best_template[1]),
            'all_scores': template_scores
        }
    
    def _calculate_template_match_score(self, story_beats: List[Dict], template_structure: List[str]) -> float:
        """Calculate how well story beats match a template structure."""
        if not story_beats or not template_structure:
            return 0.0
        
        # Simple heuristic matching based on beat distribution
        total_beats = len(story_beats)
        expected_beats = len(template_structure)
        
        # Score based on beat count similarity
        count_score = 1.0 - abs(total_beats - expected_beats) / max(total_beats, expected_beats)
        
        # Score based on intensity distribution
        if total_beats >= 2:
            intensities = [beat['intensity'] for beat in story_beats]
            
            # Check if intensity follows expected pattern
            if template_structure == self.story_templates.get('three_act', []):
                # Expect climax in final third
                if total_beats >= 3:
                    final_third_intensity = np.mean(intensities[-total_beats//3:])
                    early_intensity = np.mean(intensities[:total_beats//3])
                    distribution_score = 0.8 if final_third_intensity > early_intensity else 0.4
                else:
                    distribution_score = 0.5
            elif template_structure == self.story_templates.get('viral_content', []):
                # Expect strong hook at beginning
                if intensities[0] > np.mean(intensities):
                    distribution_score = 0.7
                else:
                    distribution_score = 0.3
            else:
                distribution_score = 0.5
        else:
            distribution_score = 0.3
        
        return (count_score * 0.4 + distribution_score * 0.6)
    
    def _calculate_narrative_engagement(self, narrative_analysis: Dict, story_beats: List[Dict], 
                                       template_matches: Dict) -> float:
        """Calculate engagement score based on narrative structure."""
        base_score = 0.5
        
        # Narrative flow contribution
        flow_scores = {
            'climax_ending': 0.3,
            'hook_opening': 0.25,
            'multi_peak': 0.2,
            'rising_action': 0.15,
            'fluctuating': 0.1,
            'falling_action': 0.05,
            'static': 0.0
        }
        flow_score = flow_scores.get(narrative_analysis.get('narrative_flow', 'static'), 0.0)
        
        # Pacing contribution
        pacing_scores = {'dynamic': 0.2, 'moderate': 0.15, 'slow': 0.1}
        pacing_score = pacing_scores.get(narrative_analysis.get('pacing', 'slow'), 0.0)
        
        # Story beats contribution
        beat_score = min(len(story_beats) * 0.05, 0.3)  # Up to 0.3 for having story beats
        
        # Template match contribution
        template_score = template_matches.get('match_score', 0.0) * 0.2
        
        # Complexity bonus (moderate complexity is best)
        complexity = narrative_analysis.get('complexity', 0.0)
        if 0.3 <= complexity <= 0.7:
            complexity_bonus = 0.1
        else:
            complexity_bonus = 0.0
        
        total_score = base_score + flow_score + pacing_score + beat_score + template_score + complexity_bonus
        return min(total_score, 2.0)  # Cap at 2.0
    
    def _generate_clip_suggestions(self, story_beats: List[Dict], visual_segments: List[Dict]) -> List[Dict]:
        """Generate clip suggestions based on story beats."""
        suggestions = []
        
        # Find high-confidence beats for clip suggestions
        high_confidence_beats = [b for b in story_beats if b['confidence'] > 0.5]
        
        for beat in high_confidence_beats[:5]:  # Limit to 5 suggestions
            # Find surrounding context
            start_time = max(0, beat['timestamp'] - 5)
            end_time = beat['timestamp'] + 10
            
            suggestions.append({
                'start_time': start_time,
                'end_time': end_time,
                'reason': f"{beat['type']}: {beat['description']}",
                'confidence': float(beat['confidence'])
            })
        
        return suggestions
    
    def _create_error_response(self, error_message: str) -> Dict[str, Any]:
        """Create error response."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'status': 'error',
            'error': error_message,
            'narrative_analysis': {
                'narrative_flow': 'unknown',
                'pacing': 'unknown',
                'complexity': 0.0
            },
            'story_beats': [],
            'template_matches': {'best_match': 'unknown', 'match_score': 0.0},
            'engagement_score': 0.0
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for story arc detection system."""
        return {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'models_loaded': self.models_loaded,
            'supported_templates': list(self.story_templates.keys()),
            'gpu_available': self.requires_gpu
        }