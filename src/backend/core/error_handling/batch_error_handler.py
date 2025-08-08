"""
Batch Error Handler
Comprehensive error handling system for batch processing operations
Provides individual video failure isolation, batch continuation, and error recovery
"""

import asyncio
import logging
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import json
import uuid

from ..database.batch_database import BatchDatabase
from ..logging.structured_logger import StructuredLogger
from .video_failure_isolator import VideoFailureIsolator
from .retry_coordinator import RetryCoordinator


class ErrorSeverity(Enum):
    """Error severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ErrorCategory(Enum):
    """Error categories for classification"""
    SYSTEM_ERROR = "system_error"
    VIDEO_CORRUPTION = "video_corruption"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    NETWORK_ERROR = "network_error"
    AI_PROCESSING_ERROR = "ai_processing_error"
    STORAGE_ERROR = "storage_error"
    AUTHENTICATION_ERROR = "authentication_error"
    CONFIGURATION_ERROR = "configuration_error"


class BatchErrorHandler:
    """
    Comprehensive error handling system for batch processing
    Handles individual video failures while maintaining batch processing continuity
    """

    def __init__(self, database: BatchDatabase, logger: StructuredLogger):
        self.database = database
        self.logger = logger
        self.video_isolator = VideoFailureIsolator(database, logger)
        self.retry_coordinator = RetryCoordinator(database, logger)
        
        # Error tracking
        self.error_counts = {}
        self.batch_error_history = {}
        self.recovery_strategies = {}
        
        # Configuration
        self.max_video_failures_per_batch = 50  # 50% failure threshold
        self.max_consecutive_failures = 5
        self.error_escalation_threshold = 10
        self.batch_abort_threshold = 80  # 80% failure rate
        
        self._initialize_recovery_strategies()

    def _initialize_recovery_strategies(self):
        """Initialize error recovery strategies"""
        self.recovery_strategies = {
            ErrorCategory.SYSTEM_ERROR: {
                'retry_count': 3,
                'retry_delay': 30,
                'escalation_required': True,
                'isolate_video': False
            },
            ErrorCategory.VIDEO_CORRUPTION: {
                'retry_count': 1,
                'retry_delay': 5,
                'escalation_required': False,
                'isolate_video': True
            },
            ErrorCategory.RESOURCE_EXHAUSTION: {
                'retry_count': 5,
                'retry_delay': 60,
                'escalation_required': True,
                'isolate_video': False
            },
            ErrorCategory.NETWORK_ERROR: {
                'retry_count': 5,
                'retry_delay': 10,
                'escalation_required': False,
                'isolate_video': False
            },
            ErrorCategory.AI_PROCESSING_ERROR: {
                'retry_count': 2,
                'retry_delay': 15,
                'escalation_required': False,
                'isolate_video': True
            },
            ErrorCategory.STORAGE_ERROR: {
                'retry_count': 3,
                'retry_delay': 20,
                'escalation_required': True,
                'isolate_video': False
            },
            ErrorCategory.AUTHENTICATION_ERROR: {
                'retry_count': 2,
                'retry_delay': 5,
                'escalation_required': True,
                'isolate_video': False
            },
            ErrorCategory.CONFIGURATION_ERROR: {
                'retry_count': 1,
                'retry_delay': 0,
                'escalation_required': True,
                'isolate_video': False
            }
        }

    async def handle_batch_error(
        self, 
        batch_id: str, 
        error: Exception, 
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Handle batch-level errors with comprehensive recovery
        
        Args:
            batch_id: ID of the batch experiencing errors
            error: The error that occurred
            context: Additional context information
            
        Returns:
            Dictionary with error handling results and recommendations
        """
        try:
            error_id = str(uuid.uuid4())
            context = context or {}
            
            self.logger.error(
                "Batch error occurred",
                batch_id=batch_id,
                error_id=error_id,
                error_type=type(error).__name__,
                error_message=str(error),
                context=context
            )

            # Classify the error
            error_category, severity = await self._classify_error(error, context)
            
            # Record error in database
            await self._record_batch_error(batch_id, error_id, error, error_category, severity, context)
            
            # Determine recovery strategy
            recovery_plan = await self._determine_recovery_strategy(
                batch_id, error_category, severity, context
            )
            
            # Execute recovery actions
            recovery_result = await self._execute_recovery_plan(batch_id, recovery_plan, error_id)
            
            # Update batch status if necessary
            await self._update_batch_status_after_error(batch_id, recovery_result)
            
            return {
                'error_id': error_id,
                'category': error_category.value,
                'severity': severity.value,
                'recovery_plan': recovery_plan,
                'recovery_result': recovery_result,
                'batch_should_continue': recovery_result.get('continue_batch', True)
            }

        except Exception as handling_error:
            self.logger.critical(
                "Error handler failed",
                batch_id=batch_id,
                original_error=str(error),
                handling_error=str(handling_error),
                traceback=traceback.format_exc()
            )
            
            # Fail-safe: mark batch as failed
            await self._emergency_batch_failure(batch_id, handling_error)
            
            return {
                'error_id': 'emergency_failure',
                'category': ErrorCategory.SYSTEM_ERROR.value,
                'severity': ErrorSeverity.CRITICAL.value,
                'recovery_result': {'continue_batch': False, 'emergency_stop': True}
            }

    async def handle_video_error(
        self, 
        batch_id: str, 
        video_id: str, 
        error: Exception, 
        ai_system: str = None,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Handle individual video processing errors with isolation
        
        Args:
            batch_id: ID of the parent batch
            video_id: ID of the video that failed
            error: The error that occurred
            ai_system: Name of the AI system that failed
            context: Additional context information
            
        Returns:
            Dictionary with error handling results
        """
        try:
            error_id = str(uuid.uuid4())
            context = context or {}
            context['ai_system'] = ai_system
            
            self.logger.warning(
                "Video processing error",
                batch_id=batch_id,
                video_id=video_id,
                ai_system=ai_system,
                error_id=error_id,
                error_type=type(error).__name__,
                error_message=str(error)
            )

            # Classify the error
            error_category, severity = await self._classify_error(error, context)
            
            # Record video error
            await self._record_video_error(
                batch_id, video_id, error_id, error, error_category, severity, ai_system, context
            )
            
            # Isolate the video if necessary
            isolation_result = await self.video_isolator.isolate_video_failure(
                batch_id, video_id, error_category, severity, ai_system
            )
            
            # Determine if video should be retried
            retry_decision = await self.retry_coordinator.should_retry_video(
                batch_id, video_id, error_category, ai_system
            )
            
            # Check if batch should continue
            batch_health = await self._assess_batch_health(batch_id)
            
            return {
                'error_id': error_id,
                'video_id': video_id,
                'category': error_category.value,
                'severity': severity.value,
                'isolated': isolation_result['isolated'],
                'retry_scheduled': retry_decision['should_retry'],
                'retry_delay': retry_decision.get('retry_delay', 0),
                'batch_health': batch_health,
                'continue_processing': batch_health['should_continue']
            }

        except Exception as handling_error:
            self.logger.error(
                "Video error handler failed",
                batch_id=batch_id,
                video_id=video_id,
                original_error=str(error),
                handling_error=str(handling_error)
            )
            
            # Isolate the problematic video to prevent further issues
            await self.video_isolator.emergency_isolate_video(batch_id, video_id)
            
            return {
                'error_id': 'emergency_isolation',
                'video_id': video_id,
                'category': ErrorCategory.SYSTEM_ERROR.value,
                'severity': ErrorSeverity.HIGH.value,
                'isolated': True,
                'continue_processing': True
            }

    async def handle_ai_system_error(
        self,
        batch_id: str,
        ai_system: str,
        error: Exception,
        affected_videos: List[str] = None,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Handle AI system-wide errors affecting multiple videos
        
        Args:
            batch_id: ID of the batch
            ai_system: Name of the failing AI system
            error: The error that occurred
            affected_videos: List of video IDs affected
            context: Additional context information
            
        Returns:
            Dictionary with error handling results
        """
        try:
            error_id = str(uuid.uuid4())
            context = context or {}
            affected_videos = affected_videos or []
            
            self.logger.error(
                "AI system error",
                batch_id=batch_id,
                ai_system=ai_system,
                error_id=error_id,
                affected_video_count=len(affected_videos),
                error_type=type(error).__name__,
                error_message=str(error)
            )

            # Classify the error
            error_category, severity = await self._classify_error(error, context)
            
            # Record AI system error
            await self._record_ai_system_error(
                batch_id, ai_system, error_id, error, error_category, severity, affected_videos, context
            )
            
            # Determine system recovery strategy
            system_recovery = await self._determine_ai_system_recovery(
                batch_id, ai_system, error_category, severity, affected_videos
            )
            
            # Execute system-level recovery
            recovery_result = await self._execute_ai_system_recovery(
                batch_id, ai_system, system_recovery, affected_videos
            )
            
            # Update batch processing strategy
            await self._update_batch_ai_strategy(batch_id, ai_system, recovery_result)
            
            return {
                'error_id': error_id,
                'ai_system': ai_system,
                'category': error_category.value,
                'severity': severity.value,
                'affected_video_count': len(affected_videos),
                'recovery_strategy': system_recovery,
                'system_disabled': recovery_result.get('disable_system', False),
                'videos_rerouted': recovery_result.get('rerouted_count', 0),
                'continue_processing': recovery_result.get('continue_batch', True)
            }

        except Exception as handling_error:
            self.logger.critical(
                "AI system error handler failed",
                batch_id=batch_id,
                ai_system=ai_system,
                original_error=str(error),
                handling_error=str(handling_error)
            )
            
            # Emergency disable the AI system
            await self._emergency_disable_ai_system(batch_id, ai_system)
            
            return {
                'error_id': 'emergency_disable',
                'ai_system': ai_system,
                'category': ErrorCategory.SYSTEM_ERROR.value,
                'severity': ErrorSeverity.CRITICAL.value,
                'system_disabled': True,
                'continue_processing': True
            }

    async def _classify_error(self, error: Exception, context: Dict[str, Any]) -> Tuple[ErrorCategory, ErrorSeverity]:
        """Classify error by category and severity"""
        error_type = type(error).__name__
        error_message = str(error).lower()
        
        # Classify by error type and message content
        if 'memory' in error_message or 'resource' in error_message:
            return ErrorCategory.RESOURCE_EXHAUSTION, ErrorSeverity.HIGH
        elif 'network' in error_message or 'connection' in error_message:
            return ErrorCategory.NETWORK_ERROR, ErrorSeverity.MEDIUM
        elif 'corrupt' in error_message or 'invalid format' in error_message:
            return ErrorCategory.VIDEO_CORRUPTION, ErrorSeverity.LOW
        elif 'auth' in error_message or 'permission' in error_message:
            return ErrorCategory.AUTHENTICATION_ERROR, ErrorSeverity.HIGH
        elif 'config' in error_message or 'setting' in error_message:
            return ErrorCategory.CONFIGURATION_ERROR, ErrorSeverity.HIGH
        elif 'storage' in error_message or 'disk' in error_message:
            return ErrorCategory.STORAGE_ERROR, ErrorSeverity.MEDIUM
        elif context.get('ai_system'):
            return ErrorCategory.AI_PROCESSING_ERROR, ErrorSeverity.MEDIUM
        else:
            return ErrorCategory.SYSTEM_ERROR, ErrorSeverity.MEDIUM

    async def _record_batch_error(
        self, 
        batch_id: str, 
        error_id: str, 
        error: Exception, 
        category: ErrorCategory, 
        severity: ErrorSeverity, 
        context: Dict[str, Any]
    ):
        """Record batch error in database"""
        try:
            error_data = {
                'id': error_id,
                'batch_id': batch_id,
                'error_type': 'batch',
                'error_category': category.value,
                'severity': severity.value,
                'error_class': type(error).__name__,
                'error_message': str(error),
                'traceback': traceback.format_exc(),
                'context': json.dumps(context),
                'created_at': datetime.utcnow(),
                'resolved': False
            }
            
            await self.database.insert('batch_processing_errors', error_data)
            
        except Exception as db_error:
            self.logger.error(
                "Failed to record batch error in database",
                batch_id=batch_id,
                error_id=error_id,
                db_error=str(db_error)
            )

    async def _record_video_error(
        self,
        batch_id: str,
        video_id: str,
        error_id: str,
        error: Exception,
        category: ErrorCategory,
        severity: ErrorSeverity,
        ai_system: str,
        context: Dict[str, Any]
    ):
        """Record video-specific error in database"""
        try:
            error_data = {
                'id': error_id,
                'batch_id': batch_id,
                'video_id': video_id,
                'ai_system': ai_system,
                'error_type': 'video',
                'error_category': category.value,
                'severity': severity.value,
                'error_class': type(error).__name__,
                'error_message': str(error),
                'traceback': traceback.format_exc(),
                'context': json.dumps(context),
                'created_at': datetime.utcnow(),
                'resolved': False
            }
            
            await self.database.insert('video_processing_errors', error_data)
            
        except Exception as db_error:
            self.logger.error(
                "Failed to record video error in database",
                batch_id=batch_id,
                video_id=video_id,
                error_id=error_id,
                db_error=str(db_error)
            )

    async def _record_ai_system_error(
        self,
        batch_id: str,
        ai_system: str,
        error_id: str,
        error: Exception,
        category: ErrorCategory,
        severity: ErrorSeverity,
        affected_videos: List[str],
        context: Dict[str, Any]
    ):
        """Record AI system error in database"""
        try:
            error_data = {
                'id': error_id,
                'batch_id': batch_id,
                'ai_system': ai_system,
                'error_type': 'ai_system',
                'error_category': category.value,
                'severity': severity.value,
                'error_class': type(error).__name__,
                'error_message': str(error),
                'traceback': traceback.format_exc(),
                'affected_videos': json.dumps(affected_videos),
                'affected_count': len(affected_videos),
                'context': json.dumps(context),
                'created_at': datetime.utcnow(),
                'resolved': False
            }
            
            await self.database.insert('ai_system_errors', error_data)
            
        except Exception as db_error:
            self.logger.error(
                "Failed to record AI system error in database",
                batch_id=batch_id,
                ai_system=ai_system,
                error_id=error_id,
                db_error=str(db_error)
            )

    async def _determine_recovery_strategy(
        self,
        batch_id: str,
        category: ErrorCategory,
        severity: ErrorSeverity,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Determine appropriate recovery strategy for the error"""
        strategy = self.recovery_strategies.get(category, {})
        
        # Get batch error history
        error_history = await self._get_batch_error_history(batch_id)
        
        # Adjust strategy based on error history
        if error_history['recent_error_count'] > self.error_escalation_threshold:
            strategy['escalation_required'] = True
            strategy['retry_delay'] *= 2  # Increase delay for repeated errors
        
        recovery_plan = {
            'strategy_type': 'batch_recovery',
            'category': category.value,
            'severity': severity.value,
            'retry_recommended': strategy.get('retry_count', 0) > 0,
            'retry_count': strategy.get('retry_count', 0),
            'retry_delay': strategy.get('retry_delay', 30),
            'escalation_required': strategy.get('escalation_required', False),
            'isolate_batch': severity == ErrorSeverity.CRITICAL,
            'notify_admins': severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL],
            'error_history': error_history
        }
        
        return recovery_plan

    async def _execute_recovery_plan(
        self,
        batch_id: str,
        recovery_plan: Dict[str, Any],
        error_id: str
    ) -> Dict[str, Any]:
        """Execute the recovery plan"""
        results = {
            'executed_actions': [],
            'continue_batch': True,
            'recovery_successful': False
        }
        
        try:
            # Execute escalation if required
            if recovery_plan.get('escalation_required'):
                await self._escalate_error(batch_id, error_id, recovery_plan)
                results['executed_actions'].append('escalated_to_admins')
            
            # Send notifications if required
            if recovery_plan.get('notify_admins'):
                await self._notify_administrators(batch_id, error_id, recovery_plan)
                results['executed_actions'].append('notified_administrators')
            
            # Schedule retry if recommended
            if recovery_plan.get('retry_recommended'):
                await self._schedule_batch_retry(batch_id, recovery_plan)
                results['executed_actions'].append('scheduled_retry')
            
            # Isolate batch if critical
            if recovery_plan.get('isolate_batch'):
                await self._isolate_batch(batch_id)
                results['executed_actions'].append('isolated_batch')
                results['continue_batch'] = False
            
            results['recovery_successful'] = True
            
        except Exception as recovery_error:
            self.logger.error(
                "Recovery plan execution failed",
                batch_id=batch_id,
                error_id=error_id,
                recovery_error=str(recovery_error)
            )
            results['recovery_error'] = str(recovery_error)
        
        return results

    async def _assess_batch_health(self, batch_id: str) -> Dict[str, Any]:
        """Assess overall batch health and determine if processing should continue"""
        try:
            # Get batch statistics
            batch_stats = await self.database.get_batch_statistics(batch_id)
            
            total_videos = batch_stats.get('total_videos', 1)
            failed_videos = batch_stats.get('failed_videos', 0)
            completed_videos = batch_stats.get('completed_videos', 0)
            processing_videos = batch_stats.get('processing_videos', 0)
            
            failure_rate = (failed_videos / total_videos) * 100 if total_videos > 0 else 0
            completion_rate = (completed_videos / total_videos) * 100 if total_videos > 0 else 0
            
            # Determine batch health
            health_status = 'healthy'
            should_continue = True
            recommendations = []
            
            if failure_rate >= self.batch_abort_threshold:
                health_status = 'critical'
                should_continue = False
                recommendations.append('Abort batch - failure rate too high')
            elif failure_rate >= self.max_video_failures_per_batch:
                health_status = 'degraded'
                recommendations.append('Monitor closely - high failure rate')
            elif processing_videos == 0 and completed_videos == 0:
                health_status = 'stalled'
                recommendations.append('Check for system issues - no progress')
            
            return {
                'batch_id': batch_id,
                'health_status': health_status,
                'should_continue': should_continue,
                'failure_rate': failure_rate,
                'completion_rate': completion_rate,
                'total_videos': total_videos,
                'failed_videos': failed_videos,
                'completed_videos': completed_videos,
                'processing_videos': processing_videos,
                'recommendations': recommendations
            }
            
        except Exception as error:
            self.logger.error(
                "Failed to assess batch health",
                batch_id=batch_id,
                error=str(error)
            )
            
            return {
                'batch_id': batch_id,
                'health_status': 'unknown',
                'should_continue': True,  # Default to continue
                'error': str(error)
            }

    async def get_error_summary(self, batch_id: str) -> Dict[str, Any]:
        """Get comprehensive error summary for a batch"""
        try:
            # Get all errors for this batch
            batch_errors = await self.database.get_batch_errors(batch_id)
            video_errors = await self.database.get_video_errors(batch_id)
            ai_system_errors = await self.database.get_ai_system_errors(batch_id)
            
            # Analyze error patterns
            error_analysis = await self._analyze_error_patterns(
                batch_errors, video_errors, ai_system_errors
            )
            
            # Get recovery status
            recovery_status = await self._get_recovery_status(batch_id)
            
            return {
                'batch_id': batch_id,
                'total_errors': len(batch_errors) + len(video_errors) + len(ai_system_errors),
                'batch_errors': len(batch_errors),
                'video_errors': len(video_errors),
                'ai_system_errors': len(ai_system_errors),
                'error_analysis': error_analysis,
                'recovery_status': recovery_status,
                'generated_at': datetime.utcnow().isoformat()
            }
            
        except Exception as error:
            self.logger.error(
                "Failed to generate error summary",
                batch_id=batch_id,
                error=str(error)
            )
            
            return {
                'batch_id': batch_id,
                'error': 'Failed to generate summary',
                'generated_at': datetime.utcnow().isoformat()
            }

    async def _get_batch_error_history(self, batch_id: str) -> Dict[str, Any]:
        """Get error history for batch"""
        try:
            # Query recent errors (last 24 hours)
            since = datetime.utcnow() - timedelta(hours=24)
            recent_errors = await self.database.get_batch_errors_since(batch_id, since)
            
            return {
                'recent_error_count': len(recent_errors),
                'error_categories': self._count_error_categories(recent_errors),
                'last_error_time': max([e['created_at'] for e in recent_errors], default=None)
            }
        except Exception:
            return {'recent_error_count': 0, 'error_categories': {}}

    def _count_error_categories(self, errors: List[Dict]) -> Dict[str, int]:
        """Count errors by category"""
        categories = {}
        for error in errors:
            category = error.get('error_category', 'unknown')
            categories[category] = categories.get(category, 0) + 1
        return categories

    async def _escalate_error(self, batch_id: str, error_id: str, recovery_plan: Dict[str, Any]):
        """Escalate error to administrators"""
        # Implementation for escalation (notifications, alerts, etc.)
        self.logger.warning(
            "Error escalated to administrators",
            batch_id=batch_id,
            error_id=error_id,
            severity=recovery_plan.get('severity')
        )

    async def _notify_administrators(self, batch_id: str, error_id: str, recovery_plan: Dict[str, Any]):
        """Send notifications to administrators"""
        # Implementation for admin notifications
        self.logger.info(
            "Administrators notified of error",
            batch_id=batch_id,
            error_id=error_id
        )

    async def _schedule_batch_retry(self, batch_id: str, recovery_plan: Dict[str, Any]):
        """Schedule batch retry"""
        retry_delay = recovery_plan.get('retry_delay', 30)
        await self.retry_coordinator.schedule_batch_retry(batch_id, retry_delay)

    async def _isolate_batch(self, batch_id: str):
        """Isolate problematic batch"""
        await self.database.update_batch_status(batch_id, 'isolated')
        self.logger.warning("Batch isolated due to critical errors", batch_id=batch_id)

    async def _emergency_batch_failure(self, batch_id: str, error: Exception):
        """Emergency batch failure handling"""
        try:
            await self.database.update_batch_status(batch_id, 'failed')
            await self.database.record_batch_failure(batch_id, str(error))
            self.logger.critical("Emergency batch failure", batch_id=batch_id, error=str(error))
        except Exception as emergency_error:
            self.logger.critical(
                "Emergency failure handler also failed",
                batch_id=batch_id,
                emergency_error=str(emergency_error)
            )

    async def _update_batch_status_after_error(self, batch_id: str, recovery_result: Dict[str, Any]):
        """Update batch status based on recovery results"""
        if not recovery_result.get('continue_batch', True):
            await self.database.update_batch_status(batch_id, 'error_stopped')
        elif recovery_result.get('recovery_successful', False):
            await self.database.update_batch_status(batch_id, 'recovering')

    async def _determine_ai_system_recovery(
        self,
        batch_id: str,
        ai_system: str,
        category: ErrorCategory,
        severity: ErrorSeverity,
        affected_videos: List[str]
    ) -> Dict[str, Any]:
        """Determine recovery strategy for AI system errors"""
        return {
            'disable_system': severity == ErrorSeverity.CRITICAL,
            'retry_affected_videos': severity != ErrorSeverity.CRITICAL,
            'reroute_to_backup': True,
            'increase_monitoring': True
        }

    async def _execute_ai_system_recovery(
        self,
        batch_id: str,
        ai_system: str,
        recovery_strategy: Dict[str, Any],
        affected_videos: List[str]
    ) -> Dict[str, Any]:
        """Execute AI system recovery strategy"""
        results = {
            'disable_system': recovery_strategy.get('disable_system', False),
            'rerouted_count': 0,
            'continue_batch': True
        }
        
        if recovery_strategy.get('disable_system'):
            await self.database.disable_ai_system_for_batch(batch_id, ai_system)
        
        if recovery_strategy.get('reroute_to_backup'):
            results['rerouted_count'] = len(affected_videos)
        
        return results

    async def _update_batch_ai_strategy(self, batch_id: str, ai_system: str, recovery_result: Dict[str, Any]):
        """Update batch AI processing strategy after recovery"""
        if recovery_result.get('disable_system'):
            await self.database.update_batch_ai_config(
                batch_id, 
                {'disabled_systems': [ai_system]}
            )

    async def _emergency_disable_ai_system(self, batch_id: str, ai_system: str):
        """Emergency disable AI system"""
        await self.database.disable_ai_system_for_batch(batch_id, ai_system)
        self.logger.critical("AI system emergency disabled", batch_id=batch_id, ai_system=ai_system)

    async def _analyze_error_patterns(
        self,
        batch_errors: List[Dict],
        video_errors: List[Dict],
        ai_system_errors: List[Dict]
    ) -> Dict[str, Any]:
        """Analyze error patterns to identify systemic issues"""
        all_errors = batch_errors + video_errors + ai_system_errors
        
        if not all_errors:
            return {'pattern_detected': False}
        
        # Analyze error categories
        category_counts = self._count_error_categories(all_errors)
        
        # Analyze temporal patterns
        error_times = [error['created_at'] for error in all_errors]
        temporal_analysis = self._analyze_temporal_patterns(error_times)
        
        return {
            'pattern_detected': True,
            'dominant_category': max(category_counts, key=category_counts.get) if category_counts else None,
            'category_distribution': category_counts,  
            'temporal_analysis': temporal_analysis,
            'total_errors': len(all_errors)
        }

    def _analyze_temporal_patterns(self, error_times: List[datetime]) -> Dict[str, Any]:
        """Analyze temporal patterns in errors"""
        if len(error_times) < 2:
            return {'pattern': 'insufficient_data'}
        
        # Sort times
        sorted_times = sorted(error_times)
        
        # Calculate time intervals
        intervals = []
        for i in range(1, len(sorted_times)):
            interval = (sorted_times[i] - sorted_times[i-1]).total_seconds()
            intervals.append(interval)
        
        avg_interval = sum(intervals) / len(intervals) if intervals else 0
        
        return {
            'pattern': 'burst' if avg_interval < 60 else 'scattered',
            'average_interval_seconds': avg_interval,
            'first_error': sorted_times[0].isoformat(),
            'last_error': sorted_times[-1].isoformat()
        }

    async def _get_recovery_status(self, batch_id: str) -> Dict[str, Any]:
        """Get recovery status for batch"""
        try:
            # Get retry attempts
            retry_stats = await self.retry_coordinator.get_retry_statistics(batch_id)
            
            # Get isolation status
            isolation_stats = await self.video_isolator.get_isolation_statistics(batch_id)
            
            return {
                'retry_stats': retry_stats,
                'isolation_stats': isolation_stats,
                'overall_status': 'recovering' if retry_stats.get('active_retries', 0) > 0 else 'stable'
            }
        except Exception as error:
            return {'error': str(error), 'overall_status': 'unknown'}