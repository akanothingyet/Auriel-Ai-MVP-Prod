import librosa
import numpy as np
import logging
import hashlib
import sqlite3
import requests
from typing import List, Dict, Any, Optional
import yaml
import os
import time
try:
    from src.backend.agents.ai_ml.base_engine import BaseEngine
except ImportError:
    # Fallback for different import contexts
    try:
        from backend.agents.ai_ml.base_engine import BaseEngine
    except ImportError:
        # Create a minimal BaseEngine if not available
        class BaseEngine:
            def __init__(self):
                pass

class MusicCopyrightDetectionEngine(BaseEngine):
    def __init__(self):
        super().__init__()
        self.system_id = "16"
        self.system_name = "Music Copyright Detection"
        self.version = "1.0.0"
        self.requires_gpu = False
        
        # Load configuration
        config_path = os.path.join(os.path.dirname(__file__), 'config.yaml')
        if os.path.exists(config_path):
            with open(config_path, 'r') as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = self._get_default_config()
        
        # Initialize logger first
        self.logger = logging.getLogger(__name__)
        
        # Copyright detection parameters
        self.sample_rate = self.config['processing']['sample_rate']
        self.chunk_duration = self.config['processing']['chunk_duration']
        self.hop_length = self.config['processing']['hop_length']
        
        # Initialize fingerprint database
        self.db_path = os.path.join(os.path.dirname(__file__), 'database', 'copyright.db')
        self.init_database()
        
        # Copyright matching thresholds
        self.match_threshold = self.config['matching']['threshold']
        self.min_match_duration = self.config['matching']['min_duration']
        
        # Processing metrics
        self.start_time = None
        
        self.logger.info(f"Initialized {self.system_name} v{self.version}")
    
    def process_video(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """
        Process video to detect copyrighted music content.
        
        Args:
            video_path: Path to the video file
            metadata: Optional metadata about the video
            
        Returns:
            Dictionary containing copyright detection results
        """
        self.start_time = time.time()
        
        try:
            return self._primary_process(video_path, metadata)
        except Exception as e:
            self.logger.error(f"Primary processing failed: {e}")
            return self._fallback_process(video_path, metadata)
    
    def _primary_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Primary copyright detection using audio fingerprinting."""
        # Extract audio from video
        audio, sr = librosa.load(video_path, sr=self.sample_rate)
        duration = len(audio) / sr
        
        # Generate audio fingerprints for the entire track
        fingerprints = self._generate_fingerprints(audio, sr)
        
        # Check against copyright database
        copyright_matches = self._check_copyright_database(fingerprints)
        
        # Analyze match quality and coverage
        match_analysis = self._analyze_matches(copyright_matches, duration)
        
        # Check against external copyright APIs
        external_matches = self._check_external_apis(audio, sr)
        
        # Generate copyright risk assessment
        risk_assessment = self._assess_copyright_risk(
            copyright_matches, external_matches, match_analysis
        )
        
        # Provide recommendations
        recommendations = self._generate_recommendations(risk_assessment, match_analysis)
        
        result = {
            'system_id': self.system_id,
            'system_name': self.system_name,
            'video_path': video_path,
            'duration': duration,
            'copyright_matches': copyright_matches,
            'external_matches': external_matches,
            'match_analysis': match_analysis,
            'risk_assessment': risk_assessment,
            'recommendations': recommendations,
            'processing_time': self._get_processing_time(),
            'status': 'success'
        }
        
        return result
    
    def _fallback_process(self, video_path: str, metadata: Dict = None) -> Dict[str, Any]:
        """Fallback copyright detection with basic analysis."""
        try:
            audio, sr = librosa.load(video_path, sr=self.sample_rate)
            duration = len(audio) / sr
            
            # Basic audio hash for simple matching
            audio_hash = self._generate_audio_hash(audio)
            
            # Simple database lookup
            basic_matches = self._basic_database_check(audio_hash)
            
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'video_path': video_path,
                'duration': duration,
                'copyright_matches': basic_matches,
                'risk_level': 'unknown',
                'analysis_type': 'fallback',
                'processing_time': self._get_processing_time(),
                'status': 'fallback'
            }
        except Exception as e:
            self.logger.error(f"Fallback processing failed: {e}")
            return {
                'system_id': self.system_id,
                'system_name': self.system_name,
                'error': str(e),
                'risk_level': 'unknown',
                'analysis_type': 'failed',
                'status': 'error'
            }
    
    def _generate_fingerprints(self, audio: np.ndarray, sr: int) -> List[Dict[str, Any]]:
        """Generate audio fingerprints for copyright matching."""
        fingerprints = []
        chunk_samples = int(self.chunk_duration * sr)
        
        for i in range(0, len(audio) - chunk_samples, chunk_samples // 2):  # 50% overlap
            chunk = audio[i:i + chunk_samples]
            timestamp = i / sr
            
            # Generate fingerprint for this chunk
            fingerprint = self._create_fingerprint(chunk, sr)
            fingerprint['timestamp'] = timestamp
            fingerprint['duration'] = self.chunk_duration
            
            fingerprints.append(fingerprint)
        
        return fingerprints
    
    def _create_fingerprint(self, audio_chunk: np.ndarray, sr: int) -> Dict[str, Any]:
        """Create a robust audio fingerprint for copyright detection."""
        # Chroma features for harmonic content
        chroma = librosa.feature.chroma_cqt(y=audio_chunk, sr=sr, hop_length=self.hop_length)
        chroma_mean = np.mean(chroma, axis=1)
        
        # Spectral centroid for timbral characteristics
        spectral_centroid = np.mean(librosa.feature.spectral_centroid(y=audio_chunk, sr=sr))
        
        # Tempo and beat information
        tempo, beats = librosa.beat.beat_track(y=audio_chunk, sr=sr)
        
        # MFCC for timbral texture
        mfcc = librosa.feature.mfcc(y=audio_chunk, sr=sr, n_mfcc=13)
        mfcc_mean = np.mean(mfcc, axis=1)
        
        # Create hash from features
        feature_vector = np.concatenate([chroma_mean, [spectral_centroid, tempo], mfcc_mean])
        feature_hash = hashlib.sha256(feature_vector.tobytes()).hexdigest()[:16]
        
        return {
            'hash': feature_hash,
            'chroma': chroma_mean.tolist(),
            'spectral_centroid': float(spectral_centroid),
            'tempo': float(tempo),
            'mfcc': mfcc_mean.tolist(),
            'energy': float(np.mean(audio_chunk ** 2))
        }
    
    def _check_copyright_database(self, fingerprints: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Check fingerprints against copyright database."""
        matches = []
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for fp in fingerprints:
            # Look for exact hash matches
            cursor.execute("""
                SELECT track_id, title, artist, label, confidence 
                FROM copyright_fingerprints 
                WHERE fingerprint_hash = ?
            """, (fp['hash'],))
            
            exact_matches = cursor.fetchall()
            
            for match in exact_matches:
                matches.append({
                    'timestamp': fp['timestamp'],
                    'duration': fp['duration'],
                    'track_id': match[0],
                    'title': match[1],
                    'artist': match[2],
                    'label': match[3],
                    'match_type': 'exact',
                    'confidence': match[4],
                    'match_strength': 1.0
                })
            
            # Look for similar fingerprints if no exact match
            if not exact_matches:
                similar_matches = self._find_similar_fingerprints(fp, cursor)
                matches.extend(similar_matches)
        
        conn.close()
        return matches
    
    def _find_similar_fingerprints(self, fingerprint: Dict[str, Any], cursor) -> List[Dict[str, Any]]:
        """Find similar fingerprints using feature comparison."""
        cursor.execute("""
            SELECT track_id, title, artist, label, chroma_features, tempo, confidence
            FROM copyright_fingerprints 
            WHERE ABS(tempo - ?) < 10
        """, (fingerprint['tempo'],))
        
        candidates = cursor.fetchall()
        matches = []
        
        for candidate in candidates:
            try:
                # Parse stored chroma features
                import json
                stored_chroma = json.loads(candidate[4]) if candidate[4] else []
                
                if stored_chroma:
                    chroma_similarity = self._calculate_chroma_similarity(
                        fingerprint['chroma'], stored_chroma
                    )
                    
                    if chroma_similarity > self.match_threshold:
                        matches.append({
                            'timestamp': fingerprint['timestamp'],
                            'duration': fingerprint['duration'],
                            'track_id': candidate[0],
                            'title': candidate[1],
                            'artist': candidate[2],
                            'label': candidate[3],
                            'match_type': 'similar',
                            'confidence': candidate[6],
                            'match_strength': float(chroma_similarity)
                        })
            except Exception as e:
                self.logger.warning(f"Error processing candidate fingerprint: {e}")
                continue
        
        return matches
    
    def _check_external_apis(self, audio: np.ndarray, sr: int) -> List[Dict[str, Any]]:
        """Check against external copyright detection APIs."""
        external_matches = []
        
        # Simulate external API calls (implement actual APIs as needed)
        apis = self.config.get('external_apis', {})
        
        for api_name, api_config in apis.items():
            if api_config.get('enabled', False):
                try:
                    matches = self._query_external_api(audio, sr, api_name, api_config)
                    external_matches.extend(matches)
                except Exception as e:
                    self.logger.error(f"External API {api_name} failed: {e}")
        
        return external_matches
    
    def _query_external_api(self, audio: np.ndarray, sr: int, api_name: str, 
                           api_config: Dict) -> List[Dict[str, Any]]:
        """Query a specific external copyright API."""
        # Placeholder for external API integration
        # Implement actual API calls (e.g., ACRCloud, Gracenote, etc.)
        
        matches = []
        
        # Example implementation structure
        if api_name == "acrcloud":
            # ACRCloud API implementation
            matches = self._query_acrcloud(audio, sr, api_config)
        elif api_name == "gracenote":
            # Gracenote API implementation
            matches = self._query_gracenote(audio, sr, api_config)
        
        return matches
    
    def _query_acrcloud(self, audio: np.ndarray, sr: int, config: Dict) -> List[Dict[str, Any]]:
        """Query ACRCloud API (placeholder implementation)."""
        # Placeholder - implement actual ACRCloud integration
        self.logger.info("ACRCloud API integration not implemented")
        return []
    
    def _query_gracenote(self, audio: np.ndarray, sr: int, config: Dict) -> List[Dict[str, Any]]:
        """Query Gracenote API (placeholder implementation)."""
        # Placeholder - implement actual Gracenote integration
        self.logger.info("Gracenote API integration not implemented")
        return []
    
    def _analyze_matches(self, matches: List[Dict[str, Any]], total_duration: float) -> Dict[str, Any]:
        """Analyze the quality and coverage of copyright matches."""
        if not matches:
            return {
                'total_matches': 0,
                'coverage_percentage': 0.0,
                'max_confidence': 0.0,
                'unique_tracks': 0,
                'match_quality': 'none'
            }
        
        # Calculate coverage
        matched_duration = sum(match['duration'] for match in matches)
        coverage_percentage = min(matched_duration / total_duration * 100, 100.0)
        
        # Find maximum confidence
        max_confidence = max(match['confidence'] for match in matches)
        
        # Count unique tracks
        unique_tracks = len(set(match['track_id'] for match in matches))
        
        # Assess match quality
        if max_confidence > 0.9 and coverage_percentage > 80:
            match_quality = 'high'
        elif max_confidence > 0.7 and coverage_percentage > 50:
            match_quality = 'medium'
        elif max_confidence > 0.5:
            match_quality = 'low'
        else:
            match_quality = 'poor'
        
        return {
            'total_matches': len(matches),
            'coverage_percentage': coverage_percentage,
            'max_confidence': max_confidence,
            'unique_tracks': unique_tracks,
            'match_quality': match_quality,
            'matched_duration': matched_duration
        }
    
    def _assess_copyright_risk(self, copyright_matches: List[Dict], 
                              external_matches: List[Dict], 
                              match_analysis: Dict) -> Dict[str, Any]:
        """Assess overall copyright risk level."""
        risk_factors = []
        risk_score = 0.0
        
        # High confidence matches are high risk
        high_conf_matches = [m for m in copyright_matches if m['confidence'] > 0.8]
        if high_conf_matches:
            risk_factors.append("High confidence copyright matches found")
            risk_score += len(high_conf_matches) * 0.3
        
        # High coverage is high risk
        if match_analysis['coverage_percentage'] > 70:
            risk_factors.append("High coverage of copyrighted content")
            risk_score += 0.4
        
        # External API matches
        if external_matches:
            risk_factors.append("External API detected copyrighted content")
            risk_score += len(external_matches) * 0.2
        
        # Major label content
        major_labels = ['Universal', 'Sony', 'Warner', 'EMI']
        major_label_matches = [m for m in copyright_matches 
                              if any(label in m.get('label', '') for label in major_labels)]
        if major_label_matches:
            risk_factors.append("Content from major record labels detected")
            risk_score += 0.3
        
        # Determine risk level
        if risk_score > 0.8:
            risk_level = 'high'
        elif risk_score > 0.5:
            risk_level = 'medium'
        elif risk_score > 0.2:
            risk_level = 'low'
        else:
            risk_level = 'minimal'
        
        return {
            'risk_level': risk_level,
            'risk_score': min(risk_score, 1.0),
            'risk_factors': risk_factors,
            'recommendation': self._get_risk_recommendation(risk_level)
        }
    
    def _generate_recommendations(self, risk_assessment: Dict, 
                                 match_analysis: Dict) -> List[Dict[str, Any]]:
        """Generate actionable recommendations based on copyright analysis."""
        recommendations = []
        
        risk_level = risk_assessment['risk_level']
        
        if risk_level == 'high':
            recommendations.extend([
                {
                    'type': 'action_required',
                    'priority': 'high',
                    'message': 'Remove or replace copyrighted content before publishing',
                    'details': 'High confidence matches with significant coverage detected'
                },
                {
                    'type': 'legal_review',
                    'priority': 'high',
                    'message': 'Consider legal review before publication',
                    'details': 'Content may result in copyright claims or takedowns'
                }
            ])
        
        elif risk_level == 'medium':
            recommendations.extend([
                {
                    'type': 'caution',
                    'priority': 'medium',
                    'message': 'Review detected matches and consider alternatives',
                    'details': 'Some copyrighted content detected with moderate confidence'
                },
                {
                    'type': 'attribution',
                    'priority': 'medium',
                    'message': 'Consider proper attribution if using licensed content',
                    'details': 'Ensure you have appropriate licenses for detected content'
                }
            ])
        
        elif risk_level == 'low':
            recommendations.append({
                'type': 'monitor',
                'priority': 'low',
                'message': 'Monitor for potential copyright claims',
                'details': 'Low confidence matches detected, monitor after publication'
            })
        
        else:
            recommendations.append({
                'type': 'clear',
                'priority': 'info',
                'message': 'No significant copyright issues detected',
                'details': 'Content appears to be original or properly licensed'
            })
        
        return recommendations
    
    def init_database(self):
        """Initialize the copyright fingerprint database."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS copyright_fingerprints (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                track_id TEXT NOT NULL,
                title TEXT NOT NULL,
                artist TEXT NOT NULL,
                album TEXT,
                label TEXT,
                release_date TEXT,
                fingerprint_hash TEXT NOT NULL,
                chroma_features TEXT,
                tempo REAL,
                confidence REAL DEFAULT 1.0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_fingerprint_hash 
            ON copyright_fingerprints(fingerprint_hash)
        ''')
        
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_tempo 
            ON copyright_fingerprints(tempo)
        ''')
        
        # Add some sample data for testing
        cursor.execute("""
            INSERT OR IGNORE INTO copyright_fingerprints 
            (track_id, title, artist, label, fingerprint_hash, tempo, confidence)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, ('test001', 'Test Song', 'Test Artist', 'Test Label', 'testhash123', 120.0, 0.95))
        
        conn.commit()
        conn.close()
        
        self.logger.info("Copyright database initialized")
    
    def health_check(self) -> Dict[str, Any]:
        """Health check for copyright detection system."""
        db_status = 'connected'
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM copyright_fingerprints")
            db_count = cursor.fetchone()[0]
            conn.close()
        except Exception as e:
            db_status = f'error: {str(e)}'
            db_count = 0
        
        return {
            'status': 'ready',
            'system_id': self.system_id,
            'system_name': self.system_name,
            'version': self.version,
            'database_status': db_status,
            'database_entries': db_count,
            'dependencies': self._check_dependencies(),
            'config_loaded': hasattr(self, 'config')
        }
    
    def _check_dependencies(self) -> Dict[str, bool]:
        """Check if all required dependencies are available."""
        dependencies = {}
        
        try:
            import librosa
            dependencies['librosa'] = True
        except ImportError:
            dependencies['librosa'] = False
        
        try:
            import sqlite3
            dependencies['sqlite3'] = True
        except ImportError:
            dependencies['sqlite3'] = False
        
        try:
            import requests
            dependencies['requests'] = True
        except ImportError:
            dependencies['requests'] = False
        
        return dependencies
    
    # Helper methods
    def _calculate_chroma_similarity(self, chroma1: List[float], chroma2: List[float]) -> float:
        """Calculate similarity between chroma feature vectors."""
        c1 = np.array(chroma1)
        c2 = np.array(chroma2)
        return float(np.corrcoef(c1, c2)[0, 1]) if len(c1) == len(c2) else 0.0
    
    def _generate_audio_hash(self, audio: np.ndarray) -> str:
        """Generate simple hash for audio data."""
        return hashlib.md5(audio.tobytes()).hexdigest()
    
    def _basic_database_check(self, audio_hash: str) -> List[Dict[str, Any]]:
        """Basic database check using audio hash."""
        # Simplified fallback check
        return []
    
    def _get_risk_recommendation(self, risk_level: str) -> str:
        """Get recommendation text for risk level."""
        recommendations = {
            'high': 'Do not publish without removing copyrighted content',
            'medium': 'Review matches and ensure proper licensing',
            'low': 'Proceed with caution, monitor for claims',
            'minimal': 'Safe to publish, no significant issues detected'
        }
        return recommendations.get(risk_level, 'Unknown risk level')
    
    def _get_processing_time(self) -> float:
        """Get processing time in seconds."""
        if self.start_time:
            return time.time() - self.start_time
        return 0.0
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Return default configuration if config file doesn't exist."""
        return {
            'system': {
                'id': '16',
                'name': 'Music Copyright Detection',
                'version': '1.0.0',
                'requires_gpu': False
            },
            'processing': {
                'sample_rate': 22050,
                'chunk_duration': 10.0,
                'hop_length': 512,
                'batch_size': 1,
                'timeout': 600,
                'max_retries': 3
            },
            'matching': {
                'threshold': 0.75,
                'min_duration': 5.0,
                'max_results': 50
            },
            'external_apis': {
                'acrcloud': {'enabled': False},
                'gracenote': {'enabled': False}
            }
        }