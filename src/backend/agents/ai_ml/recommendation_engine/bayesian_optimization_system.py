"""
Advanced Bayesian Optimization System
Statistical optimization of recommendation system parameters using Gaussian Processes
"""

import numpy as np
from typing import Dict, List, Tuple, Optional, Any, Union, Callable
import json
import os
from datetime import datetime
from scipy.optimize import minimize
from scipy.stats import norm
from sklearn.gaussian_process import GaussianProcessRegressor
from sklearn.gaussian_process.kernels import RBF, ConstantKernel, Matern, WhiteKernel
from sklearn.preprocessing import StandardScaler
import warnings
import logging

warnings.filterwarnings('ignore')

class BayesianOptimizationSystem:
    """
    Advanced Bayesian optimization for recommendation system parameter tuning
    Uses Gaussian Processes with acquisition functions for efficient optimization
    """
    
    def __init__(self):
        self.logger = self._setup_logging()
        
        # Gaussian Process models for different objectives
        self.gp_models = {}
        self.parameter_history = []
        self.objective_history = {}
        
        # Parameter spaces for optimization
        self.parameter_spaces = {
            'collaborative_filtering': {
                'n_factors': (10, 200),
                'learning_rate': (0.001, 0.1),
                'regularization': (0.001, 1.0),
                'n_epochs': (10, 100),
                'similarity_threshold': (0.1, 0.9)
            },
            'content_based': {
                'tfidf_max_features': (100, 10000),
                'similarity_threshold': (0.1, 0.9),
                'feature_weights_textual': (0.1, 0.8),
                'feature_weights_visual': (0.1, 0.8),
                'feature_weights_audio': (0.1, 0.8),
                'pca_components': (10, 200)
            },
            'hybrid_system': {
                'weight_collaborative': (0.1, 0.8),
                'weight_content_based': (0.1, 0.8),
                'weight_popularity': (0.05, 0.3),
                'weight_context': (0.05, 0.3),
                'ensemble_alpha': (0.1, 10.0),
                'switching_threshold': (0.1, 0.9)
            },
            'bandit_optimizer': {
                'epsilon': (0.01, 0.5),
                'ucb_exploration_factor': (0.5, 5.0),
                'linucb_alpha': (0.1, 5.0),
                'thompson_beta_prior': (0.5, 5.0),
                'time_decay_factor': (0.8, 0.99)
            }
        }
        
        # Acquisition functions
        self.acquisition_functions = {
            'expected_improvement': self._expected_improvement,
            'upper_confidence_bound': self._upper_confidence_bound,
            'probability_improvement': self._probability_improvement,
            'entropy_search': self._entropy_search
        }
        
        # Optimization objectives
        self.objectives = [
            'precision_at_10',
            'recall_at_10',
            'mean_reciprocal_rank',
            'diversity_score',
            'coverage_score',
            'novelty_score'
        ]
        
        # GP kernels
        self.kernels = {
            'rbf': ConstantKernel(1.0) * RBF(1.0),
            'matern32': ConstantKernel(1.0) * Matern(length_scale=1.0, nu=1.5),
            'matern52': ConstantKernel(1.0) * Matern(length_scale=1.0, nu=2.5),
            'rbf_noise': ConstantKernel(1.0) * RBF(1.0) + WhiteKernel(1e-3)
        }
        
        # Optimization settings
        self.n_initial_points = 10
        self.n_optimization_iterations = 50
        self.acquisition_function = 'expected_improvement'
        self.kernel_type = 'matern52'
        
        # Multi-objective optimization
        self.pareto_frontier = []
        self.hypervolume_history = []
        
        # Parameter scalers
        self.parameter_scalers = {}
        
        self.logger.info("Bayesian optimization system initialized")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger('BayesianOptimization')
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
            logger.setLevel(logging.INFO)
        return logger
    
    def optimize_parameters(self, component: str, objective_function: Callable,
                          n_iterations: int = None, acquisition_func: str = None) -> Dict[str, Any]:
        """
        Optimize parameters for a recommendation system component
        
        Args:
            component: Component to optimize ('collaborative_filtering', 'content_based', etc.)
            objective_function: Function to evaluate parameter configurations
            n_iterations: Number of optimization iterations
            acquisition_func: Acquisition function to use
            
        Returns:
            Optimization results
        """
        try:
            if component not in self.parameter_spaces:
                raise ValueError(f"Unknown component: {component}")
            
            n_iterations = n_iterations or self.n_optimization_iterations
            acquisition_func = acquisition_func or self.acquisition_function
            
            # Initialize parameter space
            param_space = self.parameter_spaces[component]
            param_names = list(param_space.keys())
            param_bounds = [param_space[name] for name in param_names]
            
            # Initialize scaler for this component
            if component not in self.parameter_scalers:
                self.parameter_scalers[component] = StandardScaler()
            
            # Generate initial random points
            initial_params = self._generate_initial_points(param_bounds)
            initial_objectives = []
            
            self.logger.info(f"Evaluating {len(initial_params)} initial points for {component}")
            
            for params in initial_params:
                param_dict = dict(zip(param_names, params))
                try:
                    objective_value = objective_function(param_dict)
                    initial_objectives.append(objective_value)
                    
                    # Store evaluation
                    self.parameter_history.append({
                        'component': component,
                        'parameters': param_dict,
                        'objective': objective_value,
                        'timestamp': datetime.now().isoformat(),
                        'iteration': 'initial'
                    })
                    
                except Exception as e:
                    self.logger.warning(f"Error evaluating initial point: {str(e)}")
                    initial_objectives.append(0.0)  # Fallback value
            
            # Initialize Gaussian Process
            X = np.array(initial_params)
            y = np.array(initial_objectives)
            
            # Normalize parameters
            X_scaled = self.parameter_scalers[component].fit_transform(X)
            
            # Create GP model
            kernel = self.kernels[self.kernel_type]
            gp = GaussianProcessRegressor(
                kernel=kernel,
                alpha=1e-6,
                normalize_y=True,
                n_restarts_optimizer=5,
                random_state=42
            )
            
            self.gp_models[component] = gp
            
            # Bayesian optimization loop
            best_objective = np.max(y)
            best_params = initial_params[np.argmax(y)]
            
            self.logger.info(f"Starting Bayesian optimization for {component}")
            
            for iteration in range(n_iterations):
                # Fit GP model
                gp.fit(X_scaled, y)
                
                # Optimize acquisition function
                next_params = self._optimize_acquisition_function(
                    gp, X_scaled, y, param_bounds, acquisition_func
                )
                
                # Evaluate objective at new point
                param_dict = dict(zip(param_names, next_params))
                try:
                    objective_value = objective_function(param_dict)
                except Exception as e:
                    self.logger.warning(f"Error in iteration {iteration}: {str(e)}")
                    objective_value = 0.0
                
                # Update data
                X = np.vstack([X, next_params])
                y = np.append(y, objective_value)
                X_scaled = self.parameter_scalers[component].fit_transform(X)
                
                # Update best result
                if objective_value > best_objective:
                    best_objective = objective_value
                    best_params = next_params
                    self.logger.info(f"New best objective: {best_objective:.4f}")
                
                # Store evaluation
                self.parameter_history.append({
                    'component': component,
                    'parameters': param_dict,
                    'objective': objective_value,
                    'timestamp': datetime.now().isoformat(),
                    'iteration': iteration + 1,
                    'is_improvement': objective_value > best_objective
                })
                
                # Early stopping check
                if len(y) > 20 and np.std(y[-10:]) < 0.001:
                    self.logger.info(f"Early stopping at iteration {iteration} (convergence)")
                    break
            
            # Prepare results
            best_param_dict = dict(zip(param_names, best_params))
            
            results = {
                'component': component,
                'best_parameters': best_param_dict,
                'best_objective': float(best_objective),
                'optimization_iterations': len(self.parameter_history),
                'convergence_iterations': iteration + 1,
                'acquisition_function': acquisition_func,
                'kernel_type': self.kernel_type,
                'improvement_over_baseline': self._calculate_improvement(y),
                'parameter_sensitivity': self._analyze_parameter_sensitivity(component, X, y, param_names)
            }
            
            # Store objective history
            if component not in self.objective_history:
                self.objective_history[component] = []
            self.objective_history[component].extend(y.tolist())
            
            self.logger.info(f"Optimization completed for {component}: {best_objective:.4f}")
            return results
            
        except Exception as e:
            self.logger.error(f"Error in parameter optimization: {str(e)}")
            return {'error': str(e)}
    
    def multi_objective_optimization(self, component: str, objective_functions: Dict[str, Callable],
                                   n_iterations: int = None) -> Dict[str, Any]:
        """
        Multi-objective Bayesian optimization using Pareto efficiency
        
        Args:
            component: Component to optimize
            objective_functions: Dictionary of objective functions
            n_iterations: Number of optimization iterations
            
        Returns:
            Multi-objective optimization results
        """
        try:
            if component not in self.parameter_spaces:
                raise ValueError(f"Unknown component: {component}")
            
            n_iterations = n_iterations or self.n_optimization_iterations
            param_space = self.parameter_spaces[component]
            param_names = list(param_space.keys())
            param_bounds = [param_space[name] for name in param_names]
            
            objective_names = list(objective_functions.keys())
            
            # Generate initial points
            initial_params = self._generate_initial_points(param_bounds, n_points=15)
            initial_objectives = []
            
            self.logger.info(f"Multi-objective optimization for {component} with {len(objective_names)} objectives")
            
            # Evaluate initial points
            for params in initial_params:
                param_dict = dict(zip(param_names, params))
                objectives = []
                
                for obj_name, obj_func in objective_functions.items():
                    try:
                        obj_value = obj_func(param_dict)
                        objectives.append(obj_value)
                    except Exception as e:
                        self.logger.warning(f"Error evaluating {obj_name}: {str(e)}")
                        objectives.append(0.0)
                
                initial_objectives.append(objectives)
            
            X = np.array(initial_params)
            Y = np.array(initial_objectives)  # Multiple objectives
            
            # Create GP models for each objective
            gp_models = {}
            for i, obj_name in enumerate(objective_names):
                kernel = self.kernels[self.kernel_type]
                gp_models[obj_name] = GaussianProcessRegressor(
                    kernel=kernel,
                    alpha=1e-6,
                    normalize_y=True,
                    n_restarts_optimizer=3,
                    random_state=42
                )
            
            # Multi-objective optimization loop
            pareto_front = []
            hypervolume_values = []
            
            for iteration in range(n_iterations):
                # Fit GP models
                for i, (obj_name, gp) in enumerate(gp_models.items()):
                    gp.fit(X, Y[:, i])
                
                # Multi-objective acquisition function (Expected Hypervolume Improvement)
                next_params = self._optimize_multi_objective_acquisition(
                    gp_models, X, Y, param_bounds
                )
                
                # Evaluate objectives at new point
                param_dict = dict(zip(param_names, next_params))
                new_objectives = []
                
                for obj_name, obj_func in objective_functions.items():
                    try:
                        obj_value = obj_func(param_dict)
                        new_objectives.append(obj_value)
                    except Exception as e:
                        self.logger.warning(f"Error in iteration {iteration}: {str(e)}")
                        new_objectives.append(0.0)
                
                # Update data
                X = np.vstack([X, next_params])
                Y = np.vstack([Y, new_objectives])
                
                # Update Pareto frontier
                pareto_front = self._update_pareto_frontier(X, Y)
                
                # Calculate hypervolume
                hypervolume = self._calculate_hypervolume(Y)
                hypervolume_values.append(hypervolume)
                
                if iteration % 10 == 0:
                    self.logger.info(f"Iteration {iteration}: Pareto front size = {len(pareto_front)}")
            
            # Analyze results
            results = {
                'component': component,
                'pareto_frontier': pareto_front,
                'hypervolume_history': hypervolume_values,
                'final_hypervolume': hypervolume_values[-1] if hypervolume_values else 0,
                'n_pareto_solutions': len(pareto_front),
                'objective_names': objective_names,
                'optimization_iterations': n_iterations,
                'convergence_analysis': self._analyze_convergence(hypervolume_values),
                'objective_trade_offs': self._analyze_objective_tradeoffs(pareto_front, objective_names)
            }
            
            self.pareto_frontier = pareto_front
            self.hypervolume_history = hypervolume_values
            
            self.logger.info(f"Multi-objective optimization completed: {len(pareto_front)} Pareto solutions")
            return results
            
        except Exception as e:
            self.logger.error(f"Error in multi-objective optimization: {str(e)}")
            return {'error': str(e)}
    
    def _generate_initial_points(self, param_bounds: List[Tuple[float, float]], n_points: int = None) -> np.ndarray:
        """Generate initial random points in parameter space"""
        n_points = n_points or self.n_initial_points
        n_dims = len(param_bounds)
        
        points = []
        for _ in range(n_points):
            point = []
            for low, high in param_bounds:
                if isinstance(low, int) and isinstance(high, int):
                    # Integer parameter
                    value = np.random.randint(low, high + 1)
                else:
                    # Continuous parameter
                    value = np.random.uniform(low, high)
                point.append(value)
            points.append(point)
        
        return np.array(points)
    
    def _optimize_acquisition_function(self, gp: GaussianProcessRegressor, X: np.ndarray, 
                                     y: np.ndarray, param_bounds: List[Tuple], 
                                     acquisition_func: str) -> np.ndarray:
        """Optimize acquisition function to find next point to evaluate"""
        acq_func = self.acquisition_functions[acquisition_func]
        
        def objective(x):
            x_scaled = self.parameter_scalers[list(self.gp_models.keys())[-1]].transform([x])
            return -acq_func(gp, x_scaled, y)  # Minimize negative acquisition
        
        # Multiple random starts for global optimization
        best_x = None
        best_value = float('inf')
        
        for _ in range(10):
            # Random starting point
            x0 = [np.random.uniform(low, high) for low, high in param_bounds]
            
            try:
                result = minimize(
                    objective, x0,
                    bounds=param_bounds,
                    method='L-BFGS-B',
                    options={'maxiter': 100}
                )
                
                if result.fun < best_value:
                    best_value = result.fun
                    best_x = result.x
                    
            except Exception as e:
                continue
        
        return best_x if best_x is not None else x0
    
    def _expected_improvement(self, gp: GaussianProcessRegressor, X: np.ndarray, y: np.ndarray) -> float:
        """Expected Improvement acquisition function"""
        mu, sigma = gp.predict(X, return_std=True)
        sigma = sigma.reshape(-1, 1)
        
        # Current best value
        f_best = np.max(y)
        
        # Expected Improvement
        with np.errstate(divide='warn'):
            imp = mu - f_best
            Z = imp / sigma
            ei = imp * norm.cdf(Z) + sigma * norm.pdf(Z)
            ei[sigma == 0.0] = 0.0
            
        return ei[0] if ei.shape[0] == 1 else np.sum(ei)
    
    def _upper_confidence_bound(self, gp: GaussianProcessRegressor, X: np.ndarray, y: np.ndarray, 
                               kappa: float = 2.576) -> float:
        """Upper Confidence Bound acquisition function"""
        mu, sigma = gp.predict(X, return_std=True)
        return mu + kappa * sigma
    
    def _probability_improvement(self, gp: GaussianProcessRegressor, X: np.ndarray, y: np.ndarray) -> float:
        """Probability of Improvement acquisition function"""
        mu, sigma = gp.predict(X, return_std=True)
        f_best = np.max(y)
        
        with np.errstate(divide='warn'):
            Z = (mu - f_best) / sigma
            pi = norm.cdf(Z)
            
        return pi[0] if pi.shape[0] == 1 else np.sum(pi)
    
    def _entropy_search(self, gp: GaussianProcessRegressor, X: np.ndarray, y: np.ndarray) -> float:
        """Entropy Search acquisition function (simplified)"""
        mu, sigma = gp.predict(X, return_std=True)
        # Simplified entropy approximation
        entropy = 0.5 * np.log(2 * np.pi * np.e * sigma**2)
        return np.sum(entropy)
    
    def _optimize_multi_objective_acquisition(self, gp_models: Dict, X: np.ndarray, 
                                            Y: np.ndarray, param_bounds: List[Tuple]) -> np.ndarray:
        """Optimize multi-objective acquisition function"""
        def ehvi_objective(x):
            # Expected Hypervolume Improvement (simplified)
            x_reshaped = x.reshape(1, -1)
            predicted_objectives = []
            
            for gp in gp_models.values():
                mu, sigma = gp.predict(x_reshaped, return_std=True)
                # Sample from predictive distribution
                sample = np.random.normal(mu, sigma)
                predicted_objectives.append(sample[0])
            
            # Calculate hypervolume improvement (simplified)
            current_hv = self._calculate_hypervolume(Y)
            new_Y = np.vstack([Y, predicted_objectives])
            new_hv = self._calculate_hypervolume(new_Y)
            
            return -(new_hv - current_hv)  # Minimize negative improvement
        
        # Optimize with multiple starts
        best_x = None
        best_value = float('inf')
        
        for _ in range(5):
            x0 = [np.random.uniform(low, high) for low, high in param_bounds]
            
            try:
                result = minimize(
                    ehvi_objective, x0,
                    bounds=param_bounds,
                    method='L-BFGS-B',
                    options={'maxiter': 50}
                )
                
                if result.fun < best_value:
                    best_value = result.fun
                    best_x = result.x
                    
            except Exception:
                continue
        
        return best_x if best_x is not None else x0
    
    def _update_pareto_frontier(self, X: np.ndarray, Y: np.ndarray) -> List[Dict]:
        """Update Pareto frontier with new solutions"""
        pareto_indices = self._find_pareto_frontier(Y)
        pareto_solutions = []
        
        for idx in pareto_indices:
            solution = {
                'parameters': X[idx].tolist(),
                'objectives': Y[idx].tolist(),
                'dominated_count': 0,
                'crowding_distance': 0.0
            }
            pareto_solutions.append(solution)
        
        # Calculate crowding distances
        if len(pareto_solutions) > 2:
            for i, obj_idx in enumerate(range(Y.shape[1])):
                # Sort by objective value
                pareto_solutions.sort(key=lambda x: x['objectives'][obj_idx])
                
                # Set boundary solutions to maximum distance
                pareto_solutions[0]['crowding_distance'] = float('inf')
                pareto_solutions[-1]['crowding_distance'] = float('inf')
                
                # Calculate crowding distance for intermediate solutions
                obj_range = pareto_solutions[-1]['objectives'][obj_idx] - pareto_solutions[0]['objectives'][obj_idx]
                
                if obj_range > 0:
                    for j in range(1, len(pareto_solutions) - 1):
                        distance = (pareto_solutions[j + 1]['objectives'][obj_idx] - 
                                   pareto_solutions[j - 1]['objectives'][obj_idx]) / obj_range
                        pareto_solutions[j]['crowding_distance'] += distance
        
        return pareto_solutions
    
    def _find_pareto_frontier(self, Y: np.ndarray) -> List[int]:
        """Find indices of Pareto optimal solutions"""
        pareto_indices = []
        
        for i in range(Y.shape[0]):
            is_pareto = True
            
            for j in range(Y.shape[0]):
                if i != j:
                    # Check if j dominates i
                    if np.all(Y[j] >= Y[i]) and np.any(Y[j] > Y[i]):
                        is_pareto = False
                        break
            
            if is_pareto:
                pareto_indices.append(i)
        
        return pareto_indices
    
    def _calculate_hypervolume(self, Y: np.ndarray, reference_point: np.ndarray = None) -> float:
        """Calculate hypervolume indicator (simplified 2D case)"""
        if Y.shape[1] != 2:
            # Simplified hypervolume for >2 objectives
            return float(np.prod(np.max(Y, axis=0)))
        
        if reference_point is None:
            reference_point = np.zeros(Y.shape[1])
        
        # Sort points
        pareto_indices = self._find_pareto_frontier(Y)
        pareto_points = Y[pareto_indices]
        
        if len(pareto_points) == 0:
            return 0.0
        
        # Sort by first objective
        sorted_points = pareto_points[np.argsort(pareto_points[:, 0])]
        
        # Calculate hypervolume
        hypervolume = 0.0
        prev_x = reference_point[0]
        
        for point in sorted_points:
            width = point[0] - prev_x
            height = point[1] - reference_point[1]
            hypervolume += width * max(height, 0)
            prev_x = point[0]
        
        return hypervolume
    
    def _calculate_improvement(self, objectives: np.ndarray) -> Dict[str, float]:
        """Calculate improvement over baseline"""
        if len(objectives) < 5:
            return {'mean_improvement': 0.0, 'final_improvement': 0.0}
        
        baseline = np.mean(objectives[:5])  # First 5 evaluations as baseline
        final_value = np.max(objectives)
        mean_improvement = (np.mean(objectives[5:]) - baseline) / max(baseline, 1e-6)
        final_improvement = (final_value - baseline) / max(baseline, 1e-6)
        
        return {
            'mean_improvement': float(mean_improvement),
            'final_improvement': float(final_improvement),
            'baseline_value': float(baseline),
            'final_value': float(final_value)
        }
    
    def _analyze_parameter_sensitivity(self, component: str, X: np.ndarray, 
                                     y: np.ndarray, param_names: List[str]) -> Dict[str, float]:
        """Analyze parameter sensitivity using Sobol indices (simplified)"""
        if len(X) < 20:
            return {name: 0.0 for name in param_names}
        
        sensitivity = {}
        
        # Simple correlation-based sensitivity analysis
        for i, param_name in enumerate(param_names):
            param_values = X[:, i]
            correlation = np.corrcoef(param_values, y)[0, 1]
            sensitivity[param_name] = float(abs(correlation)) if not np.isnan(correlation) else 0.0
        
        return sensitivity
    
    def _analyze_convergence(self, hypervolume_history: List[float]) -> Dict[str, Any]:
        """Analyze convergence of multi-objective optimization"""
        if len(hypervolume_history) < 10:
            return {'converged': False, 'convergence_iteration': None}
        
        # Check for convergence (no significant improvement in last 20% of iterations)
        last_portion = int(0.2 * len(hypervolume_history))
        recent_values = hypervolume_history[-last_portion:]
        
        if len(recent_values) > 5:
            improvement_rate = (recent_values[-1] - recent_values[0]) / recent_values[0]
            converged = improvement_rate < 0.01  # Less than 1% improvement
        else:
            converged = False
        
        return {
            'converged': converged,
            'final_hypervolume': hypervolume_history[-1],
            'improvement_rate': improvement_rate if len(recent_values) > 5 else 0.0,
            'convergence_iteration': len(hypervolume_history) - last_portion if converged else None
        }
    
    def _analyze_objective_tradeoffs(self, pareto_front: List[Dict], objective_names: List[str]) -> Dict[str, Any]:
        """Analyze trade-offs between objectives on Pareto frontier"""
        if len(pareto_front) < 2 or len(objective_names) < 2:
            return {}
        
        tradeoffs = {}
        objectives_matrix = np.array([sol['objectives'] for sol in pareto_front])
        
        # Calculate correlation between objectives
        for i, obj1 in enumerate(objective_names):
            for j, obj2 in enumerate(objective_names):
                if i < j:
                    correlation = np.corrcoef(objectives_matrix[:, i], objectives_matrix[:, j])[0, 1]
                    tradeoffs[f"{obj1}_vs_{obj2}"] = {
                        'correlation': float(correlation) if not np.isnan(correlation) else 0.0,
                        'trade_off_strength': 'strong' if abs(correlation) > 0.7 else 'moderate' if abs(correlation) > 0.3 else 'weak'
                    }
        
        return tradeoffs
    
    def get_optimization_history(self, component: str = None) -> Dict[str, Any]:
        """Get optimization history for analysis"""
        try:
            if component:
                history = [h for h in self.parameter_history if h['component'] == component]
            else:
                history = self.parameter_history
            
            if not history:
                return {'error': 'No optimization history available'}
            
            # Analyze history
            analysis = {
                'total_evaluations': len(history),
                'components_optimized': list(set(h['component'] for h in history)),
                'best_results': {},
                'convergence_analysis': {},
                'parameter_importance': {}
            }
            
            # Best results by component
            for comp in analysis['components_optimized']:
                comp_history = [h for h in history if h['component'] == comp]
                best_result = max(comp_history, key=lambda x: x['objective'])
                
                analysis['best_results'][comp] = {
                    'best_objective': best_result['objective'],
                    'best_parameters': best_result['parameters'],
                    'iteration': best_result['iteration'],
                    'timestamp': best_result['timestamp']
                }
            
            return analysis
            
        except Exception as e:
            self.logger.error(f"Error getting optimization history: {str(e)}")
            return {'error': str(e)}
    
    def get_system_stats(self) -> Dict[str, Any]:
        """Get comprehensive system statistics"""
        try:
            stats = {
                'parameter_spaces': {comp: len(space) for comp, space in self.parameter_spaces.items()},
                'acquisition_functions': list(self.acquisition_functions.keys()),
                'objectives': self.objectives,
                'kernel_types': list(self.kernels.keys()),
                'current_settings': {
                    'n_initial_points': self.n_initial_points,
                    'n_optimization_iterations': self.n_optimization_iterations,
                    'acquisition_function': self.acquisition_function,
                    'kernel_type': self.kernel_type
                },
                'optimization_statistics': {
                    'total_evaluations': len(self.parameter_history),
                    'components_optimized': len(set(h['component'] for h in self.parameter_history)),
                    'gp_models_trained': len(self.gp_models),
                    'pareto_solutions': len(self.pareto_frontier)
                }
            }
            
            if self.objective_history:
                stats['objective_statistics'] = {}
                for component, objectives in self.objective_history.items():
                    stats['objective_statistics'][component] = {
                        'mean': float(np.mean(objectives)),
                        'std': float(np.std(objectives)),
                        'min': float(np.min(objectives)),
                        'max': float(np.max(objectives)),
                        'improvement': self._calculate_improvement(np.array(objectives))
                    }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting system stats: {str(e)}")
            return {'error': str(e)}

