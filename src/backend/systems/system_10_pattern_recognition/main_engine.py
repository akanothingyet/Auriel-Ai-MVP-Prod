"""
System 10: Pattern Recognition Database - FAISS-based Pattern Matching Engine
==============================================================================

Advanced pattern recognition system that extracts visual patterns from video content
and builds a searchable database for viral content detection using FAISS.

Features:
- Multi-modal feature extraction (ORB, SIFT, texture, color)
- FAISS-based vector similarity search
- Pattern database persistence
- Viral potential scoring
- Real-time pattern matching
"""

import cv2
import numpy as np
import logging
import time
import asyncio
import pickle
import os
import hashlib
from typing import List, Dict, Any, Optional, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
from datetime import datetime
import yaml

# Import base engine
import sys
sys.path.append(str(Path(__file__).parent.parent.parent))
from agents.ai_ml.base_engine import BaseAIEngine, ProcessingResult

# FAISS imports with fallback
try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False
    logging.warning("FAISS not available - using fallback pattern matching")

logger = logging.getLogger(__name__)

@dataclass
class Pattern:
    """Represents a visual pattern extracted from video content"""
    pattern_id: str
    features: np.ndarray
    pattern_type: str  # 'orb', 'sift', 'texture', 'color'
    source_video: str
    timestamp: float
    frame_index: int
    engagement_score: float = 0.0
    viral_potential: float = 0.0
    metadata: Dict[str, Any] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert pattern to dictionary"""
        result = asdict(self)
        # Convert numpy array to list for serialization
        if isinstance(result['features'], np.ndarray):
            result['features'] = result['features'].tolist()
        return result

@dataclass
class PatternMatch:
    """Represents a pattern match result"""
    pattern_id: str
    similarity_score: float
    pattern_type: str
    source_video: str
    timestamp: float
    engagement_score: float
    viral_potential: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert match to dictionary"""
        return asdict(self)

