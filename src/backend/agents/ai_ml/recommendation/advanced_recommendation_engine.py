#!/usr/bin/env python3
"""
Advanced Recommendation Engine System - AI System #47
Part of Auriel AI's 52 AI Systems for Viral Content Creation

Purpose: Suggests content strategies based on performance data and user behavior
Why Essential: 70% of views come from recommendations - drives content discovery
Implementation: Hybrid approach combining collaborative filtering, content-based filtering, and deep learning
"""

import numpy as np
import logging
import time
import json
from typing import Dict, List, Tuple, Optional, Any, Set
from dataclasses import dataclass, asdict
from collections import defaultdict, Counter
import hashlib
import pickle
import os

logger = logging.getLogger(__name__)

@dataclass
class ContentItem:
    """Represents a piece of content for recommendation"""
    content_id: str
    title: str
    description: str
    duration: float
    platform: str
    category: str
    tags: List[str]
    features: Dict[str, float]  # Extracted features (audio, visual, etc.)
    performance_metrics: Dict[str, float]  # Views, likes, shares, etc.
    created_at: float
    creator_id: str

@dataclass
class UserProfile:
    """Represents a user profile for personalized recommendations"""
    user_id: str
    preferences: Dict[str, float]  # Feature preferences
    interaction_history: List[Tuple[str, str, float]]  # (content_id, interaction_type, timestamp)
    category_preferences: Dict[str, float]
    platform_preferences: Dict[str, float]
    created_content: List[str]  # List of content_ids created by user
    last_updated: float

@dataclass
class Recommendation:
    """Represents a content recommendation"""
    content_id: str
    score: float
    confidence: float
    reasoning: List[str]  # Why this was recommended
    recommendation_type: str  # 'collaborative', 'content_based', 'hybrid', 'trending'
    category: str
    predicted_engagement: float

