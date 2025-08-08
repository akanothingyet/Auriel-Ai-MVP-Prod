#!/usr/bin/env python3
"""
Concurrent User Simulator for AI Edge Functions Load Testing
Checkpoint 15.1.2: Create concurrent user simulation and request generation

This module provides realistic user behavior simulation with advanced patterns
including think time, session management, and user journey modeling.

Created: 2025-01-26
Author: Claude 4 - Integration Testing & Production Optimization Specialist
"""

import asyncio
import aiohttp
import json
import time
import random
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
import numpy as np
from collections import deque, defaultdict
import logging

logger = logging.getLogger(__name__)

class UserBehaviorPattern(Enum):
    """Different user behavior patterns for realistic simulation."""
    POWER_USER = "power_user"        # High activity, long sessions
    CASUAL_USER = "casual_user"      # Moderate activity, medium sessions
    EXPLORER = "explorer"            # Tries different features, curious behavior
    BATCH_PROCESSOR = "batch_processor"  # Submits multiple items at once
    MOBILE_USER = "mobile_user"      # Quick interactions, short sessions
    CONTENT_CREATOR = "content_creator"  # Heavy usage of AI features
    ANALYST = "analyst"              # Focuses on analytics and insights

@dataclass
class UserSession:
    """Represents a user session with behavior tracking."""
    user_id: str
    session_id: str
    behavior_pattern: UserBehaviorPattern
    start_time: float
    last_activity: float
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    avg_think_time: float = 2.0
    session_duration_target: float = 300.0  # 5 minutes default
    current_workflow: Optional[str] = None
    workflow_step: int = 0
    user_context: Dict[str, Any] = field(default_factory=dict)
    
    def is_expired(self, current_time: float) -> bool:
        """Check if session has expired."""
        session_duration = current_time - self.start_time
        idle_time = current_time - self.last_activity
        
        # Session expires if too long or idle too long
        return (session_duration > self.session_duration_target or 
                idle_time > 120)  # 2 minutes idle timeout

@dataclass
class UserWorkflow:
    """Defines a sequence of AI operations that represents a user workflow."""
    name: str
    description: str
    steps: List[Dict[str, Any]]
    probability_weights: List[float] = None
    average_duration_seconds: float = 180.0
    success_rate_threshold: float = 0.8

