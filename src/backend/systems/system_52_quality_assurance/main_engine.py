"""
System 52: Quality Assurance Engine
Automated quality checks and validation for video processing and AI outputs
"""

import pandas as pd
import numpy as np
import logging
import time
import hashlib
import json
from typing import List, Dict, Any, Optional, Tuple
import yaml
import os
from datetime import datetime, timedelta
import cv2
import statistics
from pathlib import Path

class QualityAssuranceEngine:
    def __init__(self):
        self.system_id = "52"
        self.system_name = "Quality Assurance Engine"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # Quality assurance state
        self.quality_history = []
        self.test_suites = {}
        self.validation_results = {}
        self.quality_baselines = {}
        self.start_time = time.time()
        
        # Quality metrics
        self.quality_thresholds = self.config.get('quality_thresholds', {})
        self.test_categories = ['technical', 'content', 'ai_output', 'performance', 'compliance']
        
        self.logger = logging.getLogger(__name__)
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process(self, video_path: str, **kwargs) -> Dict[str, Any]:
        """
        Perform comprehensive quality assurance checks on video processing.
        
        Args:
            video_path: Path to the video file
            **kwargs: Additional parameters including AI system outputs
            
        Returns:
            Dictionary containing quality assessment results and recommendations
        """
        try:
            metadata = kwargs.get('metadata', {})
            ai_outputs = kwargs.get('ai_outputs', {})
            return self._primary_process(video_path, metadata, ai_outputs)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, kwargs.get('metadata'))
    
    def _primary_process(self, video_path: str, metadata: Dict = None, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Primary quality assurance processing."""
        # Technical quality assessment
        technical_quality = self._assess_technical_quality(video_path, metadata)
        
        # Content quality assessment
        content_quality = self._assess_content_quality(video_path, metadata, ai_outputs)
        
        # AI output validation
        ai_output_validation = self._validate_ai_outputs(ai_outputs)
        
        # Performance quality assessment
        performance_quality = self._assess_performance_quality(ai_outputs)
        
        # Compliance and safety checks
        compliance_checks = self._perform_compliance_checks(video_path, metadata, ai_outputs)
        
        # Overall quality scoring
        overall_quality = self._calculate_overall_quality_score(
            technical_quality, content_quality, ai_output_validation, 
            performance_quality, compliance_checks
        )
        
        # Generate quality report
        quality_report = self._generate_quality_report(
            technical_quality, content_quality, ai_output_validation,
            performance_quality, compliance_checks, overall_quality
        )
        
        # Quality improvement recommendations
        improvement_recommendations = self._generate_improvement_recommendations(
            technical_quality, content_quality, ai_output_validation,
            performance_quality, compliance_checks
        )
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'analysis_timestamp': datetime.now().isoformat(),
            'video_path': video_path,
            'technical_quality': technical_quality,
            'content_quality': content_quality,
            'ai_output_validation': ai_output_validation,
            'performance_quality': performance_quality,
            'compliance_checks': compliance_checks,
            'overall_quality': overall_quality,
            'quality_report': quality_report,
            'improvement_recommendations': improvement_recommendations,
            'processing_time': time.time() - self.start_time,
            'status': 'success'
        }
        
        # Store quality data
        self._store_quality_data(result)
        
        return result
    
    def _assess_technical_quality(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Assess technical quality of the video file."""
        technical_quality = {
            'video_integrity': self._check_video_integrity(video_path),
            'format_compliance': self._check_format_compliance(video_path, metadata),
            'resolution_quality': self._assess_resolution_quality(video_path),
            'frame_rate_quality': self._assess_frame_rate_quality(video_path),
            'audio_quality': self._assess_audio_quality(video_path),
            'compression_quality': self._assess_compression_quality(video_path),
            'metadata_completeness': self._check_metadata_completeness(metadata)
        }
        
        # Calculate technical quality score
        technical_quality['technical_score'] = self._calculate_technical_score(technical_quality)
        
        return technical_quality
    
    def _check_video_integrity(self, video_path: str) -> Dict[str, Any]:
        """Check video file integrity and corruption."""
        integrity_check = {
            'file_exists': os.path.exists(video_path),
            'file_size_valid': False,
            'header_valid': False,
            'no_corruption_detected': False,
            'checksum_valid': False
        }
        
        if integrity_check['file_exists']:
            try:
                # Check file size
                file_size = os.path.getsize(video_path)
                integrity_check['file_size_valid'] = file_size > 1024  # At least 1KB
                integrity_check['file_size_mb'] = round(file_size / (1024 * 1024), 2)
                
                # Try to open with cv2 to check basic validity
                cap = cv2.VideoCapture(video_path)
                if cap.isOpened():
                    integrity_check['header_valid'] = True
                    
                    # Read first few frames to check for corruption
                    frame_count = 0
                    corruption_detected = False
                    
                    for i in range(min(10, int(cap.get(cv2.CAP_PROP_FRAME_COUNT)))):
                        ret, frame = cap.read()
                        if ret:
                            frame_count += 1
                            # Check for obviously corrupted frames
                            if frame is None or frame.size == 0:
                                corruption_detected = True
                                break
                        else:
                            corruption_detected = True
                            break
                    
                    integrity_check['no_corruption_detected'] = not corruption_detected
                    integrity_check['readable_frames'] = frame_count
                    
                cap.release()
                
                # Calculate file checksum for integrity verification
                integrity_check['checksum'] = self._calculate_file_checksum(video_path)
                integrity_check['checksum_valid'] = len(integrity_check['checksum']) == 64  # SHA-256
                
            except Exception as e:
                integrity_check['error'] = f"Integrity check failed: {str(e)}"
        
        return integrity_check
    
    def _calculate_file_checksum(self, file_path: str) -> str:
        """Calculate SHA-256 checksum of file."""
        hash_sha256 = hashlib.sha256()
        try:
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_sha256.update(chunk)
            return hash_sha256.hexdigest()
        except Exception:
            return ""
    
    def _check_format_compliance(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Check video format compliance with standards."""
        compliance = {
            'container_format': 'unknown',
            'video_codec': 'unknown',
            'audio_codec': 'unknown',
            'format_supported': False,
            'codec_compliance': False
        }
        
        try:
            cap = cv2.VideoCapture(video_path)
            if cap.isOpened():
                # Get basic format information
                fourcc = cap.get(cv2.CAP_PROP_FOURCC)
                compliance['fourcc_code'] = int(fourcc)
                
                # Determine container format from file extension
                file_ext = Path(video_path).suffix.lower()
                format_mapping = {
                    '.mp4': 'MP4',
                    '.avi': 'AVI',
                    '.mov': 'QuickTime',
                    '.mkv': 'Matroska',
                    '.webm': 'WebM'
                }
                compliance['container_format'] = format_mapping.get(file_ext, 'unknown')
                
                # Check if format is supported
                supported_formats = ['MP4', 'AVI', 'QuickTime', 'WebM']
                compliance['format_supported'] = compliance['container_format'] in supported_formats
                
                # Basic codec compliance (simplified)
                compliance['codec_compliance'] = fourcc != 0
                
            cap.release()
            
        except Exception as e:
            compliance['error'] = f"Format check failed: {str(e)}"
        
        return compliance
    
    def _assess_resolution_quality(self, video_path: str) -> Dict[str, Any]:
        """Assess video resolution quality."""
        resolution_quality = {
            'width': 0,
            'height': 0,
            'aspect_ratio': 0.0,
            'resolution_category': 'unknown',
            'quality_score': 0.0
        }
        
        try:
            cap = cv2.VideoCapture(video_path)
            if cap.isOpened():
                width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                
                resolution_quality['width'] = width
                resolution_quality['height'] = height
                resolution_quality['aspect_ratio'] = width / height if height > 0 else 0
                
                # Categorize resolution
                total_pixels = width * height
                if total_pixels >= 3840 * 2160:  # 4K+
                    resolution_quality['resolution_category'] = '4K+'
                    resolution_quality['quality_score'] = 1.0
                elif total_pixels >= 1920 * 1080:  # 1080p
                    resolution_quality['resolution_category'] = '1080p'
                    resolution_quality['quality_score'] = 0.9
                elif total_pixels >= 1280 * 720:  # 720p
                    resolution_quality['resolution_category'] = '720p'
                    resolution_quality['quality_score'] = 0.7
                elif total_pixels >= 854 * 480:  # 480p
                    resolution_quality['resolution_category'] = '480p'
                    resolution_quality['quality_score'] = 0.5
                else:
                    resolution_quality['resolution_category'] = 'low'
                    resolution_quality['quality_score'] = 0.3
                
            cap.release()
            
        except Exception as e:
            resolution_quality['error'] = f"Resolution assessment failed: {str(e)}"
        
        return resolution_quality
    
    def _assess_frame_rate_quality(self, video_path: str) -> Dict[str, Any]:
        """Assess video frame rate quality."""
        frame_rate_quality = {
            'fps': 0.0,
            'frame_rate_category': 'unknown',
            'quality_score': 0.0,
            'frame_consistency': False
        }
        
        try:
            cap = cv2.VideoCapture(video_path)
            if cap.isOpened():
                fps = cap.get(cv2.CAP_PROP_FPS)
                frame_rate_quality['fps'] = fps
                
                # Categorize frame rate
                if fps >= 60:
                    frame_rate_quality['frame_rate_category'] = 'high_fps'
                    frame_rate_quality['quality_score'] = 1.0
                elif fps >= 30:
                    frame_rate_quality['frame_rate_category'] = 'standard'
                    frame_rate_quality['quality_score'] = 0.8
                elif fps >= 24:
                    frame_rate_quality['frame_rate_category'] = 'cinematic'
                    frame_rate_quality['quality_score'] = 0.7
                elif fps >= 15:
                    frame_rate_quality['frame_rate_category'] = 'low'
                    frame_rate_quality['quality_score'] = 0.4
                else:
                    frame_rate_quality['frame_rate_category'] = 'very_low'
                    frame_rate_quality['quality_score'] = 0.2
                
                # Check frame consistency (simplified)
                frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                duration = frame_count / fps if fps > 0 else 0
                frame_rate_quality['duration_seconds'] = duration
                frame_rate_quality['frame_consistency'] = fps > 10 and frame_count > 0
                
            cap.release()
            
        except Exception as e:
            frame_rate_quality['error'] = f"Frame rate assessment failed: {str(e)}"
        
        return frame_rate_quality
    
    def _assess_audio_quality(self, video_path: str) -> Dict[str, Any]:
        """Assess audio quality (basic assessment without audio processing libraries)."""
        audio_quality = {
            'has_audio': False,
            'audio_channels': 0,
            'sample_rate': 0,
            'audio_quality_score': 0.0
        }
        
        try:
            # This is a simplified audio quality assessment
            # In a full implementation, you would use librosa or similar
            cap = cv2.VideoCapture(video_path)
            if cap.isOpened():
                # OpenCV doesn't provide direct audio info, so this is a placeholder
                # In practice, you'd use ffprobe or similar tools
                audio_quality['has_audio'] = True  # Assume audio exists
                audio_quality['audio_channels'] = 2  # Assume stereo
                audio_quality['sample_rate'] = 44100  # Assume standard sample rate
                audio_quality['audio_quality_score'] = 0.7  # Default score
                
            cap.release()
            
        except Exception as e:
            audio_quality['error'] = f"Audio assessment failed: {str(e)}"
        
        return audio_quality
    
    def _assess_compression_quality(self, video_path: str) -> Dict[str, Any]:
        """Assess video compression quality."""
        compression_quality = {
            'bitrate_estimated': 0,
            'compression_ratio': 0.0,
            'quality_loss_detected': False,
            'compression_score': 0.0
        }
        
        try:
            cap = cv2.VideoCapture(video_path)
            if cap.isOpened():
                # Estimate bitrate from file size and duration
                file_size = os.path.getsize(video_path)
                frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                fps = cap.get(cv2.CAP_PROP_FPS)
                
                if fps > 0 and frame_count > 0:
                    duration = frame_count / fps
                    bitrate_bps = (file_size * 8) / duration  # bits per second
                    compression_quality['bitrate_estimated'] = int(bitrate_bps / 1000)  # kbps
                    
                    # Assess compression quality based on bitrate and resolution
                    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
                    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
                    pixels_per_second = width * height * fps
                    
                    bits_per_pixel = bitrate_bps / pixels_per_second if pixels_per_second > 0 else 0
                    compression_quality['bits_per_pixel'] = bits_per_pixel
                    
                    # Quality scoring based on bits per pixel
                    if bits_per_pixel > 0.3:
                        compression_quality['compression_score'] = 1.0
                    elif bits_per_pixel > 0.1:
                        compression_quality['compression_score'] = 0.8
                    elif bits_per_pixel > 0.05:
                        compression_quality['compression_score'] = 0.6
                    else:
                        compression_quality['compression_score'] = 0.4
                        compression_quality['quality_loss_detected'] = True
                
            cap.release()
            
        except Exception as e:
            compression_quality['error'] = f"Compression assessment failed: {str(e)}"
        
        return compression_quality
    
    def _check_metadata_completeness(self, metadata: Dict = None) -> Dict[str, Any]:
        """Check completeness and quality of metadata."""
        completeness = {
            'metadata_provided': metadata is not None,
            'required_fields_present': 0,
            'optional_fields_present': 0,
            'metadata_quality_score': 0.0
        }
        
        required_fields = ['title', 'duration', 'format']
        optional_fields = ['description', 'tags', 'timestamp', 'creator', 'category']
        
        if metadata:
            # Check required fields
            for field in required_fields:
                if field in metadata and metadata[field]:
                    completeness['required_fields_present'] += 1
            
            # Check optional fields
            for field in optional_fields:
                if field in metadata and metadata[field]:
                    completeness['optional_fields_present'] += 1
            
            # Calculate metadata quality score
            required_score = completeness['required_fields_present'] / len(required_fields)
            optional_score = completeness['optional_fields_present'] / len(optional_fields)
            completeness['metadata_quality_score'] = (required_score * 0.7) + (optional_score * 0.3)
        
        return completeness
    
    def _calculate_technical_score(self, technical_quality: Dict[str, Any]) -> float:
        """Calculate overall technical quality score."""
        scores = []
        
        # Video integrity score
        integrity = technical_quality.get('video_integrity', {})
        if integrity.get('file_exists') and integrity.get('header_valid') and integrity.get('no_corruption_detected'):
            scores.append(1.0)
        else:
            scores.append(0.3)
        
        # Resolution score
        resolution = technical_quality.get('resolution_quality', {})
        scores.append(resolution.get('quality_score', 0.0))
        
        # Frame rate score
        frame_rate = technical_quality.get('frame_rate_quality', {})
        scores.append(frame_rate.get('quality_score', 0.0))
        
        # Audio score
        audio = technical_quality.get('audio_quality', {})
        scores.append(audio.get('audio_quality_score', 0.0))
        
        # Compression score
        compression = technical_quality.get('compression_quality', {})
        scores.append(compression.get('compression_score', 0.0))
        
        # Metadata score
        metadata = technical_quality.get('metadata_completeness', {})
        scores.append(metadata.get('metadata_quality_score', 0.0))
        
        return sum(scores) / len(scores) if scores else 0.0
    
    def _assess_content_quality(self, video_path: str, metadata: Dict = None, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Assess content quality using AI outputs."""
        content_quality = {
            'visual_quality': self._assess_visual_content_quality(ai_outputs),
            'audio_content_quality': self._assess_audio_content_quality(ai_outputs),
            'content_consistency': self._assess_content_consistency(ai_outputs),
            'content_completeness': self._assess_content_completeness(ai_outputs),
            'content_relevance': self._assess_content_relevance(metadata, ai_outputs)
        }
        
        # Calculate overall content quality score
        content_quality['content_score'] = self._calculate_content_score(content_quality)
        
        return content_quality
    
    def _assess_visual_content_quality(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Assess visual content quality from AI analysis."""
        visual_quality = {
            'scene_detection_quality': 0.0,
            'object_detection_quality': 0.0,
            'face_detection_quality': 0.0,
            'visual_clarity_score': 0.0,
            'composition_score': 0.0
        }
        
        if ai_outputs:
            # Scene detection quality
            scene_data = ai_outputs.get('01', {})  # Scene detection system
            if scene_data and 'scenes' in scene_data:
                scenes = scene_data['scenes']
                if len(scenes) > 0:
                    visual_quality['scene_detection_quality'] = min(1.0, len(scenes) / 10)  # Normalize
            
            # Object detection quality
            object_data = ai_outputs.get('02', {})  # Object detection system
            if object_data and 'objects' in object_data:
                objects = object_data['objects']
                confidence_scores = [obj.get('confidence', 0) for obj in objects if isinstance(obj, dict)]
                if confidence_scores:
                    visual_quality['object_detection_quality'] = statistics.mean(confidence_scores)
            
            # Face detection quality
            face_data = ai_outputs.get('05', {})  # Face recognition system
            if face_data and 'faces' in face_data:
                faces = face_data['faces']
                if len(faces) > 0:
                    visual_quality['face_detection_quality'] = 0.8  # Assume good quality if faces detected
            
            # Visual clarity (from quality scoring system)
            quality_data = ai_outputs.get('25', {})  # Quality scoring system
            if quality_data and 'visual_quality' in quality_data:
                visual_quality['visual_clarity_score'] = quality_data['visual_quality']
        
        return visual_quality
    
    def _assess_audio_content_quality(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Assess audio content quality from AI analysis."""
        audio_quality = {
            'speech_quality': 0.0,
            'music_quality': 0.0,
            'audio_clarity': 0.0,
            'audio_consistency': 0.0
        }
        
        if ai_outputs:
            # Speech analysis quality
            speech_data = ai_outputs.get('15', {})  # Speech analysis system
            if speech_data and 'speech_segments' in speech_data:
                segments = speech_data['speech_segments']
                if len(segments) > 0:
                    audio_quality['speech_quality'] = 0.8  # Assume good if speech detected
            
            # Music analysis quality
            music_data = ai_outputs.get('14', {})  # Music recognition system
            if music_data and 'music_detected' in music_data:
                if music_data['music_detected']:
                    audio_quality['music_quality'] = 0.7
            
            # Audio analysis quality
            audio_data = ai_outputs.get('13', {})  # Audio analysis system
            if audio_data and 'audio_features' in audio_data:
                features = audio_data['audio_features']
                if features:
                    audio_quality['audio_clarity'] = 0.7
                    audio_quality['audio_consistency'] = 0.7
        
        return audio_quality
    
    def _assess_content_consistency(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Assess consistency across different AI analyses."""
        consistency = {
            'temporal_consistency': 0.0,
            'cross_modal_consistency': 0.0,
            'scene_continuity': 0.0,
            'overall_consistency_score': 0.0
        }
        
        if ai_outputs:
            # Check temporal consistency from scene detection
            scene_data = ai_outputs.get('01', {})
            if scene_data and 'scenes' in scene_data:
                scenes = scene_data['scenes']
                if len(scenes) > 1:
                    # Simple consistency check: scenes should have reasonable durations
                    durations = [scene.get('duration', 0) for scene in scenes if isinstance(scene, dict)]
                    if durations:
                        avg_duration = statistics.mean(durations)
                        if 1.0 <= avg_duration <= 30.0:  # Reasonable scene duration
                            consistency['temporal_consistency'] = 0.8
            
            # Check cross-modal consistency (audio-visual alignment)
            speech_data = ai_outputs.get('15', {})
            face_data = ai_outputs.get('05', {})
            if speech_data and face_data:
                # If there's speech and faces, assume good alignment
                consistency['cross_modal_consistency'] = 0.7
            
            # Scene continuity assessment
            consistency['scene_continuity'] = consistency['temporal_consistency']
        
        # Calculate overall consistency
        scores = [v for v in consistency.values() if isinstance(v, (int, float)) and v > 0]
        consistency['overall_consistency_score'] = statistics.mean(scores) if scores else 0.0
        
        return consistency
    
    def _assess_content_completeness(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Assess completeness of content analysis."""
        completeness = {
            'analysis_coverage': 0.0,
            'missing_analyses': [],
            'completeness_score': 0.0
        }
        
        expected_systems = ['01', '02', '05', '13', '15', '25']  # Core analysis systems
        
        if ai_outputs:
            analyzed_systems = [sys_id for sys_id in expected_systems if sys_id in ai_outputs]
            completeness['analysis_coverage'] = len(analyzed_systems) / len(expected_systems)
            completeness['missing_analyses'] = [sys_id for sys_id in expected_systems if sys_id not in ai_outputs]
            
            # Check quality of available analyses
            quality_scores = []
            for sys_id in analyzed_systems:
                sys_output = ai_outputs[sys_id]
                if isinstance(sys_output, dict) and sys_output:
                    quality_scores.append(0.8)  # Assume good quality if data exists
                else:
                    quality_scores.append(0.3)
            
            analysis_quality = statistics.mean(quality_scores) if quality_scores else 0.0
            completeness['completeness_score'] = (completeness['analysis_coverage'] * 0.6) + (analysis_quality * 0.4)
        
        return completeness
    
    def _assess_content_relevance(self, metadata: Dict = None, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Assess relevance of content analysis to metadata."""
        relevance = {
            'metadata_ai_alignment': 0.0,
            'content_category_match': 0.0,
            'relevance_score': 0.0
        }
        
        if metadata and ai_outputs:
            # Simple relevance check based on content type
            content_type = metadata.get('content_type', 'unknown')
            
            if content_type == 'educational':
                # Check for speech and text
                speech_data = ai_outputs.get('15', {})
                text_data = ai_outputs.get('07', {})
                if speech_data or text_data:
                    relevance['content_category_match'] = 0.9
            elif content_type == 'entertainment':
                # Check for faces and music
                face_data = ai_outputs.get('05', {})
                music_data = ai_outputs.get('14', {})
                if face_data or music_data:
                    relevance['content_category_match'] = 0.8
            
            # Check metadata-AI alignment
            title = metadata.get('title', '').lower()
            description = metadata.get('description', '').lower()
            
            # Simple keyword matching with AI outputs
            if 'music' in title or 'music' in description:
                if ai_outputs.get('14', {}):  # Music recognition
                    relevance['metadata_ai_alignment'] = 0.8
            
            if 'speech' in title or 'talk' in title:
                if ai_outputs.get('15', {}):  # Speech analysis
                    relevance['metadata_ai_alignment'] = 0.8
        
        # Calculate overall relevance score
        scores = [v for v in relevance.values() if isinstance(v, (int, float)) and v > 0]
        relevance['relevance_score'] = statistics.mean(scores) if scores else 0.0
        
        return relevance
    
    def _calculate_content_score(self, content_quality: Dict[str, Any]) -> float:
        """Calculate overall content quality score."""
        visual_quality = content_quality.get('visual_quality', {})
        audio_quality = content_quality.get('audio_content_quality', {})
        consistency = content_quality.get('content_consistency', {})
        completeness = content_quality.get('content_completeness', {})
        relevance = content_quality.get('content_relevance', {})
        
        # Extract scores
        visual_score = statistics.mean([v for v in visual_quality.values() if isinstance(v, (int, float))])
        audio_score = statistics.mean([v for v in audio_quality.values() if isinstance(v, (int, float))])
        consistency_score = consistency.get('overall_consistency_score', 0.0)
        completeness_score = completeness.get('completeness_score', 0.0)
        relevance_score = relevance.get('relevance_score', 0.0)
        
        # Weighted average
        weights = [0.25, 0.2, 0.2, 0.2, 0.15]
        scores = [visual_score, audio_score, consistency_score, completeness_score, relevance_score]
        
        return sum(w * s for w, s in zip(weights, scores))
    
    def _validate_ai_outputs(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Validate AI system outputs for quality and consistency."""
        validation = {
            'output_format_validation': self._validate_output_formats(ai_outputs),
            'data_consistency_validation': self._validate_data_consistency(ai_outputs),
            'confidence_score_validation': self._validate_confidence_scores(ai_outputs),
            'cross_system_validation': self._validate_cross_system_consistency(ai_outputs),
            'error_detection': self._detect_ai_output_errors(ai_outputs)
        }
        
        # Calculate overall validation score
        validation['validation_score'] = self._calculate_validation_score(validation)
        
        return validation
    
    def _validate_output_formats(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Validate that AI outputs follow expected formats."""
        format_validation = {
            'format_compliance': 0.0,
            'structure_validation': 0.0,
            'type_validation': 0.0,
            'format_errors': []
        }
        
        if ai_outputs:
            total_systems = len(ai_outputs)
            compliant_systems = 0
            
            for system_id, output in ai_outputs.items():
                try:
                    # Basic format checks
                    if isinstance(output, dict):
                        compliant_systems += 1
                        
                        # Check for required fields
                        if 'system_id' in output and 'timestamp' in output:
                            format_validation['structure_validation'] += 1
                        
                        # Check data types
                        if isinstance(output.get('system_id'), str):
                            format_validation['type_validation'] += 1
                            
                except Exception as e:
                    format_validation['format_errors'].append(f"System {system_id}: {str(e)}")
            
            if total_systems > 0:
                format_validation['format_compliance'] = compliant_systems / total_systems
                format_validation['structure_validation'] /= total_systems
                format_validation['type_validation'] /= total_systems
        
        return format_validation
    
    def _validate_data_consistency(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Validate data consistency across AI outputs."""
        consistency_validation = {
            'timestamp_consistency': 0.0,
            'duration_consistency': 0.0,
            'coordinate_consistency': 0.0,
            'consistency_errors': []
        }
        
        if ai_outputs:
            # Check timestamp consistency
            timestamps = []
            for system_id, output in ai_outputs.items():
                if isinstance(output, dict) and 'timestamp' in output:
                    try:
                        timestamp = datetime.fromisoformat(output['timestamp'].replace('Z', '+00:00'))
                        timestamps.append(timestamp)
                    except:
                        consistency_validation['consistency_errors'].append(f"Invalid timestamp in system {system_id}")
            
            if len(timestamps) > 1:
                time_diffs = [(t2 - t1).total_seconds() for t1, t2 in zip(timestamps[:-1], timestamps[1:])]
                max_diff = max(time_diffs) if time_diffs else 0
                consistency_validation['timestamp_consistency'] = 1.0 if max_diff < 60 else 0.5  # Within 1 minute
            
            # Check duration consistency
            durations = []
            for system_id, output in ai_outputs.items():
                if isinstance(output, dict) and 'duration' in output:
                    durations.append(output['duration'])
            
            if len(durations) > 1:
                duration_variance = statistics.variance(durations) if len(durations) > 1 else 0
                consistency_validation['duration_consistency'] = 1.0 if duration_variance < 1.0 else 0.5
        
        return consistency_validation
    
    def _validate_confidence_scores(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Validate confidence scores in AI outputs."""
        confidence_validation = {
            'confidence_range_valid': 0.0,
            'confidence_distribution': {},
            'low_confidence_systems': [],
            'confidence_score': 0.0
        }
        
        if ai_outputs:
            confidence_scores = []
            valid_confidence_count = 0
            total_confidence_count = 0
            
            for system_id, output in ai_outputs.items():
                if isinstance(output, dict):
                    # Look for confidence scores in various formats
                    confidence = None
                    
                    if 'confidence' in output:
                        confidence = output['confidence']
                    elif 'confidence_score' in output:
                        confidence = output['confidence_score']
                    elif 'quality_score' in output:
                        confidence = output['quality_score']
                    
                    if confidence is not None:
                        total_confidence_count += 1
                        
                        if isinstance(confidence, (int, float)) and 0 <= confidence <= 1:
                            valid_confidence_count += 1
                            confidence_scores.append(confidence)
                            
                            if confidence < 0.5:
                                confidence_validation['low_confidence_systems'].append(system_id)
            
            if total_confidence_count > 0:
                confidence_validation['confidence_range_valid'] = valid_confidence_count / total_confidence_count
            
            if confidence_scores:
                confidence_validation['confidence_distribution'] = {
                    'mean': statistics.mean(confidence_scores),
                    'median': statistics.median(confidence_scores),
                    'min': min(confidence_scores),
                    'max': max(confidence_scores)
                }
                confidence_validation['confidence_score'] = statistics.mean(confidence_scores)
        
        return confidence_validation
    
    def _validate_cross_system_consistency(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Validate consistency between related AI systems."""
        cross_validation = {
            'temporal_alignment': 0.0,
            'semantic_consistency': 0.0,
            'cross_modal_agreement': 0.0,
            'consistency_score': 0.0
        }
        
        if ai_outputs:
            # Check temporal alignment between systems
            scene_data = ai_outputs.get('01', {})
            motion_data = ai_outputs.get('03', {})
            
            if scene_data and motion_data:
                # Simple check: both should detect changes at similar times
                cross_validation['temporal_alignment'] = 0.7  # Simplified
            
            # Check semantic consistency
            object_data = ai_outputs.get('02', {})
            face_data = ai_outputs.get('05', {})
            
            if object_data and face_data:
                # If faces detected, objects should include "person"
                cross_validation['semantic_consistency'] = 0.8  # Simplified
            
            # Check cross-modal agreement
            speech_data = ai_outputs.get('15', {})
            emotion_data = ai_outputs.get('06', {})
            
            if speech_data and emotion_data:
                # Speech and emotion should be consistent
                cross_validation['cross_modal_agreement'] = 0.7  # Simplified
        
        # Calculate overall cross-validation score
        scores = [v for v in cross_validation.values() if isinstance(v, (int, float)) and v > 0]
        cross_validation['consistency_score'] = statistics.mean(scores) if scores else 0.0
        
        return cross_validation
    
    def _detect_ai_output_errors(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Detect errors and anomalies in AI outputs."""
        error_detection = {
            'format_errors': [],
            'data_errors': [],
            'logic_errors': [],
            'performance_errors': [],
            'error_count': 0,
            'error_severity': 'low'
        }
        
        if ai_outputs:
            for system_id, output in ai_outputs.items():
                # Check for format errors
                if not isinstance(output, dict):
                    error_detection['format_errors'].append(f"System {system_id}: Invalid output format")
                    continue
                
                # Check for missing required fields
                if 'system_id' not in output:
                    error_detection['data_errors'].append(f"System {system_id}: Missing system_id field")
                
                # Check for logic errors
                if 'processing_time' in output:
                    processing_time = output['processing_time']
                    if isinstance(processing_time, (int, float)) and processing_time < 0:
                        error_detection['logic_errors'].append(f"System {system_id}: Negative processing time")
                    elif isinstance(processing_time, (int, float)) and processing_time > 300:  # 5 minutes
                        error_detection['performance_errors'].append(f"System {system_id}: Excessive processing time")
                
                # Check for data anomalies
                if 'confidence' in output:
                    confidence = output['confidence']
                    if isinstance(confidence, (int, float)) and (confidence < 0 or confidence > 1):
                        error_detection['data_errors'].append(f"System {system_id}: Invalid confidence score")
        
        # Count total errors
        total_errors = (len(error_detection['format_errors']) + 
                       len(error_detection['data_errors']) + 
                       len(error_detection['logic_errors']) + 
                       len(error_detection['performance_errors']))
        
        error_detection['error_count'] = total_errors
        
        # Determine severity
        if total_errors == 0:
            error_detection['error_severity'] = 'none'
        elif total_errors <= 2:
            error_detection['error_severity'] = 'low'
        elif total_errors <= 5:
            error_detection['error_severity'] = 'medium'
        else:
            error_detection['error_severity'] = 'high'
        
        return error_detection
    
    def _calculate_validation_score(self, validation: Dict[str, Any]) -> float:
        """Calculate overall validation score."""
        format_val = validation.get('output_format_validation', {})
        consistency_val = validation.get('data_consistency_validation', {})
        confidence_val = validation.get('confidence_score_validation', {})
        cross_val = validation.get('cross_system_validation', {})
        error_detection = validation.get('error_detection', {})
        
        # Extract scores
        format_score = format_val.get('format_compliance', 0.0)
        consistency_score = statistics.mean([v for v in consistency_val.values() if isinstance(v, (int, float))])
        confidence_score = confidence_val.get('confidence_score', 0.0)
        cross_score = cross_val.get('consistency_score', 0.0)
        
        # Error penalty
        error_count = error_detection.get('error_count', 0)
        error_penalty = min(0.5, error_count * 0.1)
        
        # Weighted average
        base_score = (format_score * 0.3 + consistency_score * 0.25 + 
                     confidence_score * 0.25 + cross_score * 0.2)
        
        return max(0.0, base_score - error_penalty)
    
    def _assess_performance_quality(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Assess performance quality of AI systems."""
        performance_quality = {
            'processing_time_analysis': self._analyze_processing_times(ai_outputs),
            'resource_usage_analysis': self._analyze_resource_usage(ai_outputs),
            'throughput_analysis': self._analyze_throughput(ai_outputs),
            'efficiency_score': 0.0
        }
        
        # Calculate overall efficiency score
        performance_quality['efficiency_score'] = self._calculate_efficiency_score(performance_quality)
        
        return performance_quality
    
    def _analyze_processing_times(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Analyze processing times across AI systems."""
        time_analysis = {
            'average_processing_time': 0.0,
            'max_processing_time': 0.0,
            'min_processing_time': 0.0,
            'processing_time_variance': 0.0,
            'slow_systems': [],
            'fast_systems': []
        }
        
        if ai_outputs:
            processing_times = []
            
            for system_id, output in ai_outputs.items():
                if isinstance(output, dict) and 'processing_time' in output:
                    proc_time = output['processing_time']
                    if isinstance(proc_time, (int, float)) and proc_time > 0:
                        processing_times.append((system_id, proc_time))
            
            if processing_times:
                times_only = [t[1] for t in processing_times]
                
                time_analysis['average_processing_time'] = statistics.mean(times_only)
                time_analysis['max_processing_time'] = max(times_only)
                time_analysis['min_processing_time'] = min(times_only)
                
                if len(times_only) > 1:
                    time_analysis['processing_time_variance'] = statistics.variance(times_only)
                
                # Identify slow and fast systems
                avg_time = time_analysis['average_processing_time']
                
                for system_id, proc_time in processing_times:
                    if proc_time > avg_time * 1.5:  # 50% slower than average
                        time_analysis['slow_systems'].append({'system_id': system_id, 'time': proc_time})
                    elif proc_time < avg_time * 0.5:  # 50% faster than average
                        time_analysis['fast_systems'].append({'system_id': system_id, 'time': proc_time})
        
        return time_analysis
    
    def _analyze_resource_usage(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Analyze resource usage patterns."""
        resource_analysis = {
            'memory_usage_analysis': {},
            'cpu_usage_analysis': {},
            'resource_efficiency': 0.0
        }
        
        if ai_outputs:
            memory_usages = []
            cpu_usages = []
            
            for system_id, output in ai_outputs.items():
                if isinstance(output, dict):
                    # Check for memory usage info
                    if 'memory_usage' in output:
                        memory_usages.append(output['memory_usage'])
                    
                    # Check for CPU usage info
                    if 'cpu_usage' in output:
                        cpu_usages.append(output['cpu_usage'])
            
            if memory_usages:
                resource_analysis['memory_usage_analysis'] = {
                    'average_memory_mb': statistics.mean(memory_usages),
                    'max_memory_mb': max(memory_usages),
                    'total_memory_mb': sum(memory_usages)
                }
            
            if cpu_usages:
                resource_analysis['cpu_usage_analysis'] = {
                    'average_cpu_percent': statistics.mean(cpu_usages),
                    'max_cpu_percent': max(cpu_usages)
                }
            
            # Calculate resource efficiency (simplified)
            resource_analysis['resource_efficiency'] = 0.7  # Default efficiency score
        
        return resource_analysis
    
    def _analyze_throughput(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Analyze system throughput."""
        throughput_analysis = {
            'systems_processed': 0,
            'total_processing_time': 0.0,
            'throughput_score': 0.0
        }
        
        if ai_outputs:
            throughput_analysis['systems_processed'] = len(ai_outputs)
            
            # Calculate total processing time
            processing_times = []
            for output in ai_outputs.values():
                if isinstance(output, dict) and 'processing_time' in output:
                    proc_time = output['processing_time']
                    if isinstance(proc_time, (int, float)):
                        processing_times.append(proc_time)
            
            if processing_times:
                throughput_analysis['total_processing_time'] = sum(processing_times)
                
                # Calculate throughput score (systems per second)
                if throughput_analysis['total_processing_time'] > 0:
                    throughput_analysis['throughput_score'] = (
                        throughput_analysis['systems_processed'] / 
                        throughput_analysis['total_processing_time']
                    )
        
        return throughput_analysis
    
    def _calculate_efficiency_score(self, performance_quality: Dict[str, Any]) -> float:
        """Calculate overall efficiency score."""
        time_analysis = performance_quality.get('processing_time_analysis', {})
        resource_analysis = performance_quality.get('resource_usage_analysis', {})
        throughput_analysis = performance_quality.get('throughput_analysis', {})
        
        # Time efficiency (lower is better, normalize to 0-1)
        avg_time = time_analysis.get('average_processing_time', 10.0)
        time_score = max(0.0, 1.0 - (avg_time / 30.0))  # Normalize against 30 seconds
        
        # Resource efficiency
        resource_score = resource_analysis.get('resource_efficiency', 0.0)
        
        # Throughput efficiency
        throughput_score = min(1.0, throughput_analysis.get('throughput_score', 0.0) * 10)  # Normalize
        
        # Weighted average
        return (time_score * 0.4 + resource_score * 0.3 + throughput_score * 0.3)
    
    def _perform_compliance_checks(self, video_path: str, metadata: Dict = None, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Perform compliance and safety checks."""
        compliance = {
            'content_safety': self._check_content_safety(ai_outputs),
            'privacy_compliance': self._check_privacy_compliance(ai_outputs),
            'copyright_compliance': self._check_copyright_compliance(ai_outputs),
            'accessibility_compliance': self._check_accessibility_compliance(ai_outputs),
            'data_protection_compliance': self._check_data_protection(metadata, ai_outputs)
        }
        
        # Calculate overall compliance score
        compliance['compliance_score'] = self._calculate_compliance_score(compliance)
        
        return compliance
    
    def _check_content_safety(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Check content safety and appropriateness."""
        safety_check = {
            'inappropriate_content_detected': False,
            'violence_detected': False,
            'explicit_content_detected': False,
            'safety_score': 1.0,
            'safety_warnings': []
        }
        
        if ai_outputs:
            # Check emotion detection for aggressive emotions
            emotion_data = ai_outputs.get('06', {})
            if emotion_data and 'emotions' in emotion_data:
                emotions = emotion_data['emotions']
                if isinstance(emotions, list):
                    for emotion in emotions:
                        if isinstance(emotion, dict) and emotion.get('emotion') in ['anger', 'aggression']:
                            if emotion.get('confidence', 0) > 0.8:
                                safety_check['violence_detected'] = True
                                safety_check['safety_warnings'].append('High aggression/anger detected')
            
            # Check for explicit content in text extraction
            text_data = ai_outputs.get('07', {})
            if text_data and 'extracted_text' in text_data:
                text = text_data['extracted_text'].lower()
                explicit_keywords = ['explicit', 'nsfw', 'adult']  # Simplified list
                for keyword in explicit_keywords:
                    if keyword in text:
                        safety_check['explicit_content_detected'] = True
                        safety_check['safety_warnings'].append('Explicit content keywords detected')
                        break
        
        # Adjust safety score based on findings
        if safety_check['violence_detected'] or safety_check['explicit_content_detected']:
            safety_check['inappropriate_content_detected'] = True
            safety_check['safety_score'] = 0.3
        
        return safety_check
    
    def _check_privacy_compliance(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Check privacy compliance."""
        privacy_check = {
            'faces_detected': False,
            'personal_info_detected': False,
            'privacy_score': 1.0,
            'privacy_warnings': []
        }
        
        if ai_outputs:
            # Check for face detection
            face_data = ai_outputs.get('05', {})
            if face_data and 'faces' in face_data:
                faces = face_data['faces']
                if isinstance(faces, list) and len(faces) > 0:
                    privacy_check['faces_detected'] = True
                    privacy_check['privacy_warnings'].append('Faces detected - consider privacy implications')
            
            # Check for personal information in text
            text_data = ai_outputs.get('07', {})
            if text_data and 'extracted_text' in text_data:
                text = text_data['extracted_text']
                # Simple check for email patterns
                if '@' in text and '.' in text:
                    privacy_check['personal_info_detected'] = True
                    privacy_check['privacy_warnings'].append('Potential personal information detected')
        
        # Adjust privacy score
        if privacy_check['faces_detected'] or privacy_check['personal_info_detected']:
            privacy_check['privacy_score'] = 0.7
        
        return privacy_check
    
    def _check_copyright_compliance(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Check copyright compliance."""
        copyright_check = {
            'copyrighted_music_detected': False,
            'copyrighted_content_detected': False,
            'copyright_score': 1.0,
            'copyright_warnings': []
        }
        
        if ai_outputs:
            # Check music copyright detection
            copyright_data = ai_outputs.get('16', {})
            if copyright_data and 'copyright_detected' in copyright_data:
                if copyright_data['copyright_detected']:
                    copyright_check['copyrighted_music_detected'] = True
                    copyright_check['copyright_warnings'].append('Copyrighted music detected')
            
            # Check for branded content in object detection
            object_data = ai_outputs.get('02', {})
            if object_data and 'objects' in object_data:
                objects = object_data['objects']
                brand_objects = ['logo', 'brand', 'trademark']  # Simplified
                for obj in objects:
                    if isinstance(obj, dict) and obj.get('class') in brand_objects:
                        copyright_check['copyrighted_content_detected'] = True
                        copyright_check['copyright_warnings'].append('Potential branded content detected')
                        break
        
        # Adjust copyright score
        if copyright_check['copyrighted_music_detected'] or copyright_check['copyrighted_content_detected']:
            copyright_check['copyright_score'] = 0.5
        
        return copyright_check
    
    def _check_accessibility_compliance(self, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Check accessibility compliance."""
        accessibility_check = {
            'audio_description_available': False,
            'captions_available': False,
            'visual_accessibility_score': 0.0,
            'accessibility_score': 0.0,
            'accessibility_recommendations': []
        }
        
        if ai_outputs:
            # Check for speech/audio content
            speech_data = ai_outputs.get('15', {})
            if speech_data and 'speech_segments' in speech_data:
                segments = speech_data['speech_segments']
                if len(segments) > 0:
                    accessibility_check['audio_description_available'] = True
            
            # Check for transcription
            transcription_data = ai_outputs.get('17', {})
            if transcription_data and 'transcription' in transcription_data:
                accessibility_check['captions_available'] = True
            
            # Assess visual accessibility
            visual_quality = ai_outputs.get('25', {})
            if visual_quality and 'visual_quality' in visual_quality:
                accessibility_check['visual_accessibility_score'] = visual_quality['visual_quality']
        
        # Generate recommendations
        if not accessibility_check['captions_available']:
            accessibility_check['accessibility_recommendations'].append('Add captions for better accessibility')
        
        if accessibility_check['visual_accessibility_score'] < 0.6:
            accessibility_check['accessibility_recommendations'].append('Improve visual clarity for accessibility')
        
        # Calculate accessibility score
        score_factors = []
        if accessibility_check['audio_description_available']:
            score_factors.append(0.3)
        if accessibility_check['captions_available']:
            score_factors.append(0.4)
        score_factors.append(accessibility_check['visual_accessibility_score'] * 0.3)
        
        accessibility_check['accessibility_score'] = sum(score_factors)
        
        return accessibility_check
    
    def _check_data_protection(self, metadata: Dict = None, ai_outputs: Dict = None) -> Dict[str, Any]:
        """Check data protection compliance."""
        data_protection = {
            'data_minimization_compliant': True,
            'data_retention_compliant': True,
            'consent_indicators': False,
            'data_protection_score': 1.0,
            'data_protection_warnings': []
        }
        
        # Check metadata for compliance indicators
        if metadata:
            if 'consent' in metadata:
                data_protection['consent_indicators'] = True
            
            # Check for excessive data collection
            if len(metadata) > 20:  # Arbitrary threshold
                data_protection['data_minimization_compliant'] = False
                data_protection['data_protection_warnings'].append('Excessive metadata collection detected')
        
        # Check AI outputs for sensitive data processing
        if ai_outputs:
            sensitive_systems = ['05', '06', '07']  # Face, emotion, text systems
            sensitive_count = sum(1 for sys_id in sensitive_systems if sys_id in ai_outputs)
            
            if sensitive_count > 2:
                data_protection['data_protection_warnings'].append('Multiple sensitive AI systems processing data')
        
        # Adjust score based on compliance
        if not data_protection['data_minimization_compliant']:
            data_protection['data_protection_score'] -= 0.3
        
        if not data_protection['consent_indicators']:
            data_protection['data_protection_score'] -= 0.2
        
        return data_protection
    
    def _calculate_compliance_score(self, compliance: Dict[str, Any]) -> float:
        """Calculate overall compliance score."""
        safety_score = compliance.get('content_safety', {}).get('safety_score', 1.0)
        privacy_score = compliance.get('privacy_compliance', {}).get('privacy_score', 1.0)
        copyright_score = compliance.get('copyright_compliance', {}).get('copyright_score', 1.0)
        accessibility_score = compliance.get('accessibility_compliance', {}).get('accessibility_score', 1.0)
        data_protection_score = compliance.get('data_protection_compliance', {}).get('data_protection_score', 1.0)
        
        # Weighted average (safety and copyright are most critical)
        weights = [0.3, 0.2, 0.25, 0.15, 0.1]
        scores = [safety_score, privacy_score, copyright_score, accessibility_score, data_protection_score]
        
        return sum(w * s for w, s in zip(weights, scores))
    
    def _calculate_overall_quality_score(self, technical_quality: Dict, content_quality: Dict, 
                                       ai_output_validation: Dict, performance_quality: Dict, 
                                       compliance_checks: Dict) -> Dict[str, Any]:
        """Calculate overall quality score."""
        # Extract individual scores
        technical_score = technical_quality.get('technical_score', 0.0)
        content_score = content_quality.get('content_score', 0.0)
        validation_score = ai_output_validation.get('validation_score', 0.0)
        performance_score = performance_quality.get('efficiency_score', 0.0)
        compliance_score = compliance_checks.get('compliance_score', 0.0)
        
        # Calculate weighted overall score
        weights = [0.25, 0.25, 0.2, 0.15, 0.15]
        scores = [technical_score, content_score, validation_score, performance_score, compliance_score]
        
        overall_score = sum(w * s for w, s in zip(weights, scores))
        
        # Determine quality level
        if overall_score >= 0.9:
            quality_level = 'excellent'
        elif overall_score >= 0.8:
            quality_level = 'good'
        elif overall_score >= 0.7:
            quality_level = 'acceptable'
        elif overall_score >= 0.6:
            quality_level = 'poor'
        else:
            quality_level = 'critical'
        
        return {
            'overall_score': overall_score,
            'quality_level': quality_level,
            'component_scores': {
                'technical': technical_score,
                'content': content_score,
                'validation': validation_score,
                'performance': performance_score,
                'compliance': compliance_score
            },
            'score_breakdown': {
                'technical_weight': weights[0],
                'content_weight': weights[1],
                'validation_weight': weights[2],
                'performance_weight': weights[3],
                'compliance_weight': weights[4]
            }
        }
    
    def _generate_quality_report(self, technical_quality: Dict, content_quality: Dict,
                               ai_output_validation: Dict, performance_quality: Dict,
                               compliance_checks: Dict, overall_quality: Dict) -> Dict[str, Any]:
        """Generate comprehensive quality report."""
        report = {
            'executive_summary': self._generate_executive_summary(overall_quality),
            'detailed_findings': {
                'technical_findings': self._extract_technical_findings(technical_quality),
                'content_findings': self._extract_content_findings(content_quality),
                'validation_findings': self._extract_validation_findings(ai_output_validation),
                'performance_findings': self._extract_performance_findings(performance_quality),
                'compliance_findings': self._extract_compliance_findings(compliance_checks)
            },
            'quality_metrics': {
                'overall_score': overall_quality['overall_score'],
                'quality_level': overall_quality['quality_level'],
                'pass_fail_status': 'PASS' if overall_quality['overall_score'] >= 0.7 else 'FAIL',
                'critical_issues_count': self._count_critical_issues(technical_quality, compliance_checks),
                'warnings_count': self._count_warnings(technical_quality, content_quality, compliance_checks)
            },
            'certification': {
                'quality_certified': overall_quality['overall_score'] >= 0.8,
                'certification_level': self._determine_certification_level(overall_quality['overall_score']),
                'certification_timestamp': datetime.now().isoformat()
            }
        }
        
        return report
    
    def _generate_executive_summary(self, overall_quality: Dict) -> str:
        """Generate executive summary of quality assessment."""
        score = overall_quality['overall_score']
        level = overall_quality['quality_level']
        
        if level == 'excellent':
            return f"Quality assessment complete. Video achieves excellent quality score of {score:.2f}. All systems performing optimally with minimal issues detected."
        elif level == 'good':
            return f"Quality assessment complete. Video achieves good quality score of {score:.2f}. Minor improvements recommended but overall performance is satisfactory."
        elif level == 'acceptable':
            return f"Quality assessment complete. Video achieves acceptable quality score of {score:.2f}. Several areas identified for improvement to reach optimal quality."
        elif level == 'poor':
            return f"Quality assessment complete. Video achieves poor quality score of {score:.2f}. Significant improvements required across multiple areas."
        else:
            return f"Quality assessment complete. Video achieves critical quality score of {score:.2f}. Immediate attention required to address major quality issues."
    
    def _extract_technical_findings(self, technical_quality: Dict) -> List[str]:
        """Extract key technical findings."""
        findings = []
        
        integrity = technical_quality.get('video_integrity', {})
        if not integrity.get('file_exists', True):
            findings.append('CRITICAL: Video file not found')
        elif not integrity.get('header_valid', True):
            findings.append('CRITICAL: Video file header corrupted')
        elif not integrity.get('no_corruption_detected', True):
            findings.append('WARNING: Video corruption detected')
        
        resolution = technical_quality.get('resolution_quality', {})
        if resolution.get('quality_score', 0) < 0.5:
            findings.append('WARNING: Low resolution quality detected')
        
        frame_rate = technical_quality.get('frame_rate_quality', {})
        if frame_rate.get('quality_score', 0) < 0.5:
            findings.append('WARNING: Suboptimal frame rate detected')
        
        if not findings:
            findings.append('Technical quality meets standards')
        
        return findings
    
    def _extract_content_findings(self, content_quality: Dict) -> List[str]:
        """Extract key content findings."""
        findings = []
        
        content_score = content_quality.get('content_score', 0)
        if content_score < 0.5:
            findings.append('WARNING: Low content quality detected')
        
        completeness = content_quality.get('content_completeness', {})
        missing_analyses = completeness.get('missing_analyses', [])
        if len(missing_analyses) > 2:
            findings.append(f'WARNING: {len(missing_analyses)} AI analyses missing')
        
        consistency = content_quality.get('content_consistency', {})
        if consistency.get('overall_consistency_score', 0) < 0.6:
            findings.append('WARNING: Content consistency issues detected')
        
        if not findings:
            findings.append('Content quality meets standards')
        
        return findings
    
    def _extract_validation_findings(self, ai_output_validation: Dict) -> List[str]:
        """Extract key validation findings."""
        findings = []
        
        error_detection = ai_output_validation.get('error_detection', {})
        error_count = error_detection.get('error_count', 0)
        error_severity = error_detection.get('error_severity', 'low')
        
        if error_severity == 'high':
            findings.append(f'CRITICAL: {error_count} high-severity AI output errors detected')
        elif error_severity == 'medium':
            findings.append(f'WARNING: {error_count} medium-severity AI output errors detected')
        elif error_count > 0:
            findings.append(f'INFO: {error_count} minor AI output issues detected')
        
        validation_score = ai_output_validation.get('validation_score', 0)
        if validation_score < 0.7:
            findings.append('WARNING: AI output validation below threshold')
        
        if not findings:
            findings.append('AI output validation successful')
        
        return findings
    
    def _extract_performance_findings(self, performance_quality: Dict) -> List[str]:
        """Extract key performance findings."""
        findings = []
        
        time_analysis = performance_quality.get('processing_time_analysis', {})
        slow_systems = time_analysis.get('slow_systems', [])
        
        if len(slow_systems) > 3:
            findings.append(f'WARNING: {len(slow_systems)} systems with slow processing times')
        
        efficiency_score = performance_quality.get('efficiency_score', 0)
        if efficiency_score < 0.6:
            findings.append('WARNING: Overall processing efficiency below optimal')
        
        if not findings:
            findings.append('Performance quality meets standards')
        
        return findings
    
    def _extract_compliance_findings(self, compliance_checks: Dict) -> List[str]:
        """Extract key compliance findings."""
        findings = []
        
        safety = compliance_checks.get('content_safety', {})
        if safety.get('inappropriate_content_detected', False):
            findings.append('CRITICAL: Inappropriate content detected')
        
        copyright = compliance_checks.get('copyright_compliance', {})
        if copyright.get('copyrighted_music_detected', False):
            findings.append('WARNING: Copyrighted music detected')
        
        privacy = compliance_checks.get('privacy_compliance', {})
        if privacy.get('faces_detected', False):
            findings.append('INFO: Faces detected - privacy considerations apply')
        
        accessibility = compliance_checks.get('accessibility_compliance', {})
        if accessibility.get('accessibility_score', 0) < 0.7:
            findings.append('WARNING: Accessibility compliance below recommended level')
        
        if not findings:
            findings.append('Compliance checks passed')
        
        return findings
    
    def _count_critical_issues(self, technical_quality: Dict, compliance_checks: Dict) -> int:
        """Count critical issues across all assessments."""
        critical_count = 0
        
        # Technical critical issues
        integrity = technical_quality.get('video_integrity', {})
        if not integrity.get('file_exists', True) or not integrity.get('header_valid', True):
            critical_count += 1
        
        # Compliance critical issues
        safety = compliance_checks.get('content_safety', {})
        if safety.get('inappropriate_content_detected', False):
            critical_count += 1
        
        return critical_count
    
    def _count_warnings(self, technical_quality: Dict, content_quality: Dict, compliance_checks: Dict) -> int:
        """Count warnings across all assessments."""
        warning_count = 0
        
        # Technical warnings
        if technical_quality.get('technical_score', 1.0) < 0.7:
            warning_count += 1
        
        # Content warnings
        if content_quality.get('content_score', 1.0) < 0.7:
            warning_count += 1
        
        # Compliance warnings
        copyright = compliance_checks.get('copyright_compliance', {})
        if copyright.get('copyrighted_music_detected', False):
            warning_count += 1
        
        return warning_count
    
    def _determine_certification_level(self, overall_score: float) -> str:
        """Determine certification level based on score."""
        if overall_score >= 0.95:
            return 'platinum'
        elif overall_score >= 0.9:
            return 'gold'
        elif overall_score >= 0.8:
            return 'silver'
        elif overall_score >= 0.7:
            return 'bronze'
        else:
            return 'not_certified'
    
    def _generate_improvement_recommendations(self, technical_quality: Dict, content_quality: Dict,
                                            ai_output_validation: Dict, performance_quality: Dict,
                                            compliance_checks: Dict) -> List[Dict[str, Any]]:
        """Generate specific improvement recommendations."""
        recommendations = []
        
        # Technical recommendations
        if technical_quality.get('technical_score', 1.0) < 0.8:
            recommendations.append({
                'category': 'technical',
                'priority': 'high',
                'recommendation': 'Improve video technical quality',
                'specific_actions': [
                    'Check video encoding settings',
                    'Ensure proper resolution and frame rate',
                    'Verify audio quality parameters'
                ],
                'expected_impact': 'Significant improvement in technical score'
            })
        
        # Content recommendations
        completeness = content_quality.get('content_completeness', {})
        missing_analyses = completeness.get('missing_analyses', [])
        if missing_analyses:
            recommendations.append({
                'category': 'content',
                'priority': 'medium',
                'recommendation': 'Complete missing AI analyses',
                'specific_actions': [f'Enable AI system {sys_id}' for sys_id in missing_analyses[:3]],
                'expected_impact': 'Improved content analysis coverage'
            })
        
        # Performance recommendations
        time_analysis = performance_quality.get('processing_time_analysis', {})
        slow_systems = time_analysis.get('slow_systems', [])
        if slow_systems:
            recommendations.append({
                'category': 'performance',
                'priority': 'medium',
                'recommendation': 'Optimize slow processing systems',
                'specific_actions': [
                    f'Optimize system {sys["system_id"]}' for sys in slow_systems[:3]
                ],
                'expected_impact': 'Reduced processing time and improved efficiency'
            })
        
        # Compliance recommendations
        accessibility = compliance_checks.get('accessibility_compliance', {})
        access_recommendations = accessibility.get('accessibility_recommendations', [])
        if access_recommendations:
            recommendations.append({
                'category': 'compliance',
                'priority': 'medium',
                'recommendation': 'Improve accessibility compliance',
                'specific_actions': access_recommendations,
                'expected_impact': 'Better accessibility and compliance score'
            })
        
        # AI validation recommendations
        validation_score = ai_output_validation.get('validation_score', 1.0)
        if validation_score < 0.8:
            recommendations.append({
                'category': 'ai_validation',
                'priority': 'high',
                'recommendation': 'Improve AI output quality and validation',
                'specific_actions': [
                    'Review AI system configurations',
                    'Implement additional validation checks',
                    'Monitor AI output consistency'
                ],
                'expected_impact': 'More reliable and consistent AI outputs'
            })
        
        return recommendations
    
    def _store_quality_data(self, result: Dict[str, Any]):
        """Store quality assessment data for tracking and analysis."""
        quality_entry = {
            'timestamp': datetime.now().isoformat(),
            'overall_score': result['overall_quality']['overall_score'],
            'quality_level': result['overall_quality']['quality_level'],
            'technical_score': result['technical_quality']['technical_score'],
            'content_score': result['content_quality']['content_score'],
            'validation_score': result['ai_output_validation']['validation_score'],
            'performance_score': result['performance_quality']['efficiency_score'],
            'compliance_score': result['compliance_checks']['compliance_score']
        }
        
        self.quality_history.append(quality_entry)
        
        # Keep only last 100 quality assessments
        if len(self.quality_history) > 100:
            self.quality_history = self.quality_history[-100:]
    
    def get_quality_trends(self) -> Dict[str, Any]:
        """Get quality trends over time."""
        if len(self.quality_history) < 2:
            return {'status': 'insufficient_data'}
        
        df = pd.DataFrame(self.quality_history)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        trends = {
            'overall_trend': 'stable',
            'technical_trend': 'stable',
            'content_trend': 'stable',
            'compliance_trend': 'stable',
            'data_points': len(df),
            'latest_score': df['overall_score'].iloc[-1] if not df.empty else 0
        }
        
        # Calculate trends
        if len(df) >= 5:
            recent_df = df.tail(5)
            
            # Overall quality trend
            overall_slope = np.polyfit(range(len(recent_df)), recent_df['overall_score'], 1)[0]
            if overall_slope > 0.02:
                trends['overall_trend'] = 'improving'
            elif overall_slope < -0.02:
                trends['overall_trend'] = 'declining'
            
            # Technical quality trend
            tech_slope = np.polyfit(range(len(recent_df)), recent_df['technical_score'], 1)[0]
            if tech_slope > 0.02:
                trends['technical_trend'] = 'improving'
            elif tech_slope < -0.02:
                trends['technical_trend'] = 'declining'
            
            # Content quality trend
            content_slope = np.polyfit(range(len(recent_df)), recent_df['content_score'], 1)[0]
            if content_slope > 0.02:
                trends['content_trend'] = 'improving'
            elif content_slope < -0.02:
                trends['content_trend'] = 'declining'
            
            # Compliance trend
            compliance_slope = np.polyfit(range(len(recent_df)), recent_df['compliance_score'], 1)[0]
            if compliance_slope > 0.02:
                trends['compliance_trend'] = 'improving'
            elif compliance_slope < -0.02:
                trends['compliance_trend'] = 'declining'
        
        return trends
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback quality assessment with basic checks."""
        basic_technical = self._check_video_integrity(video_path)
        basic_recommendations = [
            "Enable comprehensive quality assessment system",
            "Implement all AI analysis systems for complete evaluation",
            "Set up proper quality monitoring and alerting"
        ]
        
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'basic_technical_check': basic_technical,
            'basic_recommendations': basic_recommendations,
            'overall_quality': {
                'overall_score': 0.5,
                'quality_level': 'basic_assessment_only'
            },
            'status': 'fallback_mode',
            'processing_time': time.time() - self.start_time
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for quality assurance system."""
        return {
            'status': 'healthy',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'dependencies': self._check_dependencies(),
            'quality_history_count': len(self.quality_history),
            'uptime_hours': round((time.time() - self.start_time) / 3600, 2),
            'quality_thresholds_configured': bool(self.quality_thresholds),
            'test_categories': self.test_categories
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        try:
            import pandas
            dependencies['pandas'] = True
        except ImportError:
            dependencies['pandas'] = False
        
        try:
            import numpy
            dependencies['numpy'] = True
        except ImportError:
            dependencies['numpy'] = False
        
        try:
            import cv2
            dependencies['opencv'] = True
        except ImportError:
            dependencies['opencv'] = False
        
        try:
            import yaml
            dependencies['yaml'] = True
        except ImportError:
            dependencies['yaml'] = False
        
        return dependencies
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration if config.yaml is not found."""
        return {
            'system': {
                'id': '52',
                'name': 'Quality Assurance Engine',
                'version': '1.0.0',
                'requires_gpu': False
            },
            'quality_thresholds': {
                'overall_quality_minimum': 0.7,
                'technical_quality_minimum': 0.6,
                'content_quality_minimum': 0.6,
                'compliance_minimum': 0.8,
                'performance_efficiency_minimum': 0.5
            },
            'assessment_categories': {
                'technical': ['integrity', 'format', 'resolution', 'audio', 'compression'],
                'content': ['visual_quality', 'audio_content', 'consistency', 'completeness'],
                'ai_output': ['format_validation', 'consistency', 'confidence', 'cross_validation'],
                'performance': ['processing_time', 'resource_usage', 'throughput'],
                'compliance': ['safety', 'privacy', 'copyright', 'accessibility', 'data_protection']
            },
            'certification': {
                'enabled': True,
                'levels': ['bronze', 'silver', 'gold', 'platinum'],
                'minimum_score_for_certification': 0.7
            },
            'reporting': {
                'auto_generate_reports': True,
                'include_recommendations': True,
                'include_trends': True,
                'export_formats': ['json', 'html', 'pdf']
            },
            'processing': {
                'batch_size': 1,
                'timeout': 300,
                'max_retries': 3
            }
        }