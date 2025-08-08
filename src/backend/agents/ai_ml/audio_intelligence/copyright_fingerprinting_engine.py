"""
Audio Copyright & Fingerprinting Engine - Checkpoint 3.3
Advanced copyright detection system using audio fingerprinting to prevent DMCA strikes.
"""

import os
import sys
import json
import hashlib
import sqlite3
import asyncio
import logging
import tempfile
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import subprocess
import numpy as np
from concurrent.futures import ThreadPoolExecutor

try:
    import librosa
    import soundfile as sf
    AUDIO_PROCESSING_AVAILABLE = True
except ImportError:
    AUDIO_PROCESSING_AVAILABLE = False
    print("Warning: Audio processing libraries not available. Install librosa and soundfile.")

@dataclass
class AudioFingerprint:
    """Audio fingerprint data structure"""
    track_id: str
    fingerprint: str
    duration: float
    sample_rate: int
    title: Optional[str] = None
    artist: Optional[str] = None
    source: str = "unknown"
    copyright_status: str = "unknown"  # "safe", "copyright", "unclear"
    confidence_score: float = 0.0
    created_at: str = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

@dataclass
class CopyrightMatch:
    """Copyright match result"""
    track_id: str
    title: str
    artist: str
    similarity_score: float
    copyright_status: str
    risk_level: str  # "low", "medium", "high", "critical"
    recommendations: List[str]
    alternatives: List[Dict[str, Any]]
    fair_use_applicable: bool
    legal_notes: str

