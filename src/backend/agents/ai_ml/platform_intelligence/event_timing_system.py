"""
Event-Based Timing System
=========================

Advanced system for optimizing content timing around events:
- Holiday and cultural event timing optimization
- Breaking news and trending topic windows
- Sports events and live event timing
- Seasonal trend capitalization
- Real-time event detection and response
- Predictive event opportunity identification

Part of Checkpoint 5.3 Posting Time Optimization System.
"""

import torch
import torch.nn as nn
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
import pytz
import logging
from enum import Enum
import requests
import json
from collections import defaultdict
import holidays
import asyncio

from .optimal_timing_detector import Platform
from .posting_time_optimization_engine import EventTimingOpportunity

logger = logging.getLogger(__name__)


class EventType(Enum):
    """Types of events for timing optimization."""
    HOLIDAY = "holiday"
    CULTURAL_EVENT = "cultural_event"
    SPORTS_EVENT = "sports_event"
    BREAKING_NEWS = "breaking_news"
    TRENDING_TOPIC = "trending_topic"
    SEASONAL_TREND = "seasonal_trend"
    PRODUCT_LAUNCH = "product_launch"
    CELEBRITY_EVENT = "celebrity_event"
    WEATHER_EVENT = "weather_event"
    ECONOMIC_EVENT = "economic_event"


class EventImpact(Enum):
    """Impact levels of events on content performance."""
    MINIMAL = "minimal"          # <5% engagement boost
    LOW = "low"                 # 5-15% boost
    MODERATE = "moderate"       # 15-30% boost
    HIGH = "high"              # 30-60% boost
    VIRAL = "viral"            # >60% boost potential


class EventGeography(Enum):
    """Geographic scope of events."""
    HYPER_LOCAL = "hyper_local"     # City/neighborhood level
    LOCAL = "local"                 # City/metro level
    REGIONAL = "regional"           # State/province level
    NATIONAL = "national"           # Country level
    CONTINENTAL = "continental"     # Continent level
    GLOBAL = "global"              # Worldwide


@dataclass
class Event:
    """Comprehensive event data structure."""
    event_id: str
    name: str
    event_type: EventType
    start_time: datetime
    end_time: datetime
    description: str
    
    # Geographic and audience data
    geography: EventGeography
    affected_timezones: List[str]
    target_demographics: List[str]
    estimated_audience_size: int
    
    # Content and platform data
    relevant_platforms: List[Platform]
    optimal_content_types: List[str]
    suggested_hashtags: List[str]
    content_themes: List[str]
    
    # Timing and optimization data
    pre_event_window: timedelta      # Optimal posting window before event
    during_event_window: timedelta   # Optimal posting window during event
    post_event_window: timedelta     # Optimal posting window after event
    peak_engagement_offset: timedelta # When peak engagement is expected
    
    # Performance predictions
    expected_impact: EventImpact
    engagement_multiplier: float
    reach_multiplier: float
    competition_multiplier: float
    
    # Metadata
    confidence_score: float
    data_sources: List[str]
    last_updated: datetime
    is_recurring: bool
    recurrence_pattern: Optional[str] = None


@dataclass
class EventTimingRecommendation:
    """Event-based timing recommendation."""
    event: Event
    recommended_posting_time: datetime
    posting_strategy: str
    content_suggestions: List[str]
    
    # Performance expectations
    expected_engagement_boost: float
    expected_reach_boost: float
    success_probability: float
    
    # Risk assessment
    competition_level: float
    saturation_risk: float
    relevance_decay_rate: float
    
    # Execution details
    pre_posting_checklist: List[str]
    real_time_monitoring_points: List[str]
    follow_up_actions: List[str]
    
    # Cross-platform coordination
    platform_posting_sequence: List[Tuple[Platform, datetime, str]]
    cross_promotion_opportunities: List[str]


