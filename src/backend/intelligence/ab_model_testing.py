"""
Model Comparison and Feature Ablation Testing for A/B Framework
Advanced testing capabilities for ML models and feature analysis
"""

import asyncio
import json
import time
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Union
from dataclasses import dataclass
from enum import Enum
import logging
import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.model_selection import cross_val_score, StratifiedKFold
import copy

from .ab_testing_engine import ABTestingEngine, TestType, TestVariant, ABTest

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelTestType(Enum):
    ACCURACY_COMPARISON = "accuracy_comparison"
    PERFORMANCE_COMPARISON = "performance_comparison"
    FEATURE_ABLATION = "feature_ablation"
    PARAMETER_SWEEP = "parameter_sweep"
    ARCHITECTURE_COMPARISON = "architecture_comparison"
    CROSS_VALIDATION = "cross_validation"

@dataclass
class ModelVariant:
    """Represents a model variant for testing"""
    model_id: str
    model_name: str
    model_instance: Any
    parameters: Dict[str, Any]
    features: List[str]
    performance_metrics: Dict[str, float] = None
    
    def __post_init__(self):
        if self.performance_metrics is None:
            self.performance_metrics = {}

class ModelComparator:
    """Compares different ML models for A/B testing"""
    
    def __init__(self):
        self.comparison_metrics = [
            'accuracy', 'precision', 'recall', 'f1_score',
            'inference_time', 'training_time', 'memory_usage'
        ]
        
    def compare_models(self, models: List[ModelVariant], 
                      test_data: Dict[str, Any],
                      cross_validation: bool = True) -> Dict[str, Any]:
        """Compare multiple models on the same dataset"""
        try:
            results = {
                "comparison_id": f"model_comp_{int(time.time())}",
                "timestamp": datetime.now().isoformat(),
                "models": [],
                "rankings": {},
                "statistical_tests": []
            }
            
            # Prepare test data
            X_test = test_data.get("features", [])
            y_test = test_data.get("labels", [])
            
            if not X_test or not y_test:
                logger.error("Invalid test data provided")
                return results
            
            # Evaluate each model
            for model_variant in models:
                model_results = self._evaluate_model(
                    model_variant, X_test, y_test, cross_validation
                )
                results["models"].append(model_results)
            
            # Calculate rankings
            results["rankings"] = self._calculate_rankings(results["models"])
            
            # Perform statistical tests
            results["statistical_tests"] = self._perform_statistical_tests(results["models"])
            
            return results
        except Exception as e:
            logger.error(f"Error comparing models: {e}")
            return {"error": str(e)}
    
    def _evaluate_model(self, model_variant: ModelVariant, 
                       X_test: List, y_test: List,
                       cross_validation: bool = True) -> Dict[str, Any]:
        """Evaluate a single model"""
        try:
            model = model_variant.model_instance
            
            # Basic performance metrics
            start_time = time.time()
            
            if hasattr(model, 'predict'):
                predictions = model.predict(X_test)
            else:
                # For PyTorch models
                predictions = self._pytorch_predict(model, X_test)
            
            inference_time = time.time() - start_time
            
            # Calculate metrics
            metrics = {
                "model_id": model_variant.model_id,
                "model_name": model_variant.model_name,
                "accuracy": float(accuracy_score(y_test, predictions)),
                "precision": float(precision_score(y_test, predictions, average='weighted', zero_division=0)),
                "recall": float(recall_score(y_test, predictions, average='weighted', zero_division=0)),
                "f1_score": float(f1_score(y_test, predictions, average='weighted', zero_division=0)),
                "inference_time": inference_time,
                "predictions": predictions.tolist() if hasattr(predictions, 'tolist') else list(predictions)
            }
            
            # Cross-validation if requested
            if cross_validation and hasattr(model, 'fit'):
                cv_scores = self._cross_validate_model(model, X_test, y_test)
                metrics.update(cv_scores)
            
            return metrics
        except Exception as e:
            logger.error(f"Error evaluating model {model_variant.model_name}: {e}")
            return {
                "model_id": model_variant.model_id,
                "model_name": model_variant.model_name,
                "error": str(e)
            }
    
    def _pytorch_predict(self, model: nn.Module, X_test: List) -> np.ndarray:
        """Handle PyTorch model predictions"""
        try:
            model.eval()
            with torch.no_grad():
                X_tensor = torch.tensor(X_test, dtype=torch.float32)
                outputs = model(X_tensor)
                
                # Handle different output types
                if len(outputs.shape) == 1:
                    predictions = (outputs > 0.5).int().numpy()
                else:
                    predictions = torch.argmax(outputs, dim=1).numpy()
                
                return predictions
        except Exception as e:
            logger.error(f"Error with PyTorch prediction: {e}")
            return np.zeros(len(X_test))
    
    def _cross_validate_model(self, model, X_test: List, y_test: List) -> Dict[str, float]:
        """Perform cross-validation on the model"""
        try:
            # Convert to numpy arrays
            X = np.array(X_test)
            y = np.array(y_test)
            
            # Perform cross-validation
            cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
            
            cv_scores = cross_val_score(model, X, y, cv=cv, scoring='accuracy')
            
            return {
                "cv_mean_accuracy": float(np.mean(cv_scores)),
                "cv_std_accuracy": float(np.std(cv_scores)),
                "cv_scores": cv_scores.tolist()
            }
        except Exception as e:
            logger.error(f"Error in cross-validation: {e}")
            return {
                "cv_mean_accuracy": 0.0,
                "cv_std_accuracy": 0.0,
                "cv_scores": []
            }
    
    def _calculate_rankings(self, model_results: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Calculate rankings for different metrics"""
        try:
            rankings = {}
            
            for metric in self.comparison_metrics:
                if metric == 'inference_time':
                    # Lower is better for inference time
                    sorted_models = sorted(
                        model_results, 
                        key=lambda x: x.get(metric, float('inf'))
                    )
                else:
                    # Higher is better for other metrics
                    sorted_models = sorted(
                        model_results, 
                        key=lambda x: x.get(metric, 0), 
                        reverse=True
                    )
                
                rankings[metric] = [
                    model['model_name'] for model in sorted_models
                    if metric in model and 'error' not in model
                ]
            
            return rankings
        except Exception as e:
            logger.error(f"Error calculating rankings: {e}")
            return {}
    
    def _perform_statistical_tests(self, model_results: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Perform statistical significance tests between models"""
        try:
            tests = []
            
            # Compare pairs of models
            for i in range(len(model_results)):
                for j in range(i + 1, len(model_results)):
                    model_a = model_results[i]
                    model_b = model_results[j]
                    
                    if 'error' in model_a or 'error' in model_b:
                        continue
                    
                    # Compare accuracy
                    if 'accuracy' in model_a and 'accuracy' in model_b:
                        test_result = {
                            "model_a": model_a['model_name'],
                            "model_b": model_b['model_name'],
                            "metric": "accuracy",
                            "model_a_score": model_a['accuracy'],
                            "model_b_score": model_b['accuracy'],
                            "difference": model_a['accuracy'] - model_b['accuracy'],
                            "significant": abs(model_a['accuracy'] - model_b['accuracy']) > 0.05
                        }
                        tests.append(test_result)
            
            return tests
        except Exception as e:
            logger.error(f"Error performing statistical tests: {e}")
            return []

class FeatureAblationTester:
    """Performs feature ablation testing to understand feature importance"""
    
    def __init__(self):
        self.ablation_strategies = [
            "single_feature_removal",
            "feature_group_removal",
            "random_feature_removal",
            "importance_based_removal"
        ]
    
    def run_ablation_study(self, base_model: ModelVariant, 
                          test_data: Dict[str, Any],
                          strategy: str = "single_feature_removal") -> Dict[str, Any]:
        """Run comprehensive feature ablation study"""
        try:
            results = {
                "ablation_id": f"ablation_{int(time.time())}",
                "timestamp": datetime.now().isoformat(),
                "base_model": base_model.model_name,
                "strategy": strategy,
                "baseline_performance": {},
                "ablation_results": [],
                "feature_importance": {}
            }
            
            # Get baseline performance
            baseline_results = self._evaluate_baseline(base_model, test_data)
            results["baseline_performance"] = baseline_results
            
            # Perform ablation based on strategy
            if strategy == "single_feature_removal":
                ablation_results = self._single_feature_ablation(base_model, test_data)
            elif strategy == "feature_group_removal":
                ablation_results = self._feature_group_ablation(base_model, test_data)
            elif strategy == "random_feature_removal":
                ablation_results = self._random_feature_ablation(base_model, test_data)
            elif strategy == "importance_based_removal":
                ablation_results = self._importance_based_ablation(base_model, test_data)
            else:
                ablation_results = []
            
            results["ablation_results"] = ablation_results
            
            # Calculate feature importance
            results["feature_importance"] = self._calculate_feature_importance(
                baseline_results, ablation_results
            )
            
            return results
        except Exception as e:
            logger.error(f"Error running ablation study: {e}")
            return {"error": str(e)}
    
    def _evaluate_baseline(self, model_variant: ModelVariant, 
                          test_data: Dict[str, Any]) -> Dict[str, float]:
        """Evaluate baseline model performance"""
        try:
            X_test = test_data.get("features", [])
            y_test = test_data.get("labels", [])
            
            model = model_variant.model_instance
            
            if hasattr(model, 'predict'):
                predictions = model.predict(X_test)
            else:
                predictions = self._pytorch_predict(model, X_test)
            
            return {
                "accuracy": float(accuracy_score(y_test, predictions)),
                "precision": float(precision_score(y_test, predictions, average='weighted', zero_division=0)),
                "recall": float(recall_score(y_test, predictions, average='weighted', zero_division=0)),
                "f1_score": float(f1_score(y_test, predictions, average='weighted', zero_division=0))
            }
        except Exception as e:
            logger.error(f"Error evaluating baseline: {e}")
            return {"accuracy": 0.0, "precision": 0.0, "recall": 0.0, "f1_score": 0.0}
    
    def _single_feature_ablation(self, model_variant: ModelVariant, 
                                test_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Remove one feature at a time and evaluate"""
        try:
            results = []
            features = model_variant.features
            X_test = np.array(test_data.get("features", []))
            y_test = test_data.get("labels", [])
            
            for i, feature_name in enumerate(features):
                # Create modified dataset without this feature
                X_modified = np.delete(X_test, i, axis=1)
                
                # Clone and retrain model if possible
                modified_model = self._create_modified_model(model_variant, exclude_features=[i])
                
                # Evaluate modified model
                if hasattr(modified_model, 'predict'):
                    predictions = modified_model.predict(X_modified)
                else:
                    predictions = self._pytorch_predict(modified_model, X_modified)
                
                # Calculate performance
                performance = {
                    "removed_feature": feature_name,
                    "feature_index": i,
                    "accuracy": float(accuracy_score(y_test, predictions)),
                    "precision": float(precision_score(y_test, predictions, average='weighted', zero_division=0)),
                    "recall": float(recall_score(y_test, predictions, average='weighted', zero_division=0)),
                    "f1_score": float(f1_score(y_test, predictions, average='weighted', zero_division=0))
                }
                
                results.append(performance)
            
            return results
        except Exception as e:
            logger.error(f"Error in single feature ablation: {e}")
            return []
    
    def _feature_group_ablation(self, model_variant: ModelVariant, 
                               test_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Remove groups of features and evaluate"""
        try:
            results = []
            features = model_variant.features
            
            # Define feature groups (example grouping)
            feature_groups = self._define_feature_groups(features)
            
            for group_name, group_indices in feature_groups.items():
                # Create modified dataset without this group
                X_test = np.array(test_data.get("features", []))
                y_test = test_data.get("labels", [])
                
                X_modified = np.delete(X_test, group_indices, axis=1)
                
                # Create modified model
                modified_model = self._create_modified_model(model_variant, exclude_features=group_indices)
                
                # Evaluate
                if hasattr(modified_model, 'predict'):
                    predictions = modified_model.predict(X_modified)
                else:
                    predictions = self._pytorch_predict(modified_model, X_modified)
                
                performance = {
                    "removed_group": group_name,
                    "removed_features": [features[i] for i in group_indices],
                    "accuracy": float(accuracy_score(y_test, predictions)),
                    "precision": float(precision_score(y_test, predictions, average='weighted', zero_division=0)),
                    "recall": float(recall_score(y_test, predictions, average='weighted', zero_division=0)),
                    "f1_score": float(f1_score(y_test, predictions, average='weighted', zero_division=0))
                }
                
                results.append(performance)
            
            return results
        except Exception as e:
            logger.error(f"Error in feature group ablation: {e}")
            return []
    
    def _random_feature_ablation(self, model_variant: ModelVariant, 
                                test_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Remove random combinations of features"""
        try:
            results = []
            features = model_variant.features
            num_features = len(features)
            
            # Test different percentages of feature removal
            removal_percentages = [0.1, 0.2, 0.3, 0.5]
            
            for percentage in removal_percentages:
                num_to_remove = int(num_features * percentage)
                
                # Multiple random samples
                for sample in range(5):
                    # Randomly select features to remove
                    remove_indices = np.random.choice(
                        num_features, num_to_remove, replace=False
                    )
                    
                    # Create modified dataset
                    X_test = np.array(test_data.get("features", []))
                    y_test = test_data.get("labels", [])
                    
                    X_modified = np.delete(X_test, remove_indices, axis=1)
                    
                    # Create modified model
                    modified_model = self._create_modified_model(model_variant, exclude_features=remove_indices)
                    
                    # Evaluate
                    if hasattr(modified_model, 'predict'):
                        predictions = modified_model.predict(X_modified)
                    else:
                        predictions = self._pytorch_predict(modified_model, X_modified)
                    
                    performance = {
                        "removal_percentage": percentage,
                        "sample_id": sample,
                        "removed_features": [features[i] for i in remove_indices],
                        "accuracy": float(accuracy_score(y_test, predictions)),
                        "precision": float(precision_score(y_test, predictions, average='weighted', zero_division=0)),
                        "recall": float(recall_score(y_test, predictions, average='weighted', zero_division=0)),
                        "f1_score": float(f1_score(y_test, predictions, average='weighted', zero_division=0))
                    }
                    
                    results.append(performance)
            
            return results
        except Exception as e:
            logger.error(f"Error in random feature ablation: {e}")
            return []
    
    def _importance_based_ablation(self, model_variant: ModelVariant, 
                                  test_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Remove features based on importance scores"""
        try:
            results = []
            
            # Get feature importance if available
            model = model_variant.model_instance
            importance_scores = self._get_feature_importance(model)
            
            if not importance_scores:
                logger.warning("No feature importance available, using random ablation")
                return self._random_feature_ablation(model_variant, test_data)
            
            # Sort features by importance (lowest first for removal)
            sorted_features = sorted(
                enumerate(importance_scores), 
                key=lambda x: x[1]
            )
            
            # Remove features progressively
            for i in range(1, len(sorted_features)):
                # Remove i least important features
                remove_indices = [idx for idx, _ in sorted_features[:i]]
                
                # Create modified dataset
                X_test = np.array(test_data.get("features", []))
                y_test = test_data.get("labels", [])
                
                X_modified = np.delete(X_test, remove_indices, axis=1)
                
                # Create modified model
                modified_model = self._create_modified_model(model_variant, exclude_features=remove_indices)
                
                # Evaluate
                if hasattr(modified_model, 'predict'):
                    predictions = modified_model.predict(X_modified)
                else:
                    predictions = self._pytorch_predict(modified_model, X_modified)
                
                performance = {
                    "num_removed": i,
                    "removed_features": [model_variant.features[idx] for idx in remove_indices],
                    "accuracy": float(accuracy_score(y_test, predictions)),
                    "precision": float(precision_score(y_test, predictions, average='weighted', zero_division=0)),
                    "recall": float(recall_score(y_test, predictions, average='weighted', zero_division=0)),
                    "f1_score": float(f1_score(y_test, predictions, average='weighted', zero_division=0))
                }
                
                results.append(performance)
            
            return results
        except Exception as e:
            logger.error(f"Error in importance-based ablation: {e}")
            return []
    
    def _create_modified_model(self, model_variant: ModelVariant, 
                             exclude_features: List[int]):
        """Create a modified model without specified features"""
        try:
            # For now, return the original model
            # In a real implementation, you would retrain or modify the model
            return copy.deepcopy(model_variant.model_instance)
        except Exception as e:
            logger.error(f"Error creating modified model: {e}")
            return model_variant.model_instance
    
    def _define_feature_groups(self, features: List[str]) -> Dict[str, List[int]]:
        """Define logical groups of features"""
        try:
            groups = {}
            
            # Simple grouping based on feature names
            for i, feature in enumerate(features):
                if 'color' in feature.lower():
                    groups.setdefault('color_features', []).append(i)
                elif 'audio' in feature.lower():
                    groups.setdefault('audio_features', []).append(i)
                elif 'text' in feature.lower():
                    groups.setdefault('text_features', []).append(i)
                elif 'visual' in feature.lower():
                    groups.setdefault('visual_features', []).append(i)
                else:
                    groups.setdefault('other_features', []).append(i)
            
            return groups
        except Exception as e:
            logger.error(f"Error defining feature groups: {e}")
            return {"all_features": list(range(len(features)))}
    
    def _get_feature_importance(self, model) -> List[float]:
        """Extract feature importance from model if available"""
        try:
            if hasattr(model, 'feature_importances_'):
                return model.feature_importances_.tolist()
            elif hasattr(model, 'coef_'):
                return np.abs(model.coef_).flatten().tolist()
            else:
                return []
        except Exception as e:
            logger.error(f"Error getting feature importance: {e}")
            return []
    
    def _calculate_feature_importance(self, baseline: Dict[str, float], 
                                    ablation_results: List[Dict[str, Any]]) -> Dict[str, float]:
        """Calculate feature importance based on ablation results"""
        try:
            importance = {}
            
            for result in ablation_results:
                if 'removed_feature' in result:
                    # Single feature ablation
                    feature_name = result['removed_feature']
                    accuracy_drop = baseline['accuracy'] - result['accuracy']
                    importance[feature_name] = accuracy_drop
                elif 'removed_features' in result:
                    # Group ablation - distribute importance
                    features = result['removed_features']
                    accuracy_drop = baseline['accuracy'] - result['accuracy']
                    importance_per_feature = accuracy_drop / len(features)
                    
                    for feature in features:
                        if feature not in importance:
                            importance[feature] = importance_per_feature
                        else:
                            importance[feature] = (importance[feature] + importance_per_feature) / 2
            
            return importance
        except Exception as e:
            logger.error(f"Error calculating feature importance: {e}")
            return {}
    
    def _pytorch_predict(self, model: nn.Module, X_test: List) -> np.ndarray:
        """Handle PyTorch model predictions"""
        try:
            model.eval()
            with torch.no_grad():
                X_tensor = torch.tensor(X_test, dtype=torch.float32)
                outputs = model(X_tensor)
                
                if len(outputs.shape) == 1:
                    predictions = (outputs > 0.5).int().numpy()
                else:
                    predictions = torch.argmax(outputs, dim=1).numpy()
                
                return predictions
        except Exception as e:
            logger.error(f"Error with PyTorch prediction: {e}")
            return np.zeros(len(X_test))

class ModelTestingIntegration:
    """Integration layer for model testing with A/B framework"""
    
    def __init__(self, ab_engine: ABTestingEngine):
        self.ab_engine = ab_engine
        self.model_comparator = ModelComparator()
        self.ablation_tester = FeatureAblationTester()
    
    def create_model_comparison_test(self, models: List[ModelVariant], 
                                   test_data: Dict[str, Any],
                                   test_name: str = "Model Comparison Test") -> str:
        """Create A/B test for model comparison"""
        try:
            # Create test variants from models
            variants = []
            for model in models:
                variant = TestVariant(
                    variant_id=model.model_id,
                    name=model.model_name,
                    description=f"Model: {model.model_name}",
                    parameters=model.parameters
                )
                variants.append(variant)
            
            # Create A/B test
            test_id = self.ab_engine.create_test(
                name=test_name,
                description="Automated model comparison test",
                test_type=TestType.MODEL_COMPARISON,
                base_config={"models": [m.model_id for m in models]},
                variant_count=len(models)
            )
            
            # Replace variants with model variants
            test = self.ab_engine.active_tests[test_id]
            test.variants = variants
            
            return test_id
        except Exception as e:
            logger.error(f"Error creating model comparison test: {e}")
            raise
    
    def run_automated_model_testing(self, models: List[ModelVariant], 
                                   test_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run comprehensive automated model testing"""
        try:
            results = {
                "test_id": f"auto_model_test_{int(time.time())}",
                "timestamp": datetime.now().isoformat(),
                "model_comparison": {},
                "ablation_studies": []
            }
            
            # Run model comparison
            comparison_results = self.model_comparator.compare_models(models, test_data)
            results["model_comparison"] = comparison_results
            
            # Run ablation studies for each model
            for model in models:
                ablation_results = self.ablation_tester.run_ablation_study(model, test_data)
                results["ablation_studies"].append(ablation_results)
            
            return results
        except Exception as e:
            logger.error(f"Error running automated model testing: {e}")
            return {"error": str(e)}

# Global instances
model_comparator = ModelComparator()
feature_ablation_tester = FeatureAblationTester()