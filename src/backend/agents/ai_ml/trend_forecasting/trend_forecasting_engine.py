"""
Trend Forecasting Engine
=========================

Advanced trend prediction and forecasting system using Prophet, LSTM, and ensemble methods.
Integrates with existing trend analysis systems for comprehensive trend intelligence.

Checkpoint 4.3: Trend Prediction & Forecasting System
Phase 4 - High-Value Features
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import json
import warnings
warnings.filterwarnings('ignore')

# Time series and ML imports
try:
    from prophet import Prophet
    from prophet.diagnostics import cross_validation, performance_metrics
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    logging.warning("Prophet not available. Install with: pip install prophet")

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import DataLoader, TensorDataset
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    logging.warning("PyTorch not available. Install with: pip install torch")

from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error
import joblib

# Local imports
from ..patterns.trend_detector import TrendDetector
from ..platform_intelligence.trend_prediction_system import TrendPredictionSystem
from ..hashtag_intelligence.trend_analysis_engine import TrendAnalysisEngine

logger = logging.getLogger(__name__)


class TrendPhase(Enum):
    """Trend lifecycle phases"""
    EMERGENCE = "emergence"
    EARLY_GROWTH = "early_growth"
    RAPID_GROWTH = "rapid_growth"
    PEAK = "peak"
    SATURATION = "saturation"
    DECLINE = "decline"
    REVIVAL = "revival"


@dataclass
class TrendForecast:
    """Comprehensive trend forecast result"""
    trend_id: str
    trend_name: str
    platform: str
    current_phase: TrendPhase
    forecast_horizon_days: int
    
    # Prophet forecasting results
    prophet_forecast: Dict[str, Any]
    prophet_confidence: float
    
    # LSTM forecasting results
    lstm_forecast: Dict[str, Any]
    lstm_confidence: float
    
    # Ensemble prediction
    ensemble_prediction: Dict[str, Any]
    ensemble_confidence: float
    
    # Phase predictions
    phase_transitions: Dict[str, datetime]
    peak_prediction: Optional[datetime]
    decline_prediction: Optional[datetime]
    
    # Early signal detection
    early_signals: List[Dict[str, Any]]
    signal_strength: float
    
    # Cross-platform correlation
    platform_correlations: Dict[str, float]
    cross_platform_forecast: Dict[str, Dict[str, Any]]
    
    # Seasonal patterns
    seasonal_factors: Dict[str, float]
    weekly_patterns: Dict[str, float]
    
    # Recommendations
    optimal_entry_window: Tuple[datetime, datetime]
    risk_factors: List[str]
    opportunity_score: float
    
    # Metadata
    forecast_timestamp: datetime
    model_versions: Dict[str, str]
    data_quality_score: float


@dataclass
class EarlySignal:
    """Early trend emergence signal"""
    signal_type: str
    platform: str
    strength: float
    confidence: float
    first_detected: datetime
    supporting_evidence: List[str]
    false_positive_probability: float


class LSTMTrendPredictor(nn.Module):
    """LSTM neural network for trend prediction"""
    
    def __init__(self, input_size: int = 10, hidden_size: int = 64, num_layers: int = 2, 
                 output_size: int = 1, dropout: float = 0.2):
        super(LSTMTrendPredictor, self).__init__()
        
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        
        self.lstm = nn.LSTM(input_size, hidden_size, num_layers, 
                           dropout=dropout, batch_first=True)
        
        self.attention = nn.MultiheadAttention(hidden_size, num_heads=4, dropout=dropout)
        
        self.fc_layers = nn.Sequential(
            nn.Linear(hidden_size, 32),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(32, 16),
            nn.ReLU(),
            nn.Linear(16, output_size)
        )
        
        self.phase_classifier = nn.Sequential(
            nn.Linear(hidden_size, 32),
            nn.ReLU(),
            nn.Linear(32, len(TrendPhase))
        )
        
    def forward(self, x):
        # LSTM processing
        lstm_out, (hidden, cell) = self.lstm(x)
        
        # Attention mechanism
        attended, _ = self.attention(lstm_out, lstm_out, lstm_out)
        
        # Use last timestep
        last_output = attended[:, -1, :]
        
        # Predictions
        trend_prediction = self.fc_layers(last_output)
        phase_logits = self.phase_classifier(last_output)
        
        return trend_prediction, phase_logits


class TrendForecastingEngine:
    """
    Advanced trend forecasting engine using multiple models and ensemble methods
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        self.config = config or self._get_default_config()
        
        # Model availability flags
        self.prophet_available = PROPHET_AVAILABLE
        self.torch_available = TORCH_AVAILABLE
        
        # Initialize components
        self.trend_detector = TrendDetector()
        self.trend_prediction_system = TrendPredictionSystem()
        self.trend_analysis_engine = TrendAnalysisEngine()
        
        # Model storage
        self.prophet_models: Dict[str, Prophet] = {}
        self.lstm_models: Dict[str, LSTMTrendPredictor] = {}
        self.scalers: Dict[str, MinMaxScaler] = {}
        
        # Historical data storage
        self.trend_history: Dict[str, pd.DataFrame] = {}
        self.forecast_history: Dict[str, List[TrendForecast]] = {}
        
        # Early signal detection
        self.signal_history: Dict[str, List[EarlySignal]] = {}
        
        # Performance tracking
        self.model_performance: Dict[str, Dict[str, float]] = {}
        
        # Initialize mock data for MVP
        self._initialize_trend_data()
        
        logger.info("Trend Forecasting Engine initialized")
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'forecast_horizon_days': 30,
            'sequence_length': 14,
            'early_signal_threshold': 0.7,
            'ensemble_weights': {'prophet': 0.4, 'lstm': 0.4, 'rule_based': 0.2},
            'platforms': ['instagram', 'tiktok', 'youtube', 'twitter'],
            'retrain_frequency_days': 7,
            'data_quality_threshold': 0.6
        }
    
    def _initialize_trend_data(self):
        """Initialize with historical trend data for MVP"""
        logger.info("Initializing trend forecasting data...")
        
        # Create mock trend data for major categories
        trend_categories = [
            'ai_content', 'dance_challenges', 'cooking_trends', 'fashion_styles',
            'tech_reviews', 'fitness_routines', 'music_genres', 'comedy_formats'
        ]
        
        platforms = self.config['platforms']
        
        # Generate 90 days of historical data
        end_date = datetime.now()
        start_date = end_date - timedelta(days=90)
        
        for category in trend_categories:
            for platform in platforms:
                trend_key = f"{category}_{platform}"
                
                # Create synthetic trend data with realistic patterns
                df = self._generate_synthetic_trend_data(
                    trend_key, start_date, end_date, category, platform
                )
                
                self.trend_history[trend_key] = df
        
        logger.info(f"Initialized {len(self.trend_history)} trend time series")
    
    def _generate_synthetic_trend_data(
        self, 
        trend_key: str, 
        start_date: datetime, 
        end_date: datetime,
        category: str,
        platform: str
    ) -> pd.DataFrame:
        """Generate realistic synthetic trend data"""
        
        # Create date range
        dates = pd.date_range(start_date, end_date, freq='D')
        
        # Base parameters for different trend types
        trend_params = {
            'ai_content': {'base': 1000, 'growth': 0.05, 'volatility': 0.3, 'seasonal': True},
            'dance_challenges': {'base': 2000, 'growth': 0.02, 'volatility': 0.8, 'seasonal': False},
            'cooking_trends': {'base': 800, 'growth': 0.01, 'volatility': 0.2, 'seasonal': True},
            'fashion_styles': {'base': 1200, 'growth': 0.03, 'volatility': 0.4, 'seasonal': True},
            'tech_reviews': {'base': 600, 'growth': 0.04, 'volatility': 0.25, 'seasonal': False},
            'fitness_routines': {'base': 900, 'growth': 0.025, 'volatility': 0.35, 'seasonal': True},
            'music_genres': {'base': 1500, 'growth': 0.02, 'volatility': 0.6, 'seasonal': False},
            'comedy_formats': {'base': 1100, 'growth': 0.015, 'volatility': 0.45, 'seasonal': False}
        }
        
        params = trend_params.get(category, trend_params['ai_content'])
        
        # Platform multipliers
        platform_multipliers = {
            'tiktok': 1.5, 'instagram': 1.0, 'youtube': 0.8, 'twitter': 0.6
        }
        
        base_volume = params['base'] * platform_multipliers.get(platform, 1.0)
        
        # Generate trend values
        values = []
        for i, date in enumerate(dates):
            # Base trend with growth
            trend_value = base_volume * (1 + params['growth'] * i / 30)
            
            # Add seasonal patterns if applicable
            if params['seasonal']:
                # Weekly seasonality
                day_of_week = date.weekday()
                weekly_factor = 1 + 0.2 * np.sin(2 * np.pi * day_of_week / 7)
                
                # Monthly seasonality
                day_of_month = date.day
                monthly_factor = 1 + 0.1 * np.sin(2 * np.pi * day_of_month / 30)
                
                trend_value *= weekly_factor * monthly_factor
            
            # Add random volatility
            volatility_factor = 1 + np.random.normal(0, params['volatility'] * 0.1)
            trend_value *= volatility_factor
            
            # Ensure positive values
            trend_value = max(100, trend_value)
            
            values.append(trend_value)
        
        # Create additional features
        engagement_rates = np.random.normal(0.05, 0.02, len(dates))
        engagement_rates = np.clip(engagement_rates, 0.01, 0.15)
        
        creator_counts = np.random.poisson(50, len(dates)) + 10
        
        # Calculate derived metrics
        reach = np.array(values) * np.array(creator_counts) * 0.8
        virality_scores = np.array(engagement_rates) * np.log(np.array(values)) * 0.1
        
        # Create DataFrame
        df = pd.DataFrame({
            'ds': dates,  # Prophet requires 'ds' column
            'y': values,  # Prophet requires 'y' column
            'volume': values,
            'engagement_rate': engagement_rates,
            'creator_count': creator_counts,
            'reach': reach,
            'virality_score': virality_scores,
            'platform': platform,
            'category': category
        })
        
        return df
    
    async def forecast_trend(
        self, 
        trend_id: str, 
        platform: str,
        forecast_horizon_days: int = None
    ) -> TrendForecast:
        """
        Generate comprehensive trend forecast using ensemble methods
        """
        if forecast_horizon_days is None:
            forecast_horizon_days = self.config['forecast_horizon_days']
        
        logger.info(f"Generating forecast for {trend_id} on {platform}")
        
        trend_key = f"{trend_id}_{platform}"
        
        if trend_key not in self.trend_history:
            logger.warning(f"No historical data for {trend_key}")
            return self._create_default_forecast(trend_id, platform, forecast_horizon_days)
        
        df = self.trend_history[trend_key]
        
        # Data quality assessment
        data_quality_score = self._assess_data_quality(df)
        if data_quality_score < self.config['data_quality_threshold']:
            logger.warning(f"Low data quality for {trend_key}: {data_quality_score:.2f}")
        
        # Generate forecasts using different models
        forecasts = {}
        confidences = {}
        
        # Prophet forecast
        if self.prophet_available:
            try:
                prophet_result, prophet_conf = await self._prophet_forecast(
                    df, trend_key, forecast_horizon_days
                )
                forecasts['prophet'] = prophet_result
                confidences['prophet'] = prophet_conf
            except Exception as e:
                logger.error(f"Prophet forecast failed: {e}")
                forecasts['prophet'] = None
                confidences['prophet'] = 0.0
        
        # LSTM forecast
        if self.torch_available:
            try:
                lstm_result, lstm_conf = await self._lstm_forecast(
                    df, trend_key, forecast_horizon_days
                )
                forecasts['lstm'] = lstm_result
                confidences['lstm'] = lstm_conf
            except Exception as e:
                logger.error(f"LSTM forecast failed: {e}")
                forecasts['lstm'] = None
                confidences['lstm'] = 0.0
        
        # Rule-based forecast (always available as fallback)
        rule_result, rule_conf = await self._rule_based_forecast(
            df, trend_key, forecast_horizon_days
        )
        forecasts['rule_based'] = rule_result
        confidences['rule_based'] = rule_conf
        
        # Ensemble prediction
        ensemble_result, ensemble_conf = self._create_ensemble_forecast(
            forecasts, confidences
        )
        
        # Detect current trend phase
        current_phase = self._detect_trend_phase(df)
        
        # Predict phase transitions
        phase_transitions = self._predict_phase_transitions(
            df, ensemble_result, forecast_horizon_days
        )
        
        # Early signal detection
        early_signals = await self._detect_early_signals(trend_key, platform)
        signal_strength = np.mean([s.strength for s in early_signals]) if early_signals else 0.0
        
        # Cross-platform correlation analysis
        platform_correlations = await self._analyze_cross_platform_correlations(trend_id)
        cross_platform_forecast = await self._generate_cross_platform_forecasts(
            trend_id, forecast_horizon_days, ensemble_result
        )
        
        # Seasonal pattern analysis
        seasonal_factors, weekly_patterns = self._analyze_seasonal_patterns(df)
        
        # Calculate optimal entry window and opportunity score
        optimal_entry_window = self._calculate_optimal_entry_window(
            ensemble_result, phase_transitions
        )
        opportunity_score = self._calculate_opportunity_score(
            current_phase, ensemble_result, early_signals
        )
        
        # Identify risk factors
        risk_factors = self._identify_risk_factors(
            df, ensemble_result, current_phase, data_quality_score
        )
        
        # Create comprehensive forecast
        forecast = TrendForecast(
            trend_id=trend_id,
            trend_name=trend_id.replace('_', ' ').title(),
            platform=platform,
            current_phase=current_phase,
            forecast_horizon_days=forecast_horizon_days,
            
            prophet_forecast=forecasts.get('prophet', {}),
            prophet_confidence=confidences.get('prophet', 0.0),
            
            lstm_forecast=forecasts.get('lstm', {}),
            lstm_confidence=confidences.get('lstm', 0.0),
            
            ensemble_prediction=ensemble_result,
            ensemble_confidence=ensemble_conf,
            
            phase_transitions=phase_transitions,
            peak_prediction=phase_transitions.get(TrendPhase.PEAK.value),
            decline_prediction=phase_transitions.get(TrendPhase.DECLINE.value),
            
            early_signals=[asdict(s) for s in early_signals],
            signal_strength=signal_strength,
            
            platform_correlations=platform_correlations,
            cross_platform_forecast=cross_platform_forecast,
            
            seasonal_factors=seasonal_factors,
            weekly_patterns=weekly_patterns,
            
            optimal_entry_window=optimal_entry_window,
            risk_factors=risk_factors,
            opportunity_score=opportunity_score,
            
            forecast_timestamp=datetime.now(),
            model_versions={
                'prophet': '1.0' if self.prophet_available else 'N/A',
                'lstm': '1.0' if self.torch_available else 'N/A',
                'engine': '1.0'
            },
            data_quality_score=data_quality_score
        )
        
        # Store forecast for future analysis
        if trend_key not in self.forecast_history:
            self.forecast_history[trend_key] = []
        self.forecast_history[trend_key].append(forecast)
        
        logger.info(f"Generated comprehensive forecast for {trend_id}")
        return forecast
    
    async def _prophet_forecast(
        self, 
        df: pd.DataFrame, 
        trend_key: str,
        horizon_days: int
    ) -> Tuple[Dict[str, Any], float]:
        """Generate Prophet forecast"""
        
        # Prepare data for Prophet
        prophet_df = df[['ds', 'y']].copy()
        prophet_df = prophet_df.dropna()
        
        # Initialize or get existing model
        if trend_key not in self.prophet_models:
            model = Prophet(
                daily_seasonality=True,
                weekly_seasonality=True,
                yearly_seasonality=False,  # Not enough data
                seasonality_mode='multiplicative',
                changepoint_prior_scale=0.05,
                seasonality_prior_scale=10
            )
            
            # Add custom seasonalities if we have enough data
            if len(prophet_df) > 14:
                model.add_seasonality(
                    name='weekly', 
                    period=7, 
                    fourier_order=3
                )
            
            # Fit model
            model.fit(prophet_df)
            self.prophet_models[trend_key] = model
        else:
            model = self.prophet_models[trend_key]
        
        # Create future dataframe
        future = model.make_future_dataframe(periods=horizon_days)
        
        # Generate forecast
        forecast = model.predict(future)
        
        # Extract forecast data
        forecast_data = forecast.tail(horizon_days)
        
        # Calculate confidence based on uncertainty intervals
        uncertainty = forecast_data['yhat_upper'] - forecast_data['yhat_lower']
        avg_uncertainty = uncertainty.mean()
        avg_prediction = forecast_data['yhat'].mean()
        
        confidence = max(0.0, 1.0 - (avg_uncertainty / max(avg_prediction, 1)))
        
        result = {
            'predictions': forecast_data['yhat'].tolist(),
            'lower_bound': forecast_data['yhat_lower'].tolist(),
            'upper_bound': forecast_data['yhat_upper'].tolist(),
            'dates': forecast_data['ds'].dt.strftime('%Y-%m-%d').tolist(),
            'trend': forecast_data['trend'].tolist(),
            'seasonal': forecast_data.get('weekly', [0] * len(forecast_data)),
            'components': {
                'trend': forecast_data['trend'].iloc[-1],
                'seasonal_strength': forecast_data.get('weekly', pd.Series([0])).std()
            }
        }
        
        return result, confidence
    
    async def _lstm_forecast(
        self, 
        df: pd.DataFrame, 
        trend_key: str,
        horizon_days: int
    ) -> Tuple[Dict[str, Any], float]:
        """Generate LSTM forecast"""
        
        # Prepare data
        feature_columns = ['volume', 'engagement_rate', 'creator_count', 'reach', 'virality_score']
        available_columns = [col for col in feature_columns if col in df.columns]
        
        if len(available_columns) < 2:
            raise ValueError(f"Insufficient features for LSTM: {available_columns}")
        
        data = df[available_columns].values
        
        # Scale data
        if trend_key not in self.scalers:
            self.scalers[trend_key] = MinMaxScaler()
            scaled_data = self.scalers[trend_key].fit_transform(data)
        else:
            scaled_data = self.scalers[trend_key].transform(data)
        
        # Create sequences
        sequence_length = min(self.config['sequence_length'], len(scaled_data) // 2)
        X, y = self._create_sequences(scaled_data, sequence_length)
        
        if len(X) == 0:
            raise ValueError("Insufficient data for sequence creation")
        
        # Initialize or get model
        if trend_key not in self.lstm_models:
            model = LSTMTrendPredictor(
                input_size=len(available_columns),
                hidden_size=64,
                num_layers=2,
                output_size=1
            )
            
            # Train model
            self._train_lstm_model(model, X, y)
            self.lstm_models[trend_key] = model
        else:
            model = self.lstm_models[trend_key]
        
        # Generate predictions
        model.eval()
        with torch.no_grad():
            # Use last sequence as input
            last_sequence = torch.FloatTensor(X[-1:])
            
            predictions = []
            current_input = last_sequence
            
            for _ in range(horizon_days):
                pred, phase_logits = model(current_input)
                predictions.append(pred.item())
                
                # Update input sequence for next prediction
                new_input = torch.zeros_like(current_input)
                new_input[0, :-1] = current_input[0, 1:]
                new_input[0, -1, 0] = pred.item()  # Use prediction as next input
                current_input = new_input
        
        # Inverse scale predictions (only for volume column)
        volume_index = available_columns.index('volume') if 'volume' in available_columns else 0
        dummy_array = np.zeros((len(predictions), len(available_columns)))
        dummy_array[:, volume_index] = predictions
        
        inverse_scaled = self.scalers[trend_key].inverse_transform(dummy_array)
        final_predictions = inverse_scaled[:, volume_index].tolist()
        
        # Calculate confidence based on historical performance
        confidence = self._calculate_lstm_confidence(model, X, y)
        
        # Create forecast dates
        last_date = df['ds'].iloc[-1]
        forecast_dates = [
            (last_date + timedelta(days=i+1)).strftime('%Y-%m-%d')
            for i in range(horizon_days)
        ]
        
        result = {
            'predictions': final_predictions,
            'dates': forecast_dates,
            'confidence_intervals': self._calculate_lstm_intervals(final_predictions),
            'model_type': 'LSTM',
            'features_used': available_columns
        }
        
        return result, confidence
    
    def _create_sequences(self, data: np.ndarray, sequence_length: int) -> Tuple[np.ndarray, np.ndarray]:
        """Create sequences for LSTM training"""
        X, y = [], []
        
        for i in range(sequence_length, len(data)):
            X.append(data[i-sequence_length:i])
            y.append(data[i, 0])  # Predict volume (first column)
        
        return np.array(X), np.array(y)
    
    def _train_lstm_model(self, model: LSTMTrendPredictor, X: np.ndarray, y: np.ndarray):
        """Train LSTM model"""
        # Convert to tensors
        X_tensor = torch.FloatTensor(X)
        y_tensor = torch.FloatTensor(y).view(-1, 1)
        
        # Create data loader
        dataset = TensorDataset(X_tensor, y_tensor)
        dataloader = DataLoader(dataset, batch_size=32, shuffle=True)
        
        # Training setup
        optimizer = optim.Adam(model.parameters(), lr=0.001)
        criterion = nn.MSELoss()
        
        # Training loop
        model.train()
        epochs = 50
        
        for epoch in range(epochs):
            total_loss = 0
            for batch_x, batch_y in dataloader:
                optimizer.zero_grad()
                
                predictions, _ = model(batch_x)
                loss = criterion(predictions, batch_y)
                
                loss.backward()
                optimizer.step()
                
                total_loss += loss.item()
            
            if epoch % 10 == 0:
                logger.debug(f"Epoch {epoch}, Loss: {total_loss/len(dataloader):.4f}")
    
    def _calculate_lstm_confidence(self, model: LSTMTrendPredictor, X: np.ndarray, y: np.ndarray) -> float:
        """Calculate LSTM model confidence based on validation performance"""
        if len(X) < 4:
            return 0.5
        
        # Use last 20% as validation
        split_idx = int(len(X) * 0.8)
        X_val = torch.FloatTensor(X[split_idx:])
        y_val = y[split_idx:]
        
        model.eval()
        with torch.no_grad():
            pred_val, _ = model(X_val)
            predictions = pred_val.squeeze().numpy()
        
        # Calculate R²
        mse = mean_squared_error(y_val, predictions)
        variance = np.var(y_val)
        
        if variance > 0:
            r_squared = 1 - (mse / variance)
            confidence = max(0.0, min(1.0, r_squared))
        else:
            confidence = 0.5
        
        return confidence
    
    def _calculate_lstm_intervals(self, predictions: List[float]) -> Dict[str, List[float]]:
        """Calculate confidence intervals for LSTM predictions"""
        # Simple confidence intervals based on prediction variance
        std_dev = np.std(predictions) if len(predictions) > 1 else np.mean(predictions) * 0.1
        
        lower_bound = [max(0, p - 1.96 * std_dev) for p in predictions]
        upper_bound = [p + 1.96 * std_dev for p in predictions]
        
        return {
            'lower_bound': lower_bound,
            'upper_bound': upper_bound
        }
    
    async def _rule_based_forecast(
        self, 
        df: pd.DataFrame, 
        trend_key: str,
        horizon_days: int
    ) -> Tuple[Dict[str, Any], float]:
        """Generate rule-based forecast as fallback"""
        
        # Simple trend analysis
        values = df['y'].values
        
        # Calculate recent trend
        if len(values) >= 7:
            recent_avg = np.mean(values[-7:])
            older_avg = np.mean(values[-14:-7]) if len(values) >= 14 else np.mean(values[:-7])
            
            if older_avg > 0:
                growth_rate = (recent_avg - older_avg) / older_avg
            else:
                growth_rate = 0.0
        else:
            growth_rate = 0.0
            recent_avg = np.mean(values)
        
        # Generate simple predictions
        predictions = []
        base_value = values[-1] if len(values) > 0 else 1000
        
        for day in range(horizon_days):
            # Apply growth rate with diminishing returns
            diminishing_factor = 1.0 / (1 + day * 0.05)
            predicted_value = base_value * (1 + growth_rate * diminishing_factor)
            
            # Add some random variation
            noise = np.random.normal(0, predicted_value * 0.05)
            predicted_value += noise
            
            # Ensure positive
            predicted_value = max(100, predicted_value)
            predictions.append(predicted_value)
            
            # Update base for next day
            base_value = predicted_value
        
        # Create forecast dates
        last_date = df['ds'].iloc[-1]
        forecast_dates = [
            (last_date + timedelta(days=i+1)).strftime('%Y-%m-%d')
            for i in range(horizon_days)
        ]
        
        # Simple confidence based on data consistency
        if len(values) > 5:
            cv = np.std(values[-5:]) / (np.mean(values[-5:]) + 1e-6)
            confidence = max(0.3, 1.0 - cv)  # Lower confidence for high variability
        else:
            confidence = 0.5
        
        result = {
            'predictions': predictions,
            'dates': forecast_dates,
            'growth_rate': growth_rate,
            'confidence_intervals': {
                'lower_bound': [p * 0.8 for p in predictions],
                'upper_bound': [p * 1.2 for p in predictions]
            },
            'model_type': 'rule_based'
        }
        
        return result, confidence
    
    def _create_ensemble_forecast(
        self,
        forecasts: Dict[str, Optional[Dict[str, Any]]],
        confidences: Dict[str, float]
    ) -> Tuple[Dict[str, Any], float]:
        """Create ensemble forecast from individual model predictions"""
        
        weights = self.config['ensemble_weights']
        valid_forecasts = {k: v for k, v in forecasts.items() if v is not None}
        
        if not valid_forecasts:
            # Return default forecast
            default_predictions = [1000 + i * 10 for i in range(30)]
            return {
                'predictions': default_predictions,
                'method': 'default',
                'component_weights': {}
            }, 0.3
        
        # Normalize weights for available forecasts
        total_weight = sum(weights.get(k, 0) * confidences[k] for k in valid_forecasts.keys())
        
        if total_weight == 0:
            # Equal weighting
            normalized_weights = {k: 1/len(valid_forecasts) for k in valid_forecasts.keys()}
        else:
            normalized_weights = {
                k: (weights.get(k, 0) * confidences[k]) / total_weight 
                for k in valid_forecasts.keys()
            }
        
        # Combine predictions
        prediction_length = min(len(f['predictions']) for f in valid_forecasts.values())
        ensemble_predictions = []
        
        for i in range(prediction_length):
            weighted_pred = sum(
                normalized_weights[k] * f['predictions'][i] 
                for k, f in valid_forecasts.items()
            )
            ensemble_predictions.append(weighted_pred)
        
        # Calculate ensemble confidence
        weighted_confidence = sum(
            normalized_weights[k] * confidences[k] 
            for k in valid_forecasts.keys()
        )
        
        # Get dates from any available forecast
        dates = next(iter(valid_forecasts.values()))['dates'][:prediction_length]
        
        result = {
            'predictions': ensemble_predictions,
            'dates': dates,
            'method': 'weighted_ensemble',
            'component_weights': normalized_weights,
            'component_forecasts': valid_forecasts
        }
        
        return result, weighted_confidence
    
    def _assess_data_quality(self, df: pd.DataFrame) -> float:
        """Assess data quality for forecasting"""
        scores = []
        
        # Completeness score
        completeness = 1.0 - df.isnull().sum().sum() / (len(df) * len(df.columns))
        scores.append(completeness * 0.3)
        
        # Recency score
        last_date = df['ds'].max()
        days_since_last = (datetime.now() - last_date).days
        recency = max(0, 1.0 - days_since_last / 30)  # Penalize if older than 30 days
        scores.append(recency * 0.2)
        
        # Data volume score
        volume_score = min(1.0, len(df) / 30)  # Ideal: 30+ days of data
        scores.append(volume_score * 0.2)
        
        # Consistency score (low variance in day-to-day changes)
        if len(df) > 5:
            daily_changes = df['y'].pct_change().dropna()
            consistency = 1.0 - min(1.0, daily_changes.std() / 2)  # Cap at reasonable level
            scores.append(consistency * 0.3)
        else:
            scores.append(0.0)
        
        return sum(scores)
    
    def _detect_trend_phase(self, df: pd.DataFrame) -> TrendPhase:
        """Detect current trend phase based on recent data"""
        values = df['y'].values
        
        if len(values) < 7:
            return TrendPhase.EMERGENCE
        
        # Calculate growth rates for different periods
        recent_7 = np.mean(values[-7:])
        recent_14 = np.mean(values[-14:]) if len(values) >= 14 else recent_7
        recent_21 = np.mean(values[-21:]) if len(values) >= 21 else recent_14
        
        # Growth rate analysis
        short_growth = (recent_7 - recent_14) / max(recent_14, 1)
        long_growth = (recent_14 - recent_21) / max(recent_21, 1)
        
        # Determine phase based on growth patterns
        if short_growth > 0.3:  # 30%+ recent growth
            if long_growth > 0.2:
                return TrendPhase.RAPID_GROWTH
            else:
                return TrendPhase.EARLY_GROWTH
        elif short_growth > 0.05:  # 5-30% growth
            return TrendPhase.EARLY_GROWTH
        elif short_growth > -0.05:  # Stable
            if recent_7 > np.mean(values):  # Above average
                return TrendPhase.PEAK
            else:
                return TrendPhase.SATURATION
        else:  # Declining
            return TrendPhase.DECLINE
    
    def _predict_phase_transitions(
        self, 
        df: pd.DataFrame, 
        ensemble_forecast: Dict[str, Any],
        horizon_days: int
    ) -> Dict[str, datetime]:
        """Predict when trend will transition between phases"""
        
        transitions = {}
        predictions = ensemble_forecast['predictions']
        dates = [datetime.strptime(d, '%Y-%m-%d') for d in ensemble_forecast['dates']]
        
        # Find peak (maximum predicted value)
        if predictions:
            peak_idx = np.argmax(predictions)
            if peak_idx < len(dates):
                transitions[TrendPhase.PEAK.value] = dates[peak_idx]
            
            # Find decline start (first significant drop after peak)
            for i in range(peak_idx + 1, len(predictions) - 2):
                if predictions[i] < predictions[peak_idx] * 0.9:  # 10% drop from peak
                    if i < len(dates):
                        transitions[TrendPhase.DECLINE.value] = dates[i]
                    break
        
        return transitions
    
    async def _detect_early_signals(self, trend_key: str, platform: str) -> List[EarlySignal]:
        """Detect early signals of trend emergence"""
        signals = []
        
        # Mock early signals for MVP
        signal_types = [
            'influencer_adoption', 'hashtag_acceleration', 'cross_platform_spillover',
            'creator_diversity_increase', 'engagement_velocity', 'search_volume_spike'
        ]
        
        for signal_type in signal_types[:3]:  # Return top 3 signals
            strength = np.random.uniform(0.4, 0.9)
            confidence = np.random.uniform(0.6, 0.95)
            
            if strength > self.config['early_signal_threshold']:
                signal = EarlySignal(
                    signal_type=signal_type,
                    platform=platform,
                    strength=strength,
                    confidence=confidence,
                    first_detected=datetime.now() - timedelta(days=np.random.randint(1, 7)),
                    supporting_evidence=[
                        f"Detected in {signal_type} analysis",
                        "Pattern recognition confidence high",
                        "Historical correlation strong"
                    ],
                    false_positive_probability=1.0 - confidence
                )
                signals.append(signal)
        
        return signals
    
    async def _analyze_cross_platform_correlations(self, trend_id: str) -> Dict[str, float]:
        """Analyze correlations between platforms for the same trend"""
        correlations = {}
        
        platforms = self.config['platforms']
        base_platform = platforms[0] if platforms else 'instagram'
        
        for platform in platforms:
            if platform != base_platform:
                trend_key_1 = f"{trend_id}_{base_platform}"
                trend_key_2 = f"{trend_id}_{platform}"
                
                if trend_key_1 in self.trend_history and trend_key_2 in self.trend_history:
                    df1 = self.trend_history[trend_key_1]
                    df2 = self.trend_history[trend_key_2]
                    
                    # Calculate correlation between volume time series
                    if len(df1) > 5 and len(df2) > 5:
                        min_len = min(len(df1), len(df2))
                        corr = np.corrcoef(df1['y'][-min_len:], df2['y'][-min_len:])[0, 1]
                        correlations[platform] = corr if not np.isnan(corr) else 0.0
                    else:
                        correlations[platform] = 0.0
                else:
                    correlations[platform] = 0.0
        
        return correlations
    
    async def _generate_cross_platform_forecasts(
        self,
        trend_id: str,
        horizon_days: int,
        base_forecast: Dict[str, Any]
    ) -> Dict[str, Dict[str, Any]]:
        """Generate forecasts for other platforms based on correlations"""
        
        cross_platform_forecasts = {}
        platform_correlations = await self._analyze_cross_platform_correlations(trend_id)
        
        base_predictions = base_forecast['predictions']
        
        for platform, correlation in platform_correlations.items():
            # Adjust predictions based on correlation
            if abs(correlation) > 0.3:  # Significant correlation
                adjusted_predictions = [
                    pred * (1 + correlation * 0.2) for pred in base_predictions
                ]
            else:
                # Use platform-specific baseline
                platform_multipliers = {
                    'tiktok': 1.2, 'instagram': 1.0, 'youtube': 0.8, 'twitter': 0.7
                }
                multiplier = platform_multipliers.get(platform, 1.0)
                adjusted_predictions = [pred * multiplier for pred in base_predictions]
            
            cross_platform_forecasts[platform] = {
                'predictions': adjusted_predictions,
                'correlation_used': correlation,
                'confidence': abs(correlation) if abs(correlation) > 0.3 else 0.5
            }
        
        return cross_platform_forecasts
    
    def _analyze_seasonal_patterns(self, df: pd.DataFrame) -> Tuple[Dict[str, float], Dict[str, float]]:
        """Analyze seasonal and weekly patterns"""
        
        # Monthly seasonal factors
        df['month'] = df['ds'].dt.month
        monthly_avg = df.groupby('month')['y'].mean()
        overall_avg = df['y'].mean()
        
        seasonal_factors = {}
        for month in range(1, 13):
            if month in monthly_avg.index:
                seasonal_factors[str(month)] = monthly_avg[month] / overall_avg
            else:
                seasonal_factors[str(month)] = 1.0
        
        # Weekly patterns
        df['weekday'] = df['ds'].dt.day_name()
        weekly_avg = df.groupby('weekday')['y'].mean()
        
        weekly_patterns = {}
        for day in ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']:
            if day in weekly_avg.index:
                weekly_patterns[day.lower()] = weekly_avg[day] / overall_avg
            else:
                weekly_patterns[day.lower()] = 1.0
        
        return seasonal_factors, weekly_patterns
    
    def _calculate_optimal_entry_window(
        self,
        ensemble_forecast: Dict[str, Any],
        phase_transitions: Dict[str, datetime]
    ) -> Tuple[datetime, datetime]:
        """Calculate optimal window for entering the trend"""
        
        # Default to immediate entry for 7 days
        start_time = datetime.now()
        end_time = start_time + timedelta(days=7)
        
        # Adjust based on predicted peak
        if TrendPhase.PEAK.value in phase_transitions:
            peak_date = phase_transitions[TrendPhase.PEAK.value]
            
            # Optimal entry is 3-7 days before peak
            optimal_start = peak_date - timedelta(days=7)
            optimal_end = peak_date - timedelta(days=2)
            
            # Ensure future dates
            if optimal_start > start_time:
                start_time = optimal_start
                end_time = optimal_end
        
        return (start_time, end_time)
    
    def _calculate_opportunity_score(
        self,
        current_phase: TrendPhase,
        ensemble_forecast: Dict[str, Any],
        early_signals: List[EarlySignal]
    ) -> float:
        """Calculate opportunity score for entering the trend"""
        
        scores = []
        
        # Phase-based scoring
        phase_scores = {
            TrendPhase.EMERGENCE: 0.9,
            TrendPhase.EARLY_GROWTH: 0.8,
            TrendPhase.RAPID_GROWTH: 0.7,
            TrendPhase.PEAK: 0.5,
            TrendPhase.SATURATION: 0.3,
            TrendPhase.DECLINE: 0.1,
            TrendPhase.REVIVAL: 0.6
        }
        scores.append(phase_scores.get(current_phase, 0.5) * 0.4)
        
        # Growth potential from forecast
        predictions = ensemble_forecast.get('predictions', [])
        if len(predictions) >= 2:
            growth_potential = (max(predictions) - predictions[0]) / max(predictions[0], 1)
            growth_score = min(1.0, growth_potential)
            scores.append(growth_score * 0.3)
        else:
            scores.append(0.5 * 0.3)
        
        # Early signal strength
        if early_signals:
            signal_score = np.mean([s.strength for s in early_signals])
            scores.append(signal_score * 0.3)
        else:
            scores.append(0.0)
        
        return sum(scores)
    
    def _identify_risk_factors(
        self,
        df: pd.DataFrame,
        ensemble_forecast: Dict[str, Any],
        current_phase: TrendPhase,
        data_quality: float
    ) -> List[str]:
        """Identify risk factors for the trend"""
        
        risks = []
        
        # Data quality risks
        if data_quality < 0.7:
            risks.append(f"Low data quality (score: {data_quality:.2f})")
        
        # Phase-based risks
        if current_phase in [TrendPhase.PEAK, TrendPhase.SATURATION]:
            risks.append("Trend may be past its prime")
        elif current_phase == TrendPhase.DECLINE:
            risks.append("Trend is in decline phase")
        
        # Volatility risks
        recent_values = df['y'].values[-10:] if len(df) >= 10 else df['y'].values
        if len(recent_values) > 2:
            volatility = np.std(recent_values) / np.mean(recent_values)
            if volatility > 0.5:
                risks.append("High volatility detected")
        
        # Forecast confidence risks
        ensemble_confidence = ensemble_forecast.get('confidence', 0.0)
        if ensemble_confidence < 0.6:
            risks.append("Low forecast confidence")
        
        # Growth sustainability
        predictions = ensemble_forecast.get('predictions', [])
        if len(predictions) >= 7:
            late_growth = (predictions[-1] - predictions[-7]) / max(predictions[-7], 1)
            if late_growth < -0.2:  # 20% decline expected
                risks.append("Significant decline predicted")
        
        return risks
    
    def _create_default_forecast(
        self,
        trend_id: str,
        platform: str,
        forecast_horizon_days: int
    ) -> TrendForecast:
        """Create default forecast when no data is available"""
        
        # Generate basic default predictions
        base_value = 1000
        predictions = [base_value * (1 + i * 0.02) for i in range(forecast_horizon_days)]
        
        forecast_dates = [
            (datetime.now() + timedelta(days=i+1)).strftime('%Y-%m-%d')
            for i in range(forecast_horizon_days)
        ]
        
        default_forecast = {
            'predictions': predictions,
            'dates': forecast_dates,
            'method': 'default',
            'confidence': 0.3
        }
        
        return TrendForecast(
            trend_id=trend_id,
            trend_name=trend_id.replace('_', ' ').title(),
            platform=platform,
            current_phase=TrendPhase.EMERGENCE,
            forecast_horizon_days=forecast_horizon_days,
            
            prophet_forecast={},
            prophet_confidence=0.0,
            
            lstm_forecast={},
            lstm_confidence=0.0,
            
            ensemble_prediction=default_forecast,
            ensemble_confidence=0.3,
            
            phase_transitions={},
            peak_prediction=datetime.now() + timedelta(days=14),
            decline_prediction=datetime.now() + timedelta(days=30),
            
            early_signals=[],
            signal_strength=0.0,
            
            platform_correlations={},
            cross_platform_forecast={},
            
            seasonal_factors={str(i): 1.0 for i in range(1, 13)},
            weekly_patterns={day: 1.0 for day in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']},
            
            optimal_entry_window=(datetime.now(), datetime.now() + timedelta(days=7)),
            risk_factors=["Limited historical data", "Default forecast used"],
            opportunity_score=0.5,
            
            forecast_timestamp=datetime.now(),
            model_versions={'engine': '1.0'},
            data_quality_score=0.3
        )
    
    async def get_trending_forecasts(
        self,
        platform: str = "instagram",
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """Get top trending forecasts for a platform"""
        
        forecasts = []
        
        # Get recent forecasts for all trends
        for trend_key, forecast_list in self.forecast_history.items():
            if trend_key.endswith(f"_{platform}") and forecast_list:
                latest_forecast = forecast_list[-1]
                
                forecast_summary = {
                    'trend_id': latest_forecast.trend_id,
                    'trend_name': latest_forecast.trend_name,
                    'current_phase': latest_forecast.current_phase.value,
                    'opportunity_score': latest_forecast.opportunity_score,
                    'ensemble_confidence': latest_forecast.ensemble_confidence,
                    'signal_strength': latest_forecast.signal_strength,
                    'forecast_timestamp': latest_forecast.forecast_timestamp.isoformat(),
                    'peak_prediction': latest_forecast.peak_prediction.isoformat() if latest_forecast.peak_prediction else None,
                    'risk_count': len(latest_forecast.risk_factors)
                }
                
                forecasts.append(forecast_summary)
        
        # Sort by opportunity score
        forecasts.sort(key=lambda x: x['opportunity_score'], reverse=True)
        
        return forecasts[:limit]
    
    def get_engine_status(self) -> Dict[str, Any]:
        """Get engine status and capabilities"""
        return {
            'engine_version': '1.0',
            'prophet_available': self.prophet_available,
            'torch_available': self.torch_available,
            'total_trends_tracked': len(self.trend_history),
            'total_forecasts_generated': sum(len(f) for f in self.forecast_history.values()),
            'active_models': {
                'prophet': len(self.prophet_models),
                'lstm': len(self.lstm_models)
            },
            'supported_platforms': self.config['platforms'],
            'forecast_horizon_days': self.config['forecast_horizon_days'],
            'last_updated': datetime.now().isoformat()
        }


# Global engine instance
trend_forecasting_engine = TrendForecastingEngine()


# Convenience functions for external integration
async def forecast_trend(trend_id: str, platform: str = "instagram") -> TrendForecast:
    """Generate trend forecast"""
    return await trend_forecasting_engine.forecast_trend(trend_id, platform)


async def get_trending_forecasts(platform: str = "instagram") -> List[Dict[str, Any]]:
    """Get trending forecasts for platform"""
    return await trend_forecasting_engine.get_trending_forecasts(platform)


def get_forecasting_status() -> Dict[str, Any]:
    """Get forecasting engine status"""
    return trend_forecasting_engine.get_engine_status()