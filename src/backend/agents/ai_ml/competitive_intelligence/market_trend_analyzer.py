"""
Auriel AI - Market Trend Analysis System
Advanced industry-wide pattern recognition and trend forecasting

Provides comprehensive market intelligence through:
- Real-time trend detection and analysis
- Cross-platform pattern recognition
- Viral content pattern identification
- Industry evolution forecasting
- Competitive trend mapping
- Market opportunity identification
- Trend impact assessment
"""

import asyncio
import json
import logging
from typing import Dict, List, Any, Optional, Tuple, Set
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import numpy as np
import pandas as pd
import statistics
from collections import defaultdict, Counter, deque
import hashlib
import re
import time
from enum import Enum

# Advanced analytics dependencies
try:
    from sklearn.cluster import KMeans, DBSCAN
    from sklearn.decomposition import PCA
    from sklearn.preprocessing import StandardScaler, MinMaxScaler
    from sklearn.ensemble import IsolationForest
    from sklearn.metrics.pairwise import cosine_similarity
    import networkx as nx
    import matplotlib.pyplot as plt
    import seaborn as sns
    from scipy import stats
    from scipy.signal import find_peaks
except ImportError as e:
    logging.warning(f"Advanced analytics dependencies not available: {e}. Using basic analysis.")

class TrendType(Enum):
    EMERGING = "emerging"
    GROWING = "growing"
    PEAK = "peak"
    DECLINING = "declining"
    CYCLICAL = "cyclical"
    SEASONAL = "seasonal"
    DISRUPTIVE = "disruptive"

class TrendScope(Enum):
    GLOBAL = "global"
    REGIONAL = "regional"
    PLATFORM_SPECIFIC = "platform_specific"
    NICHE = "niche"
    CROSS_PLATFORM = "cross_platform"

@dataclass
class TrendSignal:
    """Represents a detected trend signal"""
    signal_id: str
    signal_name: str
    signal_type: TrendType
    signal_strength: float  # 0-1, strength of the signal
    confidence_level: float  # 0-1, confidence in detection
    first_detected: str  # ISO timestamp
    last_updated: str   # ISO timestamp
    platforms_affected: List[str]
    scope: TrendScope
    keywords: List[str]
    hashtags: List[str]
    growth_rate: float  # percentage growth rate
    momentum_score: float  # 0-1, current momentum
    peak_prediction: Optional[str]  # predicted peak date
    supporting_evidence: List[str]
    related_signals: List[str]

@dataclass
class ViralPattern:
    """Represents a viral content pattern"""
    pattern_id: str
    pattern_name: str
    pattern_category: str  # content, format, timing, engagement
    viral_indicators: List[str]
    success_probability: float  # 0-1, likelihood of going viral
    optimal_timing: Dict[str, Any]
    content_characteristics: List[str]
    platform_optimization: Dict[str, float]  # platform -> effectiveness score
    audience_resonance: Dict[str, float]  # demographic -> resonance score
    replication_difficulty: str  # easy, medium, hard
    sustainability: str  # one_time, repeatable, evergreen
    examples: List[Dict[str, Any]]
    effectiveness_metrics: Dict[str, float]

@dataclass
class MarketEvolution:
    """Represents market evolution analysis"""
    evolution_id: str
    timeframe: str  # weekly, monthly, quarterly, yearly
    evolution_stage: str  # emerging, growth, maturity, decline, transformation
    key_drivers: List[str]
    disruptive_forces: List[str]
    evolutionary_patterns: List[str]
    platform_evolution: Dict[str, str]  # platform -> evolution stage
    content_evolution: Dict[str, str]   # content type -> evolution stage
    audience_evolution: Dict[str, str]  # audience segment -> evolution stage
    technology_impacts: List[str]
    regulatory_impacts: List[str]
    economic_impacts: List[str]
    future_scenarios: List[Dict[str, Any]]
    transformation_timeline: Dict[str, str]

@dataclass
class CompetitiveTrendMap:
    """Maps competitive landscape trends"""
    map_id: str
    analysis_date: str
    trend_clusters: List[Dict[str, Any]]
    competitive_movements: List[Dict[str, Any]]
    market_convergences: List[str]
    differentiation_opportunities: List[str]
    threat_assessments: List[Dict[str, Any]]
    opportunity_windows: List[Dict[str, Any]]
    strategic_implications: List[str]
    action_recommendations: List[str]

@dataclass
class TrendForecast:
    """Comprehensive trend forecasting"""
    forecast_id: str
    forecast_horizon: str  # 1_month, 3_months, 6_months, 1_year
    emerging_trends: List[TrendSignal]
    declining_trends: List[TrendSignal]
    stable_trends: List[TrendSignal]
    disruptive_possibilities: List[Dict[str, Any]]
    market_opportunities: List[Dict[str, Any]]
    risk_factors: List[Dict[str, Any]]
    confidence_intervals: Dict[str, Tuple[float, float]]
    scenario_probabilities: Dict[str, float]
    strategic_recommendations: List[str]
    monitoring_priorities: List[str]

@dataclass
class MarketIntelligence:
    """Complete market intelligence report"""
    intelligence_id: str
    analysis_timestamp: str
    current_trends: List[TrendSignal]
    viral_patterns: List[ViralPattern]
    market_evolution: MarketEvolution
    competitive_trend_map: CompetitiveTrendMap
    trend_forecast: TrendForecast
    industry_insights: List[str]
    strategic_priorities: List[str]
    competitive_alerts: List[Dict[str, Any]]
    opportunity_assessment: Dict[str, Any]