class TrendingTopicDetector(nn.Module):
    """Neural network for detecting trending topics and their timing windows."""
    
    def __init__(self, vocab_size: int = 50000, embedding_dim: int = 128):
        super().__init__()
        self.vocab_size = vocab_size
        self.embedding_dim = embedding_dim
        
        # Text embedding layer
        self.text_embedding = nn.Embedding(vocab_size, embedding_dim)
        
        # Temporal pattern analyzer
        self.temporal_analyzer = nn.LSTM(
            input_size=embedding_dim + 24,  # embeddings + hour features
            hidden_size=256,
            num_layers=2,
            batch_first=True,
            dropout=0.2
        )
        
        # Trend momentum predictor
        self.momentum_predictor = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Peak timing predictor
        self.peak_predictor = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 24),  # 24 hours
            nn.Softmax(dim=-1)
        )
        
        # Viral potential classifier
        self.viral_classifier = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Linear(128, len(EventImpact)),
            nn.Softmax(dim=-1)
        )
        
    def forward(self, text_tokens: torch.Tensor, hour_features: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Analyze trending topics and predict optimal timing."""
        
        # Embed text
        text_emb = self.text_embedding(text_tokens)
        
        # Combine with temporal features
        combined = torch.cat([text_emb, hour_features.unsqueeze(-1).expand(-1, -1, 24)], dim=-1)
        
        # Analyze temporal patterns
        lstm_out, _ = self.temporal_analyzer(combined)
        
        # Pool sequence
        pooled = lstm_out.mean(dim=1)
        
        # Predictions
        momentum = self.momentum_predictor(pooled)
        peak_times = self.peak_predictor(pooled)
        viral_potential = self.viral_classifier(pooled)
        
        return {
            'trend_momentum': momentum,
            'peak_timing': peak_times,
            'viral_potential': viral_potential,
            'temporal_features': pooled
        }


class EventImpactPredictor(nn.Module):
    """Predicts the impact of events on content performance."""
    
    def __init__(self, feature_dim: int = 256):
        super().__init__()
        self.feature_dim = feature_dim
        
        # Event type embeddings
        self.event_type_embedding = nn.Embedding(len(EventType), 32)
        self.geography_embedding = nn.Embedding(len(EventGeography), 16)
        
        # Impact prediction network
        self.impact_predictor = nn.Sequential(
            nn.Linear(feature_dim + 48, 256),  # +48 for embeddings
            nn.ReLU(),
            nn.BatchNorm1d(256),
            nn.Dropout(0.2),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.2),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Competition multiplier predictor
        self.competition_predictor = nn.Sequential(
            nn.Linear(feature_dim + 48, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 1),
            nn.Sigmoid()
        )
        
        # Duration optimizer
        self.duration_optimizer = nn.Sequential(
            nn.Linear(feature_dim + 48, 128),
            nn.ReLU(),
            nn.Linear(128, 64),
            nn.ReLU(),
            nn.Linear(64, 3),  # pre, during, post event windows
            nn.Softmax(dim=-1)
        )
        
    def forward(self, event_features: torch.Tensor, 
                event_types: torch.Tensor, 
                geographies: torch.Tensor) -> Dict[str, torch.Tensor]:
        """Predict event impact on content performance."""
        
        # Embed categorical features
        type_emb = self.event_type_embedding(event_types)
        geo_emb = self.geography_embedding(geographies)
        
        # Combine features
        combined = torch.cat([event_features, type_emb, geo_emb], dim=-1)
        
        # Predictions
        impact_score = self.impact_predictor(combined)
        competition_multiplier = self.competition_predictor(combined)
        timing_weights = self.duration_optimizer(combined)
        
        return {
            'impact_score': impact_score,
            'competition_multiplier': competition_multiplier,
            'timing_distribution': timing_weights
        }


class EventTimingSystem:
    """Main event-based timing optimization system."""
    
    def __init__(self):
        # Neural network components
        self.trend_detector = TrendingTopicDetector()
        self.impact_predictor = EventImpactPredictor()
        
        # Event storage and management
        self.active_events: List[Event] = []
        self.historical_events: List[Event] = []
        self.event_cache: Dict[str, Event] = {}
        
        # Data sources and APIs
        self.data_sources = {
            'news_apis': [],
            'social_apis': [],
            'sports_apis': [],
            'weather_apis': []
        }
        
        # Holiday calendars
        self.holiday_calendars = {}
        
        # Initialize system
        self._initialize_holiday_calendars()
        self._initialize_recurring_events()
    
    def _initialize_holiday_calendars(self) -> None:
        """Initialize holiday calendars for major countries."""
        countries = ['US', 'GB', 'CA', 'AU', 'DE', 'FR', 'JP', 'BR', 'IN', 'MX', 'IT', 'ES']
        
        for country in countries:
            try:
                self.holiday_calendars[country] = holidays.country_holidays(country, years=range(2024, 2026))
            except Exception as e:
                logger.warning(f"Could not initialize holidays for {country}: {e}")
                self.holiday_calendars[country] = {}
    
    def _initialize_recurring_events(self) -> None:
        """Initialize major recurring events."""
        
        recurring_events = [
            # Major holidays
            {
                'name': 'Christmas',
                'type': EventType.HOLIDAY,
                'geography': EventGeography.GLOBAL,
                'impact': EventImpact.HIGH,
                'platforms': [Platform.INSTAGRAM, Platform.FACEBOOK, Platform.TIKTOK],
                'content_types': ['lifestyle', 'family', 'celebration'],
                'engagement_multiplier': 1.6
            },
            {
                'name': 'New Year',
                'type': EventType.HOLIDAY,
                'geography': EventGeography.GLOBAL,
                'impact': EventImpact.HIGH,
                'platforms': [Platform.INSTAGRAM, Platform.TIKTOK, Platform.TWITTER],
                'content_types': ['lifestyle', 'motivation', 'celebration'],
                'engagement_multiplier': 1.8
            },
            {
                'name': 'Valentine\'s Day',
                'type': EventType.CULTURAL_EVENT,
                'geography': EventGeography.GLOBAL,
                'impact': EventImpact.MODERATE,
                'platforms': [Platform.INSTAGRAM, Platform.TIKTOK],
                'content_types': ['lifestyle', 'romance', 'fashion'],
                'engagement_multiplier': 1.4
            },
            # Sports events
            {
                'name': 'Super Bowl',
                'type': EventType.SPORTS_EVENT,
                'geography': EventGeography.NATIONAL,
                'impact': EventImpact.VIRAL,
                'platforms': [Platform.TWITTER, Platform.TIKTOK, Platform.YOUTUBE],
                'content_types': ['sports', 'entertainment', 'comedy'],
                'engagement_multiplier': 2.1
            },
            {
                'name': 'World Cup',
                'type': EventType.SPORTS_EVENT,
                'geography': EventGeography.GLOBAL,
                'impact': EventImpact.VIRAL,
                'platforms': [Platform.TWITTER, Platform.INSTAGRAM, Platform.TIKTOK],
                'content_types': ['sports', 'cultural', 'celebration'],
                'engagement_multiplier': 2.5
            },
            # Seasonal trends
            {
                'name': 'Back to School',
                'type': EventType.SEASONAL_TREND,
                'geography': EventGeography.CONTINENTAL,
                'impact': EventImpact.MODERATE,
                'platforms': [Platform.INSTAGRAM, Platform.YOUTUBE, Platform.TIKTOK],
                'content_types': ['educational', 'lifestyle', 'fashion'],
                'engagement_multiplier': 1.3
            }
        ]
        
        # Convert to Event objects (simplified for demo)
        for event_data in recurring_events:
            event = Event(
                event_id=f"recurring_{event_data['name'].lower().replace(' ', '_')}",
                name=event_data['name'],
                event_type=event_data['type'],
                start_time=datetime.now() + timedelta(days=30),  # Placeholder
                end_time=datetime.now() + timedelta(days=31),    # Placeholder
                description=f"Annual {event_data['name']} event",
                geography=event_data['geography'],
                affected_timezones=['UTC'],  # Simplified
                target_demographics=['general'],
                estimated_audience_size=10000000,  # 10M placeholder
                relevant_platforms=event_data['platforms'],
                optimal_content_types=event_data['content_types'],
                suggested_hashtags=[f"#{event_data['name'].replace(' ', '')}", "#trending"],
                content_themes=event_data['content_types'],
                pre_event_window=timedelta(days=3),
                during_event_window=timedelta(days=1),
                post_event_window=timedelta(days=2),
                peak_engagement_offset=timedelta(hours=2),
                expected_impact=event_data['impact'],
                engagement_multiplier=event_data['engagement_multiplier'],
                reach_multiplier=1.2,
                competition_multiplier=1.5,
                confidence_score=0.8,
                data_sources=['internal'],
                last_updated=datetime.now(),
                is_recurring=True,
                recurrence_pattern='yearly'
            )
            self.historical_events.append(event)
    
    def detect_trending_events(self, text_data: List[str], 
                             platforms: List[Platform] = None,
                             lookback_hours: int = 24) -> List[Event]:
        """Detect trending events from text data."""
        
        if not platforms:
            platforms = [Platform.TWITTER, Platform.TIKTOK, Platform.INSTAGRAM]
        
        detected_events = []
        
        # Simulate trend detection (in real implementation, would use actual APIs)
        trending_topics = [
            {
                'name': 'Breaking Tech News',
                'momentum': 0.85,
                'peak_hour': 14,
                'viral_potential': EventImpact.HIGH,
                'content_themes': ['technology', 'news', 'innovation']
            },
            {
                'name': 'Celebrity Drama',
                'momentum': 0.92,
                'peak_hour': 19,
                'viral_potential': EventImpact.VIRAL,
                'content_themes': ['entertainment', 'celebrity', 'drama']
            },
            {
                'name': 'Sports Upset',
                'momentum': 0.78,
                'peak_hour': 21,
                'viral_potential': EventImpact.MODERATE,
                'content_themes': ['sports', 'upset', 'reaction']
            }
        ]
        
        current_time = datetime.now(timezone.utc)
        
        for topic in trending_topics:
            event = Event(
                event_id=f"trending_{topic['name'].lower().replace(' ', '_')}_{int(current_time.timestamp())}",
                name=topic['name'],
                event_type=EventType.TRENDING_TOPIC,
                start_time=current_time,
                end_time=current_time + timedelta(hours=12),  # Trending topics are short-lived
                description=f"Trending topic: {topic['name']}",
                geography=EventGeography.GLOBAL,
                affected_timezones=['UTC'],
                target_demographics=['general'],
                estimated_audience_size=5000000,
                relevant_platforms=platforms,
                optimal_content_types=topic['content_themes'],
                suggested_hashtags=[f"#{topic['name'].replace(' ', '')}", "#trending", "#viral"],
                content_themes=topic['content_themes'],
                pre_event_window=timedelta(minutes=0),  # Act immediately
                during_event_window=timedelta(hours=6),
                post_event_window=timedelta(hours=2),
                peak_engagement_offset=timedelta(hours=topic['peak_hour'] - current_time.hour),
                expected_impact=topic['viral_potential'],
                engagement_multiplier=1.0 + topic['momentum'],
                reach_multiplier=1.0 + (topic['momentum'] * 0.5),
                competition_multiplier=2.0,  # High competition for trending topics
                confidence_score=topic['momentum'],
                data_sources=['social_media_apis'],
                last_updated=current_time,
                is_recurring=False
            )
            detected_events.append(event)
        
        return detected_events
    
    def get_upcoming_events(self, days_ahead: int = 30, 
                          platforms: List[Platform] = None,
                          event_types: List[EventType] = None) -> List[Event]:
        """Get upcoming events for timing optimization."""
        
        if platforms is None:
            platforms = list(Platform)
        if event_types is None:
            event_types = list(EventType)
        
        upcoming_events = []
        current_time = datetime.now(timezone.utc)
        end_time = current_time + timedelta(days=days_ahead)
        
        # Check holiday calendars
        for country, holiday_calendar in self.holiday_calendars.items():
            for date, holiday_name in holiday_calendar.items():
                holiday_datetime = datetime.combine(date, datetime.min.time()).replace(tzinfo=timezone.utc)
                
                if current_time <= holiday_datetime <= end_time:
                    event = Event(
                        event_id=f"holiday_{country}_{holiday_name.lower().replace(' ', '_')}_{date.isoformat()}",
                        name=holiday_name,
                        event_type=EventType.HOLIDAY,
                        start_time=holiday_datetime,
                        end_time=holiday_datetime + timedelta(days=1),
                        description=f"{holiday_name} in {country}",
                        geography=EventGeography.NATIONAL,
                        affected_timezones=[self._get_country_timezone(country)],
                        target_demographics=['general'],
                        estimated_audience_size=self._get_country_population(country),
                        relevant_platforms=[Platform.INSTAGRAM, Platform.FACEBOOK, Platform.TWITTER],
                        optimal_content_types=['celebration', 'cultural', 'lifestyle'],
                        suggested_hashtags=[f"#{holiday_name.replace(' ', '')}", f"#{country}"],
                        content_themes=['celebration', 'holiday', 'cultural'],
                        pre_event_window=timedelta(days=2),
                        during_event_window=timedelta(days=1),
                        post_event_window=timedelta(days=1),
                        peak_engagement_offset=timedelta(hours=12),  # Peak at noon
                        expected_impact=EventImpact.MODERATE,
                        engagement_multiplier=1.3,
                        reach_multiplier=1.2,
                        competition_multiplier=1.4,
                        confidence_score=0.9,
                        data_sources=['holiday_calendar'],
                        last_updated=current_time,
                        is_recurring=True,
                        recurrence_pattern='yearly'
                    )
                    upcoming_events.append(event)
        
        # Add historical recurring events (projected to future)
        for historical_event in self.historical_events:
            if historical_event.is_recurring and historical_event.event_type in event_types:
                # Project recurring event to next occurrence
                projected_event = self._project_recurring_event(historical_event, current_time, end_time)
                if projected_event:
                    upcoming_events.append(projected_event)
        
        # Filter by platforms and sort by start time
        filtered_events = [
            event for event in upcoming_events
            if any(platform in event.relevant_platforms for platform in platforms)
        ]
        
        filtered_events.sort(key=lambda e: e.start_time)
        return filtered_events[:50]  # Limit to top 50 events
    
    def _get_country_timezone(self, country: str) -> str:
        """Get primary timezone for a country."""
        timezone_map = {
            'US': 'US/Eastern',
            'GB': 'Europe/London',
            'CA': 'America/Toronto',
            'AU': 'Australia/Sydney',
            'DE': 'Europe/Berlin',
            'FR': 'Europe/Paris',
            'JP': 'Asia/Tokyo',
            'BR': 'America/Sao_Paulo',
            'IN': 'Asia/Kolkata',
            'MX': 'America/Mexico_City',
            'IT': 'Europe/Rome',
            'ES': 'Europe/Madrid'
        }
        return timezone_map.get(country, 'UTC')
    
    def _get_country_population(self, country: str) -> int:
        """Get estimated social media population for a country."""
        population_map = {
            'US': 250000000,
            'GB': 50000000,
            'CA': 30000000,
            'AU': 20000000,
            'DE': 60000000,
            'FR': 50000000,
            'JP': 80000000,
            'BR': 120000000,
            'IN': 400000000,
            'MX': 60000000,
            'IT': 35000000,
            'ES': 30000000
        }
        return population_map.get(country, 10000000)
    
    def _project_recurring_event(self, historical_event: Event, 
                                current_time: datetime, 
                                end_time: datetime) -> Optional[Event]:
        """Project a recurring event to its next occurrence."""
        
        if historical_event.recurrence_pattern == 'yearly':
            # Find next occurrence of the event
            event_month = historical_event.start_time.month
            event_day = historical_event.start_time.day
            
            # Try current year first
            try:
                next_occurrence = datetime(current_time.year, event_month, event_day, tzinfo=timezone.utc)
                if next_occurrence < current_time:
                    # Try next year
                    next_occurrence = datetime(current_time.year + 1, event_month, event_day, tzinfo=timezone.utc)
                
                if next_occurrence <= end_time:
                    # Create projected event
                    projected_event = Event(
                        event_id=f"{historical_event.event_id}_{next_occurrence.year}",
                        name=historical_event.name,
                        event_type=historical_event.event_type,
                        start_time=next_occurrence,
                        end_time=next_occurrence + (historical_event.end_time - historical_event.start_time),
                        description=historical_event.description,
                        geography=historical_event.geography,
                        affected_timezones=historical_event.affected_timezones,
                        target_demographics=historical_event.target_demographics,
                        estimated_audience_size=historical_event.estimated_audience_size,
                        relevant_platforms=historical_event.relevant_platforms,
                        optimal_content_types=historical_event.optimal_content_types,
                        suggested_hashtags=historical_event.suggested_hashtags,
                        content_themes=historical_event.content_themes,
                        pre_event_window=historical_event.pre_event_window,
                        during_event_window=historical_event.during_event_window,
                        post_event_window=historical_event.post_event_window,
                        peak_engagement_offset=historical_event.peak_engagement_offset,
                        expected_impact=historical_event.expected_impact,
                        engagement_multiplier=historical_event.engagement_multiplier,
                        reach_multiplier=historical_event.reach_multiplier,
                        competition_multiplier=historical_event.competition_multiplier,
                        confidence_score=historical_event.confidence_score,
                        data_sources=historical_event.data_sources,
                        last_updated=current_time,
                        is_recurring=True,
                        recurrence_pattern=historical_event.recurrence_pattern
                    )
                    return projected_event
            except ValueError:
                # Handle leap year issues (Feb 29)
                pass
        
        return None
    
    def optimize_event_timing(self, event: Event, 
                            content_data: Dict[str, Any],
                            platform: Platform) -> EventTimingRecommendation:
        """Optimize timing around a specific event."""
        
        current_time = datetime.now(timezone.utc)
        
        # Determine optimal posting window
        if current_time < event.start_time - event.pre_event_window:
            # We're in pre-event phase
            posting_strategy = "pre_event_buildup"
            recommended_time = event.start_time - event.pre_event_window
            content_focus = "anticipation and preparation"
        elif current_time < event.start_time:
            # We're in immediate pre-event phase
            posting_strategy = "immediate_pre_event"
            recommended_time = event.start_time - timedelta(hours=2)
            content_focus = "last-minute excitement and preparation"
        elif current_time < event.start_time + event.during_event_window:
            # We're during the event
            posting_strategy = "live_event_participation"
            recommended_time = current_time + timedelta(minutes=15)  # Post soon for real-time engagement
            content_focus = "live reactions and participation"
        elif current_time < event.end_time + event.post_event_window:
            # We're in post-event phase
            posting_strategy = "post_event_reflection"
            recommended_time = current_time + timedelta(hours=1)
            content_focus = "reactions, highlights, and reflections"
        else:
            # Event opportunity has passed
            posting_strategy = "missed_opportunity"
            recommended_time = current_time
            content_focus = "general content"
        
        # Calculate expected performance boosts
        time_decay_factor = max(0.1, 1.0 - (abs((current_time - event.start_time).total_seconds()) / (7 * 24 * 3600)))  # Decay over a week
        expected_engagement_boost = event.engagement_multiplier * time_decay_factor
        expected_reach_boost = event.reach_multiplier * time_decay_factor
        
        # Generate content suggestions
        content_suggestions = []
        for theme in event.content_themes[:3]:  # Top 3 themes
            content_suggestions.append(f"Create {theme}-focused content relating to {event.name}")
        
        content_suggestions.extend([
            f"Use hashtags: {', '.join(event.suggested_hashtags[:5])}",
            f"Focus on {content_focus}",
            f"Target {event.geography.value} audience"
        ])
        
        # Risk assessment
        competition_level = event.competition_multiplier
        saturation_risk = min(1.0, competition_level / 2.0)
        
        # Calculate relevance decay (how quickly the event becomes irrelevant)
        if event.event_type == EventType.BREAKING_NEWS:
            relevance_decay_rate = 0.8  # Very fast decay
        elif event.event_type == EventType.TRENDING_TOPIC:
            relevance_decay_rate = 0.6
        elif event.event_type in [EventType.HOLIDAY, EventType.SPORTS_EVENT]:
            relevance_decay_rate = 0.3
        else:
            relevance_decay_rate = 0.4
        
        # Success probability calculation
        success_probability = (
            event.confidence_score * 0.4 +
            time_decay_factor * 0.3 +
            (1.0 - saturation_risk) * 0.2 +
            (expected_engagement_boost - 1.0) * 0.1
        )
        success_probability = max(0.1, min(1.0, success_probability))
        
        # Generate checklists
        pre_posting_checklist = [
            "Verify event is still relevant and active",
            "Check current trending hashtags related to event",
            "Ensure content aligns with event themes",
            "Review platform-specific best practices",
            "Set up real-time monitoring"
        ]
        
        real_time_monitoring_points = [
            "Monitor engagement rates in first 30 minutes",
            "Track hashtag performance",
            "Watch for trending opportunities",
            "Monitor competitor activity",
            "Adjust strategy based on real-time performance"
        ]
        
        follow_up_actions = [
            "Analyze post-event performance metrics",
            "Document lessons learned",
            "Plan follow-up content if successful",
            "Update event impact predictions",
            "Prepare for similar future events"
        ]
        
        # Cross-platform timing sequence
        platform_sequence = []
        if platform == Platform.TWITTER:
            # Twitter first for real-time events
            platform_sequence.extend([
                (Platform.TWITTER, recommended_time, "Real-time event coverage"),
                (Platform.INSTAGRAM, recommended_time + timedelta(hours=1), "Visual event content"),
                (Platform.TIKTOK, recommended_time + timedelta(hours=2), "Creative event response")
            ])
        elif platform == Platform.TIKTOK:
            # TikTok first for viral potential
            platform_sequence.extend([
                (Platform.TIKTOK, recommended_time, "Viral event content"),
                (Platform.INSTAGRAM, recommended_time + timedelta(hours=2), "Cross-promotion"),
                (Platform.YOUTUBE, recommended_time + timedelta(days=1), "Extended event analysis")
            ])
        else:
            # Default sequence
            platform_sequence.extend([
                (platform, recommended_time, "Primary event content"),
                (Platform.INSTAGRAM, recommended_time + timedelta(hours=1), "Visual follow-up"),
                (Platform.TWITTER, recommended_time + timedelta(hours=2), "Discussion and engagement")
            ])
        
        cross_promotion_opportunities = [
            "Create event-specific Story highlights",
            "Use event hashtags across platforms",
            "Cross-reference posts in comments",
            "Create platform-specific variations of the same theme"
        ]
        
        return EventTimingRecommendation(
            event=event,
            recommended_posting_time=recommended_time,
            posting_strategy=posting_strategy,
            content_suggestions=content_suggestions,
            expected_engagement_boost=expected_engagement_boost,
            expected_reach_boost=expected_reach_boost,
            success_probability=success_probability,
            competition_level=competition_level,
            saturation_risk=saturation_risk,
            relevance_decay_rate=relevance_decay_rate,
            pre_posting_checklist=pre_posting_checklist,
            real_time_monitoring_points=real_time_monitoring_points,
            follow_up_actions=follow_up_actions,
            platform_posting_sequence=platform_sequence,
            cross_promotion_opportunities=cross_promotion_opportunities
        )
    
    def get_event_calendar(self, days_ahead: int = 30) -> Dict[str, List[Event]]:
        """Get event calendar organized by date."""
        
        upcoming_events = self.get_upcoming_events(days_ahead)
        calendar = defaultdict(list)
        
        for event in upcoming_events:
            date_key = event.start_time.strftime('%Y-%m-%d')
            calendar[date_key].append(event)
        
        return dict(calendar)
    
    def analyze_event_opportunities(self, content_data: Dict[str, Any],
                                  platforms: List[Platform],
                                  days_ahead: int = 14) -> List[EventTimingRecommendation]:
        """Analyze all upcoming event opportunities for given content and platforms."""
        
        upcoming_events = self.get_upcoming_events(days_ahead, platforms)
        recommendations = []
        
        content_type = content_data.get('content_type', 'general')
        content_themes = content_data.get('themes', [])
        
        for event in upcoming_events:
            # Check if event is relevant to content
            relevance_score = 0.0
            
            # Check content type alignment
            if content_type in event.optimal_content_types:
                relevance_score += 0.4
            
            # Check theme alignment
            theme_matches = len(set(content_themes) & set(event.content_themes))
            relevance_score += min(0.4, theme_matches * 0.1)
            
            # Check platform alignment
            platform_matches = len(set(platforms) & set(event.relevant_platforms))
            relevance_score += min(0.2, platform_matches * 0.05)
            
            # Only include events with reasonable relevance
            if relevance_score >= 0.3:
                for platform in platforms:
                    if platform in event.relevant_platforms:
                        recommendation = self.optimize_event_timing(event, content_data, platform)
                        recommendation.success_probability *= relevance_score  # Adjust for relevance
                        recommendations.append(recommendation)
        
        # Sort by success probability
        recommendations.sort(key=lambda r: r.success_probability, reverse=True)
        return recommendations[:20]  # Top 20 opportunities
    
    def get_real_time_opportunities(self, platforms: List[Platform] = None) -> List[EventTimingRecommendation]:
        """Get immediate posting opportunities based on real-time events."""
        
        if platforms is None:
            platforms = [Platform.TWITTER, Platform.TIKTOK, Platform.INSTAGRAM]
        
        # Detect trending events (simulated)
        trending_events = self.detect_trending_events([], platforms)
        
        recommendations = []
        current_time = datetime.now(timezone.utc)
        
        for event in trending_events:
            # Only include events that are happening now or very soon
            time_until_event = (event.start_time - current_time).total_seconds()
            if -3600 <= time_until_event <= 1800:  # Within 1 hour past to 30 minutes future
                for platform in platforms:
                    if platform in event.relevant_platforms:
                        recommendation = self.optimize_event_timing(
                            event, 
                            {'content_type': 'trending', 'themes': event.content_themes}, 
                            platform
                        )
                        recommendations.append(recommendation)
        
        # Sort by urgency and success probability
        recommendations.sort(key=lambda r: (r.event.start_time, -r.success_probability))
        return recommendations[:10]  # Top 10 immediate opportunities