def main():
    """Demonstration of Bayesian optimization system"""
    # Initialize Bayesian optimizer
    bayes_opt = BayesianOptimizationSystem()
    
    # Example objective function for collaborative filtering
    def cf_objective(params):
        # Simulate objective evaluation (normally would train and evaluate model)
        base_score = 0.7
        
        # Add parameter-dependent performance
        score = base_score
        score += (params['n_factors'] - 100) * 0.001  # Prefer more factors
        score += (0.05 - abs(params['learning_rate'] - 0.01)) * 2  # Prefer lr around 0.01
        score -= params['regularization'] * 0.1  # Prefer less regularization
        
        # Add noise
        score += np.random.normal(0, 0.05)
        
        return np.clip(score, 0, 1)
    
    print("=== Bayesian Optimization Demo ===\n")
    
    # Single-objective optimization
    print("1. Single-objective optimization:")
    results = bayes_opt.optimize_parameters(
        'collaborative_filtering',
        cf_objective,
        n_iterations=20
    )
    
    print(f"Best parameters: {results.get('best_parameters', {})}")
    print(f"Best objective: {results.get('best_objective', 0):.4f}")
    print(f"Improvement: {results.get('improvement_over_baseline', {}).get('final_improvement', 0):.2%}")
    
    # Multi-objective optimization
    print("\n2. Multi-objective optimization:")
    
    def precision_objective(params):
        return cf_objective(params) + np.random.normal(0, 0.02)
    
    def diversity_objective(params):
        # Simulate diversity score (often trades off with precision)
        base = 0.6
        diversity_factor = params.get('regularization', 0.1) * 0.5  # More regularization = more diversity
        return np.clip(base + diversity_factor + np.random.normal(0, 0.03), 0, 1)
    
    multi_results = bayes_opt.multi_objective_optimization(
        'collaborative_filtering',
        {
            'precision': precision_objective,
            'diversity': diversity_objective
        },
        n_iterations=15
    )
    
    print(f"Pareto solutions found: {multi_results.get('n_pareto_solutions', 0)}")
    print(f"Final hypervolume: {multi_results.get('final_hypervolume', 0):.4f}")
    
    # System statistics
    stats = bayes_opt.get_system_stats()
    print(f"\n3. System Statistics:")
    print(f"Total evaluations: {stats['optimization_statistics']['total_evaluations']}")
    print(f"Components optimized: {stats['optimization_statistics']['components_optimized']}")

if __name__ == "__main__":
    main()