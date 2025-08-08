"""
Advanced Face Recognition Engine
===============================

Comprehensive face recognition system with identity tracking, demographic analysis,
expression analysis, and multi-person scene understanding for video content optimization.

Features:
- Face detection and tracking across video frames
- Face recognition and identity consistency 
- Age, gender, and ethnicity estimation
- Expression and emotion analysis
- Multi-person scene analysis
- Face quality assessment
- Privacy-aware processing options
"""

import cv2
import numpy as np
import torch
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from datetime import datetime
import logging
import hashlib
from pathlib import Path
from collections import defaultdict, Counter

try:
    import face_recognition
    import dlib  
    FACE_RECOGNITION_AVAILABLE = True
except ImportError:
    FACE_RECOGNITION_AVAILABLE = False

from ..core.base_ai_system import BaseAISystem

logger = logging.getLogger(__name__)

@dataclass
class FaceDetection:
    """Individual face detection in a frame"""
    face_id: str
    bbox: Tuple[int, int, int, int]  # (x1, y1, x2, y2) 
    confidence: float
    landmarks: Optional[List[Tuple[int, int]]]
    encoding: Optional[np.ndarray]
    frame_number: int
    timestamp: float
    
@dataclass  
class FaceAnalysis:
    """Comprehensive analysis of a detected face"""
    face_id: str
    demographics: Dict[str, Any]  # age, gender, ethnicity estimates
    expressions: Dict[str, float]  # emotion probabilities
    quality_metrics: Dict[str, float]  # blur, lighting, angle quality
    facial_features: Dict[str, Any]  # eye, nose, mouth characteristics
    accessories: List[str]  # glasses, masks, etc.
    
@dataclass
class PersonTrack:
    """Tracking information for a person across frames"""
    person_id: str
    first_seen: float
    last_seen: float
    total_appearances: int
    average_confidence: float
    face_encodings: List[np.ndarray]
    demographic_consistency: Dict[str, float]
    expression_timeline: List[Tuple[float, Dict[str, float]]]
    screen_time_percentage: float
    
@dataclass
class SceneFaceAnalysis:
    """Complete face analysis result for video scene"""
    video_id: str
    total_faces_detected: int
    unique_people_count: int
    person_tracks: List[PersonTrack] 
    frame_detections: List[FaceDetection]
    face_analyses: List[FaceAnalysis]
    scene_demographics: Dict[str, Any]
    interaction_patterns: Dict[str, Any]
    viral_face_indicators: List[str]
    processing_time: float
    privacy_level: str  # 'full', 'anonymized', 'minimal'

