"""
Time Zone Optimization System
=============================

Advanced system for optimizing content posting across global time zones:
- Global reach optimization strategies
- Multi-timezone coordination for maximum coverage
- Audience overlap analysis across time zones
- Optimal posting sequence planning
- Follow-the-sun content distribution

Part of Checkpoint 5.3 Posting Time Optimization System.
"""

import torch
import torch.nn as nn
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import pytz
from collections import defaultdict, Counter
import logging
from enum import Enum
import json

logger = logging.getLogger(__name__)


class TimezoneStrategy(Enum):
    """Timezone optimization strategies."""
    MAXIMUM_REACH = "maximum_reach"           # Maximize total global audience
    FOLLOW_THE_SUN = "follow_the_sun"         # Sequential timezone targeting
    PRIME_TIME_FOCUS = "prime_time_focus"     # Focus on prime time zones
    BUSINESS_HOURS = "business_hours"         # Target business hours globally
    WEEKEND_GLOBAL = "weekend_global"         # Weekend optimization
    EVENT_SYNCHRONIZED = "event_synchronized" # Synchronized around events


class AudienceDistributionType(Enum):
    """Types of audience distribution patterns."""
    CONCENTRATED = "concentrated"             # Most audience in few timezones
    DISTRIBUTED = "distributed"              # Even distribution across timezones
    WESTERN_HEAVY = "western_heavy"          # Heavy in Western timezones
    EASTERN_HEAVY = "eastern_heavy"          # Heavy in Eastern timezones
    BIPOLAR = "bipolar"                      # Two main concentration zones
    GLOBAL_UNIFORM = "global_uniform"        # Uniform global distribution


@dataclass
class TimezoneProfile:
    """Profile for a specific timezone."""
    timezone_name: str
    utc_offset: float                        # UTC offset in hours
    population: int                          # Estimated audience population
    primary_countries: List[str]
    major_cities: List[str]
    business_hours_start: int               # Local business start hour (0-23)
    business_hours_end: int                 # Local business end hour (0-23)
    prime_time_start: int                   # Local prime time start hour
    prime_time_end: int                     # Local prime time end hour
    weekend_activity_modifier: float        # Weekend activity multiplier
    platform_preferences: Dict[str, float]  # Platform usage preferences
    content_preferences: Dict[str, float]    # Content type preferences
    peak_engagement_hours: List[int]         # Hours with peak engagement (local)
    seasonal_patterns: Dict[str, float]      # Seasonal engagement patterns
    competition_intensity: Dict[int, float]  # Competition by hour (local)
    cultural_considerations: List[str]       # Cultural factors to consider
    language_preferences: List[str]          # Preferred languages
    last_updated: datetime
    confidence_score: float


@dataclass 
class PostingSequence:
    """Optimized posting sequence across timezones."""
    strategy: TimezoneStrategy
    total_sequences: int
    posting_times: List[Tuple[datetime, str, float, str]]  # time, timezone, score, reason
    expected_total_reach: int
    expected_engagement_rate: float
    coverage_percentage: float               # Percentage of global audience covered
    overlap_minutes: int                     # Minutes of audience overlap
    risk_assessment: Dict[str, Any]
    coordination_requirements: List[str]     # Requirements for execution
    alternative_sequences: List[List[Tuple[datetime, str, float, str]]]
    success_probability: float


@dataclass
class TimezoneAnalysis:
    """Analysis of timezone distribution and optimization opportunities."""
    audience_distribution: Dict[str, int]    # Timezone -> audience size
    distribution_type: AudienceDistributionType
    concentration_index: float               # 0-1, higher = more concentrated
    coverage_gaps: List[str]                 # Timezones with poor coverage
    overlap_opportunities: List[Tuple[str, str, int]]  # tz1, tz2, overlap_minutes
    optimal_strategies: List[TimezoneStrategy]
    recommended_posting_windows: List[Tuple[datetime, datetime, List[str]]]
    global_reach_potential: Dict[str, Any]
    competition_analysis: Dict[str, Any]