class AudioFingerprintEngine:
    """
    Core audio fingerprinting engine using Chromaprint-compatible algorithms
    with custom implementations for copyright detection.
    """
    
    def __init__(self, db_path: str = "data/copyright_database.db"):
        self.db_path = db_path
        self.logger = self._setup_logging()
        self.executor = ThreadPoolExecutor(max_workers=4)
        
        # Initialize database
        self._init_database()
        
        # Load royalty-free music database
        self._load_safe_music_database()
        
        # Fingerprinting parameters
        self.sample_rate = 11025
        self.hop_length = 512
        self.n_fft = 2048
        self.n_mels = 128
        
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for copyright system"""
        logger = logging.getLogger("AudioFingerprinting")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _init_database(self):
        """Initialize SQLite database for fingerprint storage"""
        os.makedirs(os.path.dirname(self.db_path) if os.path.dirname(self.db_path) else "data", exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Fingerprints table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS fingerprints (
                track_id TEXT PRIMARY KEY,
                fingerprint TEXT NOT NULL,
                duration REAL NOT NULL,
                sample_rate INTEGER NOT NULL,
                title TEXT,
                artist TEXT,
                source TEXT DEFAULT 'unknown',
                copyright_status TEXT DEFAULT 'unknown',
                confidence_score REAL DEFAULT 0.0,
                created_at TEXT NOT NULL
            )
        ''')
        
        # Copyright matches table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS copyright_matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_fingerprint TEXT NOT NULL,
                matched_track_id TEXT NOT NULL,
                similarity_score REAL NOT NULL,
                risk_level TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (matched_track_id) REFERENCES fingerprints (track_id)
            )
        ''')
        
        # Safe alternatives table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS safe_alternatives (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_track_id TEXT,
                alternative_track_id TEXT NOT NULL,
                similarity_score REAL NOT NULL,
                genre TEXT,
                mood TEXT,
                energy_level TEXT,
                FOREIGN KEY (alternative_track_id) REFERENCES fingerprints (track_id)
            )
        ''')
        
        conn.commit()
        conn.close()
        self.logger.info("Copyright database initialized successfully")
    
    def _load_safe_music_database(self):
        """Load initial royalty-free music database"""
        safe_tracks = [
            {
                "track_id": "safe_001",
                "title": "Acoustic Inspiration",
                "artist": "Royalty Free Music",
                "source": "freemusicarchive",
                "copyright_status": "safe",
                "genre": "acoustic",
                "mood": "uplifting",
                "energy_level": "medium"
            },
            {
                "track_id": "safe_002", 
                "title": "Electronic Beat",
                "artist": "Creative Commons",
                "source": "ccmixter",
                "copyright_status": "safe",
                "genre": "electronic",
                "mood": "energetic", 
                "energy_level": "high"
            },
            {
                "track_id": "safe_003",
                "title": "Calm Ambient",
                "artist": "Public Domain",
                "source": "freesound",
                "copyright_status": "safe",
                "genre": "ambient",
                "mood": "relaxing",
                "energy_level": "low"
            }
        ]
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for track in safe_tracks:
            # Generate mock fingerprint for demo (in real implementation, would process actual audio)
            mock_fingerprint = self._generate_mock_fingerprint(track["track_id"])
            
            cursor.execute('''
                INSERT OR REPLACE INTO fingerprints 
                (track_id, fingerprint, duration, sample_rate, title, artist, source, copyright_status, confidence_score, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                track["track_id"],
                mock_fingerprint,
                180.0,  # 3 minutes default
                self.sample_rate,
                track["title"],
                track["artist"],
                track["source"],
                track["copyright_status"],
                0.95,
                datetime.now().isoformat()
            ))
        
        conn.commit()
        conn.close()
        self.logger.info(f"Loaded {len(safe_tracks)} safe music tracks into database")
    
    def _generate_mock_fingerprint(self, track_id: str) -> str:
        """Generate mock fingerprint for demo purposes"""
        # In real implementation, this would use actual audio fingerprinting
        hash_input = f"{track_id}_{datetime.now().isoformat()}"
        return hashlib.md5(hash_input.encode()).hexdigest()
    
    async def generate_fingerprint(self, audio_file_path: str) -> Optional[AudioFingerprint]:
        """
        Generate audio fingerprint from file
        """
        try:
            if not os.path.exists(audio_file_path):
                self.logger.error(f"Audio file not found: {audio_file_path}")
                return None
            
            # Use chromaprint if available, fallback to custom implementation
            fingerprint_data = await self._chromaprint_fingerprint(audio_file_path)
            
            if not fingerprint_data:
                # Fallback to custom spectral fingerprinting
                fingerprint_data = await self._custom_fingerprint(audio_file_path)
            
            if fingerprint_data:
                track_id = hashlib.sha256(audio_file_path.encode()).hexdigest()[:16]
                
                return AudioFingerprint(
                    track_id=track_id,
                    fingerprint=fingerprint_data["fingerprint"],
                    duration=fingerprint_data["duration"],
                    sample_rate=fingerprint_data["sample_rate"],
                    source="user_upload"
                )
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error generating fingerprint: {str(e)}")
            return None
    
    async def _chromaprint_fingerprint(self, audio_file_path: str) -> Optional[Dict[str, Any]]:
        """Generate fingerprint using Chromaprint (if available)"""
        try:
            # Try to use fpcalc (chromaprint command-line tool)
            result = subprocess.run([
                'fpcalc', '-json', audio_file_path
            ], capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                data = json.loads(result.stdout)
                return {
                    "fingerprint": data.get("fingerprint", ""),
                    "duration": data.get("duration", 0),
                    "sample_rate": 11025  # Chromaprint default
                }
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired, FileNotFoundError, json.JSONDecodeError):
            # Chromaprint not available, will use fallback
            pass
        
        return None
    
    async def _custom_fingerprint(self, audio_file_path: str) -> Optional[Dict[str, Any]]:
        """Custom spectral fingerprinting implementation"""
        if not AUDIO_PROCESSING_AVAILABLE:
            # Mock fingerprint for demo when librosa not available
            return {
                "fingerprint": self._generate_mock_fingerprint(audio_file_path),
                "duration": 180.0,
                "sample_rate": self.sample_rate
            }
        
        try:
            # Load audio file
            y, sr = librosa.load(audio_file_path, sr=self.sample_rate)
            duration = len(y) / sr
            
            # Generate spectral fingerprint
            # Use chroma features for harmonic content
            chroma = librosa.feature.chroma_stft(
                y=y, sr=sr, hop_length=self.hop_length, n_fft=self.n_fft
            )
            
            # Use mel-frequency cepstral coefficients
            mfcc = librosa.feature.mfcc(
                y=y, sr=sr, n_mfcc=13, hop_length=self.hop_length, n_fft=self.n_fft
            )
            
            # Combine features and create hash
            combined_features = np.vstack([chroma, mfcc])
            feature_hash = hashlib.sha256(combined_features.tobytes()).hexdigest()
            
            return {
                "fingerprint": feature_hash,
                "duration": duration,
                "sample_rate": sr
            }
            
        except Exception as e:
            self.logger.error(f"Custom fingerprinting failed: {str(e)}")
            return None
    
    async def check_copyright(self, audio_fingerprint: AudioFingerprint, 
                           similarity_threshold: float = 0.8) -> CopyrightMatch:
        """
        Check audio fingerprint against copyright database
        """
        try:
            # Query database for similar fingerprints
            matches = await self._find_similar_fingerprints(
                audio_fingerprint.fingerprint, similarity_threshold
            )
            
            if not matches:
                # No matches found - likely safe
                return CopyrightMatch(
                    track_id="",
                    title="No Match Found",
                    artist="Unknown",
                    similarity_score=0.0,
                    copyright_status="safe",
                    risk_level="low",
                    recommendations=[
                        "No copyright matches detected",
                        "Audio appears to be original or royalty-free",
                        "Safe to use for content creation"
                    ],
                    alternatives=[],
                    fair_use_applicable=False,
                    legal_notes="No copyright concerns identified"
                )
            
            # Process best match
            best_match = matches[0]
            
            # Determine risk level
            risk_level = self._calculate_risk_level(
                best_match["similarity_score"], 
                best_match["copyright_status"]
            )
            
            # Get alternative suggestions
            alternatives = await self._get_alternative_suggestions(best_match["track_id"])
            
            # Generate recommendations
            recommendations = self._generate_recommendations(risk_level, best_match)
            
            # Assess fair use applicability
            fair_use_applicable = self._assess_fair_use(best_match, audio_fingerprint.duration)
            
            return CopyrightMatch(
                track_id=best_match["track_id"],
                title=best_match["title"] or "Unknown",
                artist=best_match["artist"] or "Unknown",
                similarity_score=best_match["similarity_score"],
                copyright_status=best_match["copyright_status"],
                risk_level=risk_level,
                recommendations=recommendations,
                alternatives=alternatives,
                fair_use_applicable=fair_use_applicable,
                legal_notes=self._generate_legal_notes(risk_level, fair_use_applicable)
            )
            
        except Exception as e:
            self.logger.error(f"Copyright check failed: {str(e)}")
            
            # Return safe default on error
            return CopyrightMatch(
                track_id="",
                title="Error in Analysis",
                artist="Unknown",
                similarity_score=0.0,
                copyright_status="unclear",
                risk_level="medium",
                recommendations=[
                    "Copyright analysis encountered an error",
                    "Manual review recommended",
                    "Consider using verified royalty-free alternatives"
                ],
                alternatives=await self._get_safe_alternatives(),
                fair_use_applicable=False,
                legal_notes="Technical error - manual copyright review advised"
            )
    
    async def _find_similar_fingerprints(self, query_fingerprint: str, 
                                       threshold: float) -> List[Dict[str, Any]]:
        """Find similar fingerprints in database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT track_id, fingerprint, title, artist, copyright_status, confidence_score
            FROM fingerprints
        ''')
        
        results = cursor.fetchall()
        conn.close()
        
        matches = []
        for result in results:
            similarity = self._calculate_similarity(query_fingerprint, result[1])
            
            if similarity >= threshold:
                matches.append({
                    "track_id": result[0],
                    "fingerprint": result[1],
                    "title": result[2],
                    "artist": result[3],
                    "copyright_status": result[4],
                    "confidence_score": result[5],
                    "similarity_score": similarity
                })
        
        # Sort by similarity score descending
        matches.sort(key=lambda x: x["similarity_score"], reverse=True)
        
        return matches
    
    def _calculate_similarity(self, fp1: str, fp2: str) -> float:
        """Calculate similarity between two fingerprints"""
        if fp1 == fp2:
            return 1.0
        
        # Simple Hamming distance for demonstration
        # In real implementation, would use proper audio fingerprint matching
        if len(fp1) != len(fp2):
            return 0.0
        
        matches = sum(c1 == c2 for c1, c2 in zip(fp1, fp2))
        return matches / len(fp1)
    
    def _calculate_risk_level(self, similarity_score: float, copyright_status: str) -> str:
        """Calculate copyright risk level"""
        if copyright_status == "safe":
            return "low"
        elif copyright_status == "copyright":
            if similarity_score >= 0.95:
                return "critical"
            elif similarity_score >= 0.85:
                return "high" 
            elif similarity_score >= 0.75:
                return "medium"
            else:
                return "low"
        else:  # unclear
            if similarity_score >= 0.9:
                return "high"
            elif similarity_score >= 0.8:
                return "medium"
            else:
                return "low"
    
    async def _get_alternative_suggestions(self, matched_track_id: str) -> List[Dict[str, Any]]:
        """Get safe alternative tracks"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get safe alternatives
        cursor.execute('''
            SELECT f.track_id, f.title, f.artist, f.copyright_status, sa.similarity_score
            FROM safe_alternatives sa
            JOIN fingerprints f ON sa.alternative_track_id = f.track_id
            WHERE sa.original_track_id = ? OR f.copyright_status = 'safe'
            ORDER BY sa.similarity_score DESC
            LIMIT 5
        ''', (matched_track_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        alternatives = []
        for result in results:
            alternatives.append({
                "track_id": result[0],
                "title": result[1],
                "artist": result[2],
                "copyright_status": result[3],
                "similarity_score": result[4] if result[4] else 0.8
            })
        
        # If no specific alternatives, add some safe defaults
        if len(alternatives) < 3:
            safe_defaults = await self._get_safe_alternatives(3 - len(alternatives))
            alternatives.extend(safe_defaults)
        
        return alternatives
    
    async def _get_safe_alternatives(self, limit: int = 5) -> List[Dict[str, Any]]:
        """Get general safe music alternatives"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT track_id, title, artist, copyright_status, confidence_score
            FROM fingerprints
            WHERE copyright_status = 'safe'
            ORDER BY confidence_score DESC
            LIMIT ?
        ''', (limit,))
        
        results = cursor.fetchall()
        conn.close()
        
        alternatives = []
        for result in results:
            alternatives.append({
                "track_id": result[0],
                "title": result[1],
                "artist": result[2],
                "copyright_status": result[3],
                "similarity_score": 0.7  # Default similarity for safe alternatives
            })
        
        return alternatives
    
    def _generate_recommendations(self, risk_level: str, match: Dict[str, Any]) -> List[str]:
        """Generate copyright recommendations"""
        recommendations = []
        
        if risk_level == "critical":
            recommendations.extend([
                "🚨 CRITICAL: High copyright risk detected",
                "Do not use this audio to avoid DMCA strikes",
                "Replace with royalty-free alternative immediately",
                "Consider legal consultation if already published"
            ])
        elif risk_level == "high":
            recommendations.extend([
                "⚠️ HIGH RISK: Potential copyright violation",
                "Strong recommendation to use alternative audio",
                "If published, monitor for copyright claims",
                "Consider fair use defense if applicable"
            ])
        elif risk_level == "medium":
            recommendations.extend([
                "⚡ MEDIUM RISK: Some copyright concerns",
                "Review fair use applicability",
                "Consider shortening audio duration",
                "Monitor for potential claims"
            ])
        else:  # low risk
            recommendations.extend([
                "✅ LOW RISK: Minimal copyright concerns",
                "Audio appears safe to use",
                "Continue with normal publishing"
            ])
        
        # Add specific recommendations based on match
        if match["copyright_status"] == "safe":
            recommendations.append("✅ Source confirmed as royalty-free")
        
        return recommendations
    
    def _assess_fair_use(self, match: Dict[str, Any], duration: float) -> bool:
        """Assess if fair use might apply"""
        # Simplified fair use assessment
        if duration < 30:  # Short clips may qualify
            return True
        elif match["copyright_status"] == "safe":
            return True
        elif match["similarity_score"] < 0.7:  # Low similarity
            return True
        
        return False
    
    def _generate_legal_notes(self, risk_level: str, fair_use_applicable: bool) -> str:
        """Generate legal compliance notes"""
        if risk_level == "critical":
            return "High risk of copyright violation. Legal action possible. Replace immediately."
        elif risk_level == "high":
            return "Significant copyright risk. Consider legal consultation before use."
        elif fair_use_applicable:
            return "Potential fair use case. Review usage context and duration."
        else:
            return "Standard copyright compliance guidelines apply."
    
    async def add_fingerprint_to_database(self, fingerprint: AudioFingerprint):
        """Add fingerprint to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO fingerprints 
            (track_id, fingerprint, duration, sample_rate, title, artist, source, copyright_status, confidence_score, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            fingerprint.track_id,
            fingerprint.fingerprint,
            fingerprint.duration,
            fingerprint.sample_rate,
            fingerprint.title,
            fingerprint.artist,
            fingerprint.source,
            fingerprint.copyright_status,
            fingerprint.confidence_score,
            fingerprint.created_at
        ))
        
        conn.commit()
        conn.close()
        self.logger.info(f"Added fingerprint to database: {fingerprint.track_id}")
    
    async def get_copyright_analytics(self) -> Dict[str, Any]:
        """Get copyright system analytics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get database statistics
        cursor.execute('SELECT COUNT(*) FROM fingerprints')
        total_fingerprints = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM fingerprints WHERE copyright_status = "safe"')
        safe_tracks = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM copyright_matches WHERE timestamp > ?', 
                      ((datetime.now() - timedelta(days=30)).isoformat(),))
        recent_checks = cursor.fetchone()[0]
        
        cursor.execute('''
            SELECT risk_level, COUNT(*) 
            FROM copyright_matches 
            WHERE timestamp > ?
            GROUP BY risk_level
        ''', ((datetime.now() - timedelta(days=30)).isoformat(),))
        
        risk_distribution = dict(cursor.fetchall())
        
        conn.close()
        
        return {
            "database_stats": {
                "total_fingerprints": total_fingerprints,
                "safe_tracks": safe_tracks,
                "copyright_tracks": total_fingerprints - safe_tracks
            },
            "recent_activity": {
                "checks_last_30_days": recent_checks,
                "risk_distribution": risk_distribution
            },
            "system_status": "operational",
            "last_updated": datetime.now().isoformat()
        }
    
    def __del__(self):
        """Cleanup resources"""
        if hasattr(self, 'executor'):
            self.executor.shutdown(wait=False)