class MarketTrendAnalyzer:
    """Advanced market trend analysis and forecasting system"""
    
    def __init__(self, config: Optional[Dict] = None):
        self.config = config or {}
        self.logger = self._setup_logging()
        
        # Data storage
        self.trend_database = []
        self.signal_history = deque(maxlen=10000)  # Rolling window
        self.pattern_library = {}
        self.market_snapshots = []
        
        # Analysis models
        self._initialize_analysis_models()
        
        # Trend detection parameters
        self.detection_params = {
            'min_signal_strength': 0.3,
            'confidence_threshold': 0.6,
            'growth_rate_threshold': 0.15,  # 15% growth threshold
            'momentum_decay': 0.1,
            'pattern_similarity_threshold': 0.7
        }
        
        # Market intelligence frameworks
        self.trend_frameworks = self._initialize_trend_frameworks()
    
    def _setup_logging(self) -> logging.Logger:
        """Setup logging configuration"""
        logger = logging.getLogger('MarketTrendAnalyzer')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
        
        return logger
    
    def _initialize_analysis_models(self):
        """Initialize machine learning models for trend analysis"""
        try:
            # Clustering models for pattern detection
            self.trend_clusterer = KMeans(n_clusters=15, random_state=42)
            self.anomaly_detector = IsolationForest(contamination=0.1, random_state=42)
            
            # Scaling for normalization
            self.trend_scaler = StandardScaler()
            self.signal_scaler = MinMaxScaler()
            
            # Dimensionality reduction
            self.pattern_reducer = PCA(n_components=8)
            
            self.models_available = True
            self.logger.info("Analysis models initialized successfully")
            
        except Exception as e:
            self.logger.warning(f"Analysis models not available: {e}. Using statistical analysis.")
            self.models_available = False
    
    def _initialize_trend_frameworks(self) -> Dict[str, Dict[str, Any]]:
        """Initialize trend analysis frameworks"""
        
        return {
            'trend_categories': {
                'content_trends': [
                    'format_innovation', 'storytelling_evolution', 'production_quality_shift',
                    'interactive_content', 'personalization_trends', 'authenticity_movement'
                ],
                'platform_trends': [
                    'algorithm_changes', 'feature_adoption', 'user_behavior_shifts',
                    'monetization_evolution', 'creator_economy_changes', 'cross_platform_integration'
                ],
                'audience_trends': [
                    'demographic_shifts', 'consumption_patterns', 'engagement_preferences',
                    'attention_span_changes', 'device_usage_evolution', 'social_behavior_trends'
                ],
                'technology_trends': [
                    'ai_integration', 'ar_vr_adoption', 'automation_tools', 
                    'analytics_advancement', 'creation_tools_evolution', 'distribution_innovation'
                ],
                'cultural_trends': [
                    'social_movements', 'generational_shifts', 'values_evolution',
                    'lifestyle_changes', 'communication_styles', 'identity_expression'
                ]
            },
            'viral_indicators': {
                'growth_patterns': [
                    'exponential_growth', 'hockey_stick_growth', 'viral_cascade',
                    'network_effect', 'social_proof_amplification', 'algorithmic_boost'
                ],
                'content_signals': [
                    'emotional_resonance', 'shareability_factor', 'conversation_starter',
                    'timing_relevance', 'cultural_alignment', 'novelty_factor'
                ],
                'engagement_signals': [
                    'high_completion_rate', 'rapid_sharing', 'comment_velocity',
                    'cross_platform_spread', 'influencer_adoption', 'mainstream_pickup'
                ]
            },
            'market_phases': [
                'innovation_phase', 'early_adoption_phase', 'growth_phase',
                'maturity_phase', 'saturation_phase', 'decline_or_transformation_phase'
            ]
        }
    
    async def analyze_market_trends(
        self,
        data_sources: Dict[str, List[Dict]],
        analysis_timeframe: str = "30_days",
        include_forecasting: bool = True
    ) -> MarketIntelligence:
        """
        Perform comprehensive market trend analysis
        
        Args:
            data_sources: Dictionary of data from various sources (social media, competitors, etc.)
            analysis_timeframe: Timeframe for analysis (7_days, 30_days, 90_days, 1_year)
            include_forecasting: Whether to include trend forecasting
            
        Returns:
            MarketIntelligence with comprehensive trend analysis
        """
        
        self.logger.info(f"Starting market trend analysis for {analysis_timeframe}")
        
        try:
            # Process and normalize data from all sources
            processed_data = await self._process_data_sources(data_sources, analysis_timeframe)
            
            # Detect current trends
            current_trends = await self._detect_current_trends(processed_data)
            
            # Identify viral patterns
            viral_patterns = await self._identify_viral_patterns(processed_data, current_trends)
            
            # Analyze market evolution
            market_evolution = await self._analyze_market_evolution(processed_data, current_trends)
            
            # Create competitive trend map
            competitive_map = await self._create_competitive_trend_map(processed_data, current_trends)
            
            # Generate forecasts if requested
            trend_forecast = None
            if include_forecasting:
                trend_forecast = await self._generate_trend_forecast(current_trends, market_evolution)
            
            # Generate strategic insights
            industry_insights = await self._generate_industry_insights(
                current_trends, viral_patterns, market_evolution
            )
            
            # Identify strategic priorities
            strategic_priorities = await self._identify_strategic_priorities(
                current_trends, competitive_map, trend_forecast
            )
            
            # Generate competitive alerts
            competitive_alerts = await self._generate_competitive_alerts(current_trends, competitive_map)
            
            # Assess opportunities
            opportunity_assessment = await self._assess_opportunities(
                current_trends, market_evolution, competitive_map
            )
            
            # Create comprehensive intelligence report
            intelligence_id = hashlib.md5(
                f"market_intel_{datetime.now().isoformat()}".encode()
            ).hexdigest()[:8]
            
            intelligence = MarketIntelligence(
                intelligence_id=intelligence_id,
                analysis_timestamp=datetime.now().isoformat(),
                current_trends=current_trends,
                viral_patterns=viral_patterns,
                market_evolution=market_evolution,
                competitive_trend_map=competitive_map,
                trend_forecast=trend_forecast or self._create_empty_forecast(),
                industry_insights=industry_insights,
                strategic_priorities=strategic_priorities,
                competitive_alerts=competitive_alerts,
                opportunity_assessment=opportunity_assessment
            )
            
            # Store for historical analysis
            self.market_snapshots.append({
                'timestamp': datetime.now().isoformat(),
                'intelligence': intelligence
            })
            
            self.logger.info(f"Market trend analysis completed: {len(current_trends)} trends detected")
            return intelligence
            
        except Exception as e:
            self.logger.error(f"Error in market trend analysis: {e}")
            raise
    
    async def _process_data_sources(
        self,
        data_sources: Dict[str, List[Dict]],
        timeframe: str
    ) -> Dict[str, Any]:
        """Process and normalize data from various sources"""
        
        processed = {
            'content_data': [],
            'engagement_data': [],
            'platform_data': [],
            'competitor_data': [],
            'external_data': [],
            'temporal_data': {},
            'metadata': {
                'timeframe': timeframe,
                'sources': list(data_sources.keys()),
                'total_records': sum(len(source_data) for source_data in data_sources.values())
            }
        }
        
        # Process each data source
        for source_name, source_data in data_sources.items():
            self.logger.info(f"Processing {len(source_data)} records from {source_name}")
            
            for record in source_data:
                # Normalize record format
                normalized_record = await self._normalize_record(record, source_name)
                
                # Categorize into appropriate data type
                if 'content' in source_name.lower():
                    processed['content_data'].append(normalized_record)
                elif 'engagement' in source_name.lower():
                    processed['engagement_data'].append(normalized_record)
                elif 'platform' in source_name.lower():
                    processed['platform_data'].append(normalized_record)
                elif 'competitor' in source_name.lower():
                    processed['competitor_data'].append(normalized_record)
                else:
                    processed['external_data'].append(normalized_record)
        
        # Create temporal aggregations
        processed['temporal_data'] = await self._create_temporal_aggregations(processed)
        
        return processed
    
    async def _normalize_record(self, record: Dict[str, Any], source_name: str) -> Dict[str, Any]:
        """Normalize a data record from any source"""
        
        normalized = {
            'source': source_name,
            'timestamp': record.get('timestamp', datetime.now().isoformat()),
            'platform': record.get('platform', 'unknown'),
            'content_type': record.get('content_type', 'unknown'),
            'metrics': record.get('metrics', {}),
            'metadata': record.get('metadata', {}),
            'raw_data': record
        }
        
        # Extract key metrics
        if 'engagement_metrics' in record:
            normalized['metrics'].update(record['engagement_metrics'])
        
        # Extract text content for analysis
        text_fields = ['caption', 'description', 'title', 'content']
        normalized['text_content'] = ''
        
        for field in text_fields:
            if field in record:
                normalized['text_content'] += f" {record[field]}"
        
        normalized['text_content'] = normalized['text_content'].strip()
        
        # Extract hashtags and keywords
        if normalized['text_content']:
            normalized['hashtags'] = self._extract_hashtags(normalized['text_content'])
            normalized['keywords'] = self._extract_keywords(normalized['text_content'])
        else:
            normalized['hashtags'] = []
            normalized['keywords'] = []
        
        return normalized
    
    def _extract_hashtags(self, text: str) -> List[str]:
        """Extract hashtags from text"""
        hashtag_pattern = r'#\w+'
        hashtags = re.findall(hashtag_pattern, text.lower())
        return list(set(hashtags))  # Remove duplicates
    
    def _extract_keywords(self, text: str) -> List[str]:
        """Extract keywords from text using simple frequency analysis"""
        
        # Remove hashtags and mentions
        cleaned_text = re.sub(r'[#@]\w+', '', text.lower())
        
        # Simple keyword extraction (in production, use NLP libraries)
        words = re.findall(r'\b[a-z]{3,}\b', cleaned_text)
        
        # Filter common stop words
        stop_words = {'the', 'and', 'for', 'are', 'but', 'not', 'you', 'all', 'can', 'had', 'her', 'was', 'one', 'our', 'out', 'day', 'get', 'has', 'him', 'his', 'how', 'its', 'may', 'new', 'now', 'old', 'see', 'two', 'who', 'boy', 'did', 'she', 'use', 'her', 'now', 'air', 'day', 'end', 'why'}
        
        filtered_words = [word for word in words if word not in stop_words]
        
        # Return most frequent words
        word_freq = Counter(filtered_words)
        return [word for word, count in word_freq.most_common(10)]
    
    async def _create_temporal_aggregations(self, processed_data: Dict[str, Any]) -> Dict[str, Any]:
        """Create temporal aggregations for trend analysis"""
        
        temporal_data = {
            'hourly_trends': defaultdict(list),
            'daily_trends': defaultdict(list),
            'weekly_trends': defaultdict(list),
            'platform_trends': defaultdict(lambda: defaultdict(list)),
            'content_trends': defaultdict(lambda: defaultdict(list)),
            'hashtag_trends': defaultdict(lambda: defaultdict(int)),
            'keyword_trends': defaultdict(lambda: defaultdict(int))
        }
        
        # Aggregate all data by time periods
        all_data = (processed_data['content_data'] + 
                   processed_data['engagement_data'] + 
                   processed_data['platform_data'])
        
        for record in all_data:
            try:
                timestamp_str = record.get('timestamp', '')
                if timestamp_str:
                    # Parse timestamp
                    timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
                    
                    # Create time-based keys
                    hour_key = timestamp.strftime('%Y-%m-%d-%H')
                    day_key = timestamp.strftime('%Y-%m-%d')
                    week_key = timestamp.strftime('%Y-W%U')
                    
                    # Aggregate by time periods
                    temporal_data['hourly_trends'][hour_key].append(record)
                    temporal_data['daily_trends'][day_key].append(record)
                    temporal_data['weekly_trends'][week_key].append(record)
                    
                    # Aggregate by platform and time
                    platform = record.get('platform', 'unknown')
                    temporal_data['platform_trends'][platform][day_key].append(record)
                    
                    # Aggregate by content type and time
                    content_type = record.get('content_type', 'unknown')
                    temporal_data['content_trends'][content_type][day_key].append(record)
                    
                    # Aggregate hashtags and keywords
                    for hashtag in record.get('hashtags', []):
                        temporal_data['hashtag_trends'][hashtag][day_key] += 1
                    
                    for keyword in record.get('keywords', []):
                        temporal_data['keyword_trends'][keyword][day_key] += 1
                        
            except Exception as e:
                self.logger.warning(f"Error processing timestamp: {e}")
                continue
        
        return temporal_data
    
    async def _detect_current_trends(self, processed_data: Dict[str, Any]) -> List[TrendSignal]:
        """Detect current market trends from processed data"""
        
        trends = []
        
        # Analyze hashtag trends
        hashtag_trends = await self._analyze_hashtag_trends(processed_data['temporal_data'])
        trends.extend(hashtag_trends)
        
        # Analyze keyword trends
        keyword_trends = await self._analyze_keyword_trends(processed_data['temporal_data'])
        trends.extend(keyword_trends)
        
        # Analyze platform trends
        platform_trends = await self._analyze_platform_trends(processed_data['temporal_data'])
        trends.extend(platform_trends)
        
        # Analyze content format trends
        content_trends = await self._analyze_content_format_trends(processed_data['temporal_data'])
        trends.extend(content_trends)
        
        # Analyze engagement pattern trends
        engagement_trends = await self._analyze_engagement_trends(processed_data)
        trends.extend(engagement_trends)
        
        # Filter and rank trends
        filtered_trends = await self._filter_and_rank_trends(trends)
        
        return filtered_trends
    
    async def _analyze_hashtag_trends(self, temporal_data: Dict[str, Any]) -> List[TrendSignal]:
        """Analyze hashtag usage trends"""
        
        trends = []
        hashtag_data = temporal_data.get('hashtag_trends', {})
        
        for hashtag, daily_counts in hashtag_data.items():
            if len(daily_counts) < 3:  # Need at least 3 data points
                continue
            
            # Calculate trend metrics
            total_usage = sum(daily_counts.values())
            if total_usage < 10:  # Minimum usage threshold
                continue
            
            # Calculate growth rate
            sorted_days = sorted(daily_counts.keys())
            recent_days = sorted_days[-3:]  # Last 3 days
            older_days = sorted_days[:-3] if len(sorted_days) > 3 else sorted_days[:1]
            
            recent_avg = statistics.mean([daily_counts[day] for day in recent_days])
            older_avg = statistics.mean([daily_counts[day] for day in older_days]) if older_days else 1
            
            growth_rate = (recent_avg - older_avg) / max(older_avg, 1)
            
            # Calculate momentum
            momentum = await self._calculate_momentum(daily_counts, sorted_days)
            
            # Determine trend type
            trend_type = await self._determine_trend_type(growth_rate, momentum, daily_counts)
            
            if growth_rate > self.detection_params['growth_rate_threshold']:
                trend = TrendSignal(
                    signal_id=f"hashtag_{hashtag.replace('#', '')}",
                    signal_name=f"Hashtag Trend: {hashtag}",
                    signal_type=trend_type,
                    signal_strength=min(growth_rate, 1.0),
                    confidence_level=min(momentum * (total_usage / 100), 1.0),
                    first_detected=sorted_days[0],
                    last_updated=sorted_days[-1],
                    platforms_affected=await self._identify_affected_platforms(hashtag, temporal_data),
                    scope=TrendScope.CROSS_PLATFORM,
                    keywords=[hashtag.replace('#', '')],
                    hashtags=[hashtag],
                    growth_rate=growth_rate,
                    momentum_score=momentum,
                    peak_prediction=await self._predict_peak(daily_counts, growth_rate),
                    supporting_evidence=[f"Usage grew {growth_rate:.1%} over recent period"],
                    related_signals=[]
                )
                trends.append(trend)
        
        return trends
    
    async def _calculate_momentum(self, daily_counts: Dict[str, int], sorted_days: List[str]) -> float:
        """Calculate momentum score for a trend"""
        
        if len(sorted_days) < 3:
            return 0.5
        
        # Calculate day-over-day changes
        changes = []
        for i in range(1, len(sorted_days)):
            prev_count = daily_counts.get(sorted_days[i-1], 0)
            curr_count = daily_counts.get(sorted_days[i], 0)
            
            if prev_count > 0:
                change = (curr_count - prev_count) / prev_count
                changes.append(change)
        
        if not changes:
            return 0.5
        
        # Calculate momentum as consistency of positive changes
        positive_changes = [c for c in changes if c > 0]
        momentum = len(positive_changes) / len(changes)
        
        # Weight by magnitude of recent changes
        recent_changes = changes[-3:] if len(changes) >= 3 else changes
        avg_recent_change = statistics.mean(recent_changes) if recent_changes else 0
        
        # Combine consistency and magnitude
        momentum = (momentum + max(0, avg_recent_change)) / 2
        
        return min(momentum, 1.0)
    
    async def _determine_trend_type(
        self,
        growth_rate: float,
        momentum: float,
        daily_counts: Dict[str, int]
    ) -> TrendType:
        """Determine the type of trend based on patterns"""
        
        if growth_rate > 1.0 and momentum > 0.8:
            return TrendType.EMERGING
        elif growth_rate > 0.5:
            return TrendType.GROWING
        elif growth_rate > -0.1 and momentum > 0.6:
            return TrendType.PEAK
        elif growth_rate < -0.2:
            return TrendType.DECLINING
        else:
            # Check for cyclical patterns
            counts = list(daily_counts.values())
            if len(counts) >= 7:  # Need at least a week of data
                # Simple cyclical detection
                weekly_pattern = await self._detect_weekly_pattern(counts)
                if weekly_pattern:
                    return TrendType.CYCLICAL
            
            return TrendType.GROWING
    
    async def _detect_weekly_pattern(self, counts: List[int]) -> bool:
        """Detect weekly cyclical patterns"""
        
        if len(counts) < 14:  # Need at least 2 weeks
            return False
        
        try:
            # Simple pattern detection: compare week 1 vs week 2
            week1 = counts[:7]
            week2 = counts[7:14]
            
            if len(week1) == 7 and len(week2) == 7:
                # Calculate correlation between weeks
                correlation = np.corrcoef(week1, week2)[0, 1] if self.models_available else 0
                return not np.isnan(correlation) and correlation > 0.6
        except:
            pass
        
        return False
    
    async def _identify_affected_platforms(self, hashtag: str, temporal_data: Dict[str, Any]) -> List[str]:
        """Identify platforms affected by a trend"""
        
        affected_platforms = []
        platform_trends = temporal_data.get('platform_trends', {})
        
        for platform, platform_data in platform_trends.items():
            # Check if hashtag appears in this platform's data
            platform_has_hashtag = False
            
            for day_data in platform_data.values():
                for record in day_data:
                    if hashtag in record.get('hashtags', []):
                        platform_has_hashtag = True
                        break
                if platform_has_hashtag:
                    break
            
            if platform_has_hashtag:
                affected_platforms.append(platform)
        
        return affected_platforms or ['cross_platform']
    
    async def _predict_peak(self, daily_counts: Dict[str, int], growth_rate: float) -> Optional[str]:
        """Predict when a trend might peak"""
        
        if growth_rate <= 0:
            return None
        
        # Simple peak prediction based on growth rate
        sorted_days = sorted(daily_counts.keys())
        
        if not sorted_days:
            return None
        
        try:
            last_date = datetime.fromisoformat(sorted_days[-1])
            
            # Estimate peak based on current growth rate
            if growth_rate > 0.5:  # High growth
                days_to_peak = 7  # Peak in a week
            elif growth_rate > 0.2:  # Medium growth
                days_to_peak = 14  # Peak in two weeks
            else:  # Low growth
                days_to_peak = 30  # Peak in a month
            
            peak_date = last_date + timedelta(days=days_to_peak)
            return peak_date.isoformat()
            
        except:
            return None
    
    async def _analyze_keyword_trends(self, temporal_data: Dict[str, Any]) -> List[TrendSignal]:
        """Analyze keyword usage trends"""
        
        trends = []
        keyword_data = temporal_data.get('keyword_trends', {})
        
        # Similar logic to hashtag analysis but for keywords
        for keyword, daily_counts in keyword_data.items():
            if len(daily_counts) < 3 or sum(daily_counts.values()) < 15:
                continue
            
            sorted_days = sorted(daily_counts.keys())
            recent_days = sorted_days[-3:]
            older_days = sorted_days[:-3] if len(sorted_days) > 3 else sorted_days[:1]
            
            recent_avg = statistics.mean([daily_counts[day] for day in recent_days])
            older_avg = statistics.mean([daily_counts[day] for day in older_days]) if older_days else 1
            
            growth_rate = (recent_avg - older_avg) / max(older_avg, 1)
            momentum = await self._calculate_momentum(daily_counts, sorted_days)
            
            if growth_rate > self.detection_params['growth_rate_threshold']:
                trend_type = await self._determine_trend_type(growth_rate, momentum, daily_counts)
                
                trend = TrendSignal(
                    signal_id=f"keyword_{keyword}",
                    signal_name=f"Keyword Trend: {keyword}",
                    signal_type=trend_type,
                    signal_strength=min(growth_rate, 1.0),
                    confidence_level=min(momentum * 0.8, 1.0),  # Slightly lower confidence for keywords
                    first_detected=sorted_days[0],
                    last_updated=sorted_days[-1],
                    platforms_affected=await self._identify_affected_platforms(keyword, temporal_data),
                    scope=TrendScope.CROSS_PLATFORM,
                    keywords=[keyword],
                    hashtags=[],
                    growth_rate=growth_rate,
                    momentum_score=momentum,
                    peak_prediction=await self._predict_peak(daily_counts, growth_rate),
                    supporting_evidence=[f"Keyword usage increased {growth_rate:.1%}"],
                    related_signals=[]
                )
                trends.append(trend)
        
        return trends
    
    async def _analyze_platform_trends(self, temporal_data: Dict[str, Any]) -> List[TrendSignal]:
        """Analyze platform-specific trends"""
        
        trends = []
        platform_data = temporal_data.get('platform_trends', {})
        
        for platform, daily_data in platform_data.items():
            if len(daily_data) < 7:  # Need at least a week of data
                continue
            
            # Analyze engagement trends per platform
            engagement_trend = await self._analyze_platform_engagement_trend(platform, daily_data)
            if engagement_trend:
                trends.append(engagement_trend)
            
            # Analyze content volume trends
            volume_trend = await self._analyze_platform_volume_trend(platform, daily_data)
            if volume_trend:
                trends.append(volume_trend)
        
        return trends
    
    async def _analyze_platform_engagement_trend(
        self,
        platform: str,
        daily_data: Dict[str, List[Dict]]
    ) -> Optional[TrendSignal]:
        """Analyze engagement trends for a specific platform"""
        
        daily_engagement = {}
        
        for day, records in daily_data.items():
            total_engagement = 0
            total_records = len(records)
            
            for record in records:
                metrics = record.get('metrics', {})
                engagement = (
                    metrics.get('likes', 0) + 
                    metrics.get('comments', 0) + 
                    metrics.get('shares', 0)
                )
                total_engagement += engagement
            
            if total_records > 0:
                daily_engagement[day] = total_engagement / total_records
        
        if len(daily_engagement) < 3:
            return None
        
        # Calculate engagement trend
        sorted_days = sorted(daily_engagement.keys())
        recent_days = sorted_days[-3:]
        older_days = sorted_days[:-3] if len(sorted_days) > 3 else sorted_days[:1]
        
        recent_avg = statistics.mean([daily_engagement[day] for day in recent_days])
        older_avg = statistics.mean([daily_engagement[day] for day in older_days]) if older_days else recent_avg
        
        if older_avg > 0:
            growth_rate = (recent_avg - older_avg) / older_avg
        else:
            growth_rate = 0
        
        if abs(growth_rate) > 0.1:  # 10% change threshold
            trend_type = TrendType.GROWING if growth_rate > 0 else TrendType.DECLINING
            
            return TrendSignal(
                signal_id=f"platform_engagement_{platform}",
                signal_name=f"{platform.title()} Engagement Trend",
                signal_type=trend_type,
                signal_strength=min(abs(growth_rate), 1.0),
                confidence_level=0.7,
                first_detected=sorted_days[0],
                last_updated=sorted_days[-1],
                platforms_affected=[platform],
                scope=TrendScope.PLATFORM_SPECIFIC,
                keywords=['engagement', platform],
                hashtags=[],
                growth_rate=growth_rate,
                momentum_score=0.6,
                peak_prediction=None,
                supporting_evidence=[f"{platform} engagement {'increased' if growth_rate > 0 else 'decreased'} by {abs(growth_rate):.1%}"],
                related_signals=[]
            )
        
        return None
    
    async def _analyze_platform_volume_trend(
        self,
        platform: str,
        daily_data: Dict[str, List[Dict]]
    ) -> Optional[TrendSignal]:
        """Analyze content volume trends for a specific platform"""
        
        daily_volumes = {day: len(records) for day, records in daily_data.items()}
        
        if len(daily_volumes) < 3:
            return None
        
        sorted_days = sorted(daily_volumes.keys())
        recent_days = sorted_days[-3:]
        older_days = sorted_days[:-3] if len(sorted_days) > 3 else sorted_days[:1]
        
        recent_avg = statistics.mean([daily_volumes[day] for day in recent_days])
        older_avg = statistics.mean([daily_volumes[day] for day in older_days]) if older_days else recent_avg
        
        if older_avg > 0:
            growth_rate = (recent_avg - older_avg) / older_avg
        else:
            growth_rate = 0
        
        if abs(growth_rate) > 0.15:  # 15% change threshold for volume
            trend_type = TrendType.GROWING if growth_rate > 0 else TrendType.DECLINING
            
            return TrendSignal(
                signal_id=f"platform_volume_{platform}",
                signal_name=f"{platform.title()} Content Volume Trend",
                signal_type=trend_type,
                signal_strength=min(abs(growth_rate), 1.0),
                confidence_level=0.8,
                first_detected=sorted_days[0],
                last_updated=sorted_days[-1],
                platforms_affected=[platform],
                scope=TrendScope.PLATFORM_SPECIFIC,
                keywords=['volume', 'content', platform],
                hashtags=[],
                growth_rate=growth_rate,
                momentum_score=0.7,
                peak_prediction=None,
                supporting_evidence=[f"{platform} content volume {'increased' if growth_rate > 0 else 'decreased'} by {abs(growth_rate):.1%}"],
                related_signals=[]
            )
        
        return None
    
    async def _analyze_content_format_trends(self, temporal_data: Dict[str, Any]) -> List[TrendSignal]:
        """Analyze content format trends"""
        
        trends = []
        content_data = temporal_data.get('content_trends', {})
        
        for content_type, daily_data in content_data.items():
            if len(daily_data) < 5:  # Need at least 5 days of data
                continue
            
            # Calculate daily volumes
            daily_volumes = {day: len(records) for day, records in daily_data.items()}
            
            sorted_days = sorted(daily_volumes.keys())
            if len(sorted_days) < 5:
                continue
            
            # Calculate trend
            recent_days = sorted_days[-3:]
            older_days = sorted_days[:-3] if len(sorted_days) > 3 else sorted_days[:2]
            
            recent_avg = statistics.mean([daily_volumes[day] for day in recent_days])
            older_avg = statistics.mean([daily_volumes[day] for day in older_days])
            
            if older_avg > 0:
                growth_rate = (recent_avg - older_avg) / older_avg
                
                if abs(growth_rate) > 0.2:  # 20% change threshold for content formats
                    trend_type = TrendType.GROWING if growth_rate > 0 else TrendType.DECLINING
                    
                    trend = TrendSignal(
                        signal_id=f"content_format_{content_type}",
                        signal_name=f"{content_type.title()} Content Format Trend",
                        signal_type=trend_type,
                        signal_strength=min(abs(growth_rate), 1.0),
                        confidence_level=0.6,
                        first_detected=sorted_days[0],
                        last_updated=sorted_days[-1],
                        platforms_affected=await self._identify_platforms_for_content_type(content_type, temporal_data),
                        scope=TrendScope.CROSS_PLATFORM,
                        keywords=[content_type, 'format'],
                        hashtags=[],
                        growth_rate=growth_rate,
                        momentum_score=0.5,
                        peak_prediction=None,
                        supporting_evidence=[f"{content_type} content volume {'increased' if growth_rate > 0 else 'decreased'} by {abs(growth_rate):.1%}"],
                        related_signals=[]
                    )
                    trends.append(trend)
        
        return trends
    
    async def _identify_platforms_for_content_type(
        self,
        content_type: str,
        temporal_data: Dict[str, Any]
    ) -> List[str]:
        """Identify platforms where a content type is popular"""
        
        platforms = []
        platform_data = temporal_data.get('platform_trends', {})
        
        for platform, daily_data in platform_data.items():
            content_found = False
            
            for records in daily_data.values():
                for record in records:
                    if record.get('content_type') == content_type:
                        content_found = True
                        break
                if content_found:
                    break
            
            if content_found:
                platforms.append(platform)
        
        return platforms or ['cross_platform']
    
    async def _analyze_engagement_trends(self, processed_data: Dict[str, Any]) -> List[TrendSignal]:
        """Analyze engagement pattern trends"""
        
        trends = []
        
        # Analyze engagement patterns across all content
        all_content = processed_data['content_data'] + processed_data['engagement_data']
        
        if not all_content:
            return trends
        
        # Group by time periods
        engagement_by_day = defaultdict(list)
        
        for record in all_content:
            timestamp = record.get('timestamp', '')
            if timestamp:
                try:
                    date = datetime.fromisoformat(timestamp.replace('Z', '+00:00')).date()
                    day_key = date.isoformat()
                    
                    metrics = record.get('metrics', {})
                    engagement_rate = await self._calculate_engagement_rate(metrics)
                    
                    if engagement_rate is not None:
                        engagement_by_day[day_key].append(engagement_rate)
                        
                except:
                    continue
        
        # Calculate daily average engagement rates
        daily_avg_engagement = {}
        for day, rates in engagement_by_day.items():
            if rates:
                daily_avg_engagement[day] = statistics.mean(rates)
        
        if len(daily_avg_engagement) < 7:  # Need at least a week
            return trends
        
        # Analyze engagement trend
        sorted_days = sorted(daily_avg_engagement.keys())
        recent_days = sorted_days[-7:]  # Last week
        older_days = sorted_days[:-7] if len(sorted_days) > 7 else sorted_days[:7]
        
        recent_avg = statistics.mean([daily_avg_engagement[day] for day in recent_days])
        older_avg = statistics.mean([daily_avg_engagement[day] for day in older_days]) if older_days else recent_avg
        
        if older_avg > 0:
            growth_rate = (recent_avg - older_avg) / older_avg
            
            if abs(growth_rate) > 0.1:  # 10% change in engagement
                trend_type = TrendType.GROWING if growth_rate > 0 else TrendType.DECLINING
                
                trend = TrendSignal(
                    signal_id="overall_engagement_trend",
                    signal_name="Overall Engagement Rate Trend",
                    signal_type=trend_type,
                    signal_strength=min(abs(growth_rate), 1.0),
                    confidence_level=0.8,
                    first_detected=sorted_days[0],
                    last_updated=sorted_days[-1],
                    platforms_affected=['all'],
                    scope=TrendScope.GLOBAL,
                    keywords=['engagement', 'interaction'],
                    hashtags=[],
                    growth_rate=growth_rate,
                    momentum_score=0.7,
                    peak_prediction=None,
                    supporting_evidence=[f"Overall engagement rate {'increased' if growth_rate > 0 else 'decreased'} by {abs(growth_rate):.1%}"],
                    related_signals=[]
                )
                trends.append(trend)
        
        return trends
    
    async def _calculate_engagement_rate(self, metrics: Dict[str, Any]) -> Optional[float]:
        """Calculate engagement rate from metrics"""
        
        views = metrics.get('views', 0)
        likes = metrics.get('likes', 0)
        comments = metrics.get('comments', 0)
        shares = metrics.get('shares', 0)
        
        if views == 0:
            return None
        
        total_engagement = likes + comments + shares
        return total_engagement / views
    
    async def _filter_and_rank_trends(self, trends: List[TrendSignal]) -> List[TrendSignal]:
        """Filter and rank trends by importance"""
        
        # Filter by minimum thresholds
        filtered_trends = []
        
        for trend in trends:
            if (trend.signal_strength >= self.detection_params['min_signal_strength'] and
                trend.confidence_level >= self.detection_params['confidence_threshold']):
                filtered_trends.append(trend)
        
        # Rank by composite score
        def trend_score(trend: TrendSignal) -> float:
            return (
                trend.signal_strength * 0.4 +
                trend.confidence_level * 0.3 +
                trend.momentum_score * 0.3
            )
        
        # Sort by score
        filtered_trends.sort(key=trend_score, reverse=True)
        
        # Identify related signals
        for i, trend in enumerate(filtered_trends):
            related = []
            for j, other_trend in enumerate(filtered_trends):
                if i != j:
                    similarity = await self._calculate_trend_similarity(trend, other_trend)
                    if similarity > self.detection_params['pattern_similarity_threshold']:
                        related.append(other_trend.signal_id)
            trend.related_signals = related[:3]  # Limit to top 3 related
        
        return filtered_trends[:50]  # Return top 50 trends
    
    async def _calculate_trend_similarity(self, trend1: TrendSignal, trend2: TrendSignal) -> float:
        """Calculate similarity between two trends"""
        
        similarity_score = 0.0
        
        # Platform overlap
        platforms1 = set(trend1.platforms_affected)
        platforms2 = set(trend2.platforms_affected)
        
        if platforms1 and platforms2:
            platform_similarity = len(platforms1 & platforms2) / len(platforms1 | platforms2)
            similarity_score += platform_similarity * 0.3
        
        # Keyword overlap
        keywords1 = set(trend1.keywords)
        keywords2 = set(trend2.keywords)
        
        if keywords1 and keywords2:
            keyword_similarity = len(keywords1 & keywords2) / len(keywords1 | keywords2)
            similarity_score += keyword_similarity * 0.4
        
        # Hashtag overlap
        hashtags1 = set(trend1.hashtags)
        hashtags2 = set(trend2.hashtags)
        
        if hashtags1 and hashtags2:
            hashtag_similarity = len(hashtags1 & hashtags2) / len(hashtags1 | hashtags2)
            similarity_score += hashtag_similarity * 0.3
        
        return similarity_score
    
    async def _identify_viral_patterns(
        self,
        processed_data: Dict[str, Any],
        current_trends: List[TrendSignal]
    ) -> List[ViralPattern]:
        """Identify viral content patterns"""
        
        patterns = []
        
        # Analyze high-performing content for patterns
        high_performing_content = await self._identify_high_performing_content(processed_data)
        
        if not high_performing_content:
            return patterns
        
        # Pattern analysis
        format_patterns = await self._analyze_viral_format_patterns(high_performing_content)
        patterns.extend(format_patterns)
        
        timing_patterns = await self._analyze_viral_timing_patterns(high_performing_content)
        patterns.extend(timing_patterns)
        
        engagement_patterns = await self._analyze_viral_engagement_patterns(high_performing_content)
        patterns.extend(engagement_patterns)
        
        content_patterns = await self._analyze_viral_content_patterns(high_performing_content)
        patterns.extend(content_patterns)
        
        return patterns[:20]  # Return top 20 patterns
    
    async def _identify_high_performing_content(self, processed_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Identify high-performing content for pattern analysis"""
        
        all_content = processed_data['content_data'] + processed_data['engagement_data']
        
        if not all_content:
            return []
        
        # Calculate performance scores
        content_with_scores = []
        
        for record in all_content:
            metrics = record.get('metrics', {})
            
            # Calculate performance score
            views = metrics.get('views', 1)
            likes = metrics.get('likes', 0)
            comments = metrics.get('comments', 0)
            shares = metrics.get('shares', 0)
            
            # Weighted engagement score
            engagement_score = (likes + comments * 2 + shares * 3) / views
            
            # Viral indicators
            viral_score = 0
            if shares > likes * 0.1:  # High share rate
                viral_score += 0.3
            if comments > likes * 0.05:  # High comment rate
                viral_score += 0.2
            if engagement_score > 0.1:  # High overall engagement
                viral_score += 0.5
            
            performance_score = engagement_score + viral_score
            
            if performance_score > 0.2:  # Threshold for high performance
                content_with_scores.append({
                    'record': record,
                    'performance_score': performance_score,
                    'engagement_score': engagement_score,
                    'viral_score': viral_score
                })
        
        # Return top performers
        content_with_scores.sort(key=lambda x: x['performance_score'], reverse=True)
        return content_with_scores[:100]  # Top 100 high performers
    
    async def _analyze_viral_format_patterns(self, high_performing_content: List[Dict[str, Any]]) -> List[ViralPattern]:
        """Analyze viral content format patterns"""
        
        patterns = []
        
        # Group by content format
        format_groups = defaultdict(list)
        
        for item in high_performing_content:
            record = item['record']
            content_type = record.get('content_type', 'unknown')
            format_groups[content_type].append(item)
        
        for content_format, items in format_groups.items():
            if len(items) < 5:  # Need minimum sample size
                continue
            
            avg_performance = statistics.mean([item['performance_score'] for item in items])
            
            if avg_performance > 0.5:  # High average performance
                # Analyze characteristics
                characteristics = await self._extract_format_characteristics(items)
                
                pattern = ViralPattern(
                    pattern_id=f"viral_format_{content_format}",
                    pattern_name=f"Viral {content_format.title()} Format",
                    pattern_category='format',
                    viral_indicators=[f"High-performing {content_format} content"],
                    success_probability=min(avg_performance, 1.0),
                    optimal_timing=await self._analyze_optimal_timing(items),
                    content_characteristics=characteristics,
                    platform_optimization=await self._analyze_platform_optimization(items),
                    audience_resonance=await self._analyze_audience_resonance(items),
                    replication_difficulty=await self._assess_replication_difficulty(characteristics),
                    sustainability='repeatable',
                    examples=await self._extract_pattern_examples(items[:3]),
                    effectiveness_metrics={
                        'average_performance': avg_performance,
                        'viral_rate': sum(1 for item in items if item['viral_score'] > 0.5) / len(items),
                        'engagement_rate': statistics.mean([item['engagement_score'] for item in items])
                    }
                )
                patterns.append(pattern)
        
        return patterns
    
    async def _extract_format_characteristics(self, items: List[Dict[str, Any]]) -> List[str]:
        """Extract characteristics from format pattern"""
        
        characteristics = []
        
        # Analyze text content
        all_text = []
        for item in items:
            record = item['record']
            text = record.get('text_content', '')
            if text:
                all_text.append(text)
        
        if all_text:
            # Common characteristics
            avg_length = statistics.mean([len(text) for text in all_text])
            characteristics.append(f"Average text length: {avg_length:.0f} characters")
            
            # Hashtag usage
            hashtag_counts = [len(record['record'].get('hashtags', [])) for record in items]
            avg_hashtags = statistics.mean(hashtag_counts) if hashtag_counts else 0
            characteristics.append(f"Average hashtags: {avg_hashtags:.1f}")
            
            # Common keywords
            all_keywords = []
            for item in items:
                all_keywords.extend(item['record'].get('keywords', []))
            
            common_keywords = Counter(all_keywords).most_common(5)
            if common_keywords:
                characteristics.append(f"Common themes: {', '.join([kw for kw, count in common_keywords])}")
        
        return characteristics
    
    async def _analyze_optimal_timing(self, items: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze optimal timing for viral content"""
        
        timing_data = {'posting_hours': [], 'posting_days': []}
        
        for item in items:
            record = item['record']
            timestamp = record.get('timestamp', '')
            
            if timestamp:
                try:
                    dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
                    timing_data['posting_hours'].append(dt.hour)
                    timing_data['posting_days'].append(dt.weekday())
                except:
                    continue
        
        optimal_timing = {}
        
        if timing_data['posting_hours']:
            hour_counter = Counter(timing_data['posting_hours'])
            optimal_timing['best_hours'] = [hour for hour, count in hour_counter.most_common(3)]
        
        if timing_data['posting_days']:
            day_counter = Counter(timing_data['posting_days'])
            day_names = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
            optimal_timing['best_days'] = [day_names[day] for day, count in day_counter.most_common(3)]
        
        return optimal_timing
    
    async def _analyze_platform_optimization(self, items: List[Dict[str, Any]]) -> Dict[str, float]:
        """Analyze platform-specific optimization scores"""
        
        platform_performance = defaultdict(list)
        
        for item in items:
            record = item['record']
            platform = record.get('platform', 'unknown')
            performance = item['performance_score']
            platform_performance[platform].append(performance)
        
        optimization_scores = {}
        
        for platform, performances in platform_performance.items():
            if len(performances) >= 2:  # Need minimum sample size
                avg_performance = statistics.mean(performances)
                optimization_scores[platform] = min(avg_performance, 1.0)
        
        return optimization_scores
    
    async def _analyze_audience_resonance(self, items: List[Dict[str, Any]]) -> Dict[str, float]:
        """Analyze audience resonance patterns"""
        
        # Mock audience resonance analysis
        # In production, this would analyze actual audience demographics
        
        resonance_scores = {
            'gen_z': 0.8,
            'millennial': 0.7,
            'gen_x': 0.5,
            'creators': 0.9,
            'general_audience': 0.6
        }
        
        return resonance_scores
    
    async def _assess_replication_difficulty(self, characteristics: List[str]) -> str:
        """Assess how difficult it is to replicate this pattern"""
        
        # Simple assessment based on characteristics
        complexity_indicators = ['professional', 'complex', 'unique', 'specialized']
        
        complexity_count = sum(
            1 for char in characteristics 
            for indicator in complexity_indicators 
            if indicator in char.lower()
        )
        
        if complexity_count >= 2:
            return 'hard'
        elif complexity_count >= 1:
            return 'medium'
        else:
            return 'easy'
    
    async def _extract_pattern_examples(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract examples for the pattern"""
        
        examples = []
        
        for item in items:
            record = item['record']
            example = {
                'content_type': record.get('content_type', 'unknown'),
                'platform': record.get('platform', 'unknown'),
                'performance_score': item['performance_score'],
                'text_preview': record.get('text_content', '')[:100] + '...' if record.get('text_content', '') else '',
                'metrics': record.get('metrics', {})
            }
            examples.append(example)
        
        return examples
    
    # Additional methods for timing, engagement, and content pattern analysis would follow similar structure
    async def _analyze_viral_timing_patterns(self, high_performing_content: List[Dict[str, Any]]) -> List[ViralPattern]:
        """Analyze viral timing patterns"""
        # Simplified implementation - would be expanded in production
        return []
    
    async def _analyze_viral_engagement_patterns(self, high_performing_content: List[Dict[str, Any]]) -> List[ViralPattern]:
        """Analyze viral engagement patterns"""
        # Simplified implementation - would be expanded in production
        return []
    
    async def _analyze_viral_content_patterns(self, high_performing_content: List[Dict[str, Any]]) -> List[ViralPattern]:
        """Analyze viral content patterns"""
        # Simplified implementation - would be expanded in production
        return []
    
    async def _analyze_market_evolution(
        self,
        processed_data: Dict[str, Any],
        current_trends: List[TrendSignal]
    ) -> MarketEvolution:
        """Analyze overall market evolution"""
        
        # Simplified market evolution analysis
        evolution_id = f"market_evolution_{datetime.now().strftime('%Y%m%d')}"
        
        return MarketEvolution(
            evolution_id=evolution_id,
            timeframe="monthly",
            evolution_stage="growth",
            key_drivers=["AI adoption", "Short-form content dominance", "Creator economy expansion"],
            disruptive_forces=["AI content creation", "Platform algorithm changes", "Regulatory changes"],
            evolutionary_patterns=["Increased personalization", "Multi-platform strategies", "Community focus"],
            platform_evolution={
                "tiktok": "maturity",
                "instagram": "growth",
                "youtube": "transformation",
                "twitter": "decline"
            },
            content_evolution={
                "video": "maturity",
                "image": "decline",
                "interactive": "emerging"
            },
            audience_evolution={
                "gen_z": "growth",
                "millennial": "maturity",
                "gen_alpha": "emerging"
            },
            technology_impacts=["AI tools democratizing creation", "Real-time editing capabilities"],
            regulatory_impacts=["Data privacy regulations", "Content moderation requirements"],
            economic_impacts=["Creator economy growth", "Brand investment in social media"],
            future_scenarios=[
                {"scenario": "AI-driven content dominance", "probability": 0.7},
                {"scenario": "Platform consolidation", "probability": 0.5}
            ],
            transformation_timeline={
                "next_quarter": "Increased AI tool adoption",
                "next_year": "Major platform feature changes",
                "long_term": "Creator economy maturation"
            }
        )
    
    async def _create_competitive_trend_map(
        self,
        processed_data: Dict[str, Any],
        current_trends: List[TrendSignal]
    ) -> CompetitiveTrendMap:
        """Create competitive trend mapping"""
        
        # Simplified competitive trend mapping
        map_id = f"competitive_map_{datetime.now().strftime('%Y%m%d')}"
        
        return CompetitiveTrendMap(
            map_id=map_id,
            analysis_date=datetime.now().isoformat(),
            trend_clusters=[
                {"cluster": "AI-driven content", "competitors": ["OpenAI", "Anthropic"], "growth": "high"},
                {"cluster": "Short-form video", "competitors": ["TikTok", "Instagram"], "growth": "stable"}
            ],
            competitive_movements=[
                {"movement": "Platform feature copying", "impact": "high"},
                {"movement": "Creator fund investments", "impact": "medium"}
            ],
            market_convergences=["Social commerce integration", "AI-assisted creation"],
            differentiation_opportunities=["Personalized content experiences", "Niche community building"],
            threat_assessments=[
                {"threat": "Algorithm dependency", "severity": "high", "likelihood": "high"},
                {"threat": "Platform policy changes", "severity": "medium", "likelihood": "medium"}
            ],
            opportunity_windows=[
                {"opportunity": "Emerging platform early adoption", "window": "6 months", "difficulty": "medium"},
                {"opportunity": "AI tool integration", "window": "3 months", "difficulty": "low"}
            ],
            strategic_implications=["Diversification necessary", "Technology investment critical"],
            action_recommendations=["Develop multi-platform strategy", "Invest in AI capabilities"]
        )
    
    async def _generate_trend_forecast(
        self,
        current_trends: List[TrendSignal],
        market_evolution: MarketEvolution
    ) -> TrendForecast:
        """Generate trend forecasting"""
        
        forecast_id = f"forecast_{datetime.now().strftime('%Y%m%d')}"
        
        # Categorize trends by trajectory
        emerging_trends = [t for t in current_trends if t.signal_type == TrendType.EMERGING]
        declining_trends = [t for t in current_trends if t.signal_type == TrendType.DECLINING]
        stable_trends = [t for t in current_trends if t.signal_type in [TrendType.PEAK, TrendType.CYCLICAL]]
        
        return TrendForecast(
            forecast_id=forecast_id,
            forecast_horizon="3_months",
            emerging_trends=emerging_trends[:10],
            declining_trends=declining_trends[:5],
            stable_trends=stable_trends[:10],
            disruptive_possibilities=[
                {"disruption": "AI-generated content mainstream adoption", "probability": 0.8, "impact": "high"},
                {"disruption": "New major platform launch", "probability": 0.3, "impact": "high"}
            ],
            market_opportunities=[
                {"opportunity": "AI content tools", "confidence": 0.9, "timeline": "immediate"},
                {"opportunity": "Community-driven platforms", "confidence": 0.7, "timeline": "6_months"}
            ],
            risk_factors=[
                {"risk": "Platform algorithm changes", "probability": 0.8, "impact": "medium"},
                {"risk": "Economic downturn affecting ad spend", "probability": 0.4, "impact": "high"}
            ],
            confidence_intervals={
                "emerging_trends": (0.6, 0.9),
                "market_opportunities": (0.7, 0.85),
                "risk_factors": (0.5, 0.8)
            },
            scenario_probabilities={
                "continued_growth": 0.7,
                "market_consolidation": 0.2,
                "major_disruption": 0.1
            },
            strategic_recommendations=[
                "Invest in AI content creation capabilities",
                "Diversify across multiple platforms",
                "Build strong community engagement",
                "Monitor emerging platforms closely"
            ],
            monitoring_priorities=[
                "AI tool adoption rates",
                "Platform algorithm changes",
                "Emerging platform growth",
                "Creator economy evolution"
            ]
        )
    
    async def _generate_industry_insights(
        self,
        current_trends: List[TrendSignal],
        viral_patterns: List[ViralPattern],
        market_evolution: MarketEvolution
    ) -> List[str]:
        """Generate strategic industry insights"""
        
        insights = []
        
        # Trend-based insights
        if len([t for t in current_trends if t.signal_type == TrendType.EMERGING]) > 3:
            insights.append("Multiple emerging trends indicate rapid market evolution and opportunity for early adopters")
        
        # Pattern-based insights
        if len(viral_patterns) > 10:
            insights.append("Rich viral pattern library suggests predictable success factors exist")
        
        # Evolution-based insights
        if market_evolution.evolution_stage == "growth":
            insights.append("Market in growth phase - focus on scaling and capturing market share")
        
        # Add strategic insights
        insights.extend([
            "Creator economy shows strong growth trajectory with increasing monetization options",
            "Multi-platform strategies becoming essential for sustainable growth",
            "AI-assisted content creation tools gaining mainstream adoption",
            "Authenticity and community building increasingly important for audience retention",
            "Short-form video continues to dominate engagement across platforms"
        ])
        
        return insights[:10]
    
    async def _identify_strategic_priorities(
        self,
        current_trends: List[TrendSignal],
        competitive_map: CompetitiveTrendMap,
        trend_forecast: Optional[TrendForecast]
    ) -> List[str]:
        """Identify strategic priorities based on analysis"""
        
        priorities = []
        
        # High-impact emerging trends
        emerging_trends = [t for t in current_trends if t.signal_type == TrendType.EMERGING and t.signal_strength > 0.7]
        if emerging_trends:
            priorities.append(f"Capitalize on emerging trend: {emerging_trends[0].signal_name}")
        
        # Competitive opportunities
        if competitive_map.differentiation_opportunities:
            priorities.append(f"Pursue differentiation: {competitive_map.differentiation_opportunities[0]}")
        
        # Forecast-based priorities
        if trend_forecast and trend_forecast.market_opportunities:
            priorities.append(f"Invest in market opportunity: {trend_forecast.market_opportunities[0]['opportunity']}")
        
        # Add general strategic priorities
        priorities.extend([
            "Develop multi-platform content distribution strategy",
            "Invest in AI-powered content creation tools",
            "Build authentic community engagement programs",
            "Monitor and adapt to platform algorithm changes",
            "Establish thought leadership in key trend areas"
        ])
        
        return priorities[:8]
    
    async def _generate_competitive_alerts(
        self,
        current_trends: List[TrendSignal],
        competitive_map: CompetitiveTrendMap
    ) -> List[Dict[str, Any]]:
        """Generate competitive alerts and warnings"""
        
        alerts = []
        
        # High-momentum competitor trends
        high_momentum_trends = [t for t in current_trends if t.momentum_score > 0.8]
        for trend in high_momentum_trends[:3]:
            alerts.append({
                'alert_type': 'trend_acceleration',
                'severity': 'medium',
                'message': f"Trend accelerating: {trend.signal_name}",
                'action_required': f"Monitor {trend.signal_name} closely and prepare response strategy",
                'timeline': 'immediate'
            })
        
        # Threat assessments from competitive map
        for threat in competitive_map.threat_assessments:
            if threat['severity'] == 'high':
                alerts.append({
                    'alert_type': 'competitive_threat',
                    'severity': threat['severity'],
                    'message': f"High-severity threat identified: {threat['threat']}",
                    'action_required': "Develop mitigation strategy",
                    'timeline': 'urgent'
                })
        
        return alerts
    
    async def _assess_opportunities(
        self,
        current_trends: List[TrendSignal],
        market_evolution: MarketEvolution,
        competitive_map: CompetitiveTrendMap
    ) -> Dict[str, Any]:
        """Assess overall opportunity landscape"""
        
        return {
            'opportunity_score': 0.75,  # High opportunity environment
            'market_attractiveness': 'high',
            'competitive_intensity': 'medium',
            'barriers_to_entry': 'low',
            'growth_potential': 'high',
            'risk_level': 'medium',
            'recommended_approach': 'aggressive_growth',
            'investment_priority': 'high',
            'time_sensitivity': 'medium',
            'success_probability': 0.7
        }
    
    def _create_empty_forecast(self) -> TrendForecast:
        """Create empty forecast when forecasting is disabled"""
        
        return TrendForecast(
            forecast_id="empty",
            forecast_horizon="none",
            emerging_trends=[],
            declining_trends=[],
            stable_trends=[],
            disruptive_possibilities=[],
            market_opportunities=[],
            risk_factors=[],
            confidence_intervals={},
            scenario_probabilities={},
            strategic_recommendations=[],
            monitoring_priorities=[]
        )

# Example usage
async def main():
    """Example usage of MarketTrendAnalyzer"""
    
    analyzer = MarketTrendAnalyzer()
    
    # Sample data sources
    data_sources = {
        'social_media_content': [
            {
                'timestamp': '2024-01-20T15:30:00Z',
                'platform': 'tiktok',
                'content_type': 'video',
                'caption': 'Day in my life as a content creator! #contentcreator #dayinmylife #viral',
                'metrics': {'views': 100000, 'likes': 15000, 'comments': 500, 'shares': 200}
            },
            {
                'timestamp': '2024-01-21T10:15:00Z',
                'platform': 'instagram',
                'content_type': 'carousel',
                'caption': 'Morning routine tips that changed my life ✨ #morningroutine #productivity',
                'metrics': {'views': 50000, 'likes': 8000, 'comments': 150, 'shares': 80}
            }
        ],
        'competitor_content': [
            {
                'timestamp': '2024-01-19T14:20:00Z',
                'platform': 'youtube',
                'content_type': 'video',
                'caption': 'Ultimate productivity guide 2024',
                'metrics': {'views': 200000, 'likes': 25000, 'comments': 800, 'shares': 300}
            }
        ]
    }
    
    # Analyze market trends
    intelligence = await analyzer.analyze_market_trends(data_sources, "30_days", True)
    
    print(f"\n=== Market Intelligence Report ===")
    print(f"Analysis ID: {intelligence.intelligence_id}")
    print(f"Current Trends: {len(intelligence.current_trends)}")
    print(f"Viral Patterns: {len(intelligence.viral_patterns)}")
    
    print(f"\n=== Top Current Trends ===")
    for trend in intelligence.current_trends[:5]:
        print(f"• {trend.signal_name}: {trend.signal_strength:.1%} strength, {trend.growth_rate:+.1%} growth")
    
    print(f"\n=== Strategic Priorities ===")
    for priority in intelligence.strategic_priorities[:5]:
        print(f"• {priority}")
    
    print(f"\n=== Industry Insights ===")
    for insight in intelligence.industry_insights[:3]:
        print(f"• {insight}")

if __name__ == "__main__":
    asyncio.run(main())