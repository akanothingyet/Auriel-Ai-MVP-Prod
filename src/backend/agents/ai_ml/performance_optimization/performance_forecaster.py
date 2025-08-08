"""
Performance Forecaster - Performance Optimization Engine Component
=================================================================

Resource demand prediction and capacity planning with time series
forecasting and intelligent resource scaling recommendations.
"""

import logging
import numpy as np
import torch
import torch.nn as nn
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import deque
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error

logger = logging.getLogger(__name__)


@dataclass
class ForecastResult:
    """Forecast result with confidence intervals."""
    timestamp: datetime
    predicted_value: float
    confidence_lower: float
    confidence_upper: float
    metric_name: str


@dataclass
class CapacityRecommendation:
    """Capacity planning recommendation."""
    resource_type: str
    current_capacity: float
    recommended_capacity: float
    confidence: float
    reasoning: str
    urgency: str
    estimated_cost_impact: float


class LSTMForecaster(nn.Module):
    """LSTM-based time series forecasting model."""
    
    def __init__(self, input_size: int = 1, hidden_size: int = 64, 
                 num_layers: int = 2, output_size: int = 1, dropout: float = 0.2):
        super().__init__()
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            dropout=dropout if num_layers > 1 else 0,
            batch_first=True
        )
        
        self.dropout = nn.Dropout(dropout)
        self.linear = nn.Linear(hidden_size, output_size)
        
    def forward(self, x):
        # x shape: (batch_size, sequence_length, input_size)
        lstm_out, _ = self.lstm(x)
        
        # Use only the last output
        last_output = lstm_out[:, -1, :]
        
        # Apply dropout and linear layer
        output = self.dropout(last_output)
        output = self.linear(output)
        
        return output