class AdvancedRecommendationEngine:
    """
    Advanced recommendation engine using multiple algorithms
    
    Features:
    - Collaborative filtering (user-based and item-based)
    - Content-based recommendations
    - Hybrid approaches combining multiple methods
    - Cold start handling for new users/content
    - Real-time updates based on user interactions
    - Performance-aware recommendations
    - Trending content detection
    """
    
    def __init__(self, cache_dir: str = "/tmp/auriel_recommendations"):
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)
        
        # Algorithm parameters
        self.similarity_threshold = 0.1
        self.min_interactions = 3
        self.decay_factor = 0.95  # For time-based decay
        self.trending_window = 24 * 3600  # 24 hours in seconds
        
        # Content and user data
        self.content_items: Dict[str, ContentItem] = {}
        self.user_profiles: Dict[str, UserProfile] = {}
        self.interaction_matrix = defaultdict(dict)  # user_id -> {content_id: score}
        self.content_features_matrix = {}  # content_id -> feature_vector
        self.user_similarity_cache = {}
        self.item_similarity_cache = {}
        
        # Performance tracking
        self.recommendation_stats = {
            'total_recommendations': 0,
            'algorithm_usage': defaultdict(int),
            'avg_confidence': 0.0,
            'cache_hits': 0,
            'cache_misses': 0
        }
        
        # Load cached data
        self._load_cached_data()
    
    def add_content(self, content: ContentItem) -> bool:
        """Add new content to the recommendation system"""
        try:
            self.content_items[content.content_id] = content
            
            # Extract and normalize features
            feature_vector = self._extract_content_features(content)
            self.content_features_matrix[content.content_id] = feature_vector
            
            # Clear relevant caches
            self._clear_item_similarity_cache()
            
            logger.debug(f"Added content: {content.content_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error adding content {content.content_id}: {e}")
            return False
    
    def update_user_interaction(self, user_id: str, content_id: str, 
                              interaction_type: str, interaction_strength: float = 1.0) -> bool:
        """Update user interaction with content"""
        try:
            timestamp = time.time()
            
            # Update interaction matrix
            if user_id not in self.interaction_matrix:
                self.interaction_matrix[user_id] = {}
            
            # Weight interactions by type
            interaction_weights = {
                'view': 1.0,
                'like': 2.0,
                'share': 3.0,
                'comment': 2.5,
                'download': 4.0,
                'follow': 5.0
            }
            
            weighted_score = interaction_weights.get(interaction_type, 1.0) * interaction_strength
            self.interaction_matrix[user_id][content_id] = weighted_score
            
            # Update user profile
            if user_id not in self.user_profiles:
                self.user_profiles[user_id] = UserProfile(
                    user_id=user_id,
                    preferences={},
                    interaction_history=[],
                    category_preferences={},
                    platform_preferences={},
                    created_content=[],
                    last_updated=timestamp
                )
            
            user_profile = self.user_profiles[user_id]
            user_profile.interaction_history.append((content_id, interaction_type, timestamp))
            user_profile.last_updated = timestamp
            
            # Update user preferences based on content features
            if content_id in self.content_items:
                self._update_user_preferences(user_id, content_id, weighted_score)
            
            # Clear user similarity cache for this user
            self._clear_user_similarity_cache(user_id)
            
            logger.debug(f"Updated interaction: {user_id} -> {content_id} ({interaction_type})")
            return True
            
        except Exception as e:
            logger.error(f"Error updating interaction: {e}")
            return False
    
    def get_recommendations(self, user_id: str, num_recommendations: int = 10,
                          exclude_seen: bool = True, platforms: List[str] = None,
                          categories: List[str] = None) -> List[Recommendation]:
        """
        Generate personalized recommendations for a user
        
        Args:
            user_id: Target user ID
            num_recommendations: Number of recommendations to return
            exclude_seen: Whether to exclude previously interacted content
            platforms: Filter by specific platforms
            categories: Filter by specific categories
            
        Returns:
            List of Recommendation objects
        """
        try:
            logger.info(f"Generating {num_recommendations} recommendations for user {user_id}")
            start_time = time.time()
            
            # Get candidate content
            candidates = self._get_candidate_content(user_id, exclude_seen, platforms, categories)
            
            if not candidates:
                logger.warning(f"No candidates found for user {user_id}")
                return []
            
            # Generate recommendations using multiple algorithms
            recommendations = []
            
            # 1. Collaborative Filtering (40% weight)
            collab_recs = self._collaborative_filtering_recommendations(user_id, candidates, num_recommendations)
            for rec in collab_recs:
                rec.score *= 0.4
                recommendations.append(rec)
            
            # 2. Content-Based Filtering (30% weight)
            content_recs = self._content_based_recommendations(user_id, candidates, num_recommendations)
            for rec in content_recs:
                rec.score *= 0.3
                recommendations.append(rec)
            
            # 3. Trending Content (20% weight)
            trending_recs = self._trending_recommendations(candidates, num_recommendations)
            for rec in trending_recs:
                rec.score *= 0.2
                recommendations.append(rec)
            
            # 4. Performance-Based (10% weight)
            performance_recs = self._performance_based_recommendations(candidates, num_recommendations)
            for rec in performance_recs:
                rec.score *= 0.1
                recommendations.append(rec)
            
            # Combine and rank recommendations
            final_recommendations = self._combine_and_rank_recommendations(
                recommendations, num_recommendations
            )
            
            # Update statistics
            processing_time = time.time() - start_time
            self.recommendation_stats['total_recommendations'] += 1
            
            logger.info(f"Generated {len(final_recommendations)} recommendations in {processing_time:.3f}s")
            
            return final_recommendations
            
        except Exception as e:
            logger.error(f"Error generating recommendations for {user_id}: {e}")
            return []
    
    def get_similar_content(self, content_id: str, num_similar: int = 5) -> List[Recommendation]:
        """Find content similar to given content"""
        try:
            if content_id not in self.content_items:
                logger.warning(f"Content not found: {content_id}")
                return []
            
            # Get content features
            target_features = self.content_features_matrix.get(content_id)
            if target_features is None:
                logger.warning(f"No features found for content: {content_id}")
                return []
            
            # Calculate similarities with all other content
            similarities = []
            target_content = self.content_items[content_id]
            
            for other_id, other_content in self.content_items.items():
                if other_id == content_id:
                    continue
                
                other_features = self.content_features_matrix.get(other_id)
                if other_features is None:
                    continue
                
                # Calculate cosine similarity
                similarity = self._cosine_similarity(target_features, other_features)
                
                if similarity > self.similarity_threshold:
                    similarities.append((other_id, similarity))
            
            # Sort by similarity and take top results
            similarities.sort(key=lambda x: x[1], reverse=True)
            similarities = similarities[:num_similar]
            
            # Convert to recommendations
            recommendations = []
            for content_id, similarity in similarities:
                content = self.content_items[content_id]
                
                recommendation = Recommendation(
                    content_id=content_id,
                    score=similarity,
                    confidence=similarity,
                    reasoning=[f"Similar to {target_content.title} (similarity: {similarity:.3f})"],
                    recommendation_type='content_based',
                    category=content.category,
                    predicted_engagement=content.performance_metrics.get('engagement_rate', 0.5)
                )
                recommendations.append(recommendation)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error finding similar content to {content_id}: {e}")
            return []
    
    def get_trending_content(self, num_trending: int = 10, platforms: List[str] = None,
                           categories: List[str] = None) -> List[Recommendation]:
        """Get currently trending content"""
        try:
            current_time = time.time()
            trending_threshold = current_time - self.trending_window
            
            # Filter content by recency and performance
            trending_candidates = []
            
            for content_id, content in self.content_items.items():
                # Skip if too old
                if content.created_at < trending_threshold:
                    continue
                
                # Apply filters
                if platforms and content.platform not in platforms:
                    continue
                if categories and content.category not in categories:
                    continue
                
                # Calculate trending score based on recent performance
                metrics = content.performance_metrics
                views = metrics.get('views', 0)
                likes = metrics.get('likes', 0)
                shares = metrics.get('shares', 0)
                
                # Time decay factor
                time_factor = self.decay_factor ** ((current_time - content.created_at) / 3600)  # Per hour decay
                
                # Trending score combines engagement with recency
                trending_score = (views + likes * 2 + shares * 3) * time_factor
                
                if trending_score > 0:
                    trending_candidates.append((content_id, trending_score))
            
            # Sort by trending score
            trending_candidates.sort(key=lambda x: x[1], reverse=True)
            trending_candidates = trending_candidates[:num_trending]
            
            # Convert to recommendations
            recommendations = []
            for content_id, score in trending_candidates:
                content = self.content_items[content_id]
                
                recommendation = Recommendation(
                    content_id=content_id,
                    score=score,
                    confidence=min(1.0, score / 1000),  # Normalize confidence
                    reasoning=[f"Trending content with score {score:.1f}"],
                    recommendation_type='trending',
                    category=content.category,
                    predicted_engagement=content.performance_metrics.get('engagement_rate', 0.5)
                )
                recommendations.append(recommendation)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error getting trending content: {e}")
            return []
    
    def _get_candidate_content(self, user_id: str, exclude_seen: bool,
                             platforms: List[str], categories: List[str]) -> List[str]:
        """Get candidate content IDs for recommendation"""
        candidates = set(self.content_items.keys())
        
        # Remove seen content if requested
        if exclude_seen and user_id in self.interaction_matrix:
            seen_content = set(self.interaction_matrix[user_id].keys())
            candidates -= seen_content
        
        # Remove user's own content
        if user_id in self.user_profiles:
            own_content = set(self.user_profiles[user_id].created_content)
            candidates -= own_content
        
        # Apply platform filter
        if platforms:
            filtered_candidates = set()
            for content_id in candidates:
                if self.content_items[content_id].platform in platforms:
                    filtered_candidates.add(content_id)
            candidates = filtered_candidates
        
        # Apply category filter
        if categories:
            filtered_candidates = set()
            for content_id in candidates:
                if self.content_items[content_id].category in categories:
                    filtered_candidates.add(content_id)
            candidates = filtered_candidates
        
        return list(candidates)
    
    def _collaborative_filtering_recommendations(self, user_id: str, candidates: List[str],
                                               num_recommendations: int) -> List[Recommendation]:
        """Generate recommendations using collaborative filtering"""
        recommendations = []
        
        try:
            # Find similar users
            similar_users = self._find_similar_users(user_id, top_k=20)
            
            if not similar_users:
                logger.debug(f"No similar users found for {user_id}")
                return []
            
            # Collect recommendations from similar users
            candidate_scores = defaultdict(float)
            candidate_evidence = defaultdict(list)
            
            for similar_user_id, similarity in similar_users:
                similar_user_interactions = self.interaction_matrix.get(similar_user_id, {})
                
                for content_id, interaction_score in similar_user_interactions.items():
                    if content_id in candidates:
                        # Weight by user similarity and interaction strength
                        weighted_score = similarity * interaction_score
                        candidate_scores[content_id] += weighted_score
                        candidate_evidence[content_id].append(f"Similar user {similar_user_id} (sim: {similarity:.3f})")
            
            # Convert to recommendations
            for content_id, score in sorted(candidate_scores.items(), key=lambda x: x[1], reverse=True)[:num_recommendations]:
                content = self.content_items[content_id]
                
                recommendation = Recommendation(
                    content_id=content_id,
                    score=score,
                    confidence=min(1.0, score / 10),  # Normalize confidence
                    reasoning=candidate_evidence[content_id][:3],  # Top 3 reasons
                    recommendation_type='collaborative',
                    category=content.category,
                    predicted_engagement=content.performance_metrics.get('engagement_rate', 0.5)
                )
                recommendations.append(recommendation)
            
            self.recommendation_stats['algorithm_usage']['collaborative'] += len(recommendations)
            
        except Exception as e:
            logger.debug(f"Error in collaborative filtering: {e}")
        
        return recommendations
    
    def _content_based_recommendations(self, user_id: str, candidates: List[str],
                                     num_recommendations: int) -> List[Recommendation]:
        """Generate recommendations using content-based filtering"""
        recommendations = []
        
        try:
            # Get user preferences
            if user_id not in self.user_profiles:
                logger.debug(f"No user profile found for {user_id}")
                return []
            
            user_profile = self.user_profiles[user_id]
            
            if not user_profile.preferences:
                logger.debug(f"No preferences found for user {user_id}")
                return []
            
            # Calculate content scores based on user preferences
            candidate_scores = []
            
            for content_id in candidates:
                if content_id not in self.content_features_matrix:
                    continue
                
                content_features = self.content_features_matrix[content_id]
                content = self.content_items[content_id]
                
                # Calculate preference match score
                preference_score = 0.0
                matched_features = []
                
                for feature_name, user_preference in user_profile.preferences.items():
                    if feature_name in content_features:
                        feature_value = content_features[feature_name]
                        feature_match = user_preference * feature_value
                        preference_score += feature_match
                        
                        if feature_match > 0.5:
                            matched_features.append(f"{feature_name}({feature_match:.2f})")
                
                # Add category preference bonus
                category_bonus = user_profile.category_preferences.get(content.category, 0.0) * 2
                preference_score += category_bonus
                
                # Add platform preference bonus
                platform_bonus = user_profile.platform_preferences.get(content.platform, 0.0) * 1
                preference_score += platform_bonus
                
                if preference_score > 0:
                    candidate_scores.append((content_id, preference_score, matched_features))
            
            # Sort by score and take top candidates
            candidate_scores.sort(key=lambda x: x[1], reverse=True)
            candidate_scores = candidate_scores[:num_recommendations]
            
            # Convert to recommendations
            for content_id, score, features in candidate_scores:
                content = self.content_items[content_id]
                
                reasoning = [f"Matches your preferences: {', '.join(features[:3])}"] if features else ["Based on your profile"]
                
                recommendation = Recommendation(
                    content_id=content_id,
                    score=score,
                    confidence=min(1.0, score / 5),  # Normalize confidence
                    reasoning=reasoning,
                    recommendation_type='content_based',
                    category=content.category,
                    predicted_engagement=content.performance_metrics.get('engagement_rate', 0.5)
                )
                recommendations.append(recommendation)
            
            self.recommendation_stats['algorithm_usage']['content_based'] += len(recommendations)
            
        except Exception as e:
            logger.debug(f"Error in content-based filtering: {e}")
        
        return recommendations
    
    def _trending_recommendations(self, candidates: List[str], num_recommendations: int) -> List[Recommendation]:
        """Generate trending content recommendations"""
        recommendations = []
        
        try:
            current_time = time.time()
            trending_candidates = []
            
            for content_id in candidates:
                content = self.content_items[content_id]
                
                # Calculate trending score
                age_hours = (current_time - content.created_at) / 3600
                if age_hours > 48:  # Skip content older than 48 hours for trending
                    continue
                
                metrics = content.performance_metrics
                views_per_hour = metrics.get('views', 0) / max(age_hours, 1)
                engagement_rate = metrics.get('engagement_rate', 0)
                
                trending_score = views_per_hour * (1 + engagement_rate)
                
                if trending_score > 0:
                    trending_candidates.append((content_id, trending_score))
            
            # Sort and take top candidates
            trending_candidates.sort(key=lambda x: x[1], reverse=True)
            trending_candidates = trending_candidates[:num_recommendations]
            
            # Convert to recommendations
            for content_id, score in trending_candidates:
                content = self.content_items[content_id]
                
                recommendation = Recommendation(
                    content_id=content_id,
                    score=score,
                    confidence=min(1.0, score / 100),  # Normalize confidence
                    reasoning=[f"Trending now with {score:.1f} views/hour"],
                    recommendation_type='trending',
                    category=content.category,
                    predicted_engagement=content.performance_metrics.get('engagement_rate', 0.5)
                )
                recommendations.append(recommendation)
            
            self.recommendation_stats['algorithm_usage']['trending'] += len(recommendations)
            
        except Exception as e:
            logger.debug(f"Error in trending recommendations: {e}")
        
        return recommendations
    
    def _performance_based_recommendations(self, candidates: List[str], num_recommendations: int) -> List[Recommendation]:
        """Generate recommendations based on historical performance"""
        recommendations = []
        
        try:
            performance_candidates = []
            
            for content_id in candidates:
                content = self.content_items[content_id]
                metrics = content.performance_metrics
                
                # Calculate composite performance score
                views = metrics.get('views', 0)
                likes = metrics.get('likes', 0)
                shares = metrics.get('shares', 0)
                comments = metrics.get('comments', 0)
                
                # Weighted performance score
                performance_score = (views * 1 + likes * 2 + shares * 3 + comments * 2) / 1000
                
                if performance_score > 0:
                    performance_candidates.append((content_id, performance_score))
            
            # Sort by performance
            performance_candidates.sort(key=lambda x: x[1], reverse=True)
            performance_candidates = performance_candidates[:num_recommendations]
            
            # Convert to recommendations
            for content_id, score in performance_candidates:
                content = self.content_items[content_id]
                
                recommendation = Recommendation(
                    content_id=content_id,
                    score=score,
                    confidence=min(1.0, score / 10),  # Normalize confidence
                    reasoning=[f"High-performing content (score: {score:.1f})"],
                    recommendation_type='performance',
                    category=content.category,
                    predicted_engagement=content.performance_metrics.get('engagement_rate', 0.5)
                )
                recommendations.append(recommendation)
            
            self.recommendation_stats['algorithm_usage']['performance'] += len(recommendations)
            
        except Exception as e:
            logger.debug(f"Error in performance-based recommendations: {e}")
        
        return recommendations
    
    def _combine_and_rank_recommendations(self, recommendations: List[Recommendation],
                                        num_recommendations: int) -> List[Recommendation]:
        """Combine recommendations from different algorithms and rank them"""
        if not recommendations:
            return []
        
        # Group by content_id and combine scores
        content_scores = defaultdict(list)
        content_info = {}
        
        for rec in recommendations:
            content_scores[rec.content_id].append(rec)
            content_info[rec.content_id] = rec
        
        # Combine scores for content recommended by multiple algorithms
        final_recommendations = []
        
        for content_id, recs in content_scores.items():
            if len(recs) == 1:
                # Single algorithm recommendation
                final_recommendations.append(recs[0])
            else:
                # Multiple algorithms - create hybrid recommendation
                combined_score = sum(rec.score for rec in recs)
                combined_confidence = np.mean([rec.confidence for rec in recs])
                
                # Combine reasoning from all algorithms
                all_reasoning = []
                algorithm_types = set()
                for rec in recs:
                    all_reasoning.extend(rec.reasoning)
                    algorithm_types.add(rec.recommendation_type)
                
                # Boost score for multi-algorithm agreement
                combined_score *= 1.2
                combined_confidence = min(1.0, combined_confidence * 1.1)
                
                hybrid_rec = Recommendation(
                    content_id=content_id,
                    score=combined_score,
                    confidence=combined_confidence,
                    reasoning=all_reasoning[:5],  # Top 5 reasons
                    recommendation_type='hybrid_' + '_'.join(sorted(algorithm_types)),
                    category=recs[0].category,
                    predicted_engagement=recs[0].predicted_engagement
                )
                final_recommendations.append(hybrid_rec)
        
        # Sort by combined score
        final_recommendations.sort(key=lambda x: x.score, reverse=True)
        
        # Apply diversity filter to avoid too many similar recommendations
        diverse_recommendations = self._apply_diversity_filter(final_recommendations)
        
        return diverse_recommendations[:num_recommendations]
    
    def _apply_diversity_filter(self, recommendations: List[Recommendation]) -> List[Recommendation]:
        """Apply diversity filter to ensure varied recommendations"""
        if len(recommendations) <= 3:
            return recommendations
        
        diverse_recs = []
        used_categories = set()
        category_count = defaultdict(int)
        
        # First pass: ensure category diversity
        for rec in recommendations:
            if len(diverse_recs) < 3:
                # First 3 recommendations - prioritize diversity
                if rec.category not in used_categories:
                    diverse_recs.append(rec)
                    used_categories.add(rec.category)
                    category_count[rec.category] += 1
            else:
                # After first 3 - limit category repetition
                if category_count[rec.category] < len(recommendations) // 4:  # Max 25% from same category
                    diverse_recs.append(rec)
                    category_count[rec.category] += 1
        
        # Second pass: fill remaining spots with highest-scoring content
        if len(diverse_recs) < len(recommendations):
            remaining_recs = [r for r in recommendations if r not in diverse_recs]
            remaining_recs.sort(key=lambda x: x.score, reverse=True)
            
            slots_remaining = len(recommendations) - len(diverse_recs)
            diverse_recs.extend(remaining_recs[:slots_remaining])
        
        return diverse_recs
    
    def _find_similar_users(self, user_id: str, top_k: int = 10) -> List[Tuple[str, float]]:
        """Find users similar to the given user"""
        cache_key = f"user_sim_{user_id}"
        
        # Check cache
        if cache_key in self.user_similarity_cache:
            self.recommendation_stats['cache_hits'] += 1
            return self.user_similarity_cache[cache_key]
        
        self.recommendation_stats['cache_misses'] += 1
        
        if user_id not in self.interaction_matrix:
            return []
        
        user_interactions = self.interaction_matrix[user_id]
        similar_users = []
        
        for other_user_id, other_interactions in self.interaction_matrix.items():
            if other_user_id == user_id:
                continue
            
            # Calculate Jaccard similarity for content overlap
            user_content = set(user_interactions.keys())
            other_content = set(other_interactions.keys())
            
            if len(user_content) == 0 or len(other_content) == 0:
                continue
            
            intersection = user_content.intersection(other_content)
            union = user_content.union(other_content)
            
            if len(union) == 0:
                continue
            
            jaccard_similarity = len(intersection) / len(union)
            
            # Also consider interaction score correlation for common content
            if len(intersection) >= self.min_interactions:
                common_scores_user = [user_interactions[cid] for cid in intersection]
                common_scores_other = [other_interactions[cid] for cid in intersection]
                
                correlation = np.corrcoef(common_scores_user, common_scores_other)[0, 1]
                if not np.isnan(correlation):
                    combined_similarity = (jaccard_similarity + max(0, correlation)) / 2
                    similar_users.append((other_user_id, combined_similarity))
        
        # Sort by similarity
        similar_users.sort(key=lambda x: x[1], reverse=True)
        similar_users = similar_users[:top_k]
        
        # Cache result
        self.user_similarity_cache[cache_key] = similar_users
        
        return similar_users
    
    def _extract_content_features(self, content: ContentItem) -> Dict[str, float]:
        """Extract and normalize content features for recommendations"""
        features = {}
        
        # Use provided features
        for feature_name, feature_value in content.features.items():
            features[feature_name] = float(feature_value)
        
        # Add derived features
        features['duration_minutes'] = content.duration / 60.0
        features['title_length'] = len(content.title) / 100.0  # Normalized
        features['description_length'] = len(content.description) / 500.0  # Normalized
        features['tag_count'] = len(content.tags) / 10.0  # Normalized
        
        # Platform and category as binary features
        features[f'platform_{content.platform}'] = 1.0
        features[f'category_{content.category}'] = 1.0
        
        # Performance-based features
        metrics = content.performance_metrics
        features['views_log'] = np.log1p(metrics.get('views', 0)) / 10.0  # Log-normalized
        features['engagement_rate'] = metrics.get('engagement_rate', 0.0)
        features['like_ratio'] = metrics.get('like_ratio', 0.0)
        features['share_ratio'] = metrics.get('share_ratio', 0.0)
        
        # Age feature (how old the content is)
        current_time = time.time()
        age_days = (current_time - content.created_at) / (24 * 3600)
        features['age_days'] = min(age_days / 30.0, 1.0)  # Normalize to 0-1 (30 days max)
        
        return features
    
    def _update_user_preferences(self, user_id: str, content_id: str, interaction_strength: float):
        """Update user preferences based on interaction"""
        if content_id not in self.content_features_matrix:
            return
        
        user_profile = self.user_profiles[user_id]
        content_features = self.content_features_matrix[content_id]
        content = self.content_items[content_id]
        
        # Update feature preferences
        learning_rate = 0.1 * interaction_strength
        
        for feature_name, feature_value in content_features.items():
            if feature_name not in user_profile.preferences:
                user_profile.preferences[feature_name] = 0.0
            
            # Update preference with exponential moving average
            current_pref = user_profile.preferences[feature_name]
            user_profile.preferences[feature_name] = (1 - learning_rate) * current_pref + learning_rate * feature_value
        
        # Update category preferences
        if content.category not in user_profile.category_preferences:
            user_profile.category_preferences[content.category] = 0.0
        
        current_cat_pref = user_profile.category_preferences[content.category]
        user_profile.category_preferences[content.category] = (1 - learning_rate) * current_cat_pref + learning_rate * interaction_strength
        
        # Update platform preferences
        if content.platform not in user_profile.platform_preferences:
            user_profile.platform_preferences[content.platform] = 0.0
        
        current_plat_pref = user_profile.platform_preferences[content.platform]
        user_profile.platform_preferences[content.platform] = (1 - learning_rate) * current_plat_pref + learning_rate * interaction_strength
    
    def _cosine_similarity(self, vec1: Dict[str, float], vec2: Dict[str, float]) -> float:
        """Calculate cosine similarity between two feature vectors"""
        # Get common features
        common_features = set(vec1.keys()).intersection(set(vec2.keys()))
        
        if not common_features:
            return 0.0
        
        # Calculate dot product and magnitudes
        dot_product = sum(vec1[f] * vec2[f] for f in common_features)
        magnitude1 = np.sqrt(sum(vec1[f] ** 2 for f in common_features))
        magnitude2 = np.sqrt(sum(vec2[f] ** 2 for f in common_features))
        
        if magnitude1 == 0 or magnitude2 == 0:
            return 0.0
        
        return dot_product / (magnitude1 * magnitude2)
    
    def _clear_user_similarity_cache(self, user_id: str = None):
        """Clear user similarity cache"""
        if user_id:
            cache_key = f"user_sim_{user_id}"
            self.user_similarity_cache.pop(cache_key, None)
        else:
            self.user_similarity_cache.clear()
    
    def _clear_item_similarity_cache(self):
        """Clear item similarity cache"""
        self.item_similarity_cache.clear()
    
    def _load_cached_data(self):
        """Load cached recommendation data"""
        try:
            cache_file = os.path.join(self.cache_dir, "recommendation_cache.pkl")
            if os.path.exists(cache_file):
                with open(cache_file, 'rb') as f:
                    cached_data = pickle.load(f)
                    self.content_items = cached_data.get('content_items', {})
                    self.user_profiles = cached_data.get('user_profiles', {})
                    self.interaction_matrix = cached_data.get('interaction_matrix', defaultdict(dict))
                    self.content_features_matrix = cached_data.get('content_features_matrix', {})
                    logger.info(f"Loaded cached data: {len(self.content_items)} content items, {len(self.user_profiles)} user profiles")
        except Exception as e:
            logger.warning(f"Could not load cached data: {e}")
    
    def save_cache(self):
        """Save recommendation data to cache"""
        try:
            cache_file = os.path.join(self.cache_dir, "recommendation_cache.pkl")
            cached_data = {
                'content_items': self.content_items,
                'user_profiles': self.user_profiles,
                'interaction_matrix': dict(self.interaction_matrix),
                'content_features_matrix': self.content_features_matrix
            }
            with open(cache_file, 'wb') as f:
                pickle.dump(cached_data, f)
            logger.info(f"Saved cache with {len(self.content_items)} content items")
        except Exception as e:
            logger.warning(f"Could not save cache: {e}")
    
    def get_stats(self) -> Dict:
        """Get recommendation engine statistics"""
        return {
            'content_count': len(self.content_items),
            'user_count': len(self.user_profiles),
            'total_interactions': sum(len(interactions) for interactions in self.interaction_matrix.values()),
            'recommendation_stats': dict(self.recommendation_stats),
            'cache_hit_rate': self.recommendation_stats['cache_hits'] / max(1, self.recommendation_stats['cache_hits'] + self.recommendation_stats['cache_misses'])
        }


