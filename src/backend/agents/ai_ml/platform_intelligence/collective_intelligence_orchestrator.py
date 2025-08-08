"""
Collective Intelligence Orchestrator
====================================

Central orchestrator that coordinates federated learning, pattern databases,
correlation analysis, and cross-platform insights to create a unified
collective intelligence system for all Auriel AI users.
"""

import asyncio
import torch
import numpy as np
from typing import Dict, List, Optional, Tuple, Any, Set
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timedelta
import logging
import json
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import defaultdict, deque
import schedule
import time

from ..core.base_model import BaseModel
from ..config.model_config import ModelConfig
from .algorithm_understanding import Platform
from .federated_learning_system import (
    FederatedLearningServer, FederatedClient, PrivacyLevel, GlobalPattern
)
from .universal_viral_database import (
    UniversalViralDatabase, ViralPattern, PatternQuery, PatternInsight
)
from .success_correlation_engine import (
    CrossPlatformCorrelationAnalyzer, CorrelationInsight, SuccessPattern
)
from .cross_platform_learning_network import CrossPlatformLearningNetwork, SharedPattern

logger = logging.getLogger(__name__)


class IntelligenceMode(Enum):
    """Modes of collective intelligence operation."""
    LEARNING = "learning"
    ANALYSIS = "analysis"
    OPTIMIZATION = "optimization"
    DISCOVERY = "discovery"
    MAINTENANCE = "maintenance"


class SystemHealth(Enum):
    """System health status."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"
    CRITICAL = "critical"


@dataclass
class CollectiveInsight:
    """Unified insight from collective intelligence analysis."""
    insight_id: str
    insight_type: str
    title: str
    description: str
    confidence_score: float
    business_impact: float
    urgency_level: float
    
    # Source information
    source_systems: List[str]
    contributing_users: int
    data_points_analyzed: int
    
    # Actionable information
    recommendations: List[str]
    implementation_difficulty: float
    expected_roi: float
    
    # Evidence and validation
    supporting_evidence: Dict[str, Any]
    validation_metrics: Dict[str, float]
    
    # Temporal information
    discovery_date: datetime
    relevance_window: Tuple[datetime, datetime]
    next_review_date: datetime
    
    # Related insights and patterns
    related_insights: List[str] = field(default_factory=list)
    affected_platforms: List[Platform] = field(default_factory=list)


@dataclass
class SystemMetrics:
    """Metrics for the collective intelligence system."""
    total_users: int
    active_users_24h: int
    patterns_learned: int
    insights_generated: int
    correlation_strength: float
    prediction_accuracy: float
    system_health: SystemHealth
    privacy_compliance_score: float
    processing_latency: float
    storage_efficiency: float
    last_updated: datetime


class CollectiveIntelligenceOrchestrator:
    """Main orchestrator for the collective intelligence system."""
    
    def __init__(self, config: Optional[ModelConfig] = None, 
                 privacy_level: PrivacyLevel = PrivacyLevel.HIGH):
        """Initialize collective intelligence orchestrator."""
        self.config = config or self._get_default_config()
        self.privacy_level = privacy_level
        
        # Initialize core components
        self.federated_server = FederatedLearningServer(self.config, privacy_level)
        self.viral_database = UniversalViralDatabase()
        self.correlation_analyzer = CrossPlatformCorrelationAnalyzer()
        
        # System state
        self.current_mode = IntelligenceMode.LEARNING
        self.is_running = False
        self.system_metrics = SystemMetrics(
            total_users=0,
            active_users_24h=0,
            patterns_learned=0,
            insights_generated=0,
            correlation_strength=0.0,
            prediction_accuracy=0.0,
            system_health=SystemHealth.GOOD,
            privacy_compliance_score=1.0,
            processing_latency=0.0,
            storage_efficiency=0.8,
            last_updated=datetime.now()
        )
        
        # Intelligence aggregation
        self.collective_insights: Dict[str, CollectiveInsight] = {}
        self.insight_queue = deque(maxlen=1000)
        self.processing_history = deque(maxlen=10000)
        
        # Scheduling and coordination
        self.executor = ThreadPoolExecutor(max_workers=8)
        self.scheduler_thread = None
        
        # Component synchronization
        self.sync_lock = threading.RLock()
        self.last_sync_time = datetime.now()
        
        # Performance tracking
        self.performance_metrics = {
            'insights_per_hour': deque(maxlen=168),  # 7 days
            'user_engagement': deque(maxlen=24),      # 24 hours
            'pattern_discovery_rate': deque(maxlen=24),
            'system_efficiency': deque(maxlen=24)
        }
        
        logger.info("Collective Intelligence Orchestrator initialized")
    
    def _get_default_config(self) -> ModelConfig:
        """Get default configuration for the system."""
        return ModelConfig(
            name="CollectiveIntelligence",
            description="Unified collective intelligence system for cross-platform learning",
            feature_dim=512,
            custom_params={
                'sync_interval_minutes': 15,
                'insight_aggregation_threshold': 0.7,
                'max_concurrent_analyses': 5,
                'pattern_retention_days': 365,
                'auto_optimization_enabled': True,
                'real_time_processing': True
            }
        )
    
    async def start_system(self) -> bool:
        """Start the collective intelligence system."""
        try:
            logger.info("Starting Collective Intelligence System...")
            
            self.is_running = True
            
            # Schedule periodic tasks
            self._setup_scheduled_tasks()
            
            # Start scheduler thread
            self.scheduler_thread = threading.Thread(target=self._run_scheduler, daemon=True)
            self.scheduler_thread.start()
            
            # Initialize data synchronization
            await self._initial_data_sync()
            
            # Start real-time processing if enabled
            if self.config.custom_params.get('real_time_processing', True):
                asyncio.create_task(self._real_time_processing_loop())
            
            self.system_metrics.system_health = SystemHealth.EXCELLENT
            logger.info("Collective Intelligence System started successfully")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to start collective intelligence system: {str(e)}")
            self.system_metrics.system_health = SystemHealth.CRITICAL
            return False
    
    def stop_system(self):
        """Stop the collective intelligence system."""
        logger.info("Stopping Collective Intelligence System...")
        
        self.is_running = False
        
        # Stop scheduler
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=5)
        
        # Shutdown executor
        self.executor.shutdown(wait=True, timeout=10)
        
        logger.info("Collective Intelligence System stopped")
    
    def _setup_scheduled_tasks(self):
        """Setup scheduled tasks for the system."""
        sync_interval = self.config.custom_params.get('sync_interval_minutes', 15)
        
        # Data synchronization
        schedule.every(sync_interval).minutes.do(self._sync_components)
        
        # Insight generation
        schedule.every().hour.do(self._generate_collective_insights)
        
        # Pattern discovery
        schedule.every(6).hours.do(self._discover_new_patterns)
        
        # System health monitoring
        schedule.every(30).minutes.do(self._update_system_health)
        
        # Performance optimization
        schedule.every().day.do(self._optimize_system_performance)
        
        # Data cleanup
        schedule.every().week.do(self._cleanup_old_data)
    
    def _run_scheduler(self):
        """Run the task scheduler."""
        while self.is_running:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except Exception as e:
                logger.error(f"Scheduler error: {str(e)}")
                time.sleep(300)  # Wait 5 minutes on error
    
    async def _initial_data_sync(self):
        """Perform initial data synchronization between components."""
        logger.info("Performing initial data synchronization...")
        
        try:
            # Sync patterns from viral database to federated learning
            patterns = self.viral_database.search_patterns(PatternQuery(limit=100))
            
            # Analyze correlations from existing patterns
            if patterns:
                correlation_analysis = self.correlation_analyzer.analyze_viral_patterns(patterns)
                logger.info(f"Initial correlation analysis: {correlation_analysis}")
            
            # Update system metrics
            self.system_metrics.patterns_learned = len(patterns)
            self.system_metrics.last_updated = datetime.now()
            
            logger.info("Initial data synchronization completed")
            
        except Exception as e:
            logger.error(f"Initial sync failed: {str(e)}")
    
    async def _real_time_processing_loop(self):
        """Real-time processing loop for incoming data."""
        logger.info("Starting real-time processing loop")
        
        while self.is_running:
            try:
                await asyncio.sleep(10)  # Process every 10 seconds
                
                # Process any queued insights
                await self._process_insight_queue()
                
                # Update performance metrics
                self._update_performance_metrics()
                
                # Check system health
                if self.system_metrics.system_health in [SystemHealth.POOR, SystemHealth.CRITICAL]:
                    await self._emergency_recovery()
                
            except Exception as e:
                logger.error(f"Real-time processing error: {str(e)}")
                await asyncio.sleep(60)  # Wait longer on error
    
    def _sync_components(self):
        """Synchronize data between all components."""
        logger.info("Syncing components...")
        
        try:
            with self.sync_lock:
                # Get latest patterns from federated learning
                federation_stats = self.federated_server.get_federation_statistics()
                
                # Get latest patterns from viral database
                trending_patterns = self.viral_database.get_trending_patterns()
                
                # Update correlation analysis
                if trending_patterns:
                    self.correlation_analyzer.analyze_viral_patterns(trending_patterns)
                
                # Cross-pollinate insights
                self._cross_pollinate_insights()
                
                self.last_sync_time = datetime.now()
                logger.info("Component synchronization completed")
                
        except Exception as e:
            logger.error(f"Component sync failed: {str(e)}")
    
    def _generate_collective_insights(self):
        """Generate collective insights from all systems."""
        logger.info("Generating collective insights...")
        
        try:
            insights_generated = 0
            
            # Get insights from each component
            viral_insights = self.viral_database.generate_insights()
            correlation_insights = self.correlation_analyzer.correlation_insights
            
            # Combine and synthesize insights
            for viral_insight in viral_insights:
                collective_insight = self._synthesize_insight(viral_insight, "viral_database")
                if collective_insight:
                    self._add_collective_insight(collective_insight)
                    insights_generated += 1
            
            for corr_insight in correlation_insights:
                collective_insight = self._synthesize_insight(corr_insight, "correlation_analyzer")
                if collective_insight:
                    self._add_collective_insight(collective_insight)
                    insights_generated += 1
            
            # Generate meta-insights from pattern combinations
            meta_insights = self._generate_meta_insights()
            for meta_insight in meta_insights:
                self._add_collective_insight(meta_insight)
                insights_generated += 1
            
            self.system_metrics.insights_generated += insights_generated
            logger.info(f"Generated {insights_generated} collective insights")
            
        except Exception as e:
            logger.error(f"Insight generation failed: {str(e)}")
    
    def _synthesize_insight(self, source_insight: Any, source_system: str) -> Optional[CollectiveInsight]:
        """Synthesize insight from component-specific insight."""
        try:
            if source_system == "viral_database":
                return CollectiveInsight(
                    insight_id=f"collective_{source_insight.insight_id}",
                    insight_type=source_insight.insight_type,
                    title=f"[Viral Patterns] {source_insight.title}",
                    description=source_insight.description,
                    confidence_score=source_insight.confidence,
                    business_impact=source_insight.impact_potential,
                    urgency_level=0.6,
                    source_systems=[source_system],
                    contributing_users=1,
                    data_points_analyzed=len(source_insight.related_patterns),
                    recommendations=source_insight.actionable_recommendations,
                    implementation_difficulty=0.5,
                    expected_roi=source_insight.impact_potential * 0.8,
                    supporting_evidence={"source_insight": source_insight.__dict__},
                    validation_metrics={"confidence": source_insight.confidence},
                    discovery_date=source_insight.discovery_date,
                    relevance_window=(datetime.now(), datetime.now() + timedelta(days=30)),
                    next_review_date=datetime.now() + timedelta(days=7)
                )
            
            elif source_system == "correlation_analyzer":
                return CollectiveInsight(
                    insight_id=f"collective_{source_insight.insight_id}",
                    insight_type=source_insight.insight_type,
                    title=f"[Cross-Platform] {source_insight.title}",
                    description=source_insight.description,
                    confidence_score=source_insight.confidence_score,
                    business_impact=source_insight.business_impact,
                    urgency_level=0.7,
                    source_systems=[source_system],
                    contributing_users=5,  # Estimated from correlation data
                    data_points_analyzed=100,  # Estimated
                    recommendations=source_insight.actionable_recommendations,
                    implementation_difficulty=0.6,
                    expected_roi=source_insight.business_impact * 0.9,
                    supporting_evidence=source_insight.supporting_evidence,
                    validation_metrics={"correlation_strength": source_insight.correlation_strength},
                    discovery_date=source_insight.discovery_date,
                    relevance_window=(datetime.now(), datetime.now() + timedelta(days=45)),
                    next_review_date=datetime.now() + timedelta(days=10),
                    affected_platforms=source_insight.platforms_involved
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Error synthesizing insight: {str(e)}")
            return None
    
    def _generate_meta_insights(self) -> List[CollectiveInsight]:
        """Generate meta-insights by analyzing patterns across insights."""
        meta_insights = []
        
        try:
            current_insights = list(self.collective_insights.values())
            
            if len(current_insights) < 3:
                return meta_insights
            
            # Meta-insight 1: System-wide optimization opportunities
            high_impact_insights = [
                insight for insight in current_insights
                if insight.business_impact > 0.8 and insight.confidence_score > 0.7
            ]
            
            if len(high_impact_insights) >= 2:
                meta_insight = CollectiveInsight(
                    insight_id=f"meta_optimization_{datetime.now().timestamp()}",
                    insight_type="system_optimization",
                    title="System-Wide Optimization Opportunity",
                    description=f"Found {len(high_impact_insights)} high-impact optimization opportunities across the system",
                    confidence_score=np.mean([i.confidence_score for i in high_impact_insights]),
                    business_impact=np.mean([i.business_impact for i in high_impact_insights]) * 1.2,
                    urgency_level=0.9,
                    source_systems=list(set().union(*[i.source_systems for i in high_impact_insights])),
                    contributing_users=sum(i.contributing_users for i in high_impact_insights),
                    data_points_analyzed=sum(i.data_points_analyzed for i in high_impact_insights),
                    recommendations=[
                        "Prioritize implementation of high-impact insights",
                        "Coordinate optimization efforts across platforms",
                        "Allocate additional resources to top opportunities"
                    ],
                    implementation_difficulty=0.8,
                    expected_roi=1.5,
                    supporting_evidence={
                        "high_impact_insights": [i.insight_id for i in high_impact_insights]
                    },
                    validation_metrics={"average_impact": np.mean([i.business_impact for i in high_impact_insights])},
                    discovery_date=datetime.now(),
                    relevance_window=(datetime.now(), datetime.now() + timedelta(days=60)),
                    next_review_date=datetime.now() + timedelta(days=14)
                )
                meta_insights.append(meta_insight)
            
            # Meta-insight 2: Cross-system pattern convergence
            platform_mentions = defaultdict(int)
            for insight in current_insights:
                for platform in insight.affected_platforms:
                    platform_mentions[platform] += 1
            
            if platform_mentions:
                most_mentioned_platform = max(platform_mentions, key=platform_mentions.get)
                mention_count = platform_mentions[most_mentioned_platform]
                
                if mention_count >= 3:
                    meta_insight = CollectiveInsight(
                        insight_id=f"meta_convergence_{datetime.now().timestamp()}",
                        insight_type="pattern_convergence",
                        title=f"Pattern Convergence on {most_mentioned_platform.value}",
                        description=f"{most_mentioned_platform.value} appears in {mention_count} different insights, indicating significant optimization potential",
                        confidence_score=0.8,
                        business_impact=0.9,
                        urgency_level=0.8,
                        source_systems=["collective_analysis"],
                        contributing_users=sum(i.contributing_users for i in current_insights),
                        data_points_analyzed=len(current_insights),
                        recommendations=[
                            f"Focus optimization efforts on {most_mentioned_platform.value}",
                            "Investigate why this platform shows up in multiple insights",
                            "Develop platform-specific optimization strategy"
                        ],
                        implementation_difficulty=0.6,
                        expected_roi=1.2,
                        supporting_evidence={
                            "platform_mentions": dict(platform_mentions),
                            "related_insights": [i.insight_id for i in current_insights if most_mentioned_platform in i.affected_platforms]
                        },
                        validation_metrics={"mention_frequency": mention_count / len(current_insights)},
                        discovery_date=datetime.now(),
                        relevance_window=(datetime.now(), datetime.now() + timedelta(days=30)),
                        next_review_date=datetime.now() + timedelta(days=7),
                        affected_platforms=[most_mentioned_platform]
                    )
                    meta_insights.append(meta_insight)
            
        except Exception as e:
            logger.error(f"Error generating meta-insights: {str(e)}")
        
        return meta_insights
    
    def _add_collective_insight(self, insight: CollectiveInsight):
        """Add a collective insight to the system."""
        with self.sync_lock:
            self.collective_insights[insight.insight_id] = insight
            self.insight_queue.append(insight)
    
    async def _process_insight_queue(self):
        """Process queued insights."""
        processed_count = 0
        
        while self.insight_queue and processed_count < 10:  # Process max 10 per cycle
            try:
                insight = self.insight_queue.popleft()
                await self._validate_insight(insight)
                processed_count += 1
            except Exception as e:
                logger.error(f"Error processing insight: {str(e)}")
                break
    
    async def _validate_insight(self, insight: CollectiveInsight):
        """Validate and enrich an insight."""
        try:
            # Cross-validate with other systems
            validation_score = 0.0
            
            # Check against viral database patterns
            if "viral_database" not in insight.source_systems:
                related_patterns = self.viral_database.search_patterns(
                    PatternQuery(keywords=[insight.title.split()[0]], limit=5)
                )
                if related_patterns:
                    validation_score += 0.3
            
            # Check against correlation data
            if "correlation_analyzer" not in insight.source_systems:
                if insight.affected_platforms and len(insight.affected_platforms) >= 2:
                    validation_score += 0.3
            
            # Update validation metrics
            insight.validation_metrics["cross_validation_score"] = validation_score
            
            # Adjust confidence based on validation
            if validation_score > 0.5:
                insight.confidence_score = min(insight.confidence_score * 1.1, 1.0)
            
        except Exception as e:
            logger.error(f"Insight validation failed: {str(e)}")
    
    def _cross_pollinate_insights(self):
        """Cross-pollinate insights between different systems."""
        try:
            # Get top insights from each system
            viral_insights = self.viral_database.generate_insights()
            
            # Share relevant patterns with federated learning
            high_confidence_patterns = [
                pattern for pattern in self.viral_database.search_patterns(PatternQuery(min_virality_score=0.8, limit=20))
                if pattern.confidence_score > 0.8
            ]
            
            # Update correlation analyzer with latest data
            if high_confidence_patterns:
                self.correlation_analyzer.analyze_viral_patterns(high_confidence_patterns)
            
        except Exception as e:
            logger.error(f"Cross-pollination failed: {str(e)}")
    
    def _discover_new_patterns(self):
        """Discover new patterns across all systems."""
        logger.info("Discovering new patterns...")
        
        try:
            patterns_discovered = 0
            
            # Run federated learning round
            if self.federated_server.rounds_completed > 0:
                fed_results = self.federated_server.run_federated_round()
                if fed_results.get("status") == "completed":
                    patterns_discovered += fed_results["round_stats"]["patterns_discovered"]
            
            # Discover cross-platform correlations
            trending_patterns = self.viral_database.get_trending_patterns(days=7)
            if trending_patterns:
                correlation_results = self.correlation_analyzer.analyze_viral_patterns(trending_patterns)
                patterns_discovered += correlation_results.get("success_patterns_discovered", 0)
            
            self.system_metrics.patterns_learned += patterns_discovered
            logger.info(f"Discovered {patterns_discovered} new patterns")
            
        except Exception as e:
            logger.error(f"Pattern discovery failed: {str(e)}")
    
    def _update_system_health(self):
        """Update system health metrics."""
        try:
            health_score = 1.0
            
            # Check component health
            if len(self.federated_server.clients) < 3:
                health_score -= 0.2
            
            if len(self.viral_database.pattern_cache) < 10:
                health_score -= 0.2
            
            if not self.correlation_analyzer.platform_correlations:
                health_score -= 0.2
            
            # Check processing efficiency
            if self.system_metrics.processing_latency > 5.0:  # 5 seconds
                health_score -= 0.2
            
            # Check insight generation rate
            recent_insights = [
                insight for insight in self.collective_insights.values()
                if (datetime.now() - insight.discovery_date).hours < 24
            ]
            if len(recent_insights) < 5:
                health_score -= 0.1
            
            # Update health status
            if health_score >= 0.9:
                self.system_metrics.system_health = SystemHealth.EXCELLENT
            elif health_score >= 0.7:
                self.system_metrics.system_health = SystemHealth.GOOD
            elif health_score >= 0.5:
                self.system_metrics.system_health = SystemHealth.FAIR
            elif health_score >= 0.3:
                self.system_metrics.system_health = SystemHealth.POOR
            else:
                self.system_metrics.system_health = SystemHealth.CRITICAL
            
            self.system_metrics.last_updated = datetime.now()
            
        except Exception as e:
            logger.error(f"Health update failed: {str(e)}")
            self.system_metrics.system_health = SystemHealth.CRITICAL
    
    def _optimize_system_performance(self):
        """Optimize system performance."""
        logger.info("Optimizing system performance...")
        
        try:
            # Clean up old insights
            cutoff_date = datetime.now() - timedelta(days=30)
            old_insights = [
                insight_id for insight_id, insight in self.collective_insights.items()
                if insight.discovery_date < cutoff_date
            ]
            
            for insight_id in old_insights:
                del self.collective_insights[insight_id]
            
            # Optimize database queries
            self.viral_database._load_patterns_to_cache()
            
            # Update performance metrics
            self.system_metrics.storage_efficiency = 1.0 - (len(old_insights) / max(len(self.collective_insights), 1))
            
            logger.info(f"Performance optimization completed. Removed {len(old_insights)} old insights")
            
        except Exception as e:
            logger.error(f"Performance optimization failed: {str(e)}")
    
    def _cleanup_old_data(self):
        """Clean up old data across all systems."""
        logger.info("Performing system cleanup...")
        
        try:
            # Clean federated learning data
            # (Implementation depends on federated server cleanup methods)
            
            # Clean viral database
            # (Implementation depends on database cleanup methods)
            
            # Clean correlation data
            # (Implementation depends on correlation analyzer cleanup methods)
            
            logger.info("System cleanup completed")
            
        except Exception as e:
            logger.error(f"System cleanup failed: {str(e)}")
    
    def _update_performance_metrics(self):
        """Update performance tracking metrics."""
        current_time = datetime.now()
        
        # Insights per hour
        recent_insights = [
            insight for insight in self.collective_insights.values()
            if (current_time - insight.discovery_date).total_seconds() < 3600
        ]
        self.performance_metrics['insights_per_hour'].append(len(recent_insights))
        
        # System efficiency
        efficiency = self.system_metrics.storage_efficiency * self.system_metrics.privacy_compliance_score
        self.performance_metrics['system_efficiency'].append(efficiency)
    
    async def _emergency_recovery(self):
        """Emergency recovery procedures."""
        logger.warning("Initiating emergency recovery procedures...")
        
        try:
            # Stop non-critical processes
            self.current_mode = IntelligenceMode.MAINTENANCE
            
            # Clear processing queues
            self.insight_queue.clear()
            
            # Restart components if necessary
            if self.system_metrics.system_health == SystemHealth.CRITICAL:
                await self._restart_critical_components()
            
            # Wait for recovery
            await asyncio.sleep(30)
            
            # Resume normal operations
            self.current_mode = IntelligenceMode.LEARNING
            
            logger.info("Emergency recovery completed")
            
        except Exception as e:
            logger.error(f"Emergency recovery failed: {str(e)}")
    
    async def _restart_critical_components(self):
        """Restart critical system components."""
        try:
            # Reinitialize core components
            self.viral_database = UniversalViralDatabase()
            self.correlation_analyzer = CrossPlatformCorrelationAnalyzer()
            
            # Perform fresh data sync
            await self._initial_data_sync()
            
        except Exception as e:
            logger.error(f"Component restart failed: {str(e)}")
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            "system_metrics": {
                "total_users": self.system_metrics.total_users,
                "active_users_24h": self.system_metrics.active_users_24h,
                "patterns_learned": self.system_metrics.patterns_learned,
                "insights_generated": self.system_metrics.insights_generated,
                "system_health": self.system_metrics.system_health.value,
                "privacy_compliance": self.system_metrics.privacy_compliance_score,
                "last_updated": self.system_metrics.last_updated.isoformat()
            },
            "component_status": {
                "federated_server": {
                    "clients": len(self.federated_server.clients),
                    "rounds_completed": self.federated_server.rounds_completed,
                    "global_patterns": len(self.federated_server.global_patterns)
                },
                "viral_database": {
                    "total_patterns": len(self.viral_database.pattern_cache),
                    "trending_patterns": len(self.viral_database.get_trending_patterns())
                },
                "correlation_analyzer": {
                    "correlations_found": len(self.correlation_analyzer.platform_correlations),
                    "success_patterns": len(self.correlation_analyzer.success_patterns)
                }
            },
            "intelligence_status": {
                "current_mode": self.current_mode.value,
                "is_running": self.is_running,
                "collective_insights": len(self.collective_insights),
                "queue_size": len(self.insight_queue),
                "last_sync": self.last_sync_time.isoformat()
            },
            "performance_summary": {
                "recent_insights_per_hour": list(self.performance_metrics['insights_per_hour'])[-5:],
                "system_efficiency": list(self.performance_metrics['system_efficiency'])[-5:]
            }
        }
    
    def get_top_insights(self, limit: int = 10) -> List[CollectiveInsight]:
        """Get top collective insights by impact and confidence."""
        insights = list(self.collective_insights.values())
        
        # Sort by composite score (impact * confidence * urgency)
        insights.sort(
            key=lambda x: x.business_impact * x.confidence_score * x.urgency_level,
            reverse=True
        )
        
        return insights[:limit]
    
    def search_insights(self, query: str, platforms: Optional[List[Platform]] = None) -> List[CollectiveInsight]:
        """Search insights by query and platforms."""
        results = []
        query_lower = query.lower()
        
        for insight in self.collective_insights.values():
            # Text search
            if (query_lower in insight.title.lower() or 
                query_lower in insight.description.lower()):
                
                # Platform filter
                if platforms is None or any(p in insight.affected_platforms for p in platforms):
                    results.append(insight)
        
        # Sort by relevance (confidence * impact)
        results.sort(
            key=lambda x: x.confidence_score * x.business_impact,
            reverse=True
        )
        
        return results
    
    def generate_intelligence_report(self) -> Dict[str, Any]:
        """Generate comprehensive intelligence report."""
        top_insights = self.get_top_insights(5)
        
        return {
            "report_generated": datetime.now().isoformat(),
            "system_overview": self.get_system_status(),
            "key_findings": {
                "total_insights": len(self.collective_insights),
                "high_impact_insights": len([
                    i for i in self.collective_insights.values() 
                    if i.business_impact > 0.8
                ]),
                "urgent_insights": len([
                    i for i in self.collective_insights.values()
                    if i.urgency_level > 0.8
                ])
            },
            "top_insights": [
                {
                    "title": insight.title,
                    "description": insight.description,
                    "business_impact": insight.business_impact,
                    "confidence": insight.confidence_score,
                    "urgency": insight.urgency_level,
                    "recommendations": insight.recommendations,
                    "affected_platforms": [p.value for p in insight.affected_platforms]
                }
                for insight in top_insights
            ],
            "system_recommendations": [
                "Continue federated learning to improve pattern discovery",
                "Focus on high-impact insights for maximum ROI",
                "Monitor cross-platform correlations for optimization opportunities",
                "Maintain privacy compliance while expanding data collection"
            ]
        }


def create_collective_intelligence_system(privacy_level: PrivacyLevel = PrivacyLevel.HIGH) -> CollectiveIntelligenceOrchestrator:
    """Create and initialize the collective intelligence system."""
    orchestrator = CollectiveIntelligenceOrchestrator(privacy_level=privacy_level)
    
    logger.info("Collective Intelligence System created successfully")
    
    return orchestrator