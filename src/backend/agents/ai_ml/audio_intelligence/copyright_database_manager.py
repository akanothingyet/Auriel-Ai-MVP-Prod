"""
Copyright Database Manager - Checkpoint 3.3
Advanced copyright database with risk scoring and royalty-free music cataloging.
"""

import os
import json
import sqlite3
import asyncio
import logging
import requests
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from pathlib import Path
import aiofiles
import concurrent.futures
from urllib.parse import urlparse

@dataclass
class MusicTrack:
    """Music track metadata"""
    track_id: str
    title: str
    artist: str
    album: Optional[str] = None
    genre: str = "unknown"
    duration: float = 0.0
    bpm: Optional[int] = None
    key: Optional[str] = None
    mood: str = "neutral"
    energy_level: str = "medium"  # low, medium, high
    copyright_status: str = "unknown"  # safe, copyright, unclear, pending
    license_type: str = "unknown"  # cc0, cc_by, cc_by_sa, royalty_free, commercial
    source: str = "unknown"
    source_url: Optional[str] = None
    tags: List[str] = None
    popularity_score: float = 0.0
    quality_score: float = 0.0
    created_at: str = None
    updated_at: str = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
        if self.updated_at is None:
            self.updated_at = self.created_at

@dataclass
class CopyrightRiskProfile:
    """Copyright risk assessment profile"""
    track_id: str
    overall_risk_score: float  # 0.0 (safe) to 1.0 (high risk)
    risk_level: str  # low, medium, high, critical
    risk_factors: Dict[str, float]
    confidence_level: float
    last_assessed: str
    assessment_version: str = "1.0"
    
    def __post_init__(self):
        if self.last_assessed is None:
            self.last_assessed = datetime.now().isoformat()

class CopyrightDatabaseManager:
    """
    Advanced copyright database manager with risk scoring and music cataloging.
    """
    
    def __init__(self, db_path: str = "data/copyright_database.db"):
        self.db_path = db_path
        self.logger = self._setup_logging()
        
        # Initialize database
        self._init_database()
        
        # Risk assessment parameters
        self.risk_weights = {
            "license_risk": 0.4,
            "source_reliability": 0.2,
            "usage_history": 0.15,
            "similarity_matches": 0.15,
            "manual_flags": 0.1
        }
        
        # Initialize with curated safe music sources
        asyncio.create_task(self._populate_safe_music_database())
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for copyright database"""
        logger = logging.getLogger("CopyrightDatabase")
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
        """Initialize comprehensive copyright database schema"""
        os.makedirs(os.path.dirname(self.db_path) if os.path.dirname(self.db_path) else "data", exist_ok=True)
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Music tracks table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS music_tracks (
                track_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                artist TEXT NOT NULL,
                album TEXT,
                genre TEXT DEFAULT 'unknown',
                duration REAL DEFAULT 0.0,
                bpm INTEGER,
                key TEXT,
                mood TEXT DEFAULT 'neutral',
                energy_level TEXT DEFAULT 'medium',
                copyright_status TEXT DEFAULT 'unknown',
                license_type TEXT DEFAULT 'unknown',
                source TEXT DEFAULT 'unknown',
                source_url TEXT,
                tags TEXT,  -- JSON array
                popularity_score REAL DEFAULT 0.0,
                quality_score REAL DEFAULT 0.0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        ''')
        
        # Copyright risk profiles table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS risk_profiles (
                track_id TEXT PRIMARY KEY,
                overall_risk_score REAL NOT NULL,
                risk_level TEXT NOT NULL,
                risk_factors TEXT NOT NULL,  -- JSON
                confidence_level REAL NOT NULL,
                last_assessed TEXT NOT NULL,
                assessment_version TEXT DEFAULT '1.0',
                FOREIGN KEY (track_id) REFERENCES music_tracks (track_id)
            )
        ''')
        
        # Safe sources table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS safe_sources (
                source_id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                url TEXT,
                reliability_score REAL DEFAULT 1.0,
                license_types TEXT,  -- JSON array
                last_verified TEXT NOT NULL,
                verification_notes TEXT
            )
        ''')
        
        # Usage history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS usage_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                track_id TEXT NOT NULL,
                usage_type TEXT NOT NULL,  -- check, download, publish
                platform TEXT,
                user_id TEXT,
                risk_outcome TEXT,  -- safe, claimed, struck
                timestamp TEXT NOT NULL,
                FOREIGN KEY (track_id) REFERENCES music_tracks (track_id)
            )
        ''')
        
        # Similarity clusters table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS similarity_clusters (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cluster_id TEXT NOT NULL,
                track_id TEXT NOT NULL,
                similarity_score REAL NOT NULL,
                cluster_type TEXT DEFAULT 'audio',  -- audio, metadata, style
                created_at TEXT NOT NULL,
                FOREIGN KEY (track_id) REFERENCES music_tracks (track_id)
            )
        ''')
        
        # Create indexes for performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_copyright_status ON music_tracks(copyright_status)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_license_type ON music_tracks(license_type)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_genre_mood ON music_tracks(genre, mood)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_risk_level ON risk_profiles(risk_level)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_usage_timestamp ON usage_history(timestamp)')
        
        conn.commit()
        conn.close()
        self.logger.info("Copyright database schema initialized successfully")
    
    async def _populate_safe_music_database(self):
        """Populate database with curated safe music sources"""
        # Register safe music sources
        safe_sources = [
            {
                "source_id": "freemusicarchive",
                "name": "Free Music Archive",
                "url": "https://freemusicarchive.org",
                "reliability_score": 0.95,
                "license_types": ["cc0", "cc_by", "cc_by_sa"],
                "verification_notes": "Curated repository of Creative Commons music"
            },
            {
                "source_id": "ccmixter",
                "name": "ccMixter",
                "url": "https://ccmixter.org",
                "reliability_score": 0.9,
                "license_types": ["cc_by", "cc_by_sa"],
                "verification_notes": "Community remix site with clear licensing"
            },
            {
                "source_id": "incompetech",
                "name": "Incompetech",
                "url": "https://incompetech.com",
                "reliability_score": 0.98,
                "license_types": ["cc_by", "royalty_free"],
                "verification_notes": "Kevin MacLeod's royalty-free music library"
            },
            {
                "source_id": "youtube_audio_library",
                "name": "YouTube Audio Library",
                "url": "https://www.youtube.com/audiolibrary",
                "reliability_score": 0.99,
                "license_types": ["cc0", "royalty_free"],
                "verification_notes": "YouTube's official royalty-free library"
            }
        ]
        
        await self._register_safe_sources(safe_sources)
        
        # Add curated safe tracks
        safe_tracks = [
            MusicTrack(
                track_id="safe_acoustic_001",
                title="Peaceful Morning",
                artist="AudioNautix",
                genre="acoustic",
                mood="peaceful",
                energy_level="low",
                copyright_status="safe",
                license_type="cc_by",
                source="freemusicarchive",
                tags=["peaceful", "morning", "acoustic", "guitar"],
                quality_score=0.85,
                popularity_score=0.7
            ),
            MusicTrack(
                track_id="safe_electronic_001", 
                title="Digital Dreams",
                artist="Incompetech",
                genre="electronic",
                mood="energetic",
                energy_level="high",
                copyright_status="safe",
                license_type="cc_by",
                source="incompetech",
                tags=["electronic", "energetic", "digital", "upbeat"],
                quality_score=0.9,
                popularity_score=0.8
            ),
            MusicTrack(
                track_id="safe_ambient_001",
                title="Calm Waters",
                artist="YouTube Audio Library",
                genre="ambient",
                mood="relaxing", 
                energy_level="low",
                copyright_status="safe",
                license_type="cc0",
                source="youtube_audio_library",
                tags=["ambient", "calm", "water", "meditation"],
                quality_score=0.88,
                popularity_score=0.6
            ),
            MusicTrack(
                track_id="safe_rock_001",
                title="Indie Rock Anthem",
                artist="ccMixter Community",
                genre="rock",
                mood="confident",
                energy_level="high",
                copyright_status="safe",
                license_type="cc_by_sa",
                source="ccmixter",
                tags=["rock", "indie", "anthem", "guitar"],
                quality_score=0.82,
                popularity_score=0.75
            ),
            MusicTrack(
                track_id="safe_jazz_001",
                title="Smooth Jazz Cafe",
                artist="Bensound",
                genre="jazz",
                mood="sophisticated",
                energy_level="medium",
                copyright_status="safe",
                license_type="royalty_free",
                source="bensound",
                tags=["jazz", "smooth", "cafe", "saxophone"],
                quality_score=0.92,
                popularity_score=0.65
            )
        ]
        
        for track in safe_tracks:
            await self.add_music_track(track)
            await self._assess_track_risk(track.track_id)
    
    async def _register_safe_sources(self, sources: List[Dict[str, Any]]):
        """Register safe music sources"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        for source in sources:
            cursor.execute('''
                INSERT OR REPLACE INTO safe_sources
                (source_id, name, url, reliability_score, license_types, last_verified, verification_notes)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                source["source_id"],
                source["name"],
                source["url"],
                source["reliability_score"],
                json.dumps(source["license_types"]),
                datetime.now().isoformat(),
                source["verification_notes"]
            ))
        
        conn.commit()
        conn.close()
        self.logger.info(f"Registered {len(sources)} safe music sources")
    
    async def add_music_track(self, track: MusicTrack):
        """Add music track to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO music_tracks
            (track_id, title, artist, album, genre, duration, bpm, key, mood, energy_level,
             copyright_status, license_type, source, source_url, tags, popularity_score, 
             quality_score, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            track.track_id, track.title, track.artist, track.album, track.genre,
            track.duration, track.bpm, track.key, track.mood, track.energy_level,
            track.copyright_status, track.license_type, track.source, track.source_url,
            json.dumps(track.tags), track.popularity_score, track.quality_score,
            track.created_at, track.updated_at
        ))
        
        conn.commit()
        conn.close()
        self.logger.info(f"Added music track: {track.title} by {track.artist}")
    
    async def _assess_track_risk(self, track_id: str) -> CopyrightRiskProfile:
        """Assess copyright risk for a track"""
        # Get track information
        track = await self.get_music_track(track_id)
        if not track:
            raise ValueError(f"Track not found: {track_id}")
        
        risk_factors = {}
        
        # License risk assessment
        license_risks = {
            "cc0": 0.0,
            "royalty_free": 0.05,
            "cc_by": 0.1,
            "cc_by_sa": 0.15,
            "commercial": 0.8,
            "unknown": 0.9
        }
        risk_factors["license_risk"] = license_risks.get(track.license_type, 0.9)
        
        # Source reliability
        source_risk = await self._get_source_reliability_risk(track.source)
        risk_factors["source_reliability"] = 1.0 - source_risk
        
        # Usage history risk
        usage_risk = await self._calculate_usage_history_risk(track_id)
        risk_factors["usage_history"] = usage_risk
        
        # Similarity matches risk  
        similarity_risk = await self._calculate_similarity_risk(track_id)
        risk_factors["similarity_matches"] = similarity_risk
        
        # Manual flags risk
        manual_risk = await self._get_manual_flags_risk(track_id)
        risk_factors["manual_flags"] = manual_risk
        
        # Calculate overall risk score
        overall_risk = sum(
            risk_factors[factor] * self.risk_weights[factor]
            for factor in risk_factors
        )
        
        # Determine risk level
        if overall_risk >= 0.8:
            risk_level = "critical"
        elif overall_risk >= 0.6:
            risk_level = "high"
        elif overall_risk >= 0.3:
            risk_level = "medium"
        else:
            risk_level = "low"
        
        # Calculate confidence level
        confidence = self._calculate_confidence_level(risk_factors, track)
        
        risk_profile = CopyrightRiskProfile(
            track_id=track_id,
            overall_risk_score=overall_risk,
            risk_level=risk_level,
            risk_factors=risk_factors,
            confidence_level=confidence
        )
        
        # Save risk profile
        await self._save_risk_profile(risk_profile)
        
        return risk_profile
    
    async def get_music_track(self, track_id: str) -> Optional[MusicTrack]:
        """Get music track by ID"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM music_tracks WHERE track_id = ?', (track_id,))
        result = cursor.fetchone()
        
        conn.close()
        
        if not result:
            return None
        
        columns = [desc[0] for desc in cursor.description]
        track_data = dict(zip(columns, result))
        
        # Parse JSON fields
        track_data["tags"] = json.loads(track_data["tags"]) if track_data["tags"] else []
        
        return MusicTrack(**track_data)
    
    async def _get_source_reliability_risk(self, source: str) -> float:
        """Get source reliability score"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT reliability_score FROM safe_sources WHERE source_id = ?', (source,))
        result = cursor.fetchone()
        
        conn.close()
        
        if result:
            return result[0]
        
        # Unknown sources are risky
        return 0.2
    
    async def _calculate_usage_history_risk(self, track_id: str) -> float:
        """Calculate risk based on usage history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get usage history
        cursor.execute('''
            SELECT risk_outcome, COUNT(*) 
            FROM usage_history 
            WHERE track_id = ? 
            GROUP BY risk_outcome
        ''', (track_id,))
        
        results = cursor.fetchall()
        conn.close()
        
        if not results:
            return 0.5  # No history = medium risk
        
        outcomes = dict(results)
        total_uses = sum(outcomes.values())
        
        # Calculate risk based on negative outcomes
        strikes = outcomes.get("struck", 0)
        claims = outcomes.get("claimed", 0)
        safe_uses = outcomes.get("safe", 0)
        
        if strikes > 0:
            return 0.9  # High risk if any strikes
        elif claims > safe_uses:
            return 0.7  # High claims ratio
        elif safe_uses > 0:
            return 0.1  # Proven safe usage
        
        return 0.5
    
    async def _calculate_similarity_risk(self, track_id: str) -> float:
        """Calculate risk based on similarity to copyrighted content"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Check similarity clusters
        cursor.execute('''
            SELECT sc.similarity_score, mt.copyright_status
            FROM similarity_clusters sc
            JOIN music_tracks mt ON sc.track_id = mt.track_id
            WHERE sc.cluster_id IN (
                SELECT cluster_id FROM similarity_clusters WHERE track_id = ?
            ) AND sc.track_id != ?
        ''', (track_id, track_id))
        
        results = cursor.fetchall()
        conn.close()
        
        if not results:
            return 0.0  # No similar tracks found
        
        max_risk = 0.0
        for similarity, copyright_status in results:
            if copyright_status == "copyright" and similarity > 0.8:
                max_risk = max(max_risk, similarity * 0.8)
            elif copyright_status == "unclear" and similarity > 0.9:
                max_risk = max(max_risk, similarity * 0.5)
        
        return max_risk
    
    async def _get_manual_flags_risk(self, track_id: str) -> float:
        """Get manual risk flags (placeholder for future implementation)"""
        # This would integrate with manual review system
        return 0.0
    
    def _calculate_confidence_level(self, risk_factors: Dict[str, float], track: MusicTrack) -> float:
        """Calculate confidence in risk assessment"""
        confidence = 1.0
        
        # Reduce confidence for unknown factors
        if track.license_type == "unknown":
            confidence *= 0.7
        if track.source == "unknown":
            confidence *= 0.6
        if not risk_factors.get("usage_history"):
            confidence *= 0.8
        
        # Increase confidence for well-documented sources
        if track.source in ["youtube_audio_library", "incompetech"]:
            confidence *= 1.1
        
        return min(confidence, 1.0)
    
    async def _save_risk_profile(self, profile: CopyrightRiskProfile):
        """Save risk profile to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT OR REPLACE INTO risk_profiles
            (track_id, overall_risk_score, risk_level, risk_factors, confidence_level, 
             last_assessed, assessment_version)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (
            profile.track_id,
            profile.overall_risk_score,
            profile.risk_level,
            json.dumps(profile.risk_factors),
            profile.confidence_level,
            profile.last_assessed,
            profile.assessment_version
        ))
        
        conn.commit()
        conn.close()
    
    async def get_safe_alternatives(self, genre: str = None, mood: str = None, 
                                  energy_level: str = None, limit: int = 10) -> List[MusicTrack]:
        """Get safe music alternatives based on criteria"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query = '''
            SELECT * FROM music_tracks 
            WHERE copyright_status = 'safe'
        '''
        params = []
        
        if genre:
            query += ' AND genre = ?'
            params.append(genre)
        
        if mood:
            query += ' AND mood = ?'
            params.append(mood)
        
        if energy_level:
            query += ' AND energy_level = ?'
            params.append(energy_level)
        
        query += ' ORDER BY popularity_score DESC, quality_score DESC LIMIT ?'
        params.append(limit)
        
        cursor.execute(query, params)
        results = cursor.fetchall()
        
        conn.close()
        
        tracks = []
        for result in results:
            columns = [desc[0] for desc in cursor.description]
            track_data = dict(zip(columns, result))
            track_data["tags"] = json.loads(track_data["tags"]) if track_data["tags"] else []
            tracks.append(MusicTrack(**track_data))
        
        return tracks
    
    async def search_music_tracks(self, query: str, filters: Dict[str, Any] = None) -> List[MusicTrack]:
        """Search music tracks with filters"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Build search query
        sql_query = '''
            SELECT * FROM music_tracks 
            WHERE (title LIKE ? OR artist LIKE ? OR tags LIKE ?)
        '''
        params = [f'%{query}%', f'%{query}%', f'%{query}%']
        
        # Apply filters
        if filters:
            if filters.get('copyright_status'):
                sql_query += ' AND copyright_status = ?'
                params.append(filters['copyright_status'])
            
            if filters.get('genre'):
                sql_query += ' AND genre = ?'
                params.append(filters['genre'])
            
            if filters.get('mood'):
                sql_query += ' AND mood = ?'  
                params.append(filters['mood'])
            
            if filters.get('min_quality'):
                sql_query += ' AND quality_score >= ?'
                params.append(filters['min_quality'])
        
        sql_query += ' ORDER BY popularity_score DESC, quality_score DESC LIMIT 50'
        
        cursor.execute(sql_query, params)
        results = cursor.fetchall()
        
        conn.close()
        
        tracks = []
        for result in results:
            columns = [desc[0] for desc in cursor.description]
            track_data = dict(zip(columns, result))
            track_data["tags"] = json.loads(track_data["tags"]) if track_data["tags"] else []
            tracks.append(MusicTrack(**track_data))
        
        return tracks
    
    async def record_usage(self, track_id: str, usage_type: str, platform: str = None, 
                          user_id: str = None, risk_outcome: str = "safe"):
        """Record track usage for risk assessment"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO usage_history
            (track_id, usage_type, platform, user_id, risk_outcome, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            track_id, usage_type, platform, user_id, risk_outcome,
            datetime.now().isoformat()
        ))
        
        conn.commit()
        conn.close()
        
        # Update risk assessment if negative outcome
        if risk_outcome in ["claimed", "struck"]:
            await self._assess_track_risk(track_id)
    
    async def get_database_statistics(self) -> Dict[str, Any]:
        """Get comprehensive database statistics"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Track statistics
        cursor.execute('SELECT COUNT(*) FROM music_tracks')
        total_tracks = cursor.fetchone()[0]
        
        cursor.execute('SELECT copyright_status, COUNT(*) FROM music_tracks GROUP BY copyright_status')
        status_distribution = dict(cursor.fetchall())
        
        cursor.execute('SELECT genre, COUNT(*) FROM music_tracks GROUP BY genre ORDER BY COUNT(*) DESC LIMIT 10')
        genre_distribution = dict(cursor.fetchall())
        
        cursor.execute('SELECT AVG(quality_score), AVG(popularity_score) FROM music_tracks')
        quality_stats = cursor.fetchone()
        
        # Risk statistics
        cursor.execute('SELECT risk_level, COUNT(*) FROM risk_profiles GROUP BY risk_level')
        risk_distribution = dict(cursor.fetchall())
        
        cursor.execute('SELECT AVG(overall_risk_score), AVG(confidence_level) FROM risk_profiles')
        risk_stats = cursor.fetchone()
        
        # Usage statistics
        cursor.execute('SELECT COUNT(*) FROM usage_history WHERE timestamp > ?', 
                      ((datetime.now() - timedelta(days=30)).isoformat(),))
        recent_usage = cursor.fetchone()[0]
        
        cursor.execute('SELECT risk_outcome, COUNT(*) FROM usage_history GROUP BY risk_outcome')
        outcome_distribution = dict(cursor.fetchall())
        
        conn.close()
        
        return {
            "total_tracks": total_tracks,
            "copyright_status_distribution": status_distribution,
            "genre_distribution": genre_distribution,
            "quality_stats": {
                "average_quality_score": quality_stats[0] or 0,
                "average_popularity_score": quality_stats[1] or 0
            },
            "risk_distribution": risk_distribution,
            "risk_stats": {
                "average_risk_score": risk_stats[0] or 0,
                "average_confidence": risk_stats[1] or 0
            },
            "usage_stats": {
                "recent_usage_count": recent_usage,
                "outcome_distribution": outcome_distribution
            },
            "last_updated": datetime.now().isoformat()
        }