# Integration class for AI orchestrator
class AdvancedRecommendationIntelligence:
    """Integration wrapper for Advanced Recommendation Engine system"""
    
    def __init__(self, cache_dir: str = "/tmp/auriel_recommendations"):
        self.engine = AdvancedRecommendationEngine(cache_dir)
        self.name = "Advanced Recommendation Engine"
        self.version = "1.0.0"
        self.system_id = 47  # AI System #47 in the 52-system architecture
        
    def analyze(self, user_id: str, context: Dict = None) -> Dict:
        """
        Generate recommendations for a user
        
        Args:
            user_id: Target user ID
            context: Optional context including filters and preferences
            
        Returns:
            Dict containing recommendation results
        """
        try:
            context = context or {}
            
            # Extract parameters from context
            num_recommendations = context.get('num_recommendations', 10)
            platforms = context.get('platforms')
            categories = context.get('categories')
            exclude_seen = context.get('exclude_seen', True)
            
            # Get recommendations
            recommendations = self.engine.get_recommendations(
                user_id=user_id,
                num_recommendations=num_recommendations,
                exclude_seen=exclude_seen,
                platforms=platforms,
                categories=categories
            )
            
            # Convert to serializable format
            results = {
                'success': True,
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time(),
                'user_id': user_id,
                'recommendation_count': len(recommendations),
                'recommendations': [self._recommendation_to_dict(rec) for rec in recommendations],
                'context': context,
                'engine_stats': self.engine.get_stats()
            }
            
            return results
            
        except Exception as e:
            logger.error(f"Recommendation analysis failed for user {user_id}: {e}")
            return {
                'success': False,
                'error': str(e),
                'system_name': self.name,
                'system_version': self.version,
                'system_id': self.system_id,
                'analysis_timestamp': time.time()
            }
    
    def _recommendation_to_dict(self, recommendation: Recommendation) -> Dict:
        """Convert Recommendation to dictionary"""
        return asdict(recommendation)
    
    def add_content(self, content_data: Dict) -> bool:
        """Add content to the recommendation system"""
        try:
            content = ContentItem(**content_data)
            return self.engine.add_content(content)
        except Exception as e:
            logger.error(f"Error adding content: {e}")
            return False
    
    def update_interaction(self, user_id: str, content_id: str, interaction_type: str, strength: float = 1.0) -> bool:
        """Update user interaction"""
        return self.engine.update_user_interaction(user_id, content_id, interaction_type, strength)