class RequestPattern:
    """Generates realistic request patterns with timing and payload variation."""
    
    def __init__(self):
        self.platform_preferences = {
            "youtube": 0.4,
            "tiktok": 0.3, 
            "instagram": 0.2,
            "twitter": 0.1
        }
        
        self.content_categories = [
            "entertainment", "education", "music", "sports", "gaming",
            "news", "lifestyle", "technology", "cooking", "travel"
        ]
        
        self.viral_keywords = [
            "trending", "viral", "challenge", "reaction", "tutorial",
            "funny", "amazing", "shocking", "epic", "satisfying"
        ]
        
        # Time-based patterns
        self.peak_hours = [9, 12, 15, 18, 21]  # Peak usage hours
        self.timezone_weights = {
            "US_Eastern": 0.3,
            "US_Pacific": 0.25,
            "Europe": 0.2,
            "Asia": 0.15,
            "Other": 0.1
        }
    
    def generate_video_features(self, content_category: str = None) -> Dict[str, Any]:
        """Generate realistic video features based on content category."""
        if not content_category:
            content_category = random.choice(self.content_categories)
        
        # Base feature vectors with realistic distributions
        base_features = {
            "audio_features": self._generate_audio_features(content_category),
            "visual_features": self._generate_visual_features(content_category),
            "text_features": self._generate_text_features(content_category),
            "emotion_features": self._generate_emotion_features(content_category),
            "timing_features": self._generate_timing_features()
        }
        
        return base_features
    
    def _generate_audio_features(self, category: str) -> List[float]:
        """Generate audio features based on content category."""
        # Different categories have different audio characteristics
        if category in ["music", "entertainment"]:
            # Higher energy, more dynamic range
            return [random.gauss(0.6, 0.2) for _ in range(128)]
        elif category in ["education", "news"]:
            # More speech-focused, lower energy
            return [random.gauss(0.3, 0.15) for _ in range(128)]
        else:
            # Default mix
            return [random.gauss(0.4, 0.18) for _ in range(128)]
    
    def _generate_visual_features(self, category: str) -> List[float]:
        """Generate visual features based on content category."""
        if category in ["gaming", "technology"]:
            # High contrast, fast movement
            return [random.gauss(0.7, 0.2) for _ in range(256)]
        elif category in ["lifestyle", "cooking"]:
            # Warmer colors, steady shots
            return [random.gauss(0.5, 0.15) for _ in range(256)]
        else:
            return [random.gauss(0.45, 0.18) for _ in range(256)]
    
    def _generate_text_features(self, category: str) -> List[float]:
        """Generate text/caption features."""
        return [random.gauss(0.4, 0.2) for _ in range(128)]
    
    def _generate_emotion_features(self, category: str) -> List[float]:
        """Generate emotion features based on content category."""
        if category == "entertainment":
            # Higher joy/excitement
            features = [random.gauss(0.7, 0.15) for _ in range(64)]
        elif category == "news":
            # More neutral/serious
            features = [random.gauss(0.3, 0.1) for _ in range(64)]
        else:
            features = [random.gauss(0.5, 0.2) for _ in range(64)]
        
        return features
    
    def _generate_timing_features(self) -> List[float]:
        """Generate timing-based features."""
        current_hour = datetime.now().hour
        
        # Adjust features based on time of day
        if current_hour in self.peak_hours:
            # Peak time - higher energy content
            return [random.gauss(0.6, 0.15) for _ in range(32)]
        else:
            # Off-peak - more varied content
            return [random.gauss(0.4, 0.2) for _ in range(32)]
    
    def get_platform_by_behavior(self, behavior: UserBehaviorPattern) -> str:
        """Choose platform based on user behavior pattern."""
        platform_preferences = {
            UserBehaviorPattern.POWER_USER: {"youtube": 0.5, "tiktok": 0.2, "instagram": 0.2, "twitter": 0.1},
            UserBehaviorPattern.CASUAL_USER: {"youtube": 0.3, "tiktok": 0.4, "instagram": 0.2, "twitter": 0.1},
            UserBehaviorPattern.EXPLORER: {"youtube": 0.25, "tiktok": 0.25, "instagram": 0.25, "twitter": 0.25},
            UserBehaviorPattern.MOBILE_USER: {"tiktok": 0.5, "instagram": 0.3, "youtube": 0.15, "twitter": 0.05},
            UserBehaviorPattern.CONTENT_CREATOR: {"youtube": 0.4, "instagram": 0.3, "tiktok": 0.2, "twitter": 0.1},
            UserBehaviorPattern.ANALYST: {"youtube": 0.6, "instagram": 0.2, "tiktok": 0.1, "twitter": 0.1}
        }
        
        prefs = platform_preferences.get(behavior, self.platform_preferences)
        platforms = list(prefs.keys())
        weights = list(prefs.values())
        
        return np.random.choice(platforms, p=weights)