class AdvancedFaceRecognitionEngine(BaseAISystem):
    """Advanced face recognition and analysis system"""
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        super().__init__(config)
        self.config = config or {}
        
        # Privacy settings
        self.privacy_level = self.config.get('privacy_level', 'anonymized')  # full, anonymized, minimal
        self.store_encodings = self.config.get('store_encodings', False)
        self.anonymize_demographics = self.config.get('anonymize_demographics', True)
        
        # Detection settings
        self.face_detection_confidence = self.config.get('face_detection_confidence', 0.5)
        self.face_recognition_tolerance = self.config.get('face_recognition_tolerance', 0.6)
        self.tracking_max_gap = self.config.get('tracking_max_gap', 10)  # frames
        
        # Initialize face detection
        self.face_cascade = None
        self.initialized = self._initialize_face_recognition()
        
        # Tracking state
        self.known_face_encodings = []
        self.known_face_ids = []
        self.person_counter = 0
        
    def _initialize_face_recognition(self) -> bool:
        """Initialize face recognition components"""
        try:
            # Initialize OpenCV cascade (always available)
            cascade_path = cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            self.face_cascade = cv2.CascadeClassifier(cascade_path)
            
            if FACE_RECOGNITION_AVAILABLE:
                logger.info("Advanced face recognition initialized with face_recognition library")
                return True
            else:
                logger.warning("face_recognition library not available, using OpenCV only")
                return False
                
        except Exception as e:
            logger.error(f"Failed to initialize face recognition: {e}")
            return False
    
    def analyze_video_faces(self, video_path: str, sample_interval: int = 5) -> SceneFaceAnalysis:
        """
        Comprehensive face analysis of video
        
        Args:
            video_path: Path to video file
            sample_interval: Process every N frames
            
        Returns:
            Complete scene face analysis
        """
        start_time = datetime.now()
        video_id = Path(video_path).stem
        
        try:
            cap = cv2.VideoCapture(video_path)
            if not cap.isOpened():
                raise ValueError(f"Cannot open video: {video_path}")
                
            fps = cap.get(cv2.CAP_PROP_FPS)
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            video_duration = total_frames / fps
            
            # Reset tracking state
            self.known_face_encodings = []
            self.known_face_ids = []
            self.person_counter = 0
            
            all_detections = []
            all_analyses = []
            person_tracks = {}
            
            frame_number = 0
            processed_frames = 0
            
            logger.info(f"Starting face analysis of {video_path} - {total_frames} frames")
            
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                    
                # Sample frames
                if frame_number % sample_interval == 0:
                    timestamp = frame_number / fps
                    
                    # Detect faces in frame
                    face_detections = self._detect_faces_in_frame(frame, frame_number, timestamp)
                    
                    # Analyze each detected face
                    for detection in face_detections:
                        face_analysis = self._analyze_face(frame, detection)
                        all_analyses.append(face_analysis)
                        
                        # Update person tracking
                        self._update_person_tracking(detection, face_analysis, person_tracks, timestamp)
                    
                    all_detections.extend(face_detections)
                    processed_frames += 1
                    
                frame_number += 1
                
            cap.release()
            
            # Finalize person tracks
            final_person_tracks = self._finalize_person_tracks(person_tracks, video_duration)
            
            # Calculate scene demographics
            scene_demographics = self._calculate_scene_demographics(all_analyses)
            
            # Analyze interaction patterns
            interaction_patterns = self._analyze_interaction_patterns(all_detections, final_person_tracks)
            
            # Identify viral face indicators
            viral_indicators = self._identify_viral_face_indicators(all_analyses, final_person_tracks)
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            result = SceneFaceAnalysis(
                video_id=video_id,
                total_faces_detected=len(all_detections),
                unique_people_count=len(final_person_tracks),
                person_tracks=final_person_tracks,
                frame_detections=all_detections if self.privacy_level == 'full' else [],
                face_analyses=all_analyses if self.privacy_level != 'minimal' else [],
                scene_demographics=scene_demographics,
                interaction_patterns=interaction_patterns,
                viral_face_indicators=viral_indicators,
                processing_time=processing_time,
                privacy_level=self.privacy_level
            )
            
            logger.info(f"Face analysis complete: {len(all_detections)} faces, {len(final_person_tracks)} people")
            return result
            
        except Exception as e:
            logger.error(f"Error in face analysis: {e}")
            return self._create_empty_result(video_id, (datetime.now() - start_time).total_seconds())
    
    def _detect_faces_in_frame(self, frame: np.ndarray, frame_number: int, timestamp: float) -> List[FaceDetection]:
        """Detect faces in a single frame"""
        detections = []
        
        try:
            if FACE_RECOGNITION_AVAILABLE and self.initialized:
                # Use face_recognition library for high accuracy
                face_locations = face_recognition.face_locations(frame, model='hog')
                face_encodings = face_recognition.face_encodings(frame, face_locations)
                face_landmarks = face_recognition.face_landmarks(frame, face_locations)
                
                for i, ((top, right, bottom, left), encoding) in enumerate(zip(face_locations, face_encodings)):
                    landmarks = face_landmarks[i] if i < len(face_landmarks) else None
                    
                    # Convert landmarks format
                    landmark_points = None
                    if landmarks:
                        landmark_points = []
                        for feature_name, points in landmarks.items():
                            landmark_points.extend(points)
                    
                    face_id = self._generate_face_id(encoding if self.store_encodings else None)
                    
                    detection = FaceDetection(
                        face_id=face_id,
                        bbox=(left, top, right, bottom),
                        confidence=0.95,  # face_recognition is generally high confidence
                        landmarks=landmark_points,
                        encoding=encoding if self.store_encodings else None,
                        frame_number=frame_number,
                        timestamp=timestamp
                    )
                    detections.append(detection)
                    
            else:
                # Fallback to OpenCV Haar cascades
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                faces = self.face_cascade.detectMultiScale(
                    gray, 
                    scaleFactor=1.1, 
                    minNeighbors=5, 
                    minSize=(30, 30)
                )
                
                for (x, y, w, h) in faces:
                    face_id = self._generate_face_id()
                    
                    detection = FaceDetection(
                        face_id=face_id,
                        bbox=(x, y, x + w, y + h),
                        confidence=0.7,  # OpenCV cascade confidence estimate
                        landmarks=None,
                        encoding=None,
                        frame_number=frame_number,
                        timestamp=timestamp
                    )
                    detections.append(detection)
                    
        except Exception as e:
            logger.error(f"Error detecting faces in frame {frame_number}: {e}")
            
        return detections
    
    def _analyze_face(self, frame: np.ndarray, detection: FaceDetection) -> FaceAnalysis:
        """Analyze a detected face for demographics and characteristics"""
        x1, y1, x2, y2 = detection.bbox
        face_region = frame[y1:y2, x1:x2]
        
        # Demographic analysis (privacy-aware)
        demographics = self._estimate_demographics(face_region) if not self.anonymize_demographics else {}
        
        # Expression analysis  
        expressions = self._analyze_expressions(face_region)
        
        # Quality metrics
        quality_metrics = self._assess_face_quality(face_region)
        
        # Facial features
        facial_features = self._analyze_facial_features(face_region, detection.landmarks)
        
        # Accessories detection
        accessories = self._detect_accessories(face_region)
        
        return FaceAnalysis(
            face_id=detection.face_id,
            demographics=demographics,
            expressions=expressions,
            quality_metrics=quality_metrics,
            facial_features=facial_features,
            accessories=accessories
        )
    
    def _estimate_demographics(self, face_region: np.ndarray) -> Dict[str, Any]:
        """Estimate age, gender, ethnicity (simplified heuristic-based)"""
        if face_region.size == 0:
            return {}
            
        # Simple heuristic-based demographic estimation
        # In production, this would use trained deep learning models
        
        height, width = face_region.shape[:2]
        gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY) if len(face_region.shape) == 3 else face_region
        
        # Age estimation based on texture and contrast
        texture_measure = np.std(gray)
        age_estimate = min(80, max(18, 25 + (texture_measure - 30) * 0.5))
        
        # Gender estimation based on face shape heuristics
        face_ratio = width / height if height > 0 else 1.0
        gender_confidence = abs(face_ratio - 0.85) * 2  # Simplified
        gender = 'male' if face_ratio > 0.85 else 'female'
        
        return {
            'age_estimate': int(age_estimate),
            'age_confidence': min(1.0, texture_measure / 50.0),
            'gender_estimate': gender,
            'gender_confidence': min(1.0, gender_confidence),
            'ethnicity_estimate': 'unknown'  # Would require specialized model
        }
    
    def _analyze_expressions(self, face_region: np.ndarray) -> Dict[str, float]:
        """Analyze facial expressions (simplified)"""
        if face_region.size == 0:
            return {'neutral': 1.0}
            
        # Simple expression analysis based on image properties
        gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY) if len(face_region.shape) == 3 else face_region
        
        # Basic brightness and contrast analysis for expression estimation
        brightness = np.mean(gray)
        contrast = np.std(gray)
        
        # Heuristic expression mapping
        expressions = {
            'happy': max(0.0, min(1.0, (brightness - 100) / 100.0)) if brightness > 100 else 0.1,
            'sad': max(0.0, min(1.0, (80 - brightness) / 80.0)) if brightness < 80 else 0.1,
            'surprised': max(0.0, min(1.0, contrast / 100.0)) if contrast > 30 else 0.1,
            'angry': max(0.0, min(1.0, (contrast - 40) / 60.0)) if contrast > 40 else 0.1,
            'neutral': 0.6  # Default baseline
        }
        
        # Normalize to sum to 1
        total = sum(expressions.values())
        return {expr: score / total for expr, score in expressions.items()}
    
    def _assess_face_quality(self, face_region: np.ndarray) -> Dict[str, float]:
        """Assess face image quality"""
        if face_region.size == 0:
            return {'overall_quality': 0.0}
            
        gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY) if len(face_region.shape) == 3 else face_region
        
        # Blur assessment using Laplacian variance
        blur_score = cv2.Laplacian(gray, cv2.CV_64F).var()
        blur_quality = min(1.0, blur_score / 500.0)  # Normalize
        
        # Lighting quality based on histogram
        hist = cv2.calcHist([gray], [0], None, [256], [0, 256])
        lighting_quality = 1.0 - (np.std(hist) / np.mean(hist) if np.mean(hist) > 0 else 1.0)
        
        # Size quality  
        size_quality = min(1.0, (face_region.shape[0] * face_region.shape[1]) / 10000.0)
        
        overall_quality = (blur_quality + lighting_quality + size_quality) / 3.0
        
        return {
            'blur_quality': float(blur_quality),
            'lighting_quality': float(lighting_quality), 
            'size_quality': float(size_quality),
            'overall_quality': float(overall_quality)
        }
    
    def _analyze_facial_features(self, face_region: np.ndarray, landmarks: Optional[List]) -> Dict[str, Any]:
        """Analyze facial features"""
        if face_region.size == 0:
            return {}
            
        # Basic facial feature analysis
        height, width = face_region.shape[:2]
        
        features = {
            'face_width': width,
            'face_height': height,
            'face_ratio': width / height if height > 0 else 1.0,
            'has_landmarks': landmarks is not None and len(landmarks) > 0
        }
        
        if landmarks:
            features['landmark_count'] = len(landmarks)
            
        return features
    
    def _detect_accessories(self, face_region: np.ndarray) -> List[str]:
        """Detect face accessories like glasses, masks, etc."""
        accessories = []
        
        if face_region.size == 0:
            return accessories
            
        # Simple heuristic-based accessory detection
        gray = cv2.cvtColor(face_region, cv2.COLOR_BGR2GRAY) if len(face_region.shape) == 3 else face_region
        
        # Edge detection for glasses (simplified)
        edges = cv2.Canny(gray, 50, 150)
        edge_density = np.sum(edges) / (gray.shape[0] * gray.shape[1])
        
        if edge_density > 0.02:  # High edge density might indicate glasses
            accessories.append('glasses')
            
        # Color analysis for masks (simplified)
        if len(face_region.shape) == 3:
            lower_region = face_region[int(face_region.shape[0] * 0.6):, :]
            if lower_region.size > 0:
                lower_brightness = np.mean(lower_region)
                upper_brightness = np.mean(face_region[:int(face_region.shape[0] * 0.4), :])
                
                if abs(lower_brightness - upper_brightness) > 30:
                    accessories.append('mask')
        
        return accessories
    
    def _update_person_tracking(self, detection: FaceDetection, analysis: FaceAnalysis, 
                               person_tracks: Dict, timestamp: float):
        """Update person tracking across frames"""
        
        if not FACE_RECOGNITION_AVAILABLE or not detection.encoding:
            # Simple tracking based on position for fallback
            person_id = f"person_{self.person_counter}"
            self.person_counter += 1
        else:
            # Use face recognition for accurate tracking
            person_id = self._match_or_create_person(detection.encoding)
        
        if person_id not in person_tracks:
            person_tracks[person_id] = {
                'first_seen': timestamp,
                'last_seen': timestamp,
                'appearances': 1,
                'confidences': [detection.confidence],
                'encodings': [detection.encoding] if detection.encoding is not None else [],
                'analyses': [analysis],
                'demographics_votes': defaultdict(list)
            }
        else:
            track = person_tracks[person_id]
            track['last_seen'] = timestamp
            track['appearances'] += 1
            track['confidences'].append(detection.confidence)
            if detection.encoding is not None:
                track['encodings'].append(detection.encoding)
            track['analyses'].append(analysis)
        
        # Update demographic voting
        if analysis.demographics:
            for key, value in analysis.demographics.items():
                if isinstance(value, (int, float, str)):
                    person_tracks[person_id]['demographics_votes'][key].append(value)
    
    def _match_or_create_person(self, encoding: np.ndarray) -> str:
        """Match face encoding to existing person or create new person"""
        if not self.known_face_encodings:
            # First person
            person_id = f"person_{self.person_counter}"
            self.known_face_encodings.append(encoding)
            self.known_face_ids.append(person_id)
            self.person_counter += 1
            return person_id
        
        # Compare with known faces
        matches = face_recognition.compare_faces(
            self.known_face_encodings, 
            encoding, 
            tolerance=self.face_recognition_tolerance
        )
        
        if True in matches:
            # Found match
            match_index = matches.index(True)
            return self.known_face_ids[match_index]
        else:
            # New person
            person_id = f"person_{self.person_counter}"
            self.known_face_encodings.append(encoding)
            self.known_face_ids.append(person_id)
            self.person_counter += 1
            return person_id
    
    def _finalize_person_tracks(self, person_tracks: Dict, video_duration: float) -> List[PersonTrack]:
        """Convert tracking data to final PersonTrack objects"""
        final_tracks = []
        
        for person_id, track_data in person_tracks.items():
            # Calculate demographics consensus
            demographic_consensus = {}
            for key, values in track_data['demographics_votes'].items():
                if values:
                    if isinstance(values[0], (int, float)):
                        demographic_consensus[key] = np.mean(values)
                    else:
                        # String values - most common
                        demographic_consensus[key] = Counter(values).most_common(1)[0][0]
            
            # Calculate expression timeline
            expression_timeline = []
            for analysis in track_data['analyses']:
                if analysis.expressions:
                    dominant_expr = max(analysis.expressions.items(), key=lambda x: x[1])
                    expression_timeline.append((track_data['last_seen'], {dominant_expr[0]: dominant_expr[1]}))
            
            # Calculate screen time
            screen_time = track_data['last_seen'] - track_data['first_seen'] 
            screen_time_percentage = (screen_time / video_duration) * 100 if video_duration > 0 else 0
            
            person_track = PersonTrack(
                person_id=person_id,
                first_seen=track_data['first_seen'],
                last_seen=track_data['last_seen'],
                total_appearances=track_data['appearances'],
                average_confidence=np.mean(track_data['confidences']),
                face_encodings=track_data['encodings'] if self.store_encodings else [],
                demographic_consistency=demographic_consensus,
                expression_timeline=expression_timeline,
                screen_time_percentage=screen_time_percentage
            )
            
            final_tracks.append(person_track)
        
        return final_tracks
    
    def _calculate_scene_demographics(self, analyses: List[FaceAnalysis]) -> Dict[str, Any]:
        """Calculate overall scene demographics"""
        if not analyses or self.anonymize_demographics:
            return {}
        
        ages = []
        genders = []
        
        for analysis in analyses:
            if analysis.demographics:
                if 'age_estimate' in analysis.demographics:
                    ages.append(analysis.demographics['age_estimate'])
                if 'gender_estimate' in analysis.demographics:
                    genders.append(analysis.demographics['gender_estimate'])
        
        demographics = {}
        
        if ages:
            demographics['average_age'] = np.mean(ages)
            demographics['age_range'] = [int(min(ages)), int(max(ages))]
            demographics['age_distribution'] = {
                'young': sum(1 for age in ages if age < 30) / len(ages),
                'middle': sum(1 for age in ages if 30 <= age < 60) / len(ages),
                'senior': sum(1 for age in ages if age >= 60) / len(ages)
            }
        
        if genders:
            gender_counts = Counter(genders)
            total = len(genders)
            demographics['gender_distribution'] = {
                gender: count / total for gender, count in gender_counts.items()
            }
        
        return demographics
    
    def _analyze_interaction_patterns(self, detections: List[FaceDetection], 
                                   person_tracks: List[PersonTrack]) -> Dict[str, Any]:
        """Analyze interaction patterns between people"""
        patterns = {
            'multi_person_scenes': 0,
            'interaction_frequency': 0.0,
            'average_people_per_frame': 0.0
        }
        
        if not detections:
            return patterns
        
        # Group detections by frame
        frame_groups = defaultdict(list)
        for detection in detections:
            frame_groups[detection.frame_number].append(detection)
        
        # Count multi-person scenes
        multi_person_frames = sum(1 for faces in frame_groups.values() if len(faces) > 1)
        patterns['multi_person_scenes'] = multi_person_frames
        
        # Average people per frame
        total_faces = sum(len(faces) for faces in frame_groups.values())
        patterns['average_people_per_frame'] = total_faces / len(frame_groups) if frame_groups else 0
        
        # Interaction frequency (simplified)
        patterns['interaction_frequency'] = multi_person_frames / len(frame_groups) if frame_groups else 0
        
        return patterns
    
    def _identify_viral_face_indicators(self, analyses: List[FaceAnalysis], 
                                      person_tracks: List[PersonTrack]) -> List[str]:
        """Identify face-related indicators of viral content"""
        indicators = []
        
        if not analyses:
            return indicators
        
        # High engagement expressions
        happy_count = sum(1 for analysis in analyses 
                         if analysis.expressions.get('happy', 0) > 0.7)
        if happy_count > len(analyses) * 0.3:
            indicators.append('high_positive_emotion')
        
        # Surprised expressions (reaction content)
        surprised_count = sum(1 for analysis in analyses 
                            if analysis.expressions.get('surprised', 0) > 0.6)
        if surprised_count > len(analyses) * 0.2:
            indicators.append('surprise_reactions')
        
        # Multiple people (social content)
        if len(person_tracks) > 1:
            indicators.append('multi_person_content')
        
        # High quality faces (professional content)
        high_quality_count = sum(1 for analysis in analyses 
                               if analysis.quality_metrics.get('overall_quality', 0) > 0.8)
        if high_quality_count > len(analyses) * 0.5:
            indicators.append('high_production_value')
        
        # Consistent person (personality/influencer content)
        if person_tracks:
            max_screen_time = max(track.screen_time_percentage for track in person_tracks)
            if max_screen_time > 70:
                indicators.append('consistent_personality')
        
        return indicators
    
    def _generate_face_id(self, encoding: Optional[np.ndarray] = None) -> str:
        """Generate unique face ID"""
        if encoding is not None:
            # Use encoding hash for consistent IDs
            encoding_bytes = encoding.tobytes()
            return hashlib.md5(encoding_bytes).hexdigest()[:16]
        else:
            # Use timestamp-based ID
            return f"face_{int(datetime.now().timestamp() * 1000)}"
    
    def _create_empty_result(self, video_id: str, processing_time: float) -> SceneFaceAnalysis:
        """Create empty result for error cases"""
        return SceneFaceAnalysis(
            video_id=video_id,
            total_faces_detected=0,
            unique_people_count=0,
            person_tracks=[],
            frame_detections=[],
            face_analyses=[],
            scene_demographics={},
            interaction_patterns={},
            viral_face_indicators=[],
            processing_time=processing_time,
            privacy_level=self.privacy_level
        )
    
    def _process_request(self, request_data: Any) -> Any:
        """Process face recognition analysis request"""
        if isinstance(request_data, dict):
            video_path = request_data.get('video_path')
            sample_interval = request_data.get('sample_interval', 5)
            
            if video_path:
                result = self.analyze_video_faces(video_path, sample_interval)
                return {
                    'success': True,
                    'analysis': result,
                    'faces_detected': result.total_faces_detected,
                    'people_count': result.unique_people_count,
                    'processing_time': result.processing_time
                }
        
        return {'success': False, 'error': 'Invalid request data'}

# Export for system registry
AdvancedFaceRecognitionSystem = AdvancedFaceRecognitionEngine