@dataclass
class PatternAnalysisResult:
    """Results from pattern analysis"""
    video_path: str
    total_patterns_extracted: int
    pattern_types: Dict[str, int]
    matches_found: List[PatternMatch]
    viral_potential_score: float
    processing_time: float
    frame_count: int
    patterns_added_to_db: int
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary"""
        result = asdict(self)
        result['matches_found'] = [match.to_dict() for match in self.matches_found]
        return result

class PatternRecognitionEngine(BaseAIEngine):
    """
    System 10: Pattern Recognition Database Engine
    
    Extracts visual patterns from video content and builds a searchable database
    for viral content detection using FAISS approximate nearest neighbor search.
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize Pattern Recognition Engine
        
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
            engine_name="Pattern Recognition Database",
            config=system_config,
            enable_metrics=True
        )
        
        # System identification
        self.system_id = "10"
        self.system_name = "Pattern Recognition Database"
        self.version = "1.0.0"
        self.system_type = "pattern_analysis"
        
        # Pattern extraction parameters
        self.orb_max_features = self.get_config('feature_extraction.orb.max_features', 1000)
        self.sift_max_features = self.get_config('feature_extraction.sift.max_features', 500)
        self.texture_window_size = self.get_config('feature_extraction.texture.window_size', 16)
        self.color_bins = self.get_config('feature_extraction.color.bins', 32)
        
        # Pattern matching parameters
        self.similarity_threshold = self.get_config('matching.similarity_threshold', 0.7)
        self.max_matches = self.get_config('matching.max_matches', 50)
        self.viral_threshold = self.get_config('scoring.viral_threshold', 0.8)
        
        # Database configuration
        self.db_path = Path(__file__).parent / 'database'
        self.db_path.mkdir(exist_ok=True)
        self.pattern_db_file = self.db_path / 'patterns.pkl'
        self.faiss_index_file = self.db_path / 'faiss_index.bin'
        
        # FAISS index and pattern storage
        self.faiss_index = None
        self.patterns_db = {}  # pattern_id -> Pattern
        self.feature_dimension = 512  # Combined feature dimension
        
        # Feature extractors
        self.orb = None
        self.sift = None
        
        logger.info(f"Initialized {self.system_name} v{self.version} - System ID: {self.system_id}")
    
    async def _load_model(self) -> bool:
        """Load feature extractors and initialize FAISS index"""
        try:
            # Initialize OpenCV feature extractors
            self.orb = cv2.ORB_create(nfeatures=self.orb_max_features)
            logger.info("ORB feature extractor initialized")
            
            # Try to initialize SIFT (may not be available in all OpenCV builds)
            try:
                self.sift = cv2.SIFT_create(nfeatures=self.sift_max_features)
                logger.info("SIFT feature extractor initialized")
            except AttributeError:
                logger.warning("SIFT not available in this OpenCV build")
                self.sift = None
            
            # Initialize or load FAISS index
            if FAISS_AVAILABLE:
                await self._load_faiss_index()
            else:
                logger.warning("FAISS not available - using fallback pattern matching")
            
            # Load existing pattern database
            await self._load_pattern_database()
            
            # Set model as loaded
            self.model = self.orb  # Use ORB as the primary model indicator
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load pattern recognition models: {e}")
            return False
    
    async def _load_faiss_index(self):
        """Load or create FAISS index"""
        try:
            if self.faiss_index_file.exists() and FAISS_AVAILABLE:
                # Load existing index
                self.faiss_index = faiss.read_index(str(self.faiss_index_file))
                logger.info(f"Loaded existing FAISS index with {self.faiss_index.ntotal} patterns")
            elif FAISS_AVAILABLE:
                # Create new index - using IndexFlatIP for cosine similarity
                self.faiss_index = faiss.IndexFlatIP(self.feature_dimension)
                logger.info("Created new FAISS index")
            else:
                self.faiss_index = None
                logger.info("Using fallback pattern matching without FAISS")
                
        except Exception as e:
            logger.error(f"Failed to load FAISS index: {e}")
            self.faiss_index = None
    
    async def _load_pattern_database(self):
        """Load existing pattern database"""
        try:
            if self.pattern_db_file.exists():
                with open(self.pattern_db_file, 'rb') as f:
                    self.patterns_db = pickle.load(f)
                logger.info(f"Loaded existing pattern database with {len(self.patterns_db)} patterns")
            else:
                self.patterns_db = {}
                logger.info("Created new pattern database")
                
        except Exception as e:
            logger.error(f"Failed to load pattern database: {e}")
            self.patterns_db = {}
    
    async def _save_pattern_database(self):
        """Save pattern database to disk"""
        try:
            with open(self.pattern_db_file, 'wb') as f:
                pickle.dump(self.patterns_db, f)
            
            if FAISS_AVAILABLE and self.faiss_index is not None:
                faiss.write_index(self.faiss_index, str(self.faiss_index_file))
                
            logger.debug("Pattern database saved successfully")
            
        except Exception as e:
            logger.error(f"Failed to save pattern database: {e}")
    
    async def process(self, input_data: Any, **kwargs) -> ProcessingResult:
        """
        Process video through pattern recognition
        
        Args:
            input_data: Video path or configuration dictionary
            **kwargs: Additional processing parameters
            
        Returns:
            ProcessingResult with pattern analysis results
        """
        start_time = time.time()
        
        try:
            # Parse input data
            if isinstance(input_data, str):
                video_path = input_data
                config = {}
            elif isinstance(input_data, dict):
                video_path = input_data.get('video_path')
                if not video_path:
                    return ProcessingResult(
                        success=False,
                        error="No video_path provided in input_data"
                    )
                config = input_data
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
            
            # Extract patterns from video
            patterns = await self._extract_patterns_from_video(video_path, config)
            
            # Find matches in existing database
            matches = await self._find_pattern_matches(patterns)
            
            # Add new patterns to database
            patterns_added = await self._add_patterns_to_database(patterns, video_path)
            
            # Calculate viral potential score
            viral_score = self._calculate_viral_potential(patterns, matches)
            
            # Create result
            processing_time = time.time() - start_time
            
            result = PatternAnalysisResult(
                video_path=video_path,
                total_patterns_extracted=len(patterns),
                pattern_types=self._count_pattern_types(patterns),
                matches_found=matches,
                viral_potential_score=viral_score,
                processing_time=processing_time,
                frame_count=config.get('frame_count', 0),
                patterns_added_to_db=patterns_added
            )
            
            return ProcessingResult(
                success=True,
                data=result.to_dict(),
                processing_time=processing_time,
                confidence_score=viral_score,
                metadata={
                    'system_id': self.system_id,
                    'patterns_in_db': len(self.patterns_db),
                    'faiss_enabled': FAISS_AVAILABLE and self.faiss_index is not None
                }
            )
            
        except Exception as e:
            processing_time = time.time() - start_time
            logger.error(f"Pattern recognition processing failed: {e}")
            
            return ProcessingResult(
                success=False,
                error=str(e),
                processing_time=processing_time
            )
    
    async def _extract_patterns_from_video(self, video_path: str, config: Dict) -> List[Pattern]:
        """Extract patterns from video frames"""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            raise ValueError(f"Cannot open video file: {video_path}")
        
        patterns = []
        frame_count = 0
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        
        # Processing parameters
        max_frames = config.get('max_frames', 100)
        frame_skip = config.get('frame_skip', max(1, int(fps / 2)))  # Process 2 FPS
        
        logger.info(f"Extracting patterns from {video_path}: {total_frames} frames at {fps:.2f} FPS")
        logger.info(f"Frame skip: {frame_skip}, Max frames: {max_frames}")
        
        processed_frames = 0
        
        while processed_frames < max_frames:
            ret, frame = cap.read()
            if not ret:
                break
            
            # Skip frames for efficiency
            if frame_count % frame_skip != 0:
                frame_count += 1
                continue
            
            timestamp = frame_count / fps
            
            # Extract patterns from current frame
            frame_patterns = await self._extract_frame_patterns(frame, video_path, timestamp, frame_count)
            patterns.extend(frame_patterns)
            
            frame_count += 1
            processed_frames += 1
            
            # Progress logging
            if processed_frames % 20 == 0:
                progress = (processed_frames / max_frames) * 100
                logger.info(f"Pattern extraction progress: {progress:.1f}% ({len(patterns)} patterns)")
        
        cap.release()
        config['frame_count'] = frame_count
        
        logger.info(f"Pattern extraction complete: {len(patterns)} patterns from {processed_frames} frames")
        return patterns
    
    async def _extract_frame_patterns(self, frame: np.ndarray, video_path: str, 
                                    timestamp: float, frame_index: int) -> List[Pattern]:
        """Extract all types of patterns from a single frame"""
        patterns = []
        
        try:
            # Convert to grayscale for feature extraction
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # Extract ORB features
            if self.orb is not None:
                orb_pattern = await self._extract_orb_features(gray, video_path, timestamp, frame_index)
                if orb_pattern:
                    patterns.append(orb_pattern)
            
            # Extract SIFT features (if available)
            if self.sift is not None:
                sift_pattern = await self._extract_sift_features(gray, video_path, timestamp, frame_index)
                if sift_pattern:
                    patterns.append(sift_pattern)
            
            # Extract texture features
            texture_pattern = await self._extract_texture_features(gray, video_path, timestamp, frame_index)
            if texture_pattern:
                patterns.append(texture_pattern)
            
            # Extract color features
            color_pattern = await self._extract_color_features(frame, video_path, timestamp, frame_index)
            if color_pattern:
                patterns.append(color_pattern)
            
        except Exception as e:
            logger.error(f"Error extracting patterns from frame {frame_index}: {e}")
        
        return patterns
    
    async def _extract_orb_features(self, gray: np.ndarray, video_path: str, 
                                  timestamp: float, frame_index: int) -> Optional[Pattern]:
        """Extract ORB keypoint features"""
        try:
            keypoints, descriptors = self.orb.detectAndCompute(gray, None)
            
            if descriptors is not None and len(descriptors) > 0:
                # Aggregate descriptors using mean and std
                mean_desc = np.mean(descriptors, axis=0)
                std_desc = np.std(descriptors, axis=0)
                combined_features = np.concatenate([mean_desc, std_desc])
                
                # Normalize features
                features = combined_features / (np.linalg.norm(combined_features) + 1e-8)
                
                # Pad or truncate to fixed dimension
                if len(features) < self.feature_dimension:
                    features = np.pad(features, (0, self.feature_dimension - len(features)))
                else:
                    features = features[:self.feature_dimension]
                
                pattern_id = self._generate_pattern_id(video_path, timestamp, 'orb')
                
                return Pattern(
                    pattern_id=pattern_id,
                    features=features,
                    pattern_type='orb',
                    source_video=video_path,
                    timestamp=timestamp,
                    frame_index=frame_index,
                    metadata={'keypoints_count': len(keypoints)}
                )
            
        except Exception as e:
            logger.error(f"Error extracting ORB features: {e}")
        
        return None
    
    async def _extract_sift_features(self, gray: np.ndarray, video_path: str, 
                                   timestamp: float, frame_index: int) -> Optional[Pattern]:
        """Extract SIFT keypoint features"""
        try:
            keypoints, descriptors = self.sift.detectAndCompute(gray, None)
            
            if descriptors is not None and len(descriptors) > 0:
                # Aggregate descriptors using mean and std
                mean_desc = np.mean(descriptors, axis=0)
                std_desc = np.std(descriptors, axis=0)
                combined_features = np.concatenate([mean_desc, std_desc])
                
                # Normalize features
                features = combined_features / (np.linalg.norm(combined_features) + 1e-8)
                
                # Pad or truncate to fixed dimension
                if len(features) < self.feature_dimension:
                    features = np.pad(features, (0, self.feature_dimension - len(features)))
                else:
                    features = features[:self.feature_dimension]
                
                pattern_id = self._generate_pattern_id(video_path, timestamp, 'sift')
                
                return Pattern(
                    pattern_id=pattern_id,
                    features=features,
                    pattern_type='sift',
                    source_video=video_path,
                    timestamp=timestamp,
                    frame_index=frame_index,
                    metadata={'keypoints_count': len(keypoints)}
                )
            
        except Exception as e:
            logger.error(f"Error extracting SIFT features: {e}")
        
        return None
    
    async def _extract_texture_features(self, gray: np.ndarray, video_path: str, 
                                      timestamp: float, frame_index: int) -> Optional[Pattern]:
        """Extract texture features using gradient analysis"""
        try:
            # Calculate gradients
            grad_x = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
            grad_y = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
            
            # Calculate gradient magnitude and direction
            magnitude = np.sqrt(grad_x**2 + grad_y**2)
            direction = np.arctan2(grad_y, grad_x)
            
            # Create texture histogram
            hist_mag, _ = np.histogram(magnitude.flatten(), bins=64, range=(0, 255))
            hist_dir, _ = np.histogram(direction.flatten(), bins=64, range=(-np.pi, np.pi))
            
            # Combine texture features
            texture_features = np.concatenate([hist_mag, hist_dir])
            
            # Normalize features
            features = texture_features / (np.linalg.norm(texture_features) + 1e-8)
            
            # Pad or truncate to fixed dimension
            if len(features) < self.feature_dimension:
                features = np.pad(features, (0, self.feature_dimension - len(features)))
            else:
                features = features[:self.feature_dimension]
            
            pattern_id = self._generate_pattern_id(video_path, timestamp, 'texture')
            
            return Pattern(
                pattern_id=pattern_id,
                features=features,
                pattern_type='texture',
                source_video=video_path,
                timestamp=timestamp,
                frame_index=frame_index,
                metadata={'texture_complexity': np.std(magnitude)}
            )
            
        except Exception as e:
            logger.error(f"Error extracting texture features: {e}")
        
        return None
    
    async def _extract_color_features(self, frame: np.ndarray, video_path: str, 
                                    timestamp: float, frame_index: int) -> Optional[Pattern]:
        """Extract color histogram features"""
        try:
            # Convert to HSV color space
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            # Calculate histograms for each channel
            hist_h = cv2.calcHist([hsv], [0], None, [self.color_bins], [0, 180])
            hist_s = cv2.calcHist([hsv], [1], None, [self.color_bins], [0, 256])
            hist_v = cv2.calcHist([hsv], [2], None, [self.color_bins], [0, 256])
            
            # Combine color histograms
            color_features = np.concatenate([hist_h.flatten(), hist_s.flatten(), hist_v.flatten()])
            
            # Normalize features
            features = color_features / (np.linalg.norm(color_features) + 1e-8)
            
            # Pad or truncate to fixed dimension
            if len(features) < self.feature_dimension:
                features = np.pad(features, (0, self.feature_dimension - len(features)))
            else:
                features = features[:self.feature_dimension]
            
            pattern_id = self._generate_pattern_id(video_path, timestamp, 'color')
            
            return Pattern(
                pattern_id=pattern_id,
                features=features,
                pattern_type='color',
                source_video=video_path,
                timestamp=timestamp,
                frame_index=frame_index,
                metadata={'color_diversity': np.std(color_features)}
            )
            
        except Exception as e:
            logger.error(f"Error extracting color features: {e}")
        
        return None
    
    def _generate_pattern_id(self, video_path: str, timestamp: float, pattern_type: str) -> str:
        """Generate unique pattern ID"""
        video_name = Path(video_path).stem
        content = f"{video_name}_{timestamp:.3f}_{pattern_type}"
        return hashlib.md5(content.encode()).hexdigest()
    
    async def _find_pattern_matches(self, patterns: List[Pattern]) -> List[PatternMatch]:
        """Find matches for patterns in the database"""
        matches = []
        
        if not patterns or len(self.patterns_db) == 0:
            return matches
        
        try:
            if FAISS_AVAILABLE and self.faiss_index is not None and self.faiss_index.ntotal > 0:
                # Use FAISS for efficient similarity search
                matches = await self._faiss_pattern_search(patterns)
            else:
                # Use fallback similarity search
                matches = await self._fallback_pattern_search(patterns)
                
        except Exception as e:
            logger.error(f"Error finding pattern matches: {e}")
        
        return matches
    
    async def _faiss_pattern_search(self, patterns: List[Pattern]) -> List[PatternMatch]:
        """Use FAISS for pattern matching"""
        matches = []
        
        try:
            for pattern in patterns:
                # Normalize features for cosine similarity
                query_vector = pattern.features.reshape(1, -1).astype('float32')
                query_vector = query_vector / (np.linalg.norm(query_vector) + 1e-8)
                
                # Search for similar patterns
                k = min(self.max_matches, self.faiss_index.ntotal)
                if k > 0:
                    similarities, indices = self.faiss_index.search(query_vector, k)
                    
                    # Convert results to matches
                    for similarity, idx in zip(similarities[0], indices[0]):
                        if similarity >= self.similarity_threshold:
                            # Find pattern by index (this is a simplification - in practice, 
                            # you'd maintain an index-to-pattern mapping)
                            pattern_ids = list(self.patterns_db.keys())
                            if 0 <= idx < len(pattern_ids):
                                matched_pattern_id = pattern_ids[idx]
                                matched_pattern = self.patterns_db[matched_pattern_id]
                                
                                match = PatternMatch(
                                    pattern_id=matched_pattern_id,
                                    similarity_score=float(similarity),
                                    pattern_type=matched_pattern.pattern_type,
                                    source_video=matched_pattern.source_video,
                                    timestamp=matched_pattern.timestamp,
                                    engagement_score=matched_pattern.engagement_score,
                                    viral_potential=matched_pattern.viral_potential
                                )
                                matches.append(match)
                                
        except Exception as e:
            logger.error(f"Error in FAISS pattern search: {e}")
        
        return matches
    
    async def _fallback_pattern_search(self, patterns: List[Pattern]) -> List[PatternMatch]:
        """Fallback pattern matching using cosine similarity"""
        matches = []
        
        try:
            for query_pattern in patterns:
                best_matches = []
                
                for stored_pattern_id, stored_pattern in self.patterns_db.items():
                    # Only compare patterns of the same type
                    if stored_pattern.pattern_type != query_pattern.pattern_type:
                        continue
                    
                    # Calculate cosine similarity
                    similarity = self._cosine_similarity(
                        query_pattern.features, 
                        stored_pattern.features
                    )
                    
                    if similarity >= self.similarity_threshold:
                        best_matches.append((stored_pattern_id, stored_pattern, similarity))
                
                # Sort by similarity and take top matches
                best_matches.sort(key=lambda x: x[2], reverse=True)
                best_matches = best_matches[:self.max_matches]
                
                # Convert to PatternMatch objects
                for pattern_id, pattern, similarity in best_matches:
                    match = PatternMatch(
                        pattern_id=pattern_id,
                        similarity_score=similarity,
                        pattern_type=pattern.pattern_type,
                        source_video=pattern.source_video,
                        timestamp=pattern.timestamp,
                        engagement_score=pattern.engagement_score,
                        viral_potential=pattern.viral_potential
                    )
                    matches.append(match)
                    
        except Exception as e:
            logger.error(f"Error in fallback pattern search: {e}")
        
        return matches
    
    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors"""
        try:
            dot_product = np.dot(vec1, vec2)
            norm1 = np.linalg.norm(vec1)
            norm2 = np.linalg.norm(vec2)
            
            if norm1 == 0 or norm2 == 0:
                return 0.0
            
            return dot_product / (norm1 * norm2)
            
        except Exception:
            return 0.0
    
    async def _add_patterns_to_database(self, patterns: List[Pattern], video_path: str) -> int:
        """Add new patterns to the database"""
        patterns_added = 0
        
        try:
            new_features = []
            new_patterns = []
            
            for pattern in patterns:
                # Check if pattern already exists
                if pattern.pattern_id not in self.patterns_db:
                    # Add to patterns database
                    self.patterns_db[pattern.pattern_id] = pattern
                    
                    # Prepare for FAISS index
                    if FAISS_AVAILABLE and self.faiss_index is not None:
                        normalized_features = pattern.features / (np.linalg.norm(pattern.features) + 1e-8)
                        new_features.append(normalized_features.astype('float32'))
                        new_patterns.append(pattern)
                    
                    patterns_added += 1
            
            # Add to FAISS index if available
            if FAISS_AVAILABLE and self.faiss_index is not None and new_features:
                features_matrix = np.vstack(new_features)
                self.faiss_index.add(features_matrix)
            
            # Save database if patterns were added
            if patterns_added > 0:
                await self._save_pattern_database()
                logger.info(f"Added {patterns_added} new patterns to database")
            
        except Exception as e:
            logger.error(f"Error adding patterns to database: {e}")
        
        return patterns_added
    
    def _calculate_viral_potential(self, patterns: List[Pattern], matches: List[PatternMatch]) -> float:
        """Calculate viral potential score based on pattern analysis"""
        if not patterns:
            return 0.0
        
        try:
            # Base score from pattern diversity
            pattern_types = set(p.pattern_type for p in patterns)
            diversity_score = len(pattern_types) / 4.0  # 4 possible types
            
            # Match score - higher if patterns match known viral content
            match_score = 0.0
            if matches:
                # Use average viral potential of matches, weighted by similarity
                total_weight = 0.0
                weighted_viral = 0.0
                
                for match in matches:
                    weight = match.similarity_score
                    weighted_viral += match.viral_potential * weight
                    total_weight += weight
                
                if total_weight > 0:
                    match_score = weighted_viral / total_weight
            
            # Complexity score based on pattern features
            complexity_score = 0.0
            for pattern in patterns:
                feature_std = np.std(pattern.features)
                complexity_score += feature_std
            
            if patterns:
                complexity_score /= len(patterns)
                complexity_score = min(complexity_score, 1.0)  # Cap at 1.0
            
            # Combine scores
            viral_potential = (
                0.4 * diversity_score +
                0.4 * match_score +
                0.2 * complexity_score
            )
            
            return min(viral_potential, 1.0)
            
        except Exception as e:
            logger.error(f"Error calculating viral potential: {e}")
            return 0.0
    
    def _count_pattern_types(self, patterns: List[Pattern]) -> Dict[str, int]:
        """Count patterns by type"""
        counts = {'orb': 0, 'sift': 0, 'texture': 0, 'color': 0}
        
        for pattern in patterns:
            if pattern.pattern_type in counts:
                counts[pattern.pattern_type] += 1
        
        return counts
    
    async def _engine_health_check(self) -> bool:
        """Engine-specific health check"""
        try:
            # Check feature extractors
            if not self.orb:
                return False
            
            # Check database connectivity
            if not self.db_path.exists():
                return False
            
            # Test feature extraction with dummy image
            dummy_image = np.zeros((64, 64), dtype=np.uint8)
            keypoints, descriptors = self.orb.detectAndCompute(dummy_image, None)
            
            # Should return at least empty results
            return True
            
        except Exception as e:
            logger.error(f"Pattern recognition health check failed: {e}")
            return False
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get comprehensive system information"""
        return {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'system_type': self.system_type,
            'patterns_in_database': len(self.patterns_db),
            'faiss_available': FAISS_AVAILABLE,
            'faiss_index_size': self.faiss_index.ntotal if FAISS_AVAILABLE and self.faiss_index else 0,
            'feature_extractors': {
                'orb_available': self.orb is not None,
                'sift_available': self.sift is not None
            },
            'configuration': {
                'feature_dimension': self.feature_dimension,
                'similarity_threshold': self.similarity_threshold,
                'max_matches': self.max_matches,
                'viral_threshold': self.viral_threshold
            },
            'database_stats': {
                'total_patterns': len(self.patterns_db),
                'pattern_types': self._count_pattern_types(list(self.patterns_db.values())),
                'database_size_mb': self.pattern_db_file.stat().st_size / 1024 / 1024 if self.pattern_db_file.exists() else 0
            },
            'status': self.get_status()
        }
    
    async def _cleanup_resources(self):
        """Clean up system resources"""
        try:
            # Save database before cleanup
            await self._save_pattern_database()
            
            # Clear feature extractors
            self.orb = None
            self.sift = None
            
            # Clear FAISS index
            self.faiss_index = None
            
            # Clear patterns database
            self.patterns_db.clear()
            
            logger.info("Pattern Recognition Engine resources cleaned up")
            
        except Exception as e:
            logger.error(f"Error cleaning up resources: {e}")


# Legacy compatibility function
def process_video(video_path: str, metadata: Dict = None) -> Dict[str, Any]:
    """
    Legacy compatibility function for existing orchestrator integration
    """
    try:
        # Create engine instance
        engine = PatternRecognitionEngine()
        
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
            data = processing_result.data
            return {
                'system_id': '10',
                'system_name': 'Pattern Recognition Database',
                'video_path': video_path,
                'total_patterns_extracted': data.get('total_patterns_extracted', 0),
                'pattern_types': data.get('pattern_types', {}),
                'matches_found': data.get('matches_found', []),
                'viral_potential_score': data.get('viral_potential_score', 0.0),
                'processing_time': processing_result.processing_time,
                'patterns_added_to_db': data.get('patterns_added_to_db', 0),
                'confidence_score': processing_result.confidence_score
            }
        else:
            return {
                'system_id': '10',
                'error': processing_result.error,
                'viral_potential_score': 0.0,
                'patterns_found': 0
            }
    
    except Exception as e:
        logger.error(f"Legacy compatibility function failed: {e}")
        return {
            'system_id': '10',
            'error': str(e),
            'viral_potential_score': 0.0,
            'patterns_found': 0
        }