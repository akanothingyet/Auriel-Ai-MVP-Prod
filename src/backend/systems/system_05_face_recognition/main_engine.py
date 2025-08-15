"""
System 05: Face Recognition Engine
Face detection, recognition, and tracking for person identification in videos
"""

import cv2
import face_recognition
import numpy as np
import logging
from typing import List, Dict, Any, Optional, Tuple
from collections import defaultdict
import time
import os
import json
from pathlib import Path
import sys
import asyncio

# Add parent directories to path for imports
sys.path.append(str(Path(__file__).parent.parent.parent))

# Import base class from new architecture
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult, SystemStatus

class FaceRecognitionEngine(BaseAIEngine):
    """Face detection, recognition, and tracking system"""
    
    def __init__(self):
        # Initialize base engine with engine name
        super().__init__(engine_name="face_recognition_system_05")
        
        self.system_id = "05"
        self.system_name = "Face Recognition"
        self.version = "1.0.0"
        
        # Recognition parameters
        self.tolerance = 0.6  # Lower = more strict matching
        self.model = "hog"  # 'hog' (faster, CPU) or 'cnn' (accurate, GPU)
        self.max_faces_per_frame = 10
        self.frame_skip = 3  # Process every 3rd frame for performance
        
        # Known faces database (for production, load from persistent storage)
        self.known_face_encodings = []
        self.known_face_names = []
        self.face_id_counter = 0
        
        self.logger = logging.getLogger(f"auriel.systems.{self.system_id}")
        self.logger.info(f"Initialized {self.system_name} Engine v{self.version}")
    
    async def _load_model(self) -> bool:
        """Load face recognition models"""
        try:
            # Face recognition library loads models on first use
            # Pre-load by doing a test detection
            test_image = np.zeros((100, 100, 3), dtype=np.uint8)
            face_recognition.face_locations(test_image, model=self.model)
            
            self.is_initialized = True
            self.status = SystemStatus.HEALTHY
            self.logger.info("Face recognition models loaded successfully")
            return True
        except Exception as e:
            self.logger.error(f"Failed to load face recognition models: {e}")
            self.status = SystemStatus.DEGRADED
            return False
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """Process video for face recognition"""
        try:
            # Extract video path and metadata from input
            if isinstance(input_data, dict):
                video_path = input_data.get('video_path')
                video_id = input_data.get('video_id', 'unknown')
                metadata = input_data.get('metadata', {})
            else:
                video_path = str(input_data)
                video_id = 'unknown'
                metadata = {}
            
            # Ensure model is loaded
            if not self.is_initialized:
                await self._load_model()
            
            start_time = time.time()
            
            # Process synchronously (wrap in executor for true async if needed)
            result = await asyncio.get_event_loop().run_in_executor(
                None,
                self._process_video_sync,
                video_path,
                video_id,
                metadata
            )
            
            processing_time = time.time() - start_time
            
            return ProcessingResult(
                success=True,
                data=result,
                processing_time=processing_time,
                metadata={'system_id': self.system_id, 'version': self.version}
            )
            
        except Exception as e:
            self.logger.error(f"Face recognition processing failed: {e}")
            return ProcessingResult(
                success=False,
                error=str(e),
                metadata={'system_id': self.system_id}
            )
    
    def _process_video_sync(self, video_path: str, video_id: str, metadata: Dict) -> Dict[str, Any]:
        """Synchronous video processing for face recognition"""
        self.logger.info(f"Starting face recognition for video {video_id}")
        
        # Process video for face detection and recognition
        result = self._process_video_faces(video_path, metadata)
        
        # Add metadata
        result.update({
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_id': video_id,
            'video_path': video_path,
            'timestamp': time.time()
        })
        
        self.logger.info(f"Completed face recognition: {result['faces_detected']} faces detected, {result['unique_faces']} unique")
        return result
    
    def _process_video_faces(self, video_path: str, metadata: Optional[Dict] = None) -> Dict[str, Any]:
        """Process video to detect and recognize faces."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        faces = []
        face_tracks = defaultdict(list)
        unique_face_embeddings = []
        unique_face_ids = []
        frame_num = 0
        
        self.logger.info(f"Processing video: {frame_count} frames at {fps} FPS")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Skip frames for performance
            if frame_num % self.frame_skip != 0:
                frame_num += 1
                continue
            
            # Process frame for faces
            frame_faces = self._detect_faces_in_frame(frame, frame_num, fps)
            
            # Track and identify faces
            for face_data in frame_faces:
                # Try to match with known faces or assign new ID
                face_id = self._identify_or_assign_face(
                    face_data['encoding'],
                    unique_face_embeddings,
                    unique_face_ids
                )
                
                face_data['face_id'] = face_id
                face_data['name'] = f"Person_{face_id}"
                
                # Store face data
                faces.append(face_data)
                face_tracks[face_id].append(face_data)
            
            frame_num += 1
            
            # Log progress every 300 frames
            if frame_num % 300 == 0:
                self.logger.debug(f"Processed {frame_num}/{frame_count} frames")
        
        cap.release()
        
        # Generate face appearance summary
        face_summary = self._generate_face_summary(faces, face_tracks, fps)
        
        # Calculate key moments for each person
        key_moments = self._extract_key_moments(face_tracks, fps)
        
        return {
            'faces_detected': len(faces),
            'unique_faces': len(unique_face_ids),
            'video_metrics': {
                'width': width,
                'height': height,
                'fps': fps,
                'total_frames': frame_count,
                'frames_processed': frame_num // self.frame_skip
            },
            'faces': faces[:100],  # Limit to first 100 for response size
            'face_summary': face_summary,
            'key_moments': key_moments,
            'face_tracks': {
                str(face_id): [
                    {
                        'frame': f['frame'],
                        'timestamp': f['timestamp'],
                        'confidence': f['confidence']
                    }
                    for f in tracks[:10]  # First 10 appearances per person
                ]
                for face_id, tracks in face_tracks.items()
            }
        }
    
    def _detect_faces_in_frame(self, frame: np.ndarray, frame_num: int, fps: float) -> List[Dict]:
        """Detect faces in a single frame."""
        faces_in_frame = []
        
        try:
            # Resize frame for faster processing
            small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb_small_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
            # Detect face locations and encodings
            face_locations = face_recognition.face_locations(rgb_small_frame, model=self.model)
            face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
            
            # Limit number of faces processed per frame
            if len(face_locations) > self.max_faces_per_frame:
                face_locations = face_locations[:self.max_faces_per_frame]
                face_encodings = face_encodings[:self.max_faces_per_frame]
            
            for face_location, face_encoding in zip(face_locations, face_encodings):
                # Scale back up face locations
                top, right, bottom, left = face_location
                top *= 4
                right *= 4
                bottom *= 4
                left *= 4
                
                face_data = {
                    'frame': frame_num,
                    'timestamp': frame_num / fps,
                    'location': {
                        'top': int(top),
                        'right': int(right),
                        'bottom': int(bottom),
                        'left': int(left),
                        'width': int(right - left),
                        'height': int(bottom - top),
                        'center_x': int((left + right) / 2),
                        'center_y': int((top + bottom) / 2)
                    },
                    'encoding': face_encoding,  # Keep as numpy array for now
                    'confidence': 0.95  # Default high confidence for face_recognition library
                }
                
                faces_in_frame.append(face_data)
                
        except Exception as e:
            self.logger.warning(f"Face detection failed for frame {frame_num}: {e}")
            # Fall back to OpenCV cascade classifier
            faces_in_frame = self._detect_faces_opencv_fallback(frame, frame_num, fps)
        
        return faces_in_frame
    
    def _detect_faces_opencv_fallback(self, frame: np.ndarray, frame_num: int, fps: float) -> List[Dict]:
        """Fallback face detection using OpenCV."""
        faces_in_frame = []
        
        try:
            # Load OpenCV face cascade
            face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            
            # Convert to grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Detect faces
            detected_faces = face_cascade.detectMultiScale(gray, 1.1, 4)
            
            for (x, y, w, h) in detected_faces:
                face_data = {
                    'frame': frame_num,
                    'timestamp': frame_num / fps,
                    'location': {
                        'top': int(y),
                        'right': int(x + w),
                        'bottom': int(y + h),
                        'left': int(x),
                        'width': int(w),
                        'height': int(h),
                        'center_x': int(x + w/2),
                        'center_y': int(y + h/2)
                    },
                    'encoding': np.zeros(128),  # Placeholder encoding
                    'confidence': 0.5  # Lower confidence for fallback
                }
                faces_in_frame.append(face_data)
                
        except Exception as e:
            self.logger.error(f"OpenCV fallback also failed: {e}")
        
        return faces_in_frame
    
    def _identify_or_assign_face(self, face_encoding: np.ndarray, 
                                 unique_embeddings: List, 
                                 unique_ids: List) -> int:
        """Identify a face or assign a new ID."""
        if len(unique_embeddings) > 0:
            # Compare with existing unique faces
            matches = face_recognition.compare_faces(unique_embeddings, face_encoding, tolerance=self.tolerance)
            
            if True in matches:
                # Found a match
                match_index = matches.index(True)
                return unique_ids[match_index]
        
        # No match found, assign new ID
        new_id = self.face_id_counter
        self.face_id_counter += 1
        unique_embeddings.append(face_encoding)
        unique_ids.append(new_id)
        
        return new_id
    
    def _generate_face_summary(self, faces: List[Dict], face_tracks: Dict, fps: float) -> Dict[str, Any]:
        """Generate summary statistics for detected faces."""
        summary = {}
        
        for face_id, appearances in face_tracks.items():
            if len(appearances) == 0:
                continue
            
            # Calculate appearance statistics
            timestamps = [app['timestamp'] for app in appearances]
            first_appearance = min(timestamps)
            last_appearance = max(timestamps)
            total_appearances = len(appearances)
            
            # Calculate average face size
            avg_width = np.mean([app['location']['width'] for app in appearances])
            avg_height = np.mean([app['location']['height'] for app in appearances])
            avg_confidence = np.mean([app['confidence'] for app in appearances])
            
            # Identify key moments (center of screen, largest size)
            center_moments = [
                app for app in appearances
                if 0.3 < app['location']['center_x'] / 1920 < 0.7  # Assuming 1920 width
            ]
            
            largest_appearance = max(appearances, 
                                    key=lambda x: x['location']['width'] * x['location']['height'])
            
            summary[f"Person_{face_id}"] = {
                'face_id': face_id,
                'total_appearances': total_appearances,
                'first_appearance': first_appearance,
                'last_appearance': last_appearance,
                'duration_visible': last_appearance - first_appearance,
                'avg_confidence': float(avg_confidence),
                'avg_face_size': {
                    'width': float(avg_width),
                    'height': float(avg_height),
                    'area': float(avg_width * avg_height)
                },
                'screen_time_percentage': (total_appearances / len(faces)) * 100 if faces else 0,
                'center_screen_appearances': len(center_moments),
                'largest_appearance_frame': largest_appearance['frame'],
                'largest_appearance_timestamp': largest_appearance['timestamp']
            }
        
        return summary
    
    def _extract_key_moments(self, face_tracks: Dict, fps: float) -> Dict[str, List[Dict]]:
        """Extract key moments for each detected person."""
        key_moments = {}
        
        for face_id, appearances in face_tracks.items():
            if len(appearances) < 5:  # Skip if too few appearances
                continue
            
            person_key_moments = []
            
            # First appearance
            first = min(appearances, key=lambda x: x['timestamp'])
            person_key_moments.append({
                'type': 'first_appearance',
                'timestamp': first['timestamp'],
                'frame': first['frame'],
                'confidence': first['confidence']
            })
            
            # Largest face (closest to camera)
            largest = max(appearances, 
                         key=lambda x: x['location']['width'] * x['location']['height'])
            person_key_moments.append({
                'type': 'closest_to_camera',
                'timestamp': largest['timestamp'],
                'frame': largest['frame'],
                'face_size': largest['location']['width'] * largest['location']['height']
            })
            
            # Most centered appearance
            def center_score(app):
                cx = app['location']['center_x']
                cy = app['location']['center_y']
                # Assuming 1920x1080 video
                return abs(cx - 960) + abs(cy - 540)
            
            most_centered = min(appearances, key=center_score)
            person_key_moments.append({
                'type': 'most_centered',
                'timestamp': most_centered['timestamp'],
                'frame': most_centered['frame'],
                'position': {
                    'x': most_centered['location']['center_x'],
                    'y': most_centered['location']['center_y']
                }
            })
            
            key_moments[f"Person_{face_id}"] = person_key_moments
        
        return key_moments
    
    def _create_error_response(self, video_id: str, error_message: str) -> Dict[str, Any]:
        """Create a standardized error response."""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_id': video_id,
            'status': 'error',
            'error': error_message,
            'faces_detected': 0,
            'unique_faces': 0,
            'faces': [],
            'face_summary': {},
            'timestamp': time.time()
        }
    
    def health_check(self) -> Dict[str, Any]:
        """Check system health and dependencies."""
        health_status = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'status': 'healthy',
            'checks': {}
        }
        
        # Check face_recognition library
        try:
            import face_recognition
            test_image = np.zeros((100, 100, 3), dtype=np.uint8)
            face_recognition.face_locations(test_image)
            health_status['checks']['face_recognition'] = 'ok'
        except Exception as e:
            health_status['checks']['face_recognition'] = f'error: {str(e)}'
            health_status['status'] = 'degraded'
        
        # Check OpenCV
        try:
            import cv2
            test_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
            health_status['checks']['opencv'] = 'ok'
        except Exception as e:
            health_status['checks']['opencv'] = f'error: {str(e)}'
            health_status['status'] = 'degraded'
        
        # Check dlib
        try:
            import dlib
            health_status['checks']['dlib'] = 'ok'
        except Exception as e:
            health_status['checks']['dlib'] = f'error: {str(e)}'
            health_status['status'] = 'degraded'
        
        health_status['checks']['known_faces_count'] = len(self.known_face_names)
        health_status['checks']['model'] = self.model
        health_status['checks']['tolerance'] = self.tolerance
        
        return health_status

# Auto-registration with the AI system
face_recognition_engine = FaceRecognitionEngine()