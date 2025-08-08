"""
Advanced Hybrid Recommendation Models
Combines multiple recommendation approaches for superior performance
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Union
import json
import os
from datetime import datetime, timedelta
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.linear_model import Ridge, ElasticNet
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import cross_val_score
import pandas as pd
import logging

class HybridRecommendationModels:
    """
    Advanced hybrid recommendation system combining multiple approaches
    Implements weighted, switching, mixed, and ensemble hybrid methods
    """
    
    def __init__(self):
        self.logger = self._setup_logging()
        
        # Component recommenders (to be injected)
        self.collaborative_filter = None
        self.content_based_filter = None
        self.popularity_recommender = None
        
        # Ensemble models
        self.ensemble_models = {
            'linear': Ridge(alpha=1.0),
            'forest': RandomForestRegressor(n_estimators=100, random_state=42),
            'gradient_boost': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'elastic_net': ElasticNet(alpha=1.0, l1_ratio=0.5, random_state=42)
        }
        
        # Hybrid strategies
        self.hybrid_strategies = {
            'weighted': self._weighted_hybrid,
            'switching': self._switching_hybrid,
            'mixed': self._mixed_hybrid,
            'cascade': self._cascade_hybrid,
            'ensemble': self._ensemble_hybrid
        }
        
        # Strategy weights and parameters
        self.strategy_weights = {
            'collaborative': 0.4,
            'content_based': 0.35,
            'popularity': 0.15,
            'context': 0.1
        }
        
        # Switching conditions
        self.switching_thresholds = {
            'min_interactions': 5,
            'min_similarity': 0.1,
            'cold_start_threshold': 3
        }
        
        # Context factors
        self.context_factors = {}
        
        # Performance tracking
        self.strategy_performance = {}
        self.user_strategy_preferences = {}
        
        # Scalers for ensemble features
        self.feature_scaler = StandardScaler()
        self.ensemble_trained = False
        
        self.logger.info("Hybrid recommendation models initialized")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger('HybridRecommendations')
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    def set_component_recommenders(self, collaborative_filter=None, content_based_filter=None, popularity_recommender=None):
        """Set component recommendation systems"""
        self.collaborative_filter = collaborative_filter
        self.content_based_filter = content_based_filter
        self.popularity_recommender = popularity_recommender
        
        self.logger.info("Component recommenders configured")
    
    def get_hybrid_recommendations(self, user_id: str, strategy: str = 'weighted',
                                 n_recommendations: int = 10, context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Generate hybrid recommendations using specified strategy
        
        Args:
            user_id: Target user ID
            strategy: Hybrid strategy to use
            n_recommendations: Number of recommendations to return
            context: Additional context information
            
        Returns:
            List of hybrid recommendations
        """
        try:
            if strategy not in self.hybrid_strategies:
                raise ValueError(f"Unknown hybrid strategy: {strategy}")
            
            # Apply context if provided
            if context:
                self.context_factors[user_id] = context
            
            # Get recommendations using specified strategy
            recommendations = self.hybrid_strategies[strategy](user_id, n_recommendations)
            
            # Add hybrid metadata
            for rec in recommendations:
                rec['hybrid_strategy'] = strategy
                rec['generated_at'] = datetime.now().isoformat()
                if context:
                    rec['context_factors'] = context
            
            # Track strategy performance
            if user_id not in self.strategy_performance:
                self.strategy_performance[user_id] = {}
            if strategy not in self.strategy_performance[user_id]:
                self.strategy_performance[user_id][strategy] = {'uses': 0, 'avg_score': 0}
            
            self.strategy_performance[user_id][strategy]['uses'] += 1
            
            self.logger.info(f"Generated {len(recommendations)} hybrid recommendations using {strategy} strategy")
            return recommendations
            
        except Exception as e:
            self.logger.error(f"Error generating hybrid recommendations: {str(e)}")
            return []
    
    def _weighted_hybrid(self, user_id: str, n_recommendations: int) -> List[Dict[str, Any]]:
        """
        Weighted hybrid approach - combines scores from multiple recommenders
        """
        all_recommendations = {}
        
        # Get recommendations from each component
        if self.collaborative_filter:
            cf_recs = self.collaborative_filter.get_user_recommendations(user_id, n_recommendations=n_recommendations*2)
            for rec in cf_recs:
                content_id = rec['content_id']
                weighted_score = rec.get('predicted_score', 0) * self.strategy_weights['collaborative']
                
                if content_id not in all_recommendations:
                    all_recommendations[content_id] = {
                        'content_id': content_id,
                        'total_score': 0,
                        'component_scores': {},
                        'confidence': 0,
                        'methods': []
                    }
                
                all_recommendations[content_id]['total_score'] += weighted_score
                all_recommendations[content_id]['component_scores']['collaborative'] = rec.get('predicted_score', 0)
                all_recommendations[content_id]['confidence'] += rec.get('confidence', 0) * self.strategy_weights['collaborative']
                all_recommendations[content_id]['methods'].append('collaborative')
        
        # Content-based recommendations
        if self.content_based_filter:
            cb_recs = self.content_based_filter.get_content_recommendations(user_id, n_recommendations=n_recommendations*2)
            for rec in cb_recs:
                content_id = rec['content_id']
                weighted_score = rec.get('similarity_score', 0) * self.strategy_weights['content_based']
                
                if content_id not in all_recommendations:
                    all_recommendations[content_id] = {
                        'content_id': content_id,
                        'total_score': 0,
                        'component_scores': {},
                        'confidence': 0,
                        'methods': []
                    }
                
                all_recommendations[content_id]['total_score'] += weighted_score
                all_recommendations[content_id]['component_scores']['content_based'] = rec.get('similarity_score', 0)
                all_recommendations[content_id]['confidence'] += rec.get('confidence', 0) * self.strategy_weights['content_based']
                all_recommendations[content_id]['methods'].append('content_based')
        
        # Popularity-based boost
        popularity_boost = self._get_popularity_boost()
        for content_id in all_recommendations:
            if content_id in popularity_boost:
                boost_score = popularity_boost[content_id] * self.strategy_weights['popularity']
                all_recommendations[content_id]['total_score'] += boost_score
                all_recommendations[content_id]['component_scores']['popularity'] = popularity_boost[content_id]
                all_recommendations[content_id]['methods'].append('popularity')
        
        # Context boost
        context_boost = self._get_context_boost(user_id)
        for content_id in all_recommendations:
            if content_id in context_boost:
                boost_score = context_boost[content_id] * self.strategy_weights['context']
                all_recommendations[content_id]['total_score'] += boost_score
                all_recommendations[content_id]['component_scores']['context'] = context_boost[content_id]
                all_recommendations[content_id]['methods'].append('context')
        
        # Sort by total score and return top N
        sorted_recommendations = sorted(
            all_recommendations.values(),
            key=lambda x: x['total_score'],
            reverse=True
        )[:n_recommendations]
        
        # Add final metadata
        for rec in sorted_recommendations:
            rec['method'] = 'weighted_hybrid'
            rec['num_components'] = len(rec['methods'])
            rec['methods'] = list(set(rec['methods']))  # Remove duplicates
        
        return sorted_recommendations
    
    def _switching_hybrid(self, user_id: str, n_recommendations: int) -> List[Dict[str, Any]]:
        """
        Switching hybrid approach - switches between recommenders based on conditions
        """
        # Determine which recommender to use
        recommender_choice = self._choose_recommender(user_id)
        
        if recommender_choice == 'collaborative' and self.collaborative_filter:
            recommendations = self.collaborative_filter.get_user_recommendations(user_id, n_recommendations=n_recommendations)
            method_used = 'collaborative'
            
        elif recommender_choice == 'content_based' and self.content_based_filter:
            recommendations = self.content_based_filter.get_content_recommendations(user_id, n_recommendations=n_recommendations)
            method_used = 'content_based'
            
        else:
            # Fallback to popularity-based
            recommendations = self._get_popularity_recommendations(n_recommendations)
            method_used = 'popularity'
        
        # Add switching metadata
        for rec in recommendations:
            rec['method'] = 'switching_hybrid'
            rec['primary_method'] = method_used
            rec['switching_reason'] = self._get_switching_reason(user_id, recommender_choice)
        
        return recommendations
    
    def _mixed_hybrid(self, user_id: str, n_recommendations: int) -> List[Dict[str, Any]]:
        """
        Mixed hybrid approach - presents recommendations from multiple systems simultaneously
        """
        recommendations = []
        
        # Distribute recommendations across methods
        cf_count = int(n_recommendations * 0.4)
        cb_count = int(n_recommendations * 0.4)
        pop_count = n_recommendations - cf_count - cb_count
        
        # Get collaborative filtering recommendations
        if self.collaborative_filter and cf_count > 0:
            cf_recs = self.collaborative_filter.get_user_recommendations(user_id, n_recommendations=cf_count)
            for rec in cf_recs:
                rec['method'] = 'mixed_hybrid'
                rec['primary_method'] = 'collaborative'
                rec['mix_position'] = len(recommendations)
                recommendations.append(rec)
        
        # Get content-based recommendations
        if self.content_based_filter and cb_count > 0:
            cb_recs = self.content_based_filter.get_content_recommendations(user_id, n_recommendations=cb_count)
            for rec in cb_recs:
                rec['method'] = 'mixed_hybrid'
                rec['primary_method'] = 'content_based'
                rec['mix_position'] = len(recommendations)
                recommendations.append(rec)
        
        # Get popularity recommendations
        if pop_count > 0:
            pop_recs = self._get_popularity_recommendations(pop_count)
            for rec in pop_recs:
                rec['method'] = 'mixed_hybrid'
                rec['primary_method'] = 'popularity'
                rec['mix_position'] = len(recommendations)
                recommendations.append(rec)
        
        # Shuffle to mix recommendations
        np.random.seed(42)
        np.random.shuffle(recommendations)
        
        # Re-assign positions after shuffling
        for i, rec in enumerate(recommendations):
            rec['final_position'] = i
        
        return recommendations[:n_recommendations]
    
    def _cascade_hybrid(self, user_id: str, n_recommendations: int) -> List[Dict[str, Any]]:
        """
        Cascade hybrid approach - uses subsequent recommenders to refine results
        """
        recommendations = []
        remaining_count = n_recommendations
        
        # Start with collaborative filtering
        if self.collaborative_filter and remaining_count > 0:
            cf_recs = self.collaborative_filter.get_user_recommendations(user_id, n_recommendations=remaining_count)
            # Filter by confidence threshold
            high_conf_recs = [rec for rec in cf_recs if rec.get('confidence', 0) > 0.7]
            
            for rec in high_conf_recs:
                rec['method'] = 'cascade_hybrid'
                rec['cascade_level'] = 1
                rec['cascade_method'] = 'collaborative'
                recommendations.append(rec)
                remaining_count -= 1
                if remaining_count <= 0:
                    break
        
        # Use content-based for remaining slots
        if self.content_based_filter and remaining_count > 0:
            cb_recs = self.content_based_filter.get_content_recommendations(user_id, n_recommendations=remaining_count)
            # Avoid duplicates
            existing_ids = {rec['content_id'] for rec in recommendations}
            
            for rec in cb_recs:
                if rec['content_id'] not in existing_ids:
                    rec['method'] = 'cascade_hybrid'
                    rec['cascade_level'] = 2
                    rec['cascade_method'] = 'content_based'
                    recommendations.append(rec)
                    remaining_count -= 1
                    if remaining_count <= 0:
                        break
        
        # Fill remaining with popularity
        if remaining_count > 0:
            pop_recs = self._get_popularity_recommendations(remaining_count)
            existing_ids = {rec['content_id'] for rec in recommendations}
            
            for rec in pop_recs:
                if rec['content_id'] not in existing_ids:
                    rec['method'] = 'cascade_hybrid'
                    rec['cascade_level'] = 3
                    rec['cascade_method'] = 'popularity'
                    recommendations.append(rec)
                    remaining_count -= 1
                    if remaining_count <= 0:
                        break
        
        return recommendations
    
    def _ensemble_hybrid(self, user_id: str, n_recommendations: int) -> List[Dict[str, Any]]:
        """
        Ensemble hybrid approach - uses ML models to combine recommendations
        """
        if not self.ensemble_trained:
            self.logger.warning("Ensemble models not trained, falling back to weighted hybrid")
            return self._weighted_hybrid(user_id, n_recommendations)
        
        # Get candidate recommendations from all methods
        candidates = self._get_candidate_recommendations(user_id, n_recommendations * 3)
        
        if not candidates:
            return []
        
        # Extract features for ensemble
        feature_matrix = self._extract_ensemble_features(user_id, candidates)
        
        # Get predictions from all ensemble models
        ensemble_scores = {}
        for model_name, model in self.ensemble_models.items():
            if hasattr(model, 'predict'):
                try:
                    scores = model.predict(feature_matrix)
                    ensemble_scores[model_name] = scores
                except Exception as e:
                    self.logger.warning(f"Ensemble model {model_name} prediction failed: {str(e)}")
        
        if not ensemble_scores:
            return self._weighted_hybrid(user_id, n_recommendations)
        
        # Combine ensemble predictions
        final_scores = np.mean(list(ensemble_scores.values()), axis=0)
        
        # Create recommendations with ensemble scores
        recommendations = []
        for i, candidate in enumerate(candidates):
            if i < len(final_scores):
                recommendation = candidate.copy()
                recommendation['ensemble_score'] = float(final_scores[i])
                recommendation['method'] = 'ensemble_hybrid'
                recommendation['ensemble_models'] = list(ensemble_scores.keys())
                recommendations.append(recommendation)
        
        # Sort by ensemble score and return top N
        recommendations.sort(key=lambda x: x['ensemble_score'], reverse=True)
        return recommendations[:n_recommendations]
    
    def _choose_recommender(self, user_id: str) -> str:
        """Choose appropriate recommender based on user and system conditions"""
        # Check user interaction count
        user_interaction_count = self._get_user_interaction_count(user_id)
        
        if user_interaction_count < self.switching_thresholds['cold_start_threshold']:
            return 'popularity'
        elif user_interaction_count < self.switching_thresholds['min_interactions']:
            return 'content_based'
        else:
            return 'collaborative'
    
    def _get_user_interaction_count(self, user_id: str) -> int:
        """Get user's interaction count (placeholder - would query database)"""
        # This would typically query a database
        # For demo purposes, return a random count
        return np.random.randint(0, 20)
    
    def _get_switching_reason(self, user_id: str, choice: str) -> str:
        """Get explanation for switching decision"""
        interaction_count = self._get_user_interaction_count(user_id)
        
        if choice == 'popularity':
            return f"New user with {interaction_count} interactions - using popular content"
        elif choice == 'content_based':
            return f"Limited interactions ({interaction_count}) - using content similarity"
        elif choice == 'collaborative':
            return f"Sufficient interactions ({interaction_count}) - using collaborative filtering"
        else:
            return "Default choice"
    
    def _get_popularity_boost(self) -> Dict[str, float]:
        """Get popularity boost scores for content (placeholder)"""
        # This would calculate popularity from engagement metrics
        return {
            'video1': 0.8,
            'video2': 0.6,
            'video3': 0.9,
            'video4': 0.7,
            'video5': 0.5
        }
    
    def _get_context_boost(self, user_id: str) -> Dict[str, float]:
        """Get context-based boost scores"""
        context = self.context_factors.get(user_id, {})
        boost_scores = {}
        
        # Time-based boost
        current_hour = datetime.now().hour
        if 'preferred_times' in context:
            time_preference = context['preferred_times']
            if current_hour in time_preference:
                # Boost content that matches current time preference
                boost_scores.update({
                    'video1': 0.2,
                    'video2': 0.15,
                    'video3': 0.25
                })
        
        # Device-based boost
        if 'device_type' in context:
            if context['device_type'] == 'mobile':
                # Boost mobile-optimized content
                boost_scores.update({
                    'video4': 0.3,
                    'video5': 0.2
                })
        
        return boost_scores
    
    def _get_popularity_recommendations(self, n_recommendations: int) -> List[Dict[str, Any]]:
        """Get popularity-based recommendations"""
        popularity_scores = self._get_popularity_boost()
        
        recommendations = []
        for content_id, score in sorted(popularity_scores.items(), key=lambda x: x[1], reverse=True)[:n_recommendations]:
            recommendations.append({
                'content_id': content_id,
                'predicted_score': score,
                'similarity_score': score,
                'confidence': 0.6,
                'method': 'popularity',
                'explanation': 'Popular content with high engagement'
            })
        
        return recommendations
    
    def _get_candidate_recommendations(self, user_id: str, n_candidates: int) -> List[Dict[str, Any]]:
        """Get candidate recommendations from all methods for ensemble"""
        candidates = {}
        
        # Collaborative filtering candidates
        if self.collaborative_filter:
            cf_recs = self.collaborative_filter.get_user_recommendations(user_id, n_recommendations=n_candidates)
            for rec in cf_recs:
                content_id = rec['content_id']
                if content_id not in candidates:
                    candidates[content_id] = rec.copy()
                    candidates[content_id]['cf_score'] = rec.get('predicted_score', 0)
                    candidates[content_id]['cf_confidence'] = rec.get('confidence', 0)
        
        # Content-based candidates
        if self.content_based_filter:
            cb_recs = self.content_based_filter.get_content_recommendations(user_id, n_recommendations=n_candidates)
            for rec in cb_recs:
                content_id = rec['content_id']
                if content_id not in candidates:
                    candidates[content_id] = rec.copy()
                else:
                    candidates[content_id]['cb_score'] = rec.get('similarity_score', 0)
                    candidates[content_id]['cb_confidence'] = rec.get('confidence', 0)
        
        # Add popularity scores
        popularity_scores = self._get_popularity_boost()
        for content_id in candidates:
            candidates[content_id]['popularity_score'] = popularity_scores.get(content_id, 0)
        
        return list(candidates.values())
    
    def _extract_ensemble_features(self, user_id: str, candidates: List[Dict]) -> np.ndarray:
        """Extract features for ensemble models"""
        features = []
        
        for candidate in candidates:
            feature_vector = [
                candidate.get('cf_score', 0),
                candidate.get('cf_confidence', 0),
                candidate.get('cb_score', 0),
                candidate.get('cb_confidence', 0),
                candidate.get('popularity_score', 0),
                len(candidate.get('methods', [])),  # Number of methods that recommended this item
                self._get_user_interaction_count(user_id) / 20,  # Normalized user activity
                1.0 if user_id in self.context_factors else 0.0,  # Has context
                datetime.now().hour / 24,  # Time of day normalized
                np.random.random()  # Random feature for exploration
            ]
            features.append(feature_vector)
        
        feature_matrix = np.array(features)
        
        # Scale features if scaler is fitted
        if hasattr(self.feature_scaler, 'scale_'):
            feature_matrix = self.feature_scaler.transform(feature_matrix)
        
        return feature_matrix
    
    def train_ensemble_models(self, training_data: List[Dict]) -> Dict[str, float]:
        """
        Train ensemble models on historical data
        
        Args:
            training_data: Historical interaction data with ratings
            
        Returns:
            Training performance metrics
        """
        try:
            if not training_data:
                return {}
            
            # Prepare training data
            X = []  # Features
            y = []  # Target ratings
            
            for interaction in training_data:
                user_id = interaction['user_id']
                content_id = interaction['content_id']
                rating = interaction.get('rating', interaction.get('engagement_score', 0))
                
                # Create dummy candidate for feature extraction
                candidate = {
                    'content_id': content_id,
                    'cf_score': np.random.random(),
                    'cf_confidence': np.random.random(),
                    'cb_score': np.random.random(),
                    'cb_confidence': np.random.random(),
                    'popularity_score': np.random.random(),
                    'methods': ['collaborative', 'content_based']
                }
                
                features = self._extract_ensemble_features(user_id, [candidate])[0]
                X.append(features)
                y.append(rating)
            
            X = np.array(X)
            y = np.array(y)
            
            # Fit feature scaler
            X = self.feature_scaler.fit_transform(X)
            
            # Train each ensemble model
            performance_metrics = {}
            for model_name, model in self.ensemble_models.items():
                try:
                    # Train model
                    model.fit(X, y)
                    
                    # Cross-validation
                    cv_scores = cross_val_score(model, X, y, cv=5, scoring='neg_mean_squared_error')
                    performance_metrics[model_name] = {
                        'cv_rmse': float(np.sqrt(-cv_scores.mean())),
                        'cv_std': float(cv_scores.std())
                    }
                    
                    self.logger.info(f"Trained {model_name}: RMSE={performance_metrics[model_name]['cv_rmse']:.3f}")
                    
                except Exception as e:
                    self.logger.error(f"Error training {model_name}: {str(e)}")
                    performance_metrics[model_name] = {'error': str(e)}
            
            self.ensemble_trained = True
            
            return performance_metrics
            
        except Exception as e:
            self.logger.error(f"Error training ensemble models: {str(e)}")
            return {}
    
    def optimize_weights(self, validation_data: List[Dict]) -> Dict[str, float]:
        """
        Optimize strategy weights using validation data
        
        Args:
            validation_data: Validation interaction data
            
        Returns:
            Optimized weights
        """
        try:
            # Grid search for optimal weights
            weight_combinations = [
                {'collaborative': 0.5, 'content_based': 0.3, 'popularity': 0.15, 'context': 0.05},
                {'collaborative': 0.4, 'content_based': 0.35, 'popularity': 0.15, 'context': 0.1},
                {'collaborative': 0.3, 'content_based': 0.4, 'popularity': 0.2, 'context': 0.1},
                {'collaborative': 0.45, 'content_based': 0.25, 'popularity': 0.2, 'context': 0.1},
                {'collaborative': 0.35, 'content_based': 0.45, 'popularity': 0.1, 'context': 0.1}
            ]
            
            best_weights = None
            best_score = -np.inf
            
            for weights in weight_combinations:
                # Temporarily set weights
                original_weights = self.strategy_weights.copy()
                self.strategy_weights = weights
                
                # Evaluate on validation data
                score = self._evaluate_strategy('weighted', validation_data)
                
                if score > best_score:
                    best_score = score
                    best_weights = weights.copy()
                
                # Restore original weights
                self.strategy_weights = original_weights
            
            if best_weights:
                self.strategy_weights = best_weights
                self.logger.info(f"Optimized weights: {best_weights}, Score: {best_score:.3f}")
            
            return best_weights if best_weights else self.strategy_weights
            
        except Exception as e:
            self.logger.error(f"Error optimizing weights: {str(e)}")
            return self.strategy_weights
    
    def _evaluate_strategy(self, strategy: str, validation_data: List[Dict]) -> float:
        """Evaluate strategy performance on validation data"""
        total_score = 0
        valid_predictions = 0
        
        # Group validation data by user
        user_data = {}
        for item in validation_data:
            user_id = item['user_id']
            if user_id not in user_data:
                user_data[user_id] = []
            user_data[user_id].append(item)
        
        # Evaluate for each user
        for user_id, items in user_data.items():
            try:
                # Get recommendations
                recommendations = self.get_hybrid_recommendations(user_id, strategy=strategy, n_recommendations=10)
                recommended_ids = [rec['content_id'] for rec in recommendations]
                
                # Calculate hit rate
                actual_ids = [item['content_id'] for item in items]
                hits = len(set(actual_ids) & set(recommended_ids))
                
                if len(recommended_ids) > 0:
                    precision = hits / len(recommended_ids)
                    total_score += precision
                    valid_predictions += 1
                    
            except Exception as e:
                continue
        
        return total_score / valid_predictions if valid_predictions > 0 else 0
    
    def analyze_strategy_performance(self) -> Dict[str, Any]:
        """Analyze performance of different hybrid strategies"""
        try:
            analysis = {
                'strategy_usage': {},
                'user_preferences': {},
                'performance_comparison': {},
                'recommendations': []
            }
            
            # Strategy usage statistics
            total_uses = 0
            for user_strategies in self.strategy_performance.values():
                for strategy, stats in user_strategies.items():
                    if strategy not in analysis['strategy_usage']:
                        analysis['strategy_usage'][strategy] = 0
                    analysis['strategy_usage'][strategy] += stats['uses']
                    total_uses += stats['uses']
            
            # Normalize to percentages
            if total_uses > 0:
                for strategy in analysis['strategy_usage']:
                    analysis['strategy_usage'][strategy] = (analysis['strategy_usage'][strategy] / total_uses) * 100
            
            # User preference analysis
            for user_id, strategies in self.strategy_performance.items():
                if strategies:
                    best_strategy = max(strategies.keys(), key=lambda s: strategies[s].get('avg_score', 0))
                    analysis['user_preferences'][user_id] = {
                        'preferred_strategy': best_strategy,
                        'strategy_scores': strategies
                    }
            
            # Performance comparison
            all_strategies = set()
            for user_strategies in self.strategy_performance.values():
                all_strategies.update(user_strategies.keys())
            
            for strategy in all_strategies:
                scores = []
                uses = 0
                for user_strategies in self.strategy_performance.values():
                    if strategy in user_strategies:
                        scores.append(user_strategies[strategy].get('avg_score', 0))
                        uses += user_strategies[strategy].get('uses', 0)
                
                if scores:
                    analysis['performance_comparison'][strategy] = {
                        'avg_score': float(np.mean(scores)),
                        'std_score': float(np.std(scores)),
                        'total_uses': uses,
                        'user_count': len(scores)
                    }
            
            # Generate recommendations
            if analysis['performance_comparison']:
                best_overall = max(
                    analysis['performance_comparison'].keys(),
                    key=lambda s: analysis['performance_comparison'][s]['avg_score']
                )
                analysis['recommendations'].append(f"Best overall strategy: {best_overall}")
                
                most_used = max(
                    analysis['strategy_usage'].keys(),
                    key=lambda s: analysis['strategy_usage'][s]
                )
                analysis['recommendations'].append(f"Most used strategy: {most_used}")
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing strategy performance: {str(e)}")
            return {}
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        try:
            stats = {
                'hybrid_strategies': list(self.hybrid_strategies.keys()),
                'strategy_weights': self.strategy_weights,
                'switching_thresholds': self.switching_thresholds,
                'ensemble_models': list(self.ensemble_models.keys()),
                'ensemble_trained': self.ensemble_trained,
                'users_tracked': len(self.strategy_performance),
                'context_users': len(self.context_factors),
                'component_systems': {
                    'collaborative_filter': self.collaborative_filter is not None,
                    'content_based_filter': self.content_based_filter is not None,
                    'popularity_recommender': self.popularity_recommender is not None
                }
            }
            
            # Performance statistics
            if self.strategy_performance:
                all_uses = sum(
                    sum(strategy_stats['uses'] for strategy_stats in user_stats.values())
                    for user_stats in self.strategy_performance.values()
                )
                stats['total_recommendations_generated'] = all_uses
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting system stats: {str(e)}")
            return {}

def main():
    """Demonstration of hybrid recommendation models"""
    # Initialize hybrid system
    hybrid_system = HybridRecommendationModels()
    
    # Example training data
    training_data = [
        {'user_id': 'user1', 'content_id': 'video1', 'rating': 4.5},
        {'user_id': 'user1', 'content_id': 'video2', 'rating': 3.8},
        {'user_id': 'user2', 'content_id': 'video1', 'rating': 4.2},
        {'user_id': 'user2', 'content_id': 'video3', 'rating': 4.7}
    ]
    
    # Train ensemble models
    training_metrics = hybrid_system.train_ensemble_models(training_data)
    print("Training Metrics:", json.dumps(training_metrics, indent=2))
    
    # Get hybrid recommendations
    context = {'device_type': 'mobile', 'preferred_times': [14, 15, 16]}
    recommendations = hybrid_system.get_hybrid_recommendations(
        'user1', 
        strategy='weighted',
        n_recommendations=5,
        context=context
    )
    print("Hybrid Recommendations:", json.dumps(recommendations, indent=2))
    
    # System statistics
    stats = hybrid_system.get_system_stats()
    print("System Statistics:", json.dumps(stats, indent=2))

if __name__ == "__main__":
    main()