class PerformanceForecaster:
    """
    Time series forecasting system for performance metrics.
    
    Predicts future resource demand and provides capacity planning
    recommendations with confidence intervals.
    """
    
    def __init__(self, sequence_length: int = 50):
        self.sequence_length = sequence_length
        
        # Models for different metrics
        self.models = {
            'cpu_usage': LSTMForecaster(),
            'memory_usage': LSTMForecaster(),
            'gpu_usage': LSTMForecaster(),
            'disk_io': LSTMForecaster(),
            'network_io': LSTMForecaster(),
            'active_tasks': LSTMForecaster(),
            'response_time': LSTMForecaster()
        }
        
        # Optimizers
        self.optimizers = {
            metric: torch.optim.Adam(model.parameters(), lr=0.001)
            for metric, model in self.models.items()
        }
        
        # Data scalers
        self.scalers = {
            metric: MinMaxScaler() for metric in self.models.keys()
        }
        
        # Historical data
        self.metric_history: Dict[str, deque] = {
            metric: deque(maxlen=5000) for metric in self.models.keys()
        }
        
        # Training state
        self.is_trained = {metric: False for metric in self.models.keys()}
        self.training_losses = {metric: deque(maxlen=100) for metric in self.models.keys()}
        
        # Forecasting results
        self.forecast_cache: Dict[str, List[ForecastResult]] = {}
        self.capacity_recommendations: List[CapacityRecommendation] = []
        
        # Performance tracking
        self.forecast_accuracy = {metric: deque(maxlen=100) for metric in self.models.keys()}
        
        logger.info("PerformanceForecaster initialized")
    
    def update_forecast(self, historical_data: List[Any]) -> bool:
        """Update forecasting models with new historical data."""
        try:
            if not historical_data:
                return False
            
            # Extract metrics from historical data
            extracted_metrics = self._extract_metrics_from_data(historical_data)
            
            # Update metric history
            for metric_name, values in extracted_metrics.items():
                if metric_name in self.metric_history:
                    self.metric_history[metric_name].extend(values)
            
            # Train models if we have enough data
            for metric_name in self.models.keys():
                if len(self.metric_history[metric_name]) >= self.sequence_length * 2:
                    self._train_model(metric_name)
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating forecast: {e}")
            return False
    
    def _extract_metrics_from_data(self, historical_data: List[Any]) -> Dict[str, List[float]]:
        """Extract metrics from historical data."""
        try:
            extracted = {metric: [] for metric in self.models.keys()}
            
            for data_point in historical_data:
                # Extract CPU usage
                cpu_value = getattr(data_point, 'cpu_percent', 0)
                extracted['cpu_usage'].append(float(cpu_value))
                
                # Extract memory usage
                memory_value = getattr(data_point, 'memory_percent', 0)
                extracted['memory_usage'].append(float(memory_value))
                
                # Extract GPU usage
                gpu_value = getattr(data_point, 'gpu_percent', 0)
                extracted['gpu_usage'].append(float(gpu_value))
                
                # Extract disk I/O
                disk_read = getattr(data_point, 'disk_io_read', 0)
                disk_write = getattr(data_point, 'disk_io_write', 0)
                extracted['disk_io'].append(float(disk_read + disk_write))
                
                # Extract network I/O
                net_sent = getattr(data_point, 'network_io_sent', 0)
                net_recv = getattr(data_point, 'network_io_recv', 0)
                extracted['network_io'].append(float(net_sent + net_recv))
                
                # Extract active tasks
                tasks = getattr(data_point, 'active_tasks', 0)
                extracted['active_tasks'].append(float(tasks))
                
                # Extract response time (estimate from processing time)
                response_time = getattr(data_point, 'processing_time', 1.0)
                extracted['response_time'].append(float(response_time))
            
            return extracted
            
        except Exception as e:
            logger.error(f"Error extracting metrics: {e}")
            return {metric: [] for metric in self.models.keys()}
    
    def _train_model(self, metric_name: str) -> bool:
        """Train forecasting model for a specific metric."""
        try:
            if metric_name not in self.models:
                return False
            
            # Prepare training data
            data = list(self.metric_history[metric_name])
            if len(data) < self.sequence_length * 2:
                return False
            
            # Create sequences
            X, y = self._create_sequences(data)
            if len(X) == 0:
                return False
            
            # Scale data
            X_scaled = self.scalers[metric_name].fit_transform(X.reshape(-1, 1)).reshape(X.shape)
            y_scaled = self.scalers[metric_name].transform(y.reshape(-1, 1)).flatten()
            
            # Convert to tensors
            X_tensor = torch.FloatTensor(X_scaled).unsqueeze(-1)  # Add feature dimension
            y_tensor = torch.FloatTensor(y_scaled)
            
            # Training parameters
            model = self.models[metric_name]
            optimizer = self.optimizers[metric_name]
            criterion = nn.MSELoss()
            
            # Training loop
            epochs = 50
            batch_size = min(32, len(X_tensor))
            
            model.train()
            total_loss = 0
            
            for epoch in range(epochs):
                epoch_loss = 0
                
                # Mini-batch training
                for i in range(0, len(X_tensor), batch_size):
                    end_idx = min(i + batch_size, len(X_tensor))
                    
                    batch_X = X_tensor[i:end_idx]
                    batch_y = y_tensor[i:end_idx]
                    
                    # Forward pass
                    predictions = model(batch_X).squeeze()
                    loss = criterion(predictions, batch_y)
                    
                    # Backward pass
                    optimizer.zero_grad()
                    loss.backward()
                    optimizer.step()
                    
                    epoch_loss += loss.item()
                
                avg_epoch_loss = epoch_loss / max(1, len(X_tensor) // batch_size)
                total_loss += avg_epoch_loss
                
                if epoch % 10 == 0:
                    logger.debug(f"Training {metric_name} - Epoch {epoch}, Loss: {avg_epoch_loss:.6f}")
            
            avg_loss = total_loss / epochs
            self.training_losses[metric_name].append(avg_loss)
            self.is_trained[metric_name] = True
            
            # Evaluate model
            self._evaluate_model(metric_name, X_tensor, y_tensor)
            
            logger.debug(f"Model training completed for {metric_name}")
            return True
            
        except Exception as e:
            logger.error(f"Error training model for {metric_name}: {e}")
            return False
    
    def _create_sequences(self, data: List[float]) -> Tuple[np.ndarray, np.ndarray]:
        """Create input sequences and targets for training."""
        try:
            X, y = [], []
            
            for i in range(self.sequence_length, len(data)):
                X.append(data[i-self.sequence_length:i])
                y.append(data[i])
            
            return np.array(X), np.array(y)
            
        except Exception as e:
            logger.error(f"Error creating sequences: {e}")
            return np.array([]), np.array([])
    
    def _evaluate_model(self, metric_name: str, X_tensor: torch.Tensor, y_tensor: torch.Tensor):
        """Evaluate model performance."""
        try:
            model = self.models[metric_name]
            model.eval()
            
            with torch.no_grad():
                predictions = model(X_tensor).squeeze()
                mse = mean_squared_error(y_tensor.numpy(), predictions.numpy())
                mae = mean_absolute_error(y_tensor.numpy(), predictions.numpy())
                
                # Calculate accuracy as 1 - normalized MAE
                y_range = y_tensor.max().item() - y_tensor.min().item()
                normalized_mae = mae / max(y_range, 1e-6)
                accuracy = max(0, 1 - normalized_mae)
                
                self.forecast_accuracy[metric_name].append(accuracy)
                
                logger.debug(f"Model evaluation for {metric_name} - MSE: {mse:.6f}, MAE: {mae:.6f}, Accuracy: {accuracy:.4f}")
            
        except Exception as e:
            logger.error(f"Error evaluating model for {metric_name}: {e}")
    
    def forecast_performance(self, hours_ahead: int = 24) -> Dict[str, Any]:
        """Generate performance forecast."""
        try:
            forecasts = {}
            
            # Generate forecasts for each metric
            for metric_name in self.models.keys():
                if self.is_trained[metric_name] and len(self.metric_history[metric_name]) >= self.sequence_length:
                    forecast_results = self._forecast_metric(metric_name, hours_ahead)
                    if forecast_results:
                        forecasts[metric_name] = forecast_results
            
            # Generate capacity recommendations
            recommendations = self._generate_capacity_recommendations(forecasts)
            
            # Calculate overall forecast confidence
            confidence_scores = []
            for metric_name, results in forecasts.items():
                if metric_name in self.forecast_accuracy and self.forecast_accuracy[metric_name]:
                    confidence_scores.append(np.mean(list(self.forecast_accuracy[metric_name])))
            
            overall_confidence = np.mean(confidence_scores) if confidence_scores else 0.0
            
            # Cache results
            self.forecast_cache = forecasts
            self.capacity_recommendations = recommendations
            
            return {
                'forecasts': forecasts,
                'capacity_recommendations': [
                    {
                        'resource_type': rec.resource_type,
                        'current_capacity': rec.current_capacity,
                        'recommended_capacity': rec.recommended_capacity,
                        'confidence': rec.confidence,
                        'reasoning': rec.reasoning,
                        'urgency': rec.urgency,
                        'estimated_cost_impact': rec.estimated_cost_impact
                    }
                    for rec in recommendations
                ],
                'forecast_horizon_hours': hours_ahead,
                'overall_confidence': overall_confidence,
                'generated_at': datetime.now().isoformat(),
                'metrics_forecasted': list(forecasts.keys())
            }
            
        except Exception as e:
            logger.error(f"Error generating performance forecast: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def _forecast_metric(self, metric_name: str, hours_ahead: int) -> List[Dict[str, Any]]:
        """Forecast a specific metric."""
        try:
            model = self.models[metric_name]
            scaler = self.scalers[metric_name]
            
            # Get recent data for input sequence
            recent_data = list(self.metric_history[metric_name])[-self.sequence_length:]
            if len(recent_data) < self.sequence_length:
                return []
            
            # Scale recent data
            recent_scaled = scaler.transform(np.array(recent_data).reshape(-1, 1)).flatten()
            
            # Generate forecasts
            model.eval()
            forecasts = []
            current_sequence = recent_scaled.copy()
            
            # Forecast step by step
            steps_per_hour = 60  # Assume 1-minute intervals
            total_steps = hours_ahead * steps_per_hour
            
            with torch.no_grad():
                for step in range(total_steps):
                    # Prepare input
                    input_sequence = torch.FloatTensor(current_sequence[-self.sequence_length:]).unsqueeze(0).unsqueeze(-1)
                    
                    # Predict next value
                    prediction = model(input_sequence).item()
                    
                    # Calculate confidence interval (simple approach)
                    prediction_std = 0.1  # Simplified standard deviation
                    confidence_lower = prediction - 1.96 * prediction_std
                    confidence_upper = prediction + 1.96 * prediction_std
                    
                    # Denormalize prediction
                    pred_denorm = scaler.inverse_transform([[prediction]])[0][0]
                    lower_denorm = scaler.inverse_transform([[confidence_lower]])[0][0]
                    upper_denorm = scaler.inverse_transform([[confidence_upper]])[0][0]
                    
                    # Create forecast result
                    forecast_time = datetime.now() + timedelta(minutes=step+1)
                    
                    # Store only hourly predictions to reduce data
                    if step % steps_per_hour == 0 or step < 60:  # Store first hour minutely, then hourly
                        forecasts.append({
                            'timestamp': forecast_time.isoformat(),
                            'predicted_value': float(pred_denorm),
                            'confidence_lower': float(lower_denorm),
                            'confidence_upper': float(upper_denorm),
                            'step': step + 1
                        })
                    
                    # Update sequence for next prediction
                    current_sequence = np.append(current_sequence[1:], prediction)
            
            return forecasts
            
        except Exception as e:
            logger.error(f"Error forecasting metric {metric_name}: {e}")
            return []
    
    def _generate_capacity_recommendations(self, forecasts: Dict[str, List[Dict[str, Any]]]) -> List[CapacityRecommendation]:
        """Generate capacity planning recommendations."""
        try:
            recommendations = []
            
            # Analyze each metric for capacity needs
            for metric_name, forecast_data in forecasts.items():
                if not forecast_data:
                    continue
                
                # Get peak predicted value
                peak_value = max(item['predicted_value'] for item in forecast_data)
                current_value = forecast_data[0]['predicted_value'] if forecast_data else 0
                
                # Generate recommendations based on metric type
                if metric_name == 'cpu_usage':
                    recommendations.extend(self._cpu_capacity_recommendations(current_value, peak_value))
                elif metric_name == 'memory_usage':
                    recommendations.extend(self._memory_capacity_recommendations(current_value, peak_value))
                elif metric_name == 'gpu_usage':
                    recommendations.extend(self._gpu_capacity_recommendations(current_value, peak_value))
                elif metric_name == 'active_tasks':
                    recommendations.extend(self._task_capacity_recommendations(current_value, peak_value))
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error generating capacity recommendations: {e}")
            return []
    
    def _cpu_capacity_recommendations(self, current: float, peak: float) -> List[CapacityRecommendation]:
        """Generate CPU capacity recommendations."""
        recommendations = []
        
        if peak > 90:
            recommendations.append(CapacityRecommendation(
                resource_type="CPU",
                current_capacity=100.0,  # Assume 100% current capacity
                recommended_capacity=130.0,  # Recommend 30% increase
                confidence=0.85,
                reasoning=f"Peak CPU usage predicted at {peak:.1f}%, exceeding safe threshold",
                urgency="high",
                estimated_cost_impact=0.3  # 30% cost increase
            ))
        elif peak > 80:
            recommendations.append(CapacityRecommendation(
                resource_type="CPU",
                current_capacity=100.0,
                recommended_capacity=115.0,  # Recommend 15% increase
                confidence=0.75,
                reasoning=f"CPU usage approaching limits at {peak:.1f}%",
                urgency="medium",
                estimated_cost_impact=0.15
            ))
        
        return recommendations
    
    def _memory_capacity_recommendations(self, current: float, peak: float) -> List[CapacityRecommendation]:
        """Generate memory capacity recommendations."""
        recommendations = []
        
        if peak > 85:
            recommendations.append(CapacityRecommendation(
                resource_type="Memory",
                current_capacity=100.0,
                recommended_capacity=140.0,  # Recommend 40% increase
                confidence=0.9,
                reasoning=f"Peak memory usage predicted at {peak:.1f}%, risk of swapping",
                urgency="high",
                estimated_cost_impact=0.25
            ))
        elif peak > 75:
            recommendations.append(CapacityRecommendation(
                resource_type="Memory",
                current_capacity=100.0,
                recommended_capacity=120.0,  # Recommend 20% increase
                confidence=0.8,
                reasoning=f"Memory usage trending high at {peak:.1f}%",
                urgency="medium",
                estimated_cost_impact=0.15
            ))
        
        return recommendations
    
    def _gpu_capacity_recommendations(self, current: float, peak: float) -> List[CapacityRecommendation]:
        """Generate GPU capacity recommendations."""
        recommendations = []
        
        if peak > 95:
            recommendations.append(CapacityRecommendation(
                resource_type="GPU",
                current_capacity=100.0,
                recommended_capacity=200.0,  # Recommend additional GPU
                confidence=0.8,
                reasoning=f"GPU saturation predicted at {peak:.1f}%, bottleneck likely",
                urgency="critical",
                estimated_cost_impact=1.0  # 100% cost increase for additional GPU
            ))
        elif peak > 85:
            recommendations.append(CapacityRecommendation(
                resource_type="GPU",
                current_capacity=100.0,
                recommended_capacity=150.0,  # Recommend GPU upgrade
                confidence=0.75,
                reasoning=f"High GPU utilization predicted at {peak:.1f}%",
                urgency="medium",
                estimated_cost_impact=0.5
            ))
        
        return recommendations
    
    def _task_capacity_recommendations(self, current: float, peak: float) -> List[CapacityRecommendation]:
        """Generate task processing capacity recommendations."""
        recommendations = []
        
        if peak > 15:  # Assuming max 20 concurrent tasks
            recommendations.append(CapacityRecommendation(
                resource_type="Worker_Capacity",
                current_capacity=20.0,
                recommended_capacity=30.0,  # Recommend 50% increase
                confidence=0.8,
                reasoning=f"Peak concurrent tasks predicted at {peak:.0f}, approaching limits",
                urgency="medium",
                estimated_cost_impact=0.2
            ))
        
        return recommendations
    
    def get_forecast_summary(self) -> Dict[str, Any]:
        """Get summary of current forecasts."""
        try:
            if not self.forecast_cache:
                return {'status': 'no_forecasts_available'}
            
            summary = {}
            
            for metric_name, forecasts in self.forecast_cache.items():
                if not forecasts:
                    continue
                
                values = [f['predicted_value'] for f in forecasts]
                
                summary[metric_name] = {
                    'current_predicted': forecasts[0]['predicted_value'] if forecasts else 0,
                    'peak_predicted': max(values) if values else 0,
                    'min_predicted': min(values) if values else 0,
                    'avg_predicted': np.mean(values) if values else 0,
                    'trend': 'increasing' if len(values) > 1 and values[-1] > values[0] else 'stable',
                    'forecast_points': len(forecasts),
                    'accuracy': np.mean(list(self.forecast_accuracy[metric_name])) if self.forecast_accuracy[metric_name] else 0.0
                }
            
            return {
                'summary': summary,
                'total_recommendations': len(self.capacity_recommendations),
                'high_urgency_recommendations': len([r for r in self.capacity_recommendations if r.urgency == 'high']),
                'trained_models': sum(1 for trained in self.is_trained.values() if trained),
                'total_models': len(self.models)
            }
            
        except Exception as e:
            logger.error(f"Error getting forecast summary: {e}")
            return {'status': 'error', 'message': str(e)}
    
    def cleanup(self):
        """Clean up forecaster resources."""
        try:
            logger.info("Cleaning up PerformanceForecaster...")
            
            # Clear data structures
            for metric_history in self.metric_history.values():
                metric_history.clear()
            
            for training_loss in self.training_losses.values():
                training_loss.clear()
            
            for accuracy in self.forecast_accuracy.values():
                accuracy.clear()
            
            self.forecast_cache.clear()
            self.capacity_recommendations.clear()
            
            logger.info("PerformanceForecaster cleanup completed")
            
        except Exception as e:
            logger.error(f"Error during PerformanceForecaster cleanup: {e}")