class WorkflowDefinitions:
    """Pre-defined user workflows for realistic AI testing."""
    
    @staticmethod
    def get_all_workflows() -> List[UserWorkflow]:
        """Get all predefined workflows."""
        return [
            WorkflowDefinitions.content_creation_workflow(),
            WorkflowDefinitions.viral_analysis_workflow(),
            WorkflowDefinitions.content_moderation_workflow(),
            WorkflowDefinitions.batch_processing_workflow(),
            WorkflowDefinitions.analytics_deep_dive_workflow(),
            WorkflowDefinitions.pattern_discovery_workflow(),
            WorkflowDefinitions.competitive_analysis_workflow()
        ]
    
    @staticmethod
    def content_creation_workflow() -> UserWorkflow:
        """Workflow for content creators."""
        return UserWorkflow(
            name="content_creation",
            description="Creator uploads video, gets AI insights, and optimizes",
            steps=[
                {
                    "endpoint": "/functions/v1/process-video",
                    "description": "Upload and process video",
                    "payload_type": "video_processing",
                    "expected_duration": 30
                },
                {
                    "endpoint": "/functions/v1/predict-viral-score",
                    "description": "Get viral prediction",
                    "payload_type": "viral_prediction",
                    "expected_duration": 10
                },
                {
                    "endpoint": "/functions/v1/recognize-patterns",
                    "description": "Analyze patterns",
                    "payload_type": "pattern_analysis",
                    "expected_duration": 15
                },
                {
                    "endpoint": "/functions/v1/ai-analytics",
                    "description": "Get detailed analytics",
                    "payload_type": "analytics",
                    "expected_duration": 12
                }
            ],
            probability_weights=[1.0, 0.9, 0.7, 0.6],
            average_duration_seconds=240
        )
    
    @staticmethod
    def viral_analysis_workflow() -> UserWorkflow:
        """Workflow focused on viral content analysis."""
        return UserWorkflow(
            name="viral_analysis",
            description="Analyze content for viral potential",
            steps=[
                {
                    "endpoint": "/functions/v1/predict-viral-score",
                    "description": "Get viral score",
                    "payload_type": "viral_prediction",
                    "expected_duration": 8
                },
                {
                    "endpoint": "/functions/v1/recognize-patterns",
                    "description": "Find viral patterns",
                    "payload_type": "pattern_analysis",
                    "expected_duration": 12
                },
                {
                    "endpoint": "/functions/v1/ai-analytics",
                    "description": "Trend analysis",
                    "payload_type": "analytics",
                    "expected_duration": 10
                }
            ],
            probability_weights=[1.0, 0.8, 0.7],
            average_duration_seconds=150
        )
    
    @staticmethod
    def content_moderation_workflow() -> UserWorkflow:
        """Workflow for content moderation."""
        return UserWorkflow(
            name="content_moderation",
            description="Moderate content for safety and compliance",
            steps=[
                {
                    "endpoint": "/functions/v1/moderate-content",
                    "description": "Check content safety",
                    "payload_type": "moderation",
                    "expected_duration": 8
                },
                {
                    "endpoint": "/functions/v1/ai-analytics",
                    "description": "Get moderation insights",
                    "payload_type": "analytics",
                    "expected_duration": 6
                }
            ],
            probability_weights=[1.0, 0.6],
            average_duration_seconds=60
        )
    
    @staticmethod
    def batch_processing_workflow() -> UserWorkflow:
        """Workflow for batch processing multiple videos."""
        return UserWorkflow(
            name="batch_processing",
            description="Process multiple videos in batch",
            steps=[
                {
                    "endpoint": "/functions/v1/batch-process",
                    "description": "Submit batch job",
                    "payload_type": "batch_processing",
                    "expected_duration": 45
                },
                {
                    "endpoint": "/functions/v1/ai-analytics",
                    "description": "Analyze batch results",
                    "payload_type": "analytics",
                    "expected_duration": 15
                }
            ],
            probability_weights=[1.0, 0.8],
            average_duration_seconds=180
        )
    
    @staticmethod
    def analytics_deep_dive_workflow() -> UserWorkflow:
        """Deep analytics workflow."""
        return UserWorkflow(
            name="analytics_deep_dive",
            description="Comprehensive analytics analysis",
            steps=[
                {
                    "endpoint": "/functions/v1/ai-analytics",
                    "description": "Performance analytics",
                    "payload_type": "analytics",
                    "expected_duration": 12
                },
                {
                    "endpoint": "/functions/v1/predict-viral-score",
                    "description": "Viral potential",
                    "payload_type": "viral_prediction",
                    "expected_duration": 8
                },
                {
                    "endpoint": "/functions/v1/recognize-patterns",
                    "description": "Pattern insights",
                    "payload_type": "pattern_analysis",
                    "expected_duration": 10
                }
            ],
            probability_weights=[1.0, 0.7, 0.8],
            average_duration_seconds=180
        )
    
    @staticmethod
    def pattern_discovery_workflow() -> UserWorkflow:
        """Pattern discovery and analysis workflow."""
        return UserWorkflow(
            name="pattern_discovery",
            description="Discover and analyze content patterns",
            steps=[
                {
                    "endpoint": "/functions/v1/recognize-patterns",
                    "description": "Pattern recognition",
                    "payload_type": "pattern_analysis",
                    "expected_duration": 15
                },
                {
                    "endpoint": "/functions/v1/ml-inference",
                    "description": "ML pattern analysis",
                    "payload_type": "ml_inference",
                    "expected_duration": 12
                },
                {
                    "endpoint": "/functions/v1/ai-analytics",
                    "description": "Pattern insights",
                    "payload_type": "analytics",
                    "expected_duration": 8
                }
            ],
            probability_weights=[1.0, 0.6, 0.7],
            average_duration_seconds=200
        )
    
    @staticmethod
    def competitive_analysis_workflow() -> UserWorkflow:
        """Competitive analysis workflow."""
        return UserWorkflow(
            name="competitive_analysis",
            description="Analyze competitive content landscape",
            steps=[
                {
                    "endpoint": "/functions/v1/ai-analytics",
                    "description": "Market analysis",
                    "payload_type": "analytics",
                    "expected_duration": 20
                },
                {
                    "endpoint": "/functions/v1/predict-viral-score",
                    "description": "Competitive scoring",
                    "payload_type": "viral_prediction",
                    "expected_duration": 10
                },
                {
                    "endpoint": "/functions/v1/recognize-patterns",
                    "description": "Competitive patterns",
                    "payload_type": "pattern_analysis",
                    "expected_duration": 15
                }
            ],
            probability_weights=[1.0, 0.8, 0.6],
            average_duration_seconds=270
        )

class ConcurrentUserSimulator:
    """
    Advanced concurrent user simulator with realistic behavior patterns.
    
    Features:
    - Multiple user behavior patterns (power user, casual, explorer, etc.)
    - Realistic user workflows and journeys
    - Session management with timeouts and continuity
    - Dynamic think time based on user type and system response
    - Geographic and timezone simulation
    - Platform preference modeling
    """
    
    def __init__(self, base_url: str = "http://localhost:54321"):
        self.base_url = base_url.rstrip('/')
        self.active_sessions: Dict[str, UserSession] = {}
        self.completed_sessions: List[UserSession] = []
        self.request_pattern = RequestPattern()
        self.workflows = WorkflowDefinitions.get_all_workflows()
        self.workflow_by_name = {w.name: w for w in self.workflows}
        
        # Behavior pattern distribution (realistic distribution)
        self.behavior_distribution = {
            UserBehaviorPattern.CASUAL_USER: 0.4,
            UserBehaviorPattern.POWER_USER: 0.2,
            UserBehaviorPattern.CONTENT_CREATOR: 0.15,
            UserBehaviorPattern.EXPLORER: 0.1,
            UserBehaviorPattern.MOBILE_USER: 0.08,
            UserBehaviorPattern.ANALYST: 0.05,
            UserBehaviorPattern.BATCH_PROCESSOR: 0.02
        }
        
        # Headers for different user types
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
            "Mozilla/5.0 (iPhone; CPU iPhone OS 14_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/14.0 Mobile/15E148 Safari/604.1",
            "Mozilla/5.0 (Android 11; Mobile; rv:89.0) Gecko/89.0 Firefox/89.0"
        ]
    
    def _choose_behavior_pattern(self) -> UserBehaviorPattern:
        """Choose user behavior pattern based on realistic distribution."""
        patterns = list(self.behavior_distribution.keys())
        weights = list(self.behavior_distribution.values())
        return np.random.choice(patterns, p=weights)
    
    def _create_user_session(self, user_id: str = None) -> UserSession:
        """Create a new user session with realistic parameters."""
        if not user_id:
            user_id = f"user_{uuid.uuid4().hex[:8]}"
        
        session_id = f"session_{uuid.uuid4().hex[:8]}"
        behavior = self._choose_behavior_pattern()
        
        # Session duration based on behavior pattern
        duration_targets = {
            UserBehaviorPattern.POWER_USER: random.gauss(600, 120),     # 10 min avg
            UserBehaviorPattern.CASUAL_USER: random.gauss(180, 60),     # 3 min avg
            UserBehaviorPattern.EXPLORER: random.gauss(300, 90),        # 5 min avg  
            UserBehaviorPattern.BATCH_PROCESSOR: random.gauss(450, 100), # 7.5 min avg
            UserBehaviorPattern.MOBILE_USER: random.gauss(120, 30),     # 2 min avg
            UserBehaviorPattern.CONTENT_CREATOR: random.gauss(480, 120), # 8 min avg
            UserBehaviorPattern.ANALYST: random.gauss(420, 90)          # 7 min avg
        }
        
        # Think time based on behavior pattern
        think_times = {
            UserBehaviorPattern.POWER_USER: random.gauss(1.5, 0.5),
            UserBehaviorPattern.CASUAL_USER: random.gauss(3.0, 1.0),
            UserBehaviorPattern.EXPLORER: random.gauss(4.0, 1.5),
            UserBehaviorPattern.BATCH_PROCESSOR: random.gauss(8.0, 2.0),
            UserBehaviorPattern.MOBILE_USER: random.gauss(2.0, 0.8),
            UserBehaviorPattern.CONTENT_CREATOR: random.gauss(2.5, 1.0),
            UserBehaviorPattern.ANALYST: random.gauss(5.0, 2.0)
        }
        
        current_time = time.time()
        session = UserSession(
            user_id=user_id,
            session_id=session_id,
            behavior_pattern=behavior,
            start_time=current_time,
            last_activity=current_time,
            avg_think_time=max(0.5, think_times.get(behavior, 2.0)),
            session_duration_target=max(60, duration_targets.get(behavior, 300)),
            user_context={
                "timezone": np.random.choice(list(self.request_pattern.timezone_weights.keys()), 
                                           p=list(self.request_pattern.timezone_weights.values())),
                "preferred_platform": self.request_pattern.get_platform_by_behavior(behavior),
                "content_interests": random.sample(self.request_pattern.content_categories, k=3),
                "device_type": "mobile" if behavior == UserBehaviorPattern.MOBILE_USER else "desktop"
            }
        )
        
        return session
    
    def _choose_workflow_for_behavior(self, behavior: UserBehaviorPattern) -> Optional[UserWorkflow]:
        """Choose appropriate workflow based on user behavior pattern."""
        workflow_preferences = {
            UserBehaviorPattern.POWER_USER: ["content_creation", "analytics_deep_dive", "competitive_analysis"],
            UserBehaviorPattern.CASUAL_USER: ["viral_analysis", "content_creation"],
            UserBehaviorPattern.EXPLORER: ["pattern_discovery", "viral_analysis", "analytics_deep_dive"],
            UserBehaviorPattern.BATCH_PROCESSOR: ["batch_processing", "content_moderation"],
            UserBehaviorPattern.MOBILE_USER: ["viral_analysis", "content_creation"],
            UserBehaviorPattern.CONTENT_CREATOR: ["content_creation", "viral_analysis", "pattern_discovery"],
            UserBehaviorPattern.ANALYST: ["analytics_deep_dive", "competitive_analysis", "pattern_discovery"]
        }
        
        preferred_workflows = workflow_preferences.get(behavior, ["viral_analysis"])
        available_workflows = [w for w in preferred_workflows if w in self.workflow_by_name]
        
        if not available_workflows:
            return None
        
        workflow_name = random.choice(available_workflows)
        return self.workflow_by_name[workflow_name]
    
    def _generate_payload_for_step(self, step: Dict[str, Any], session: UserSession) -> Dict[str, Any]:
        """Generate payload for a specific workflow step."""
        payload_type = step.get("payload_type", "default")
        
        # Base video ID for session continuity
        video_id = session.user_context.get("current_video_id")
        if not video_id:
            video_id = f"{session.user_id}_video_{int(time.time())}"
            session.user_context["current_video_id"] = video_id
        
        platform = session.user_context.get("preferred_platform", "youtube")
        content_category = random.choice(session.user_context.get("content_interests", ["entertainment"]))
        
        # Generate content features
        content_features = self.request_pattern.generate_video_features(content_category)
        
        if payload_type == "viral_prediction":
            return {
                "video_id": video_id,
                "platform": platform,
                "content_features": content_features,
                "temporal_context": {
                    "target_audience": "general",
                    "content_category": content_category,
                    "cultural_context": "western",
                    "timing_context": "peak" if datetime.now().hour in self.request_pattern.peak_hours else "off_peak"
                },
                "trend_analysis": {
                    "include_seasonal_factors": True,
                    "trend_alignment_depth": "detailed"
                },
                "analysis_depth": "comprehensive" if session.behavior_pattern == UserBehaviorPattern.ANALYST else "detailed",
                "enable_tracking": session.behavior_pattern in [UserBehaviorPattern.POWER_USER, UserBehaviorPattern.ANALYST]
            }
        
        elif payload_type == "pattern_analysis":
            return {
                "video_id": video_id,
                "platform": platform,
                "content_features": content_features,
                "analysis_options": {
                    "include_audio_patterns": True,
                    "batch_processing": session.behavior_pattern == UserBehaviorPattern.BATCH_PROCESSOR,
                    "confidence_threshold": 0.7,
                    "pattern_categories": ["viral", "trending", "engaging"]
                },
                "timeline_mapping": True,
                "similarity_matching": True
            }
        
        elif payload_type == "moderation":
            return {
                "video_id": video_id,
                "platform": platform,
                "content_features": content_features,
                "moderation_options": {
                    "check_nsfw": True,
                    "check_violence": True,
                    "check_hate_speech": True,
                    "brand_safety": True,
                    "age_appropriateness": True
                },
                "confidence_threshold": 0.85,
                "platform_rules": True
            }
        
        elif payload_type == "video_processing":
            return {
                "video_id": video_id,
                "platform": platform,
                "processing_options": {
                    "extract_clips": True,
                    "analyze_emotions": True,
                    "process_audio": True,
                    "generate_insights": True
                },
                "content_features": content_features,
                "priority": "high" if session.behavior_pattern == UserBehaviorPattern.POWER_USER else "normal"
            }
        
        elif payload_type == "batch_processing":
            # Generate multiple video IDs for batch processing
            batch_video_ids = [f"{session.user_id}_batch_video_{i}_{int(time.time())}" for i in range(5)]
            return {
                "batch_id": f"batch_{session.session_id}_{int(time.time())}",
                "video_ids": batch_video_ids,
                "processing_type": "comprehensive_analysis",
                "priority": "normal",
                "batch_options": {
                    "parallel_processing": True,
                    "progress_tracking": True,
                    "result_aggregation": True
                }
            }
        
        elif payload_type == "analytics":
            return {
                "video_id": video_id,
                "analytics_type": "comprehensive" if session.behavior_pattern == UserBehaviorPattern.ANALYST else "standard",
                "metrics_requested": [
                    "engagement_prediction",
                    "audience_analysis",
                    "competitive_analysis" if session.behavior_pattern == UserBehaviorPattern.ANALYST else "trend_analysis",
                    "performance_forecasting"
                ],
                "time_range": "30d" if session.behavior_pattern == UserBehaviorPattern.ANALYST else "7d"
            }
        
        elif payload_type == "ml_inference":
            return {
                "model_name": "pattern_recognition_engine",
                "model_version": "latest",
                "input_data": content_features,
                "inference_options": {
                    "batch_mode": session.behavior_pattern == UserBehaviorPattern.BATCH_PROCESSOR,
                    "confidence_threshold": 0.75,
                    "return_explanations": session.behavior_pattern in [UserBehaviorPattern.ANALYST, UserBehaviorPattern.EXPLORER]
                }
            }
        
        else:
            # Default payload
            return {
                "video_id": video_id,
                "platform": platform,
                "content_features": content_features,
                "options": {"test_mode": True}
            }
    
    def _get_request_headers(self, session: UserSession) -> Dict[str, str]:
        """Generate realistic request headers for user session."""
        user_agent = random.choice(self.user_agents)
        
        # Mobile-specific user agent for mobile users
        if session.user_context.get("device_type") == "mobile":
            mobile_agents = [ua for ua in self.user_agents if "Mobile" in ua or "iPhone" in ua or "Android" in ua]
            if mobile_agents:
                user_agent = random.choice(mobile_agents)
        
        return {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {session.session_id}",
            "User-Agent": user_agent,
            "X-Session-ID": session.session_id,
            "X-User-ID": session.user_id,
            "X-Device-Type": session.user_context.get("device_type", "desktop"),
            "X-Timezone": session.user_context.get("timezone", "US_Eastern"),
            "X-Platform-Preference": session.user_context.get("preferred_platform", "youtube")
        }
    
    def _calculate_dynamic_think_time(self, session: UserSession, response_time_ms: int, success: bool) -> float:
        """Calculate dynamic think time based on system response and user behavior."""
        base_think_time = session.avg_think_time
        
        # Adjust based on response time
        if response_time_ms > 5000:  # Slow response
            think_time_multiplier = 1.5  # User waits longer after slow response
        elif response_time_ms > 2000:
            think_time_multiplier = 1.2
        else:
            think_time_multiplier = 1.0
        
        # Adjust based on success/failure
        if not success:
            think_time_multiplier *= 1.8  # User pauses after errors
        
        # Behavior-specific adjustments
        behavior_multipliers = {
            UserBehaviorPattern.POWER_USER: 0.8,    # Faster interactions
            UserBehaviorPattern.MOBILE_USER: 0.9,   # Quick mobile interactions
            UserBehaviorPattern.EXPLORER: 1.3,      # Takes time to explore
            UserBehaviorPattern.ANALYST: 1.5,       # Analyzes results carefully
            UserBehaviorPattern.BATCH_PROCESSOR: 2.0 # Waits for batch completion
        }
        
        behavior_multiplier = behavior_multipliers.get(session.behavior_pattern, 1.0)
        
        # Add some randomness
        randomness = random.gauss(1.0, 0.2)
        
        final_think_time = base_think_time * think_time_multiplier * behavior_multiplier * randomness
        
        # Ensure reasonable bounds
        return max(0.5, min(final_think_time, 30.0))
    
    async def simulate_user_session(self, session: UserSession, 
                                  http_session: aiohttp.ClientSession) -> List[Dict[str, Any]]:
        """Simulate a complete user session with realistic behavior."""
        session_results = []
        current_time = time.time()
        
        logger.info(f"Starting session {session.session_id} for user {session.user_id} "
                   f"({session.behavior_pattern.value}) - target duration: {session.session_duration_target:.0f}s")
        
        # Choose initial workflow
        workflow = self._choose_workflow_for_behavior(session.behavior_pattern)
        if workflow:
            session.current_workflow = workflow.name
        
        while not session.is_expired(current_time) and session.total_requests < 50:  # Max 50 requests per session
            try:
                if workflow and session.workflow_step < len(workflow.steps):
                    # Continue current workflow
                    step = workflow.steps[session.workflow_step]
                    
                    # Check if user will execute this step based on probability
                    if session.workflow_step < len(workflow.probability_weights):
                        step_probability = workflow.probability_weights[session.workflow_step]
                        if random.random() > step_probability:
                            # Skip this step
                            session.workflow_step += 1
                            continue
                    
                    endpoint = step["endpoint"]
                    payload = self._generate_payload_for_step(step, session)
                    expected_duration = step.get("expected_duration", 10)
                    
                else:
                    # Workflow completed or no workflow - choose random action
                    ai_endpoints = [
                        "/functions/v1/predict-viral-score",
                        "/functions/v1/recognize-patterns", 
                        "/functions/v1/moderate-content",
                        "/functions/v1/ai-analytics"
                    ]
                    endpoint = random.choice(ai_endpoints)
                    payload = self._generate_payload_for_step({"payload_type": "viral_prediction"}, session)
                    expected_duration = 10
                
                # Make request
                headers = self._get_request_headers(session)
                url = f"{self.base_url}{endpoint}"
                
                start_time = time.time()
                
                try:
                    async with http_session.post(
                        url=url,
                        json=payload,
                        headers=headers,
                        timeout=aiohttp.ClientTimeout(total=30)
                    ) as response:
                        response_text = await response.text()
                        end_time = time.time()
                        response_time_ms = int((end_time - start_time) * 1000)
                        
                        success = 200 <= response.status < 300
                        
                        # Update session stats
                        session.total_requests += 1
                        session.last_activity = end_time
                        
                        if success:
                            session.successful_requests += 1
                        else:
                            session.failed_requests += 1
                        
                        # Record result
                        result = {
                            "session_id": session.session_id,
                            "user_id": session.user_id,
                            "behavior_pattern": session.behavior_pattern.value,
                            "workflow": session.current_workflow,
                            "workflow_step": session.workflow_step,
                            "endpoint": endpoint,
                            "start_time": start_time,
                            "end_time": end_time,
                            "response_time_ms": response_time_ms,
                            "status_code": response.status,
                            "success": success,
                            "payload_size": len(json.dumps(payload)),
                            "response_size": len(response_text),
                            "expected_duration": expected_duration,
                            "user_context": session.user_context.copy()
                        }
                        
                        session_results.append(result)
                        
                        # Move to next workflow step
                        if workflow and session.workflow_step < len(workflow.steps):
                            session.workflow_step += 1
                        
                        # Calculate think time
                        think_time = self._calculate_dynamic_think_time(session, response_time_ms, success)
                        
                        logger.debug(f"User {session.user_id} - {endpoint} - {response_time_ms}ms - "
                                   f"Think time: {think_time:.1f}s")
                        
                        # Wait for think time
                        await asyncio.sleep(think_time)
                        
                except asyncio.TimeoutError:
                    end_time = time.time()
                    response_time_ms = int((end_time - start_time) * 1000)
                    
                    session.total_requests += 1
                    session.failed_requests += 1
                    session.last_activity = end_time
                    
                    result = {
                        "session_id": session.session_id,
                        "user_id": session.user_id,
                        "behavior_pattern": session.behavior_pattern.value,
                        "workflow": session.current_workflow,
                        "workflow_step": session.workflow_step,
                        "endpoint": endpoint,
                        "start_time": start_time,
                        "end_time": end_time,
                        "response_time_ms": response_time_ms,
                        "status_code": 408,
                        "success": False,
                        "error": "Request timeout",
                        "payload_size": len(json.dumps(payload)),
                        "response_size": 0,
                        "expected_duration": expected_duration,
                        "user_context": session.user_context.copy()
                    }
                    
                    session_results.append(result)
                    
                    # Longer think time after timeout
                    await asyncio.sleep(self._calculate_dynamic_think_time(session, response_time_ms, False))
                
                current_time = time.time()
                
            except Exception as e:
                logger.error(f"Session {session.session_id} error: {e}")
                session.failed_requests += 1
                break
        
        # Session completed
        session_duration = current_time - session.start_time
        logger.info(f"Session {session.session_id} completed - Duration: {session_duration:.0f}s, "
                   f"Requests: {session.total_requests}, Success: {session.successful_requests}, "
                   f"Failed: {session.failed_requests}")
        
        return session_results
    
    async def run_concurrent_simulation(self, num_users: int, duration_seconds: int) -> List[Dict[str, Any]]:
        """Run concurrent user simulation with specified number of users and duration."""
        logger.info(f"Starting concurrent simulation: {num_users} users for {duration_seconds} seconds")
        
        all_results = []
        
        # Create HTTP session with connection pooling
        connector = aiohttp.TCPConnector(
            limit=num_users * 2,
            limit_per_host=num_users * 2
        )
        
        async with aiohttp.ClientSession(connector=connector) as http_session:
            # Create initial user sessions
            user_sessions = [self._create_user_session(f"user_{i:04d}") for i in range(num_users)]
            
            # Track active sessions
            active_sessions = {session.session_id: session for session in user_sessions}
            
            # Start all user simulations
            simulation_tasks = []
            for session in user_sessions:
                task = asyncio.create_task(self.simulate_user_session(session, http_session))
                simulation_tasks.append(task)
            
            # Wait for all simulations to complete or timeout
            try:
                results_lists = await asyncio.wait_for(
                    asyncio.gather(*simulation_tasks, return_exceptions=True),
                    timeout=duration_seconds + 60  # Allow some buffer
                )
                
                # Collect all results
                for results in results_lists:
                    if isinstance(results, Exception):
                        logger.error(f"User simulation failed: {results}")
                    else:
                        all_results.extend(results)
                
            except asyncio.TimeoutError:
                logger.warning("Simulation timed out, collecting partial results")
                
                # Cancel remaining tasks and collect partial results
                for task in simulation_tasks:
                    if not task.done():
                        task.cancel()
                
                # Try to get results from completed tasks
                for task in simulation_tasks:
                    try:
                        if task.done() and not task.cancelled():
                            results = task.result()
                            if not isinstance(results, Exception):
                                all_results.extend(results)
                    except Exception as e:
                        logger.error(f"Error collecting partial results: {e}")
        
        logger.info(f"Concurrent simulation completed: {len(all_results)} total requests")
        return all_results

def main():
    """Main function for testing the simulator."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Concurrent User Simulator for AI Edge Functions")
    parser.add_argument("--base-url", default="http://localhost:54321", help="Base URL for Supabase Edge Functions")
    parser.add_argument("--users", type=int, default=10, help="Number of concurrent users")
    parser.add_argument("--duration", type=int, default=300, help="Test duration in seconds")
    parser.add_argument("--output", help="Output file for results")
    
    args = parser.parse_args()
    
    async def run_simulation():
        simulator = ConcurrentUserSimulator(base_url=args.base_url)
        results = await simulator.run_concurrent_simulation(args.users, args.duration)
        
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(results, f, indent=2)
            print(f"Results saved to {args.output}")
        else:
            print(f"Simulation completed: {len(results)} requests")
            if results:
                success_rate = sum(1 for r in results if r.get("success", False)) / len(results)
                avg_response_time = sum(r.get("response_time_ms", 0) for r in results) / len(results)
                print(f"Success rate: {success_rate:.2%}")
                print(f"Average response time: {avg_response_time:.0f}ms")
    
    asyncio.run(run_simulation())

if __name__ == "__main__":
    main()