class TimezoneOverlapAnalyzer(nn.Module):
    """Analyzes overlaps and synergies between timezones."""
    
    def __init__(self, num_timezones: int = 40):
        super().__init__()
        self.num_timezones = num_timezones
        
        # Timezone embeddings
        self.timezone_embedding = nn.Embedding(num_timezones, 64)
        
        # Overlap analyzer
        self.overlap_analyzer = nn.Sequential(
            nn.Linear(128, 256),  # 64 * 2 timezones
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Synergy detector
        self.synergy_detector = nn.Sequential(
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 32),
            nn.ReLU(),
            nn.Linear(32, 1),
            nn.Sigmoid()
        )
        
        # Optimal timing predictor
        self.timing_optimizer = nn.Sequential(
            nn.Linear(128, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 24),  # 24 hours
            nn.Softmax(dim=-1)
        )
        
    def forward(self, timezone_pairs: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze timezone overlaps and synergies."""
        
        # Get timezone embeddings
        tz1_emb = self.timezone_embedding(timezone_pairs[:, 0])
        tz2_emb = self.timezone_embedding(timezone_pairs[:, 1])
        
        # Combine embeddings
        combined = torch.cat([tz1_emb, tz2_emb], dim=-1)
        
        # Analyze overlap
        overlap_score = self.overlap_analyzer(combined)
        
        # Detect synergy
        synergy_score = self.synergy_detector(combined)
        
        # Optimize timing
        optimal_hours = self.timing_optimizer(combined)
        
        return {
            'overlap_score': overlap_score,
            'synergy_score': synergy_score,
            'optimal_hours': optimal_hours
        }


class GlobalReachOptimizer(nn.Module):
    """Optimizes posting strategy for maximum global reach."""
    
    def __init__(self, feature_dim: int = 256):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Reach prediction network
        self.reach_predictor = nn.Sequential(
            nn.Linear(feature_dim, 512),
            nn.ReLU(),
            nn.BatchNorm1d(512),
            nn.Dropout(0.2),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 1),
            nn.Sigmoid()
        )
        
        # Strategy selector
        self.strategy_selector = nn.Sequential(
            nn.Linear(feature_dim, 256),
            nn.ReLU(),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, len(TimezoneStrategy)),
            nn.Softmax(dim=-1)
        )
        
        # Sequence optimizer
        self.sequence_optimizer = nn.LSTM(
            input_size=feature_dim,
            hidden_size=256,
            num_layers=2,
            batch_first=True,
            dropout=0.1
        )
        
        # Quality assessor
        self.quality_assessor = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
    def forward(self, global_features: torch.Tensor,
                sequence_features: torch.Tensor = None) -> Dict[str, torch.Tensor]:
        """Optimize global reach strategy."""
        
        # Predict reach
        reach_score = self.reach_predictor(global_features)
        
        # Select strategy
        strategy_probs = self.strategy_selector(global_features)
        
        if sequence_features is not None:
            # Optimize sequence
            sequence_output, _ = self.sequence_optimizer(sequence_features)
            sequence_quality = self.quality_assessor(sequence_output.mean(dim=1))
        else:
            sequence_quality = torch.zeros_like(reach_score)
        
        return {
            'reach_score': reach_score,
            'strategy_probabilities': strategy_probs,
            'sequence_quality': sequence_quality
        }


class TimezoneOptimizationSystem:
    """Main timezone optimization system."""
    
    def __init__(self):
        # Initialize timezone profiles
        self.timezone_profiles: Dict[str, TimezoneProfile] = {}
        self.timezone_mappings: Dict[str, int] = {}
        
        # Neural network components
        self.overlap_analyzer = TimezoneOverlapAnalyzer()
        self.reach_optimizer = GlobalReachOptimizer()
        
        # Analysis cache
        self.analysis_cache: Dict[str, TimezoneAnalysis] = {}
        
        # Initialize timezone data
        self._initialize_timezone_profiles()
        self._initialize_timezone_mappings()
        
    def _initialize_timezone_profiles(self) -> None:
        """Initialize comprehensive timezone profiles."""
        
        timezone_data = [
            {
                'name': 'US/Pacific',
                'offset': -8,
                'population': 50000000,
                'countries': ['United States'],
                'cities': ['Los Angeles', 'San Francisco', 'Seattle'],
                'business_start': 9, 'business_end': 17,
                'prime_start': 19, 'prime_end': 23,
                'platform_prefs': {'tiktok': 0.9, 'instagram': 0.8, 'youtube': 0.7},
                'content_prefs': {'entertainment': 0.9, 'lifestyle': 0.8, 'tech': 0.7},
                'peak_hours': [7, 8, 12, 18, 19, 20, 21],
                'languages': ['English', 'Spanish']
            },
            {
                'name': 'US/Eastern', 
                'offset': -5,
                'population': 120000000,
                'countries': ['United States'],
                'cities': ['New York', 'Miami', 'Atlanta'],
                'business_start': 9, 'business_end': 17,
                'prime_start': 19, 'prime_end': 23,
                'platform_prefs': {'instagram': 0.9, 'tiktok': 0.8, 'youtube': 0.8},
                'content_prefs': {'news': 0.9, 'business': 0.8, 'entertainment': 0.8},
                'peak_hours': [7, 8, 12, 17, 18, 19, 20],
                'languages': ['English']
            },
            {
                'name': 'Europe/London',
                'offset': 0,
                'population': 70000000,
                'countries': ['United Kingdom', 'Ireland'],
                'cities': ['London', 'Dublin', 'Edinburgh'],
                'business_start': 9, 'business_end': 17,
                'prime_start': 19, 'prime_end': 22,
                'platform_prefs': {'instagram': 0.8, 'youtube': 0.8, 'tiktok': 0.7},
                'content_prefs': {'culture': 0.9, 'news': 0.8, 'sports': 0.8},
                'peak_hours': [8, 9, 12, 13, 17, 18, 19],
                'languages': ['English']
            },
            {
                'name': 'Europe/Paris',
                'offset': 1,
                'population': 150000000,
                'countries': ['France', 'Germany', 'Spain', 'Italy'],
                'cities': ['Paris', 'Berlin', 'Madrid', 'Rome'],
                'business_start': 9, 'business_end': 18,
                'prime_start': 20, 'prime_end': 23,
                'platform_prefs': {'instagram': 0.9, 'youtube': 0.8, 'tiktok': 0.6},
                'content_prefs': {'culture': 0.9, 'fashion': 0.8, 'food': 0.8},
                'peak_hours': [8, 9, 12, 13, 18, 19, 20],
                'languages': ['French', 'German', 'Spanish', 'Italian']
            },
            {
                'name': 'Asia/Tokyo',
                'offset': 9,
                'population': 200000000,
                'countries': ['Japan', 'South Korea'],
                'cities': ['Tokyo', 'Seoul', 'Osaka'],
                'business_start': 9, 'business_end': 18,
                'prime_start': 19, 'prime_end': 23,
                'platform_prefs': {'youtube': 0.9, 'instagram': 0.7, 'tiktok': 0.8},
                'content_prefs': {'gaming': 0.9, 'anime': 0.9, 'tech': 0.8},
                'peak_hours': [7, 8, 12, 18, 19, 20, 21, 22],
                'languages': ['Japanese', 'Korean']
            },
            {
                'name': 'Australia/Sydney',
                'offset': 10,
                'population': 15000000,
                'countries': ['Australia'],
                'cities': ['Sydney', 'Melbourne'],
                'business_start': 9, 'business_end': 17,
                'prime_start': 19, 'prime_end': 22,
                'platform_prefs': {'instagram': 0.9, 'tiktok': 0.8, 'youtube': 0.7},
                'content_prefs': {'lifestyle': 0.9, 'sports': 0.8, 'travel': 0.8},
                'peak_hours': [7, 8, 9, 17, 18, 19, 20],
                'languages': ['English']
            },
            {
                'name': 'Asia/Shanghai',
                'offset': 8,
                'population': 400000000,
                'countries': ['China'],
                'cities': ['Shanghai', 'Beijing', 'Guangzhou'],
                'business_start': 9, 'business_end': 18,
                'prime_start': 19, 'prime_end': 23,
                'platform_prefs': {'tiktok': 0.9, 'youtube': 0.6, 'instagram': 0.5},
                'content_prefs': {'entertainment': 0.9, 'education': 0.8, 'tech': 0.8},
                'peak_hours': [7, 8, 12, 18, 19, 20, 21, 22],
                'languages': ['Chinese']
            },
            {
                'name': 'America/Sao_Paulo',
                'offset': -3,
                'population': 80000000,
                'countries': ['Brazil', 'Argentina'],
                'cities': ['São Paulo', 'Rio de Janeiro', 'Buenos Aires'],
                'business_start': 9, 'business_end': 18,
                'prime_start': 19, 'prime_end': 23,
                'platform_prefs': {'instagram': 0.9, 'tiktok': 0.9, 'youtube': 0.8},
                'content_prefs': {'entertainment': 0.9, 'music': 0.9, 'sports': 0.8},
                'peak_hours': [8, 12, 18, 19, 20, 21, 22],
                'languages': ['Portuguese', 'Spanish']
            }
        ]
        
        for tz_data in timezone_data:
            profile = TimezoneProfile(
                timezone_name=tz_data['name'],
                utc_offset=tz_data['offset'],
                population=tz_data['population'],
                primary_countries=tz_data['countries'],
                major_cities=tz_data['cities'],
                business_hours_start=tz_data['business_start'],
                business_hours_end=tz_data['business_end'],
                prime_time_start=tz_data['prime_start'],
                prime_time_end=tz_data['prime_end'],
                weekend_activity_modifier=1.2,
                platform_preferences=tz_data['platform_prefs'],
                content_preferences=tz_data['content_prefs'],
                peak_engagement_hours=tz_data['peak_hours'],
                seasonal_patterns={
                    'spring': 1.1, 'summer': 1.2, 'fall': 1.0, 'winter': 0.9
                },
                competition_intensity={
                    hour: 0.3 + 0.4 * max(0, np.sin((hour - 9) * np.pi / 8))
                    for hour in range(24)
                },
                cultural_considerations=[],
                language_preferences=tz_data['languages'],
                last_updated=datetime.now(),
                confidence_score=0.8
            )
            self.timezone_profiles[tz_data['name']] = profile
    
    def _initialize_timezone_mappings(self) -> None:
        """Initialize timezone to integer mappings for neural networks."""
        self.timezone_mappings = {
            tz_name: idx for idx, tz_name in enumerate(self.timezone_profiles.keys())
        }
    
    def analyze_audience_distribution(self, audience_data: Dict[str, int]) -> TimezoneAnalysis:
        """Analyze audience distribution across timezones."""
        
        if not audience_data:
            raise ValueError("Audience data cannot be empty")
        
        total_audience = sum(audience_data.values())
        
        # Calculate concentration index (Gini coefficient)
        sorted_audiences = sorted(audience_data.values(), reverse=True)
        cumsum = np.cumsum(sorted_audiences)
        concentration_index = (2 * sum((i + 1) * aud for i, aud in enumerate(sorted_audiences)) - 
                              (len(sorted_audiences) + 1) * total_audience) / (len(sorted_audiences) * total_audience)
        
        # Determine distribution type
        distribution_type = self._classify_distribution_type(audience_data, concentration_index)
        
        # Find coverage gaps
        coverage_gaps = [
            tz_name for tz_name in self.timezone_profiles.keys()
            if audience_data.get(tz_name, 0) < total_audience * 0.05
        ]
        
        # Analyze overlap opportunities
        overlap_opportunities = self._find_overlap_opportunities(audience_data)
        
        # Recommend optimal strategies
        optimal_strategies = self._recommend_strategies(audience_data, distribution_type, concentration_index)
        
        # Calculate optimal posting windows
        posting_windows = self._calculate_posting_windows(audience_data)
        
        # Assess global reach potential
        global_reach_potential = self._assess_global_reach_potential(audience_data)
        
        # Competition analysis
        competition_analysis = self._analyze_competition_by_timezone(audience_data)
        
        analysis = TimezoneAnalysis(
            audience_distribution=audience_data,
            distribution_type=distribution_type,
            concentration_index=concentration_index,
            coverage_gaps=coverage_gaps,
            overlap_opportunities=overlap_opportunities,
            optimal_strategies=optimal_strategies,
            recommended_posting_windows=posting_windows,
            global_reach_potential=global_reach_potential,
            competition_analysis=competition_analysis
        )
        
        # Cache analysis
        cache_key = json.dumps(sorted(audience_data.items()))
        self.analysis_cache[cache_key] = analysis
        
        return analysis
    
    def _classify_distribution_type(self, audience_data: Dict[str, int], 
                                  concentration_index: float) -> AudienceDistributionType:
        """Classify the type of audience distribution."""
        
        total_audience = sum(audience_data.values())
        
        # Calculate regional concentrations
        western_timezones = ['US/Pacific', 'US/Eastern', 'America/Sao_Paulo']
        eastern_timezones = ['Asia/Tokyo', 'Asia/Shanghai', 'Australia/Sydney']
        european_timezones = ['Europe/London', 'Europe/Paris']
        
        western_share = sum(audience_data.get(tz, 0) for tz in western_timezones) / total_audience
        eastern_share = sum(audience_data.get(tz, 0) for tz in eastern_timezones) / total_audience
        european_share = sum(audience_data.get(tz, 0) for tz in european_timezones) / total_audience
        
        if concentration_index > 0.7:
            return AudienceDistributionType.CONCENTRATED
        elif western_share > 0.6:
            return AudienceDistributionType.WESTERN_HEAVY
        elif eastern_share > 0.6:
            return AudienceDistributionType.EASTERN_HEAVY
        elif abs(western_share - eastern_share) > 0.3 and european_share < 0.2:
            return AudienceDistributionType.BIPOLAR
        elif max(western_share, eastern_share, european_share) < 0.4:
            return AudienceDistributionType.GLOBAL_UNIFORM
        else:
            return AudienceDistributionType.DISTRIBUTED
    
    def _find_overlap_opportunities(self, audience_data: Dict[str, int]) -> List[Tuple[str, str, int]]:
        """Find timezone overlap opportunities."""
        
        opportunities = []
        
        for tz1_name, tz1_profile in self.timezone_profiles.items():
            for tz2_name, tz2_profile in self.timezone_profiles.items():
                if tz1_name >= tz2_name:  # Avoid duplicates
                    continue
                
                # Calculate time overlap in business/prime hours
                tz1_audience = audience_data.get(tz1_name, 0)
                tz2_audience = audience_data.get(tz2_name, 0)
                
                if tz1_audience == 0 or tz2_audience == 0:
                    continue
                
                # Calculate overlap windows
                overlap_minutes = self._calculate_timezone_overlap(tz1_profile, tz2_profile)
                
                if overlap_minutes > 60:  # At least 1 hour overlap
                    opportunities.append((tz1_name, tz2_name, overlap_minutes))
        
        # Sort by overlap duration
        opportunities.sort(key=lambda x: x[2], reverse=True)
        return opportunities[:10]  # Top 10 opportunities
    
    def _calculate_timezone_overlap(self, tz1: TimezoneProfile, tz2: TimezoneProfile) -> int:
        """Calculate overlap minutes between two timezones during active hours."""
        
        # Convert business hours to UTC
        tz1_business_utc_start = (tz1.business_hours_start - tz1.utc_offset) % 24
        tz1_business_utc_end = (tz1.business_hours_end - tz1.utc_offset) % 24
        
        tz2_business_utc_start = (tz2.business_hours_start - tz2.utc_offset) % 24
        tz2_business_utc_end = (tz2.business_hours_end - tz2.utc_offset) % 24
        
        # Handle day wrap-around
        if tz1_business_utc_start > tz1_business_utc_end:
            tz1_ranges = [(tz1_business_utc_start, 24), (0, tz1_business_utc_end)]
        else:
            tz1_ranges = [(tz1_business_utc_start, tz1_business_utc_end)]
        
        if tz2_business_utc_start > tz2_business_utc_end:
            tz2_ranges = [(tz2_business_utc_start, 24), (0, tz2_business_utc_end)]
        else:
            tz2_ranges = [(tz2_business_utc_start, tz2_business_utc_end)]
        
        # Calculate overlap
        total_overlap_hours = 0
        for start1, end1 in tz1_ranges:
            for start2, end2 in tz2_ranges:
                overlap_start = max(start1, start2)
                overlap_end = min(end1, end2)
                if overlap_start < overlap_end:
                    total_overlap_hours += overlap_end - overlap_start
        
        return int(total_overlap_hours * 60)  # Convert to minutes
    
    def _recommend_strategies(self, audience_data: Dict[str, int],
                            distribution_type: AudienceDistributionType,
                            concentration_index: float) -> List[TimezoneStrategy]:
        """Recommend optimal timezone strategies."""
        
        strategies = []
        
        if distribution_type == AudienceDistributionType.CONCENTRATED:
            strategies.append(TimezoneStrategy.PRIME_TIME_FOCUS)
        elif distribution_type == AudienceDistributionType.GLOBAL_UNIFORM:
            strategies.extend([TimezoneStrategy.FOLLOW_THE_SUN, TimezoneStrategy.MAXIMUM_REACH])
        elif distribution_type in [AudienceDistributionType.WESTERN_HEAVY, AudienceDistributionType.EASTERN_HEAVY]:
            strategies.extend([TimezoneStrategy.PRIME_TIME_FOCUS, TimezoneStrategy.BUSINESS_HOURS])
        elif distribution_type == AudienceDistributionType.BIPOLAR:
            strategies.append(TimezoneStrategy.FOLLOW_THE_SUN)
        else:  # DISTRIBUTED
            strategies.extend([TimezoneStrategy.MAXIMUM_REACH, TimezoneStrategy.FOLLOW_THE_SUN])
        
        # Add weekend strategy if applicable
        weekend_audience = sum(audience_data.values()) * 0.3  # Assume 30% weekend activity
        if weekend_audience > 10000:
            strategies.append(TimezoneStrategy.WEEKEND_GLOBAL)
        
        return strategies
    
    def _calculate_posting_windows(self, audience_data: Dict[str, int]) -> List[Tuple[datetime, datetime, List[str]]]:
        """Calculate optimal posting windows."""
        
        windows = []
        current_utc = datetime.now(timezone.utc)
        
        # Generate 24-hour window options
        for hour_offset in range(0, 24, 2):  # Every 2 hours
            window_start = current_utc + timedelta(hours=hour_offset)
            window_end = window_start + timedelta(hours=2)
            
            # Calculate audience activity during this window
            active_timezones = []
            total_active_audience = 0
            
            for tz_name, audience_size in audience_data.items():
                if audience_size == 0:
                    continue
                
                tz_profile = self.timezone_profiles[tz_name]
                
                # Convert UTC window to local time
                tz = pytz.timezone(tz_name)
                local_start = window_start.astimezone(tz)
                local_end = window_end.astimezone(tz)
                
                # Check if this is a good time in this timezone
                local_hour = local_start.hour
                if local_hour in tz_profile.peak_engagement_hours:
                    active_timezones.append(tz_name)
                    total_active_audience += audience_size
            
            if total_active_audience > sum(audience_data.values()) * 0.2:  # At least 20% of audience
                windows.append((window_start, window_end, active_timezones))
        
        # Sort by potential audience size
        windows.sort(key=lambda x: sum(audience_data.get(tz, 0) for tz in x[2]), reverse=True)
        return windows[:10]  # Top 10 windows
    
    def _assess_global_reach_potential(self, audience_data: Dict[str, int]) -> Dict[str, Any]:
        """Assess global reach potential."""
        
        total_audience = sum(audience_data.values())
        covered_timezones = len([size for size in audience_data.values() if size > 0])
        total_timezones = len(self.timezone_profiles)
        
        # Calculate regional coverage
        regions = {
            'North America': ['US/Pacific', 'US/Eastern'],
            'Europe': ['Europe/London', 'Europe/Paris'],
            'Asia': ['Asia/Tokyo', 'Asia/Shanghai'],
            'Oceania': ['Australia/Sydney'],
            'South America': ['America/Sao_Paulo']
        }
        
        regional_coverage = {}
        for region, timezones in regions.items():
            region_audience = sum(audience_data.get(tz, 0) for tz in timezones)
            regional_coverage[region] = {
                'audience': region_audience,
                'percentage': region_audience / total_audience if total_audience > 0 else 0,
                'timezone_coverage': len([tz for tz in timezones if audience_data.get(tz, 0) > 0])
            }
        
        return {
            'total_audience': total_audience,
            'timezone_coverage_percentage': covered_timezones / total_timezones,
            'regional_coverage': regional_coverage,
            'global_distribution_score': 1 - (sum(audience_data.values())**2) / (len(audience_data) * sum(v**2 for v in audience_data.values())),
            'reach_potential_rating': min(1.0, covered_timezones / total_timezones * 1.2)
        }
    
    def _analyze_competition_by_timezone(self, audience_data: Dict[str, int]) -> Dict[str, Any]:
        """Analyze competition levels by timezone."""
        
        competition_by_tz = {}
        
        for tz_name, audience_size in audience_data.items():
            if audience_size == 0:
                continue
            
            tz_profile = self.timezone_profiles[tz_name]
            
            # Average competition during peak hours
            peak_competition = np.mean([
                tz_profile.competition_intensity.get(hour, 0.5)
                for hour in tz_profile.peak_engagement_hours
            ])
            
            # Business hours competition
            business_hours = list(range(tz_profile.business_hours_start, tz_profile.business_hours_end + 1))
            business_competition = np.mean([
                tz_profile.competition_intensity.get(hour, 0.5)
                for hour in business_hours
            ])
            
            competition_by_tz[tz_name] = {
                'peak_hours_competition': peak_competition,
                'business_hours_competition': business_competition,
                'audience_size': audience_size,
                'competition_vs_audience_ratio': peak_competition / (audience_size / 1000000)  # Competition per million audience
            }
        
        # Global competition analysis
        avg_competition = np.mean([data['peak_hours_competition'] for data in competition_by_tz.values()])
        high_competition_zones = [
            tz for tz, data in competition_by_tz.items() 
            if data['peak_hours_competition'] > avg_competition * 1.2
        ]
        low_competition_zones = [
            tz for tz, data in competition_by_tz.items() 
            if data['peak_hours_competition'] < avg_competition * 0.8
        ]
        
        return {
            'by_timezone': competition_by_tz,
            'global_average_competition': avg_competition,
            'high_competition_zones': high_competition_zones,
            'low_competition_zones': low_competition_zones,
            'competition_variance': np.var([data['peak_hours_competition'] for data in competition_by_tz.values()]),
            'opportunity_zones': low_competition_zones  # Zones with lower competition
        }
    
    def optimize_posting_sequence(self, audience_data: Dict[str, int],
                                strategy: TimezoneStrategy,
                                content_type: str = 'general',
                                max_posts: int = 5) -> PostingSequence:
        """Optimize posting sequence across timezones."""
        
        if strategy == TimezoneStrategy.FOLLOW_THE_SUN:
            return self._optimize_follow_the_sun(audience_data, content_type, max_posts)
        elif strategy == TimezoneStrategy.MAXIMUM_REACH:
            return self._optimize_maximum_reach(audience_data, content_type, max_posts)
        elif strategy == TimezoneStrategy.PRIME_TIME_FOCUS:
            return self._optimize_prime_time_focus(audience_data, content_type, max_posts)
        elif strategy == TimezoneStrategy.BUSINESS_HOURS:
            return self._optimize_business_hours(audience_data, content_type, max_posts)
        elif strategy == TimezoneStrategy.WEEKEND_GLOBAL:
            return self._optimize_weekend_global(audience_data, content_type, max_posts)
        else:
            # Default to maximum reach
            return self._optimize_maximum_reach(audience_data, content_type, max_posts)
    
    def _optimize_follow_the_sun(self, audience_data: Dict[str, int],
                               content_type: str, max_posts: int) -> PostingSequence:
        """Optimize for follow-the-sun strategy."""
        
        current_utc = datetime.now(timezone.utc)
        posting_times = []
        
        # Sort timezones by UTC offset (west to east)
        sorted_timezones = sorted(
            [(tz_name, profile.utc_offset) for tz_name, profile in self.timezone_profiles.items()
             if audience_data.get(tz_name, 0) > 0],
            key=lambda x: x[1]
        )
        
        # Schedule posts to follow the sun
        for i, (tz_name, utc_offset) in enumerate(sorted_timezones[:max_posts]):
            tz_profile = self.timezone_profiles[tz_name]
            audience_size = audience_data[tz_name]
            
            # Find optimal hour in this timezone (prime time start)
            optimal_local_hour = tz_profile.prime_time_start
            
            # Convert to UTC
            optimal_utc_hour = (optimal_local_hour - utc_offset) % 24
            
            # Schedule for next occurrence of this hour
            hours_until_optimal = (optimal_utc_hour - current_utc.hour) % 24
            post_time = current_utc + timedelta(hours=hours_until_optimal)
            
            # Calculate engagement score
            base_engagement = tz_profile.platform_preferences.get(content_type.lower(), 0.7)
            content_boost = tz_profile.content_preferences.get(content_type.lower(), 1.0)
            engagement_score = base_engagement * content_boost
            
            reason = f"Prime time in {tz_name} ({tz_profile.major_cities[0] if tz_profile.major_cities else 'region'})"
            
            posting_times.append((post_time, tz_name, engagement_score, reason))
        
        # Calculate metrics
        total_reach = sum(audience_data.get(tz, 0) for _, tz, _, _ in posting_times)
        avg_engagement = np.mean([score for _, _, score, _ in posting_times])
        coverage_percentage = len(posting_times) / len([tz for tz, size in audience_data.items() if size > 0])
        
        return PostingSequence(
            strategy=TimezoneStrategy.FOLLOW_THE_SUN,
            total_sequences=len(posting_times),
            posting_times=posting_times,
            expected_total_reach=total_reach,
            expected_engagement_rate=avg_engagement,
            coverage_percentage=coverage_percentage,
            overlap_minutes=0,  # No overlap by design
            risk_assessment={'timezone_dependency': 'high', 'timing_precision': 'critical'},
            coordination_requirements=['Automated scheduling across timezones'],
            alternative_sequences=[],
            success_probability=min(1.0, avg_engagement * coverage_percentage)
        )
    
    def _optimize_maximum_reach(self, audience_data: Dict[str, int],
                              content_type: str, max_posts: int) -> PostingSequence:
        """Optimize for maximum global reach."""
        
        current_utc = datetime.now(timezone.utc)
        
        # Find the best global posting time by analyzing all timezones simultaneously
        best_times = []
        
        for hour_offset in range(0, 24, 2):  # Check every 2 hours
            candidate_time = current_utc + timedelta(hours=hour_offset)
            total_active_audience = 0
            weighted_engagement = 0
            active_timezones = []
            
            for tz_name, audience_size in audience_data.items():
                if audience_size == 0:
                    continue
                
                tz_profile = self.timezone_profiles[tz_name]
                
                # Convert UTC time to local time
                tz = pytz.timezone(tz_name)
                local_time = candidate_time.astimezone(tz)
                local_hour = local_time.hour
                
                # Calculate engagement potential at this local time
                if local_hour in tz_profile.peak_engagement_hours:
                    engagement_multiplier = 1.0
                elif tz_profile.business_hours_start <= local_hour <= tz_profile.business_hours_end:
                    engagement_multiplier = 0.7
                elif tz_profile.prime_time_start <= local_hour <= tz_profile.prime_time_end:
                    engagement_multiplier = 0.9
                else:
                    engagement_multiplier = 0.3
                
                if engagement_multiplier > 0.5:  # Only count if reasonably good time
                    active_audience = audience_size * engagement_multiplier
                    total_active_audience += active_audience
                    
                    base_engagement = tz_profile.platform_preferences.get(content_type.lower(), 0.7)
                    content_boost = tz_profile.content_preferences.get(content_type.lower(), 1.0)
                    tz_engagement = base_engagement * content_boost * engagement_multiplier
                    
                    weighted_engagement += tz_engagement * audience_size
                    active_timezones.append(tz_name)
            
            if active_timezones:
                avg_engagement = weighted_engagement / sum(audience_data.get(tz, 0) for tz in active_timezones)
                best_times.append((candidate_time, total_active_audience, avg_engagement, active_timezones))
        
        # Sort by total active audience
        best_times.sort(key=lambda x: x[1], reverse=True)
        
        # Create posting sequence
        posting_times = []
        for i, (post_time, active_audience, engagement_score, timezones) in enumerate(best_times[:max_posts]):
            reason = f"Global reach across {len(timezones)} timezones ({active_audience:,} audience)"
            posting_times.append((post_time, ','.join(timezones), engagement_score, reason))
        
        if not posting_times:
            # Fallback to prime time in largest timezone
            largest_tz = max(audience_data.items(), key=lambda x: x[1])
            tz_name, audience_size = largest_tz
            tz_profile = self.timezone_profiles[tz_name]
            
            optimal_local_hour = tz_profile.prime_time_start
            optimal_utc_hour = (optimal_local_hour - tz_profile.utc_offset) % 24
            hours_until_optimal = (optimal_utc_hour - current_utc.hour) % 24
            post_time = current_utc + timedelta(hours=hours_until_optimal)
            
            posting_times = [(post_time, tz_name, 0.8, f"Fallback to largest timezone {tz_name}")]
        
        total_reach = sum(audience_data.get(tz, 0) for tz in audience_data if audience_data[tz] > 0)
        avg_engagement = np.mean([score for _, _, score, _ in posting_times])
        
        return PostingSequence(
            strategy=TimezoneStrategy.MAXIMUM_REACH,
            total_sequences=len(posting_times),
            posting_times=posting_times,
            expected_total_reach=total_reach,
            expected_engagement_rate=avg_engagement,
            coverage_percentage=1.0,  # Maximum reach by definition
            overlap_minutes=120,  # Expect some overlap for maximum reach
            risk_assessment={'timezone_coordination': 'medium', 'engagement_variance': 'medium'},
            coordination_requirements=['Single global posting time coordination'],
            alternative_sequences=[],
            success_probability=min(1.0, avg_engagement * 0.9)
        )
    
    def _optimize_prime_time_focus(self, audience_data: Dict[str, int],
                                 content_type: str, max_posts: int) -> PostingSequence:
        """Optimize for prime time focus strategy."""
        
        current_utc = datetime.now(timezone.utc)
        prime_time_opportunities = []
        
        for tz_name, audience_size in audience_data.items():
            if audience_size == 0:
                continue
            
            tz_profile = self.timezone_profiles[tz_name]
            
            # Calculate prime time posting opportunity
            prime_start_utc = (tz_profile.prime_time_start - tz_profile.utc_offset) % 24
            prime_end_utc = (tz_profile.prime_time_end - tz_profile.utc_offset) % 24
            
            # Find next prime time occurrence
            hours_until_prime = (prime_start_utc - current_utc.hour) % 24
            post_time = current_utc + timedelta(hours=hours_until_prime)
            
            # Calculate engagement score
            base_engagement = tz_profile.platform_preferences.get(content_type.lower(), 0.7)
            content_boost = tz_profile.content_preferences.get(content_type.lower(), 1.0)
            prime_time_boost = 1.3  # Prime time boost
            
            engagement_score = base_engagement * content_boost * prime_time_boost
            
            prime_time_opportunities.append({
                'post_time': post_time,
                'timezone': tz_name,
                'audience_size': audience_size,
                'engagement_score': engagement_score,
                'reason': f"Prime time in {tz_name} ({tz_profile.major_cities[0] if tz_profile.major_cities else 'region'})"
            })
        
        # Sort by engagement potential (audience_size * engagement_score)
        prime_time_opportunities.sort(
            key=lambda x: x['audience_size'] * x['engagement_score'], 
            reverse=True
        )
        
        # Select top opportunities
        posting_times = [
            (opp['post_time'], opp['timezone'], opp['engagement_score'], opp['reason'])
            for opp in prime_time_opportunities[:max_posts]
        ]
        
        total_reach = sum(opp['audience_size'] for opp in prime_time_opportunities[:max_posts])
        avg_engagement = np.mean([opp['engagement_score'] for opp in prime_time_opportunities[:max_posts]])
        coverage_percentage = len(posting_times) / len([tz for tz, size in audience_data.items() if size > 0])
        
        return PostingSequence(
            strategy=TimezoneStrategy.PRIME_TIME_FOCUS,
            total_sequences=len(posting_times),
            posting_times=posting_times,
            expected_total_reach=total_reach,
            expected_engagement_rate=avg_engagement,
            coverage_percentage=coverage_percentage,
            overlap_minutes=30,  # Minimal overlap for focus
            risk_assessment={'competition': 'high', 'engagement_quality': 'high'},
            coordination_requirements=['Prime time scheduling precision'],
            alternative_sequences=[],
            success_probability=min(1.0, avg_engagement * coverage_percentage * 1.1)  # Boost for prime time focus
        )
    
    def _optimize_business_hours(self, audience_data: Dict[str, int],
                               content_type: str, max_posts: int) -> PostingSequence:
        """Optimize for business hours strategy."""
        
        current_utc = datetime.now(timezone.utc)
        business_opportunities = []
        
        for tz_name, audience_size in audience_data.items():
            if audience_size == 0:
                continue
            
            tz_profile = self.timezone_profiles[tz_name]
            
            # Find optimal business hour (usually mid-morning or after lunch)
            optimal_business_hours = [10, 14]  # 10 AM and 2 PM are typically good
            
            for business_hour in optimal_business_hours:
                if tz_profile.business_hours_start <= business_hour <= tz_profile.business_hours_end:
                    business_hour_utc = (business_hour - tz_profile.utc_offset) % 24
                    hours_until_business = (business_hour_utc - current_utc.hour) % 24
                    post_time = current_utc + timedelta(hours=hours_until_business)
                    
                    # Business hours are good for professional/educational content
                    content_multiplier = 1.2 if content_type.lower() in ['business', 'educational', 'news'] else 0.8
                    
                    base_engagement = tz_profile.platform_preferences.get(content_type.lower(), 0.7)
                    content_boost = tz_profile.content_preferences.get(content_type.lower(), 1.0)
                    
                    engagement_score = base_engagement * content_boost * content_multiplier
                    
                    business_opportunities.append({
                        'post_time': post_time,
                        'timezone': tz_name,
                        'audience_size': audience_size,
                        'engagement_score': engagement_score,
                        'reason': f"Business hours ({business_hour}:00) in {tz_name}"
                    })
                    break  # Take first available business hour
        
        # Sort by engagement potential
        business_opportunities.sort(
            key=lambda x: x['audience_size'] * x['engagement_score'], 
            reverse=True
        )
        
        posting_times = [
            (opp['post_time'], opp['timezone'], opp['engagement_score'], opp['reason'])
            for opp in business_opportunities[:max_posts]
        ]
        
        total_reach = sum(opp['audience_size'] for opp in business_opportunities[:max_posts])
        avg_engagement = np.mean([opp['engagement_score'] for opp in business_opportunities[:max_posts]])
        coverage_percentage = len(posting_times) / len([tz for tz, size in audience_data.items() if size > 0])
        
        return PostingSequence(
            strategy=TimezoneStrategy.BUSINESS_HOURS,
            total_sequences=len(posting_times),
            posting_times=posting_times,
            expected_total_reach=total_reach,
            expected_engagement_rate=avg_engagement,
            coverage_percentage=coverage_percentage,
            overlap_minutes=180,  # 3 hours overlap for business coordination
            risk_assessment={'weekend_performance': 'poor', 'professional_engagement': 'high'},
            coordination_requirements=['Business day scheduling', 'Professional content optimization'],
            alternative_sequences=[],
            success_probability=min(1.0, avg_engagement * coverage_percentage)
        )
    
    def _optimize_weekend_global(self, audience_data: Dict[str, int],
                               content_type: str, max_posts: int) -> PostingSequence:
        """Optimize for weekend global strategy."""
        
        current_utc = datetime.now(timezone.utc)
        
        # Find next weekend (Saturday/Sunday)
        days_until_weekend = (5 - current_utc.weekday()) % 7  # 0=Monday, 6=Sunday
        if days_until_weekend == 0 and current_utc.weekday() == 6:  # It's Sunday
            days_until_weekend = 6  # Next Saturday
        elif days_until_weekend <= 1:  # Friday or Saturday
            days_until_weekend = max(1, days_until_weekend)
        
        weekend_start = current_utc + timedelta(days=days_until_weekend)
        
        weekend_opportunities = []
        
        for tz_name, audience_size in audience_data.items():
            if audience_size == 0:
                continue
            
            tz_profile = self.timezone_profiles[tz_name]
            
            # Weekend posting usually works well in late morning/early afternoon
            weekend_hours = [10, 11, 14, 15, 16]
            
            for weekend_hour in weekend_hours:
                weekend_hour_utc = (weekend_hour - tz_profile.utc_offset) % 24
                post_time = weekend_start.replace(
                    hour=int(weekend_hour_utc),
                    minute=0,
                    second=0,
                    microsecond=0
                )
                
                # Apply weekend activity modifier
                weekend_multiplier = tz_profile.weekend_activity_modifier
                
                base_engagement = tz_profile.platform_preferences.get(content_type.lower(), 0.7)
                content_boost = tz_profile.content_preferences.get(content_type.lower(), 1.0)
                
                # Weekend is good for lifestyle, entertainment content
                content_weekend_boost = 1.2 if content_type.lower() in ['lifestyle', 'entertainment', 'travel'] else 1.0
                
                engagement_score = base_engagement * content_boost * weekend_multiplier * content_weekend_boost
                
                weekend_opportunities.append({
                    'post_time': post_time,
                    'timezone': tz_name,
                    'audience_size': audience_size,
                    'engagement_score': engagement_score,
                    'reason': f"Weekend ({weekend_hour}:00) in {tz_name}"
                })
                break  # Take first good weekend hour
        
        # Sort by engagement potential
        weekend_opportunities.sort(
            key=lambda x: x['audience_size'] * x['engagement_score'], 
            reverse=True
        )
        
        posting_times = [
            (opp['post_time'], opp['timezone'], opp['engagement_score'], opp['reason'])
            for opp in weekend_opportunities[:max_posts]
        ]
        
        total_reach = sum(opp['audience_size'] for opp in weekend_opportunities[:max_posts])
        avg_engagement = np.mean([opp['engagement_score'] for opp in weekend_opportunities[:max_posts]])
        coverage_percentage = len(posting_times) / len([tz for tz, size in audience_data.items() if size > 0])
        
        return PostingSequence(
            strategy=TimezoneStrategy.WEEKEND_GLOBAL,
            total_sequences=len(posting_times),
            posting_times=posting_times,
            expected_total_reach=total_reach,
            expected_engagement_rate=avg_engagement,
            coverage_percentage=coverage_percentage,
            overlap_minutes=240,  # 4 hours overlap for weekend coordination
            risk_assessment={'business_content_risk': 'high', 'casual_engagement': 'high'},
            coordination_requirements=['Weekend scheduling', 'Casual content optimization'],
            alternative_sequences=[],
            success_probability=min(1.0, avg_engagement * coverage_percentage * 1.15)  # Weekend boost
        )
    
    def get_timezone_insights(self, audience_data: Dict[str, int]) -> Dict[str, Any]:
        """Get comprehensive timezone optimization insights."""
        
        analysis = self.analyze_audience_distribution(audience_data)
        
        # Calculate additional insights
        insights = {
            'audience_summary': {
                'total_audience': sum(audience_data.values()),
                'active_timezones': len([size for size in audience_data.values() if size > 0]),
                'largest_timezone': max(audience_data.items(), key=lambda x: x[1])[0],
                'distribution_type': analysis.distribution_type.value,
                'concentration_index': analysis.concentration_index
            },
            'optimization_opportunities': {
                'best_strategies': [strategy.value for strategy in analysis.optimal_strategies],
                'coverage_gaps': analysis.coverage_gaps,
                'overlap_opportunities': len(analysis.overlap_opportunities),
                'global_reach_score': analysis.global_reach_potential['reach_potential_rating']
            },
            'posting_recommendations': {
                'optimal_windows': len(analysis.recommended_posting_windows),
                'competition_analysis': analysis.competition_analysis,
                'high_opportunity_zones': analysis.competition_analysis['opportunity_zones']
            },
            'timezone_profiles': {
                tz_name: {
                    'audience_size': audience_data.get(tz_name, 0),
                    'utc_offset': profile.utc_offset,
                    'prime_time': f"{profile.prime_time_start}-{profile.prime_time_end}",
                    'business_hours': f"{profile.business_hours_start}-{profile.business_hours_end}",
                    'major_cities': profile.major_cities[:3]  # Top 3 cities
                }
                for tz_name, profile in self.timezone_profiles.items()
                if audience_data.get(tz_name, 0) > 0
            }
        }
        
        return insights