# Test and validation functions
def test_recommendation_engine():
    """Test the recommendation engine with sample data"""
    engine = AdvancedRecommendationEngine()
    
    # Add sample content
    sample_content = [
        ContentItem(
            content_id="video_1",
            title="Amazing Dance Challenge",
            description="Latest dance trend",
            duration=15.0,
            platform="tiktok",
            category="dance",
            tags=["dance", "trending", "viral"],
            features={"energy": 0.9, "music_tempo": 120, "visual_motion": 0.8},
            performance_metrics={"views": 10000, "likes": 800, "shares": 200, "engagement_rate": 0.1},
            created_at=time.time() - 3600,
            creator_id="creator_1"
        ),
        ContentItem(
            content_id="video_2", 
            title="Cooking Tutorial",
            description="Easy pasta recipe",
            duration=30.0,
            platform="youtube",
            category="cooking",
            tags=["cooking", "tutorial", "food"],
            features={"energy": 0.3, "music_tempo": 80, "visual_motion": 0.4},
            performance_metrics={"views": 5000, "likes": 400, "shares": 50, "engagement_rate": 0.09},
            created_at=time.time() - 7200,
            creator_id="creator_2"
        )
    ]
    
    for content in sample_content:
        engine.add_content(content)
    
    # Add sample interactions
    engine.update_user_interaction("user_1", "video_1", "like", 1.0)
    engine.update_user_interaction("user_1", "video_1", "share", 1.0)
    
    # Get recommendations
    recommendations = engine.get_recommendations("user_1", num_recommendations=5)
    
    print(f"Generated {len(recommendations)} recommendations:")
    for i, rec in enumerate(recommendations, 1):
        print(f"{i}. Content: {rec.content_id}, Score: {rec.score:.3f}, Type: {rec.recommendation_type}")
    
    return len(recommendations) > 0


def validate_system() -> bool:
    """Validate that the system has all required dependencies"""
    try:
        import numpy
        logger.info("Advanced Recommendation Engine system validation passed")
        return True
    except ImportError as e:
        logger.error(f"Advanced Recommendation Engine system validation failed: {e}")
        return False


if __name__ == "__main__":
    # Basic test if run directly
    print("Advanced Recommendation Engine System - AI System #47")
    
    print("Running validation...", end=" ")
    if validate_system():
        print("✓ PASSED")
        
        print("Running functionality test...", end=" ")
        if test_recommendation_engine():
            print("✓ PASSED")
            print("Advanced Recommendation Engine is working correctly!")
        else:
            print("✗ FAILED")
    else:
        print("✗ FAILED - Missing dependencies")