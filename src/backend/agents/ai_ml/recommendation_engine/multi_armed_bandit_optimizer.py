"""
Multi-Armed Bandit Optimization System
Optimizes recommendation strategy selection using bandit algorithms
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Union
import json
import os
from datetime import datetime, timedelta
from collections import defaultdict, deque
import math
import logging

class MultiArmedBanditOptimizer:
    """
    Multi-armed bandit system for optimizing recommendation strategy selection
    Implements UCB1, Thompson Sampling, Epsilon-Greedy, and LinUCB algorithms
    """
    
    def __init__(self, strategies: List[str] = None):
        self.logger = self._setup_logging()
        
        # Available strategies (arms)
        self.strategies = strategies or [
            'weighted_hybrid',
            'switching_hybrid', 
            'mixed_hybrid',
            'cascade_hybrid',
            'ensemble_hybrid',
            'collaborative_only',
            'content_based_only',
            'popularity_only'
        ]
        
        # Bandit algorithms
        self.bandit_algorithms = {
            'epsilon_greedy': self._epsilon_greedy,
            'ucb1': self._ucb1,
            'thompson_sampling': self._thompson_sampling,
            'linucb': self._linucb
        }
        
        # Algorithm parameters
        self.epsilon = 0.1  # For epsilon-greedy
        self.alpha = 1.0    # For LinUCB
        self.beta_a = 1.0   # For Thompson sampling (Beta prior)
        self.beta_b = 1.0   # For Thompson sampling (Beta prior)
        
        # Strategy statistics
        self.strategy_stats = {strategy: {
            'pulls': 0,
            'rewards': [],
            'cumulative_reward': 0,
            'average_reward': 0,
            'confidence_bound': 0,
            'last_selected': None,
            'beta_a': self.beta_a,  # For Thompson sampling
            'beta_b': self.beta_b   # For Thompson sampling
        } for strategy in self.strategies}
        
        # Context-aware statistics (for LinUCB)
        self.context_features = {}
        self.strategy_models = {}  # Linear models for each strategy
        
        # Performance tracking
        self.selection_history = deque(maxlen=1000)
        self.reward_history = deque(maxlen=1000)
        self.regret_history = []
        
        # User-specific bandits (contextual)
        self.user_bandits = {}
        
        # Time-aware parameters
        self.time_decay_factor = 0.95
        self.exploration_factor = 2.0
        
        # Current algorithm
        self.current_algorithm = 'ucb1'
        
        self.logger.info(f"Multi-armed bandit optimizer initialized with {len(self.strategies)} strategies")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger('BanditOptimizer')
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    def select_strategy(self, user_id: str = None, context: Dict[str, Any] = None, 
                       algorithm: str = None) -> Dict[str, Any]:
        """
        Select optimal strategy using specified bandit algorithm
        
        Args:
            user_id: User identifier for personalized selection
            context: Context features for contextual bandits
            algorithm: Bandit algorithm to use
            
        Returns:
            Strategy selection result
        """
        try:
            # Use specified algorithm or default
            algorithm = algorithm or self.current_algorithm
            
            if algorithm not in self.bandit_algorithms:
                raise ValueError(f"Unknown bandit algorithm: {algorithm}")
            
            # Context-aware selection
            if context:
                self.context_features[user_id or 'global'] = context
            
            # Select strategy using bandit algorithm
            selection_result = self.bandit_algorithms[algorithm](user_id, context)
            
            # Record selection
            selection_record = {
                'strategy': selection_result['strategy'],
                'algorithm': algorithm,
                'user_id': user_id,
                'context': context,
                'timestamp': datetime.now().isoformat(),
                'confidence': selection_result.get('confidence', 0),
                'exploration_factor': selection_result.get('exploration_factor', 0)
            }
            
            self.selection_history.append(selection_record)
            
            # Update pull count
            self.strategy_stats[selection_result['strategy']]['pulls'] += 1
            self.strategy_stats[selection_result['strategy']]['last_selected'] = datetime.now()
            
            self.logger.info(f"Selected strategy: {selection_result['strategy']} using {algorithm}")
            return selection_result
            
        except Exception as e:
            self.logger.error(f"Error selecting strategy: {str(e)}")
            # Fallback to random selection
            return {
                'strategy': np.random.choice(self.strategies),
                'algorithm': 'random_fallback',
                'confidence': 0.1,
                'error': str(e)
            }
    
    def _epsilon_greedy(self, user_id: str = None, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Epsilon-greedy strategy selection"""
        # Exploration vs exploitation
        if np.random.random() < self.epsilon:
            # Explore: random strategy
            strategy = np.random.choice(self.strategies)
            exploration_factor = 1.0
        else:
            # Exploit: best strategy
            best_strategy = max(
                self.strategies,
                key=lambda s: self.strategy_stats[s]['average_reward']
            )
            strategy = best_strategy
            exploration_factor = 0.0
        
        return {
            'strategy': strategy,
            'algorithm': 'epsilon_greedy',
            'confidence': 1.0 - self.epsilon if exploration_factor == 0 else self.epsilon,
            'exploration_factor': exploration_factor,
            'expected_reward': self.strategy_stats[strategy]['average_reward']
        }
    
    def _ucb1(self, user_id: str = None, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Upper Confidence Bound (UCB1) strategy selection"""
        total_pulls = sum(stats['pulls'] for stats in self.strategy_stats.values())
        
        if total_pulls == 0:
            # No data yet, select randomly
            strategy = np.random.choice(self.strategies)
            confidence_bound = float('inf')
        else:
            ucb_values = {}
            
            for strategy in self.strategies:
                stats = self.strategy_stats[strategy]
                
                if stats['pulls'] == 0:
                    # Unselected strategy gets infinite UCB
                    ucb_values[strategy] = float('inf')
                else:
                    # UCB1 formula
                    average_reward = stats['average_reward']
                    confidence_interval = math.sqrt(
                        (self.exploration_factor * math.log(total_pulls)) / stats['pulls']
                    )
                    ucb_values[strategy] = average_reward + confidence_interval
                    stats['confidence_bound'] = confidence_interval
            
            # Select strategy with highest UCB
            strategy = max(ucb_values.keys(), key=lambda s: ucb_values[s])
            confidence_bound = ucb_values[strategy]
        
        return {
            'strategy': strategy,
            'algorithm': 'ucb1',
            'confidence': min(confidence_bound / 2, 1.0),  # Normalize
            'exploration_factor': self.exploration_factor,
            'ucb_value': confidence_bound if confidence_bound != float('inf') else 999,
            'total_pulls': total_pulls
        }
    
    def _thompson_sampling(self, user_id: str = None, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Thompson Sampling strategy selection using Beta distribution"""
        samples = {}
        
        for strategy in self.strategies:
            stats = self.strategy_stats[strategy]
            # Sample from Beta distribution
            sample = np.random.beta(stats['beta_a'], stats['beta_b'])
            samples[strategy] = sample
        
        # Select strategy with highest sample
        strategy = max(samples.keys(), key=lambda s: samples[s])
        sample_value = samples[strategy]
        
        return {
            'strategy': strategy,
            'algorithm': 'thompson_sampling',
            'confidence': sample_value,
            'exploration_factor': self.strategy_stats[strategy]['beta_b'] / (
                self.strategy_stats[strategy]['beta_a'] + self.strategy_stats[strategy]['beta_b']
            ),
            'sample_value': sample_value,
            'beta_params': {
                'alpha': self.strategy_stats[strategy]['beta_a'],
                'beta': self.strategy_stats[strategy]['beta_b']
            }
        }
    
    def _linucb(self, user_id: str = None, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """LinUCB (Linear Upper Confidence Bound) for contextual bandits"""
        if not context:
            # Fallback to UCB1 if no context
            return self._ucb1(user_id, context)
        
        # Convert context to feature vector
        feature_vector = self._context_to_features(context)
        
        # Initialize models if needed
        if not self.strategy_models:
            feature_dim = len(feature_vector)
            for strategy in self.strategies:
                self.strategy_models[strategy] = {
                    'A': np.identity(feature_dim),  # Design matrix
                    'b': np.zeros(feature_dim),     # Response vector
                    'theta': np.zeros(feature_dim), # Parameter estimate
                    'predictions': []
                }
        
        # Compute UCB for each strategy
        ucb_values = {}
        
        for strategy in self.strategies:
            model = self.strategy_models[strategy]
            
            try:
                # Compute confidence bound
                A_inv = np.linalg.inv(model['A'])
                theta = A_inv @ model['b']
                
                # Predicted reward
                predicted_reward = theta @ feature_vector
                
                # Confidence bound
                confidence_bound = self.alpha * math.sqrt(
                    feature_vector @ A_inv @ feature_vector
                )
                
                # UCB value
                ucb_values[strategy] = predicted_reward + confidence_bound
                
                # Update model parameters
                model['theta'] = theta
                model['predictions'].append(predicted_reward)
                
            except np.linalg.LinAlgError:
                # Singular matrix, use small random value
                ucb_values[strategy] = np.random.random() * 0.1
        
        # Select strategy with highest UCB
        strategy = max(ucb_values.keys(), key=lambda s: ucb_values[s])
        ucb_value = ucb_values[strategy]
        
        return {
            'strategy': strategy,
            'algorithm': 'linucb',
            'confidence': min(ucb_value, 1.0),
            'exploration_factor': self.alpha,
            'ucb_value': ucb_value,
            'context_features': feature_vector.tolist(),
            'predicted_reward': self.strategy_models[strategy]['theta'] @ feature_vector
        }
    
    def _context_to_features(self, context: Dict[str, Any]) -> np.ndarray:
        """Convert context dictionary to feature vector"""
        features = []
        
        # Time features
        current_hour = datetime.now().hour
        features.extend([
            current_hour / 24,  # Normalized hour
            1.0 if 9 <= current_hour <= 17 else 0.0,  # Business hours
            1.0 if current_hour >= 18 or current_hour <= 6 else 0.0  # Evening/night
        ])
        
        # Device features
        device_type = context.get('device_type', 'unknown')
        features.extend([
            1.0 if device_type == 'mobile' else 0.0,
            1.0 if device_type == 'desktop' else 0.0,
            1.0 if device_type == 'tablet' else 0.0
        ])
        
        # User activity features
        features.extend([
            min(context.get('session_length', 0) / 3600, 1.0),  # Normalized session length
            min(context.get('page_views', 0) / 100, 1.0),       # Normalized page views
            context.get('engagement_score', 0.5)                 # Engagement score
        ])
        
        # Content preference features
        preferred_categories = context.get('preferred_categories', {})
        features.extend([
            min(preferred_categories.get('entertainment', 0) / 10, 1.0),
            min(preferred_categories.get('education', 0) / 10, 1.0),
            min(preferred_categories.get('news', 0) / 10, 1.0)
        ])
        
        # Bias term
        features.append(1.0)
        
        return np.array(features)
    
    def update_reward(self, strategy: str, reward: float, user_id: str = None, 
                     context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Update strategy statistics with observed reward
        
        Args:
            strategy: Strategy that was used
            reward: Observed reward (e.g., engagement score, click-through rate)
            user_id: User identifier
            context: Context features used
            
        Returns:
            Update statistics
        """
        try:
            if strategy not in self.strategy_stats:
                raise ValueError(f"Unknown strategy: {strategy}")
            
            stats = self.strategy_stats[strategy]
            
            # Apply time decay to existing rewards
            if stats['rewards']:
                decayed_rewards = [r * self.time_decay_factor for r in stats['rewards']]
                stats['rewards'] = decayed_rewards
            
            # Add new reward
            stats['rewards'].append(reward)
            stats['cumulative_reward'] += reward
            
            # Update average reward
            if stats['rewards']:
                stats['average_reward'] = np.mean(stats['rewards'])
            
            # Update Thompson Sampling parameters
            if reward > 0.5:  # Success threshold
                stats['beta_a'] += 1
            else:
                stats['beta_b'] += 1
            
            # Update LinUCB model if context is available
            if context and self.strategy_models:
                feature_vector = self._context_to_features(context)
                model = self.strategy_models[strategy]
                
                # Update design matrix and response vector
                model['A'] += np.outer(feature_vector, feature_vector)
                model['b'] += reward * feature_vector
            
            # Record reward
            reward_record = {
                'strategy': strategy,
                'reward': reward,
                'user_id': user_id,
                'context': context,
                'timestamp': datetime.now().isoformat(),
                'cumulative_pulls': stats['pulls']
            }
            
            self.reward_history.append(reward_record)
            
            # Calculate regret (simple version)
            best_average = max(s['average_reward'] for s in self.strategy_stats.values())
            regret = best_average - stats['average_reward']
            self.regret_history.append(regret)
            
            update_stats = {
                'strategy': strategy,
                'reward': reward,
                'average_reward': stats['average_reward'],
                'total_pulls': stats['pulls'],
                'regret': regret,
                'thompson_params': {
                    'beta_a': stats['beta_a'],
                    'beta_b': stats['beta_b']
                }
            }
            
            self.logger.info(f"Updated reward for {strategy}: {reward:.3f} (avg: {stats['average_reward']:.3f})")
            return update_stats
            
        except Exception as e:
            self.logger.error(f"Error updating reward: {str(e)}")
            return {'error': str(e)}
    
    def get_strategy_rankings(self) -> List[Dict[str, Any]]:
        """
        Get current strategy rankings based on performance
        
        Returns:
            List of strategies ranked by performance
        """
        try:
            rankings = []
            
            for strategy in self.strategies:
                stats = self.strategy_stats[strategy]
                
                # Calculate various metrics
                ranking_data = {
                    'strategy': strategy,
                    'average_reward': stats['average_reward'],
                    'total_pulls': stats['pulls'],
                    'cumulative_reward': stats['cumulative_reward'],
                    'confidence_bound': stats['confidence_bound'],
                    'last_selected': stats['last_selected'].isoformat() if stats['last_selected'] else None,
                    'win_rate': (stats['beta_a'] - 1) / max(stats['beta_a'] + stats['beta_b'] - 2, 1),
                    'exploration_priority': stats['beta_b'] / max(stats['beta_a'] + stats['beta_b'], 1)
                }
                
                # Add recent performance (last 10 selections)
                if len(stats['rewards']) >= 10:
                    ranking_data['recent_performance'] = np.mean(stats['rewards'][-10:])
                else:
                    ranking_data['recent_performance'] = stats['average_reward']
                
                rankings.append(ranking_data)
            
            # Sort by average reward (descending)
            rankings.sort(key=lambda x: x['average_reward'], reverse=True)
            
            # Add rank information
            for i, ranking in enumerate(rankings):
                ranking['rank'] = i + 1
                ranking['rank_percentile'] = (len(rankings) - i) / len(rankings)
            
            return rankings
            
        except Exception as e:
            self.logger.error(f"Error getting strategy rankings: {str(e)}")
            return []
    
    def analyze_regret(self) -> Dict[str, Any]:
        """
        Analyze regret accumulation over time
        
        Returns:
            Regret analysis results
        """
        try:
            if not self.regret_history:
                return {'error': 'No regret data available'}
            
            regret_array = np.array(self.regret_history)
            cumulative_regret = np.cumsum(regret_array)
            
            analysis = {
                'total_regret': float(cumulative_regret[-1]),
                'average_regret': float(np.mean(regret_array)),
                'regret_trend': self._calculate_trend(cumulative_regret),
                'regret_reduction_rate': self._calculate_regret_reduction(),
                'optimal_strategy_percentage': self._calculate_optimal_selection_rate(),
                'exploration_vs_exploitation': self._analyze_exploration_exploitation(),
                'regret_statistics': {
                    'min': float(np.min(regret_array)),
                    'max': float(np.max(regret_array)),
                    'std': float(np.std(regret_array)),
                    'median': float(np.median(regret_array))
                }
            }
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error analyzing regret: {str(e)}")
            return {'error': str(e)}
    
    def _calculate_trend(self, cumulative_regret: np.ndarray) -> str:
        """Calculate regret trend (increasing, decreasing, stable)"""
        if len(cumulative_regret) < 10:
            return 'insufficient_data'
        
        recent_slope = np.polyfit(range(-10, 0), cumulative_regret[-10:], 1)[0]
        
        if recent_slope > 0.1:
            return 'increasing'
        elif recent_slope < -0.1:
            return 'decreasing'
        else:
            return 'stable'
    
    def _calculate_regret_reduction(self) -> float:
        """Calculate rate of regret reduction"""
        if len(self.regret_history) < 20:
            return 0.0
        
        first_half = np.mean(self.regret_history[:len(self.regret_history)//2])
        second_half = np.mean(self.regret_history[len(self.regret_history)//2:])
        
        return float((first_half - second_half) / first_half) if first_half > 0 else 0.0
    
    def _calculate_optimal_selection_rate(self) -> float:
        """Calculate percentage of optimal strategy selections"""
        if not self.selection_history:
            return 0.0
        
        # Find current best strategy
        best_strategy = max(
            self.strategies,
            key=lambda s: self.strategy_stats[s]['average_reward']
        )
        
        optimal_selections = sum(
            1 for record in self.selection_history 
            if record['strategy'] == best_strategy
        )
        
        return optimal_selections / len(self.selection_history)
    
    def _analyze_exploration_exploitation(self) -> Dict[str, float]:
        """Analyze exploration vs exploitation balance"""
        if not self.selection_history:
            return {'exploration': 0.0, 'exploitation': 0.0}
        
        exploration_count = sum(
            1 for record in self.selection_history 
            if record.get('exploration_factor', 0) > 0.5
        )
        
        exploration_rate = exploration_count / len(self.selection_history)
        
        return {
            'exploration': exploration_rate,
            'exploitation': 1.0 - exploration_rate
        }
    
    def optimize_parameters(self, optimization_data: List[Dict]) -> Dict[str, Any]:
        """
        Optimize bandit algorithm parameters using historical data
        
        Args:
            optimization_data: Historical performance data
            
        Returns:
            Optimization results
        """
        try:
            optimization_results = {}
            
            # Optimize epsilon for epsilon-greedy
            best_epsilon = self.epsilon
            best_performance = 0
            
            for epsilon in [0.05, 0.1, 0.15, 0.2, 0.25]:
                performance = self._evaluate_epsilon_greedy(optimization_data, epsilon)
                if performance > best_performance:
                    best_performance = performance
                    best_epsilon = epsilon
            
            optimization_results['epsilon_greedy'] = {
                'best_epsilon': best_epsilon,
                'performance': best_performance
            }
            
            # Optimize alpha for LinUCB
            best_alpha = self.alpha
            best_performance = 0
            
            for alpha in [0.1, 0.5, 1.0, 1.5, 2.0]:
                performance = self._evaluate_linucb(optimization_data, alpha)
                if performance > best_performance:
                    best_performance = performance
                    best_alpha = alpha
            
            optimization_results['linucb'] = {
                'best_alpha': best_alpha,
                'performance': best_performance
            }
            
            # Optimize exploration factor for UCB1
            best_factor = self.exploration_factor
            best_performance = 0
            
            for factor in [1.0, 1.5, 2.0, 2.5, 3.0]:
                performance = self._evaluate_ucb1(optimization_data, factor)
                if performance > best_performance:
                    best_performance = performance
                    best_factor = factor
            
            optimization_results['ucb1'] = {
                'best_exploration_factor': best_factor,
                'performance': best_performance
            }
            
            # Update parameters
            self.epsilon = best_epsilon
            self.alpha = best_alpha
            self.exploration_factor = best_factor
            
            self.logger.info(f"Optimized parameters: epsilon={best_epsilon}, alpha={best_alpha}, exploration={best_factor}")
            return optimization_results
            
        except Exception as e:
            self.logger.error(f"Error optimizing parameters: {str(e)}")
            return {'error': str(e)}
    
    def _evaluate_epsilon_greedy(self, data: List[Dict], epsilon: float) -> float:
        """Evaluate epsilon-greedy performance with given epsilon"""
        # Simplified evaluation - would run full simulation in practice
        exploration_benefit = epsilon * 0.5  # Benefit from exploration
        exploitation_loss = epsilon * 0.3    # Loss from not exploiting
        return exploration_benefit - exploitation_loss
    
    def _evaluate_linucb(self, data: List[Dict], alpha: float) -> float:
        """Evaluate LinUCB performance with given alpha"""
        # Simplified evaluation
        return 0.8 - abs(alpha - 1.0) * 0.2  # Peak at alpha=1.0
    
    def _evaluate_ucb1(self, data: List[Dict], exploration_factor: float) -> float:
        """Evaluate UCB1 performance with given exploration factor"""
        # Simplified evaluation
        return 0.9 - abs(exploration_factor - 2.0) * 0.1  # Peak at factor=2.0
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        try:
            stats = {
                'algorithms': list(self.bandit_algorithms.keys()),
                'strategies': self.strategies,
                'current_algorithm': self.current_algorithm,
                'parameters': {
                    'epsilon': self.epsilon,
                    'alpha': self.alpha,
                    'exploration_factor': self.exploration_factor,
                    'time_decay_factor': self.time_decay_factor
                },
                'performance': {
                    'total_selections': len(self.selection_history),
                    'total_rewards': len(self.reward_history),
                    'average_regret': float(np.mean(self.regret_history)) if self.regret_history else 0,
                    'total_regret': float(np.sum(self.regret_history)) if self.regret_history else 0
                },
                'strategy_statistics': {}
            }
            
            # Strategy-specific statistics
            for strategy, strategy_stats in self.strategy_stats.items():
                stats['strategy_statistics'][strategy] = {
                    'pulls': strategy_stats['pulls'],
                    'average_reward': strategy_stats['average_reward'],
                    'cumulative_reward': strategy_stats['cumulative_reward'],
                    'win_rate': (strategy_stats['beta_a'] - 1) / max(strategy_stats['beta_a'] + strategy_stats['beta_b'] - 2, 1),
                    'last_selected': strategy_stats['last_selected'].isoformat() if strategy_stats['last_selected'] else None
                }
            
            # Algorithm usage
            algorithm_usage = {}
            for record in self.selection_history:
                algo = record['algorithm']
                algorithm_usage[algo] = algorithm_usage.get(algo, 0) + 1
            
            stats['algorithm_usage'] = algorithm_usage
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting system stats: {str(e)}")
            return {'error': str(e)}

def main():
    """Demonstration of multi-armed bandit optimizer"""
    # Initialize bandit optimizer
    bandit = MultiArmedBanditOptimizer()
    
    # Simulate strategy selections and rewards
    print("=== Multi-Armed Bandit Optimization Demo ===\n")
    
    for i in range(100):
        # Select strategy
        context = {
            'device_type': np.random.choice(['mobile', 'desktop', 'tablet']),
            'session_length': np.random.exponential(1800),  # Average 30 min
            'engagement_score': np.random.beta(2, 3)
        }
        
        selection = bandit.select_strategy(
            user_id=f"user_{i % 10}",
            context=context,
            algorithm='ucb1'
        )
        
        # Simulate reward (some strategies perform better)
        strategy_performance = {
            'weighted_hybrid': 0.7,
            'ensemble_hybrid': 0.65,
            'ucb1': 0.6,
            'switching_hybrid': 0.55,
            'mixed_hybrid': 0.5
        }
        
        base_reward = strategy_performance.get(selection['strategy'], 0.4)
        noise = np.random.normal(0, 0.1)
        reward = np.clip(base_reward + noise, 0, 1)
        
        # Update with reward
        bandit.update_reward(selection['strategy'], reward, f"user_{i % 10}", context)
    
    # Get strategy rankings
    rankings = bandit.get_strategy_rankings()
    print("Strategy Rankings:")
    for rank in rankings[:5]:
        print(f"  {rank['rank']}. {rank['strategy']}: {rank['average_reward']:.3f} avg reward, {rank['total_pulls']} pulls")
    
    # Analyze regret
    regret_analysis = bandit.analyze_regret()
    print(f"\nRegret Analysis:")
    print(f"  Total Regret: {regret_analysis.get('total_regret', 0):.3f}")
    print(f"  Average Regret: {regret_analysis.get('average_regret', 0):.3f}")
    print(f"  Optimal Selection Rate: {regret_analysis.get('optimal_strategy_percentage', 0):.1%}")
    
    # System statistics
    stats = bandit.get_system_stats()
    print(f"\nSystem Statistics:")
    print(f"  Total Selections: {stats['performance']['total_selections']}")
    print(f"  Current Algorithm: {stats['current_algorithm']}")
    print(f"  Parameters: ε={stats['parameters']['epsilon']}, α={stats['parameters']['alpha']}")

if __name__ == "__main__":
    main()