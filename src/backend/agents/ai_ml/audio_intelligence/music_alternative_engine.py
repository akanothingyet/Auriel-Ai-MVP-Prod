"""
Music Alternative Suggestion Engine - Checkpoint 3.3
Advanced similarity matching for safe music alternatives to copyrighted content.
"""

import os
import json
import math
import numpy as np
import sqlite3
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from collections import defaultdict
import heapq

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    from sklearn.cluster import KMeans
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("Warning: Scikit-learn not available. Using fallback similarity algorithms.")

@dataclass
class MusicSimilarityScore:
    """Music similarity score breakdown"""
    overall_similarity: float  # 0.0 to 1.0
    genre_similarity: float
    mood_similarity: float
    energy_similarity: float
    style_similarity: float
    metadata_similarity: float
    audio_similarity: float = 0.0  # When audio fingerprints are available
    confidence: float = 1.0

@dataclass
class AlternativeRecommendation:
    """Alternative music recommendation"""
    track_id: str
    title: str
    artist: str
    similarity_score: MusicSimilarityScore
    copyright_status: str
    license_type: str
    source: str
    quality_score: float
    popularity_score: float
    recommendation_reason: str
    tags: List[str]
    download_url: Optional[str] = None
    preview_url: Optional[str] = None

class MusicAlternativeEngine:
    """
    Advanced music alternative suggestion engine using multi-dimensional similarity matching.
    """
    
    def __init__(self, db_path: str = "data/copyright_database.db"):
        self.db_path = db_path
        self.logger = self._setup_logging()
        
        # Similarity weights for different factors
        self.similarity_weights = {
            "genre": 0.25,
            "mood": 0.20,
            "energy": 0.15,
            "style": 0.15,
            "metadata": 0.15,
            "audio": 0.10  # When available
        }
        
        # Genre similarity mapping
        self.genre_similarities = self._build_genre_similarity_map()
        
        # Mood similarity mapping
        self.mood_similarities = self._build_mood_similarity_map()
        
        # Energy level mapping
        self.energy_levels = {"low": 1, "medium": 2, "high": 3}
        
        # Initialize TF-IDF vectorizer for text similarity
        if SKLEARN_AVAILABLE:
            self.tfidf_vectorizer = TfidfVectorizer(stop_words='english', max_features=1000)
        else:
            self.tfidf_vectorizer = None
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging for alternative engine"""
        logger = logging.getLogger("MusicAlternativeEngine")
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _build_genre_similarity_map(self) -> Dict[str, Dict[str, float]]:
        """Build genre similarity mapping"""
        return {
            "rock": {"pop": 0.7, "indie": 0.8, "alternative": 0.9, "metal": 0.6, "punk": 0.7},
            "pop": {"rock": 0.7, "electronic": 0.6, "indie": 0.5, "dance": 0.8, "r&b": 0.6},
            "electronic": {"dance": 0.9, "techno": 0.8, "ambient": 0.6, "pop": 0.6, "trance": 0.8},
            "jazz": {"blues": 0.8, "soul": 0.7, "funk": 0.6, "classical": 0.5, "r&b": 0.6},
            "classical": {"orchestral": 0.9, "instrumental": 0.7, "ambient": 0.5, "jazz": 0.5},
            "hip-hop": {"r&b": 0.7, "rap": 0.9, "trap": 0.8, "pop": 0.5, "electronic": 0.4},
            "country": {"folk": 0.8, "bluegrass": 0.7, "rock": 0.5, "americana": 0.9},
            "folk": {"country": 0.8, "acoustic": 0.9, "indie": 0.6, "americana": 0.7},
            "ambient": {"electronic": 0.6, "classical": 0.5, "instrumental": 0.8, "new_age": 0.9},
            "reggae": {"ska": 0.8, "dub": 0.7, "world": 0.6, "pop": 0.4}
        }
    
    def _build_mood_similarity_map(self) -> Dict[str, Dict[str, float]]:
        """Build mood similarity mapping"""
        return {
            "happy": {"uplifting": 0.9, "energetic": 0.8, "peaceful": 0.4, "confident": 0.7, "playful": 0.8},
            "sad": {"melancholic": 0.9, "emotional": 0.8, "peaceful": 0.6, "dramatic": 0.7, "nostalgic": 0.8},
            "energetic": {"uplifting": 0.8, "confident": 0.7, "exciting": 0.9, "happy": 0.8, "powerful": 0.8},
            "peaceful": {"relaxing": 0.9, "calm": 0.9, "meditative": 0.8, "soothing": 0.9, "serene": 0.8},
            "romantic": {"emotional": 0.7, "intimate": 0.8, "tender": 0.8, "passionate": 0.7, "dreamy": 0.6},
            "mysterious": {"dark": 0.8, "atmospheric": 0.7, "suspenseful": 0.8, "ethereal": 0.6},
            "confident": {"powerful": 0.8, "bold": 0.9, "energetic": 0.7, "triumphant": 0.8},
            "nostalgic": {"melancholic": 0.7, "wistful": 0.8, "reflective": 0.7, "bittersweet": 0.8}
        }
    
    async def find_alternatives(self, query_track: Dict[str, Any], 
                              num_alternatives: int = 10,
                              require_safe: bool = True,
                              min_similarity: float = 0.3) -> List[AlternativeRecommendation]:
        """
        Find alternative music tracks similar to the query track
        """
        try:
            # Get candidate tracks from database
            candidates = await self._get_candidate_tracks(query_track, require_safe)
            
            if not candidates:
                self.logger.warning("No candidate tracks found for alternatives")
                return []
            
            # Calculate similarities for all candidates
            similarities = []
            for candidate in candidates:
                similarity_score = await self._calculate_similarity(query_track, candidate)
                
                if similarity_score.overall_similarity >= min_similarity:
                    recommendation = AlternativeRecommendation(
                        track_id=candidate["track_id"],
                        title=candidate["title"],
                        artist=candidate["artist"],
                        similarity_score=similarity_score,
                        copyright_status=candidate["copyright_status"],
                        license_type=candidate["license_type"],
                        source=candidate["source"],
                        quality_score=candidate["quality_score"],
                        popularity_score=candidate["popularity_score"],
                        recommendation_reason=self._generate_recommendation_reason(similarity_score),
                        tags=json.loads(candidate["tags"]) if candidate["tags"] else []
                    )
                    similarities.append(recommendation)
            
            # Sort by similarity score and quality
            similarities.sort(key=lambda x: (
                x.similarity_score.overall_similarity * 0.7 + 
                x.quality_score * 0.2 + 
                x.popularity_score * 0.1
            ), reverse=True)
            
            # Return top alternatives
            return similarities[:num_alternatives]
            
        except Exception as e:
            self.logger.error(f"Error finding alternatives: {str(e)}")
            return []
    
    async def _get_candidate_tracks(self, query_track: Dict[str, Any], 
                                  require_safe: bool) -> List[Dict[str, Any]]:
        """Get candidate tracks for similarity comparison"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Build query based on requirements
        query_sql = 'SELECT * FROM music_tracks WHERE 1=1'
        params = []
        
        if require_safe:
            query_sql += ' AND copyright_status = "safe"'
        
        # Prefer tracks from the same genre or similar genres
        if query_track.get("genre"):
            similar_genres = list(self.genre_similarities.get(query_track["genre"], {}).keys())
            similar_genres.append(query_track["genre"])
            placeholders = ','.join(['?'] * len(similar_genres))
            query_sql += f' AND genre IN ({placeholders})'
            params.extend(similar_genres)
        
        # Exclude the query track itself if it has an ID
        if query_track.get("track_id"):
            query_sql += ' AND track_id != ?'
            params.append(query_track["track_id"])
        
        # Order by quality and popularity
        query_sql += ' ORDER BY quality_score DESC, popularity_score DESC LIMIT 200'
        
        cursor.execute(query_sql, params)
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        
        return results
    
    async def _calculate_similarity(self, query_track: Dict[str, Any], 
                                  candidate_track: Dict[str, Any]) -> MusicSimilarityScore:
        """Calculate comprehensive similarity score between tracks"""
        
        # Genre similarity
        genre_sim = self._calculate_genre_similarity(
            query_track.get("genre", ""), 
            candidate_track.get("genre", "")
        )
        
        # Mood similarity
        mood_sim = self._calculate_mood_similarity(
            query_track.get("mood", ""),
            candidate_track.get("mood", "")
        )
        
        # Energy similarity
        energy_sim = self._calculate_energy_similarity(
            query_track.get("energy_level", ""),
            candidate_track.get("energy_level", "")
        )
        
        # Style similarity (using tags)
        style_sim = await self._calculate_style_similarity(
            query_track.get("tags", []),
            json.loads(candidate_track.get("tags", "[]"))
        )
        
        # Metadata similarity (title, artist)
        metadata_sim = await self._calculate_metadata_similarity(
            query_track, candidate_track
        )
        
        # Calculate overall similarity
        overall_similarity = (
            genre_sim * self.similarity_weights["genre"] +
            mood_sim * self.similarity_weights["mood"] +
            energy_sim * self.similarity_weights["energy"] +
            style_sim * self.similarity_weights["style"] +
            metadata_sim * self.similarity_weights["metadata"]
        )
        
        # Adjust weights if audio similarity is not available
        total_weight = sum([
            self.similarity_weights["genre"],
            self.similarity_weights["mood"], 
            self.similarity_weights["energy"],
            self.similarity_weights["style"],
            self.similarity_weights["metadata"]
        ])
        
        overall_similarity = overall_similarity / total_weight
        
        return MusicSimilarityScore(
            overall_similarity=min(overall_similarity, 1.0),
            genre_similarity=genre_sim,
            mood_similarity=mood_sim,
            energy_similarity=energy_sim,
            style_similarity=style_sim,
            metadata_similarity=metadata_sim,
            audio_similarity=0.0,  # Not implemented yet
            confidence=self._calculate_confidence(genre_sim, mood_sim, energy_sim)
        )
    
    def _calculate_genre_similarity(self, genre1: str, genre2: str) -> float:
        """Calculate similarity between genres"""
        if not genre1 or not genre2:
            return 0.0
        
        genre1, genre2 = genre1.lower(), genre2.lower()
        
        if genre1 == genre2:
            return 1.0
        
        # Check similarity mapping
        return self.genre_similarities.get(genre1, {}).get(genre2, 0.0)
    
    def _calculate_mood_similarity(self, mood1: str, mood2: str) -> float:
        """Calculate similarity between moods"""
        if not mood1 or not mood2:
            return 0.0
        
        mood1, mood2 = mood1.lower(), mood2.lower()
        
        if mood1 == mood2:
            return 1.0
        
        # Check similarity mapping
        return self.mood_similarities.get(mood1, {}).get(mood2, 0.0)
    
    def _calculate_energy_similarity(self, energy1: str, energy2: str) -> float:
        """Calculate similarity between energy levels"""
        if not energy1 or not energy2:
            return 0.0
        
        energy1, energy2 = energy1.lower(), energy2.lower()
        
        if energy1 == energy2:
            return 1.0
        
        # Convert to numeric values
        val1 = self.energy_levels.get(energy1, 0)
        val2 = self.energy_levels.get(energy2, 0)
        
        if val1 == 0 or val2 == 0:
            return 0.0
        
        # Calculate similarity based on distance
        distance = abs(val1 - val2)
        max_distance = max(self.energy_levels.values()) - min(self.energy_levels.values())
        
        return 1.0 - (distance / max_distance)
    
    async def _calculate_style_similarity(self, tags1: List[str], tags2: List[str]) -> float:
        """Calculate similarity based on tags/styles"""
        if not tags1 or not tags2:
            return 0.0
        
        # Convert to lowercase sets
        set1 = set([tag.lower() for tag in tags1])
        set2 = set([tag.lower() for tag in tags2])
        
        if not set1 or not set2:
            return 0.0
        
        # Jaccard similarity
        intersection = len(set1.intersection(set2))
        union = len(set1.union(set2))
        
        return intersection / union if union > 0 else 0.0
    
    async def _calculate_metadata_similarity(self, track1: Dict[str, Any], 
                                           track2: Dict[str, Any]) -> float:
        """Calculate similarity based on metadata (title, artist)"""
        if not SKLEARN_AVAILABLE:
            # Fallback to simple string similarity
            return self._simple_text_similarity(
                f"{track1.get('title', '')} {track1.get('artist', '')}",
                f"{track2.get('title', '')} {track2.get('artist', '')}"
            )
        
        # Combine title and artist for text similarity
        text1 = f"{track1.get('title', '')} {track1.get('artist', '')}"
        text2 = f"{track2.get('title', '')} {track2.get('artist', '')}"
        
        if not text1.strip() or not text2.strip():
            return 0.0
        
        try:
            # Use TF-IDF for text similarity
            tfidf_matrix = self.tfidf_vectorizer.fit_transform([text1, text2])
            similarity = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:2])[0][0]
            return similarity
        except:
            # Fallback to simple similarity
            return self._simple_text_similarity(text1, text2)
    
    def _simple_text_similarity(self, text1: str, text2: str) -> float:
        """Simple text similarity fallback"""
        if not text1 or not text2:
            return 0.0
        
        # Convert to word sets
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())
        
        if not words1 or not words2:
            return 0.0
        
        # Jaccard similarity
        intersection = len(words1.intersection(words2))
        union = len(words1.union(words2))
        
        return intersection / union if union > 0 else 0.0
    
    def _calculate_confidence(self, genre_sim: float, mood_sim: float, energy_sim: float) -> float:
        """Calculate confidence in similarity assessment"""
        # Higher confidence when multiple factors align
        non_zero_factors = sum([1 for sim in [genre_sim, mood_sim, energy_sim] if sim > 0])
        
        base_confidence = 0.5 + (non_zero_factors * 0.15)
        
        # Boost confidence for high similarities
        avg_similarity = (genre_sim + mood_sim + energy_sim) / 3
        confidence_boost = avg_similarity * 0.3
        
        return min(base_confidence + confidence_boost, 1.0)
    
    def _generate_recommendation_reason(self, similarity_score: MusicSimilarityScore) -> str:
        """Generate human-readable recommendation reason"""
        reasons = []
        
        if similarity_score.genre_similarity > 0.8:
            reasons.append("same genre")
        elif similarity_score.genre_similarity > 0.5:
            reasons.append("similar genre")
        
        if similarity_score.mood_similarity > 0.8:
            reasons.append("matching mood")
        elif similarity_score.mood_similarity > 0.5:
            reasons.append("similar mood")
        
        if similarity_score.energy_similarity > 0.8:
            reasons.append("same energy level")
        
        if similarity_score.style_similarity > 0.6:
            reasons.append("similar style tags")
        
        if similarity_score.metadata_similarity > 0.5:
            reasons.append("similar artist/title")
        
        if not reasons:
            return "general musical compatibility"
        
        return "Recommended for " + ", ".join(reasons)
    
    async def find_alternatives_by_fingerprint(self, audio_fingerprint: str,
                                             num_alternatives: int = 10) -> List[AlternativeRecommendation]:
        """Find alternatives based on audio fingerprint similarity"""
        # This would integrate with the fingerprinting engine
        # For now, return empty list as placeholder
        return []
    
    async def get_trending_alternatives(self, genre: str = None, 
                                      mood: str = None,
                                      limit: int = 20) -> List[AlternativeRecommendation]:
        """Get trending safe music alternatives"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        query_sql = '''
            SELECT * FROM music_tracks 
            WHERE copyright_status = 'safe'
        '''
        params = []
        
        if genre:
            query_sql += ' AND genre = ?'
            params.append(genre)
        
        if mood:
            query_sql += ' AND mood = ?'
            params.append(mood)
        
        # Order by popularity and recent usage
        query_sql += '''
            ORDER BY popularity_score DESC, quality_score DESC
            LIMIT ?
        '''
        params.append(limit)
        
        cursor.execute(query_sql, params)
        columns = [desc[0] for desc in cursor.description]
        results = [dict(zip(columns, row)) for row in cursor.fetchall()]
        
        conn.close()
        
        alternatives = []
        for track in results:
            # Create placeholder similarity score for trending tracks
            similarity_score = MusicSimilarityScore(
                overall_similarity=0.8,  # High for trending
                genre_similarity=1.0 if genre and track["genre"] == genre else 0.5,
                mood_similarity=1.0 if mood and track["mood"] == mood else 0.5,
                energy_similarity=0.7,
                style_similarity=0.6,
                metadata_similarity=0.5,
                confidence=0.8
            )
            
            recommendation = AlternativeRecommendation(
                track_id=track["track_id"],
                title=track["title"],
                artist=track["artist"],
                similarity_score=similarity_score,
                copyright_status=track["copyright_status"],
                license_type=track["license_type"],
                source=track["source"],
                quality_score=track["quality_score"],
                popularity_score=track["popularity_score"],
                recommendation_reason="Popular safe alternative",
                tags=json.loads(track["tags"]) if track["tags"] else []
            )
            alternatives.append(recommendation)
        
        return alternatives
    
    async def cluster_similar_tracks(self, track_ids: List[str]) -> Dict[str, List[str]]:
        """Cluster tracks by similarity for better recommendations"""
        if not SKLEARN_AVAILABLE or len(track_ids) < 2:
            return {"cluster_0": track_ids}
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get track data
        placeholders = ','.join(['?'] * len(track_ids))
        cursor.execute(f'''
            SELECT track_id, genre, mood, energy_level, tags
            FROM music_tracks
            WHERE track_id IN ({placeholders})
        ''', track_ids)
        
        tracks = cursor.fetchall()
        conn.close()
        
        if len(tracks) < 2:
            return {"cluster_0": track_ids}
        
        try:
            # Create feature vectors for clustering
            features = []
            track_id_list = []
            
            for track in tracks:
                track_id, genre, mood, energy, tags_json = track
                
                # Create feature vector
                feature_dict = {
                    "genre": genre or "",
                    "mood": mood or "", 
                    "energy": energy or "",
                    "tags": " ".join(json.loads(tags_json) if tags_json else [])
                }
                
                feature_text = " ".join(feature_dict.values())
                features.append(feature_text)
                track_id_list.append(track_id)
            
            # TF-IDF vectorization
            tfidf_matrix = self.tfidf_vectorizer.fit_transform(features)
            
            # K-means clustering
            n_clusters = min(3, len(tracks))  # Max 3 clusters
            kmeans = KMeans(n_clusters=n_clusters, random_state=42)
            cluster_labels = kmeans.fit_predict(tfidf_matrix.toarray())
            
            # Group by clusters
            clusters = defaultdict(list)
            for track_id, label in zip(track_id_list, cluster_labels):
                clusters[f"cluster_{label}"].append(track_id)
            
            return dict(clusters)
            
        except Exception as e:
            self.logger.error(f"Clustering failed: {str(e)}")
            return {"cluster_0": track_ids}
    
    async def get_recommendation_analytics(self) -> Dict[str, Any]:
        """Get analytics on recommendation performance"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Get recommendation statistics
        cursor.execute('''
            SELECT genre, COUNT(*) as count, AVG(quality_score) as avg_quality
            FROM music_tracks
            WHERE copyright_status = 'safe'
            GROUP BY genre
            ORDER BY count DESC
        ''')
        genre_stats = [{"genre": row[0], "count": row[1], "avg_quality": row[2]} 
                      for row in cursor.fetchall()]
        
        cursor.execute('''
            SELECT mood, COUNT(*) as count, AVG(popularity_score) as avg_popularity
            FROM music_tracks
            WHERE copyright_status = 'safe'
            GROUP BY mood
            ORDER BY count DESC
        ''')
        mood_stats = [{"mood": row[0], "count": row[1], "avg_popularity": row[2]}
                     for row in cursor.fetchall()]
        
        cursor.execute('''
            SELECT COUNT(*) as total_safe,
                   AVG(quality_score) as avg_quality,
                   AVG(popularity_score) as avg_popularity
            FROM music_tracks
            WHERE copyright_status = 'safe'
        ''')
        overall_stats = cursor.fetchone()
        
        conn.close()
        
        return {
            "total_safe_tracks": overall_stats[0],
            "average_quality": overall_stats[1] or 0,
            "average_popularity": overall_stats[2] or 0,
            "genre_distribution": genre_stats,
            "mood_distribution": mood_stats,
            "recommendation_engine_status": "operational",
            "last_updated": datetime.now().isoformat()
        }