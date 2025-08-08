"""
Retry Coordinator
Manages retry logic and scheduling for failed video processing operations
Implements exponential backoff and intelligent retry strategies
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import json
import uuid
import math
import random

from ..database.batch_database import BatchDatabase
from ..logging.structured_logger import StructuredLogger


class RetryStrategy(Enum):
    """Retry strategies for different error types"""
    IMMEDIATE = "immediate"
    EXPONENTIAL_BACKOFF = "exponential_backoff"
    LINEAR_BACKOFF = "linear_backoff"
    FIXED_INTERVAL = "fixed_interval"
    ADAPTIVE = "adaptive"
    NO_RETRY = "no_retry"


class RetryPriority(Enum):
    """Retry priority levels"""
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class RetryCoordinator:
    """
    Coordinates retry operations for failed video processing
    Implements intelligent retry strategies with exponential backoff
    """

    def __init__(self, database: BatchDatabase, logger: StructuredLogger):
        self.database = database
        self.logger = logger
        
        # Retry tracking
        self.retry_queues = {}  # priority -> list of retry tasks
        self.active_retries = {}  # video_id -> retry info
        self.retry_history = {}  # video_id -> list of retry attempts
        
        # Configuration
        self.max_retry_attempts = {
            'video_corruption': 1,
            'resource_exhaustion': 5,
            'network_error': 3,
            'ai_processing_error': 2,
            'storage_error': 3,
            'authentication_error': 2,
            'configuration_error': 1,
            'system_error': 3
        }
        
        self.base_retry_delays = {
            'video_corruption': 60,      # 1 minute
            'resource_exhaustion': 300,  # 5 minutes
            'network_error': 30,         # 30 seconds
            'ai_processing_error': 120,  # 2 minutes
            'storage_error': 180,        # 3 minutes
            'authentication_error': 60,  # 1 minute
            'configuration_error': 600,  # 10 minutes
            'system_error': 120          # 2 minutes
        }
        
        self.retry_strategies = {
            'video_corruption': RetryStrategy.NO_RETRY,
            'resource_exhaustion': RetryStrategy.EXPONENTIAL_BACKOFF,
            'network_error': RetryStrategy.EXPONENTIAL_BACKOFF,
            'ai_processing_error': RetryStrategy.LINEAR_BACKOFF,
            'storage_error': RetryStrategy.EXPONENTIAL_BACKOFF,
            'authentication_error': RetryStrategy.FIXED_INTERVAL,
            'configuration_error': RetryStrategy.NO_RETRY,
            'system_error': RetryStrategy.ADAPTIVE
        }
        
        # Retry limits
        self.max_concurrent_retries = 10
        self.retry_timeout = timedelta(hours=2)
        self.max_total_retry_time = timedelta(hours=6)
        
        # Initialize retry queues
        for priority in RetryPriority:
            self.retry_queues[priority.value] = []

    async def should_retry_video(
        self,
        batch_id: str,
        video_id: str,
        error_category: str,
        ai_system: str = None,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Determine if a video should be retried and when
        
        Args:
            batch_id: ID of the batch
            video_id: ID of the failed video
            error_category: Category of the error
            ai_system: AI system that failed
            context: Additional context information
            
        Returns:
            Dictionary with retry decision and timing
        """
        try:
            context = context or {}
            
            self.logger.info(
                "Evaluating retry eligibility",
                batch_id=batch_id,
                video_id=video_id,
                error_category=error_category,
                ai_system=ai_system
            )

            # Get retry history for this video
            retry_history = await self._get_retry_history(batch_id, video_id)
            
            # Check basic retry eligibility
            eligibility = await self._check_retry_eligibility(
                batch_id, video_id, error_category, retry_history, context
            )
            
            if not eligibility['eligible']:
                return {
                    'should_retry': False,
                    'reason': eligibility['reason'],
                    'video_id': video_id
                }
            
            # Determine retry strategy and timing
            retry_strategy = self._get_retry_strategy(error_category, retry_history, context)
            retry_delay = self._calculate_retry_delay(error_category, retry_history, retry_strategy)
            retry_priority = self._determine_retry_priority(error_category, retry_history, context)
            
            # Schedule the retry
            retry_info = await self._schedule_retry(
                batch_id, video_id, error_category, ai_system, 
                retry_strategy, retry_delay, retry_priority, context
            )
            
            return {
                'should_retry': True,
                'retry_id': retry_info['retry_id'],
                'retry_strategy': retry_strategy.value,
                'retry_delay': retry_delay,
                'retry_priority': retry_priority.value,
                'retry_after': retry_info['retry_after'],
                'attempt_number': retry_info['attempt_number']
            }

        except Exception as error:
            self.logger.error(
                "Retry evaluation failed",
                batch_id=batch_id,
                video_id=video_id,
                error=str(error)
            )
            
            return {
                'should_retry': False,
                'error': str(error),
                'video_id': video_id
            }

    async def schedule_batch_retry(
        self,
        batch_id: str,
        delay_seconds: int = 300,
        priority: RetryPriority = RetryPriority.NORMAL
    ) -> Dict[str, Any]:
        """
        Schedule a retry for an entire batch
        
        Args:
            batch_id: ID of the batch to retry
            delay_seconds: Delay before retry in seconds
            priority: Priority of the retry
            
        Returns:
            Dictionary with scheduling results
        """
        try:
            retry_id = str(uuid.uuid4())
            retry_after = datetime.utcnow() + timedelta(seconds=delay_seconds)
            
            self.logger.info(
                "Scheduling batch retry",
                batch_id=batch_id,
                retry_id=retry_id,
                retry_after=retry_after,
                priority=priority.value
            )

            # Create batch retry record
            batch_retry_data = {
                'id': retry_id,
                'batch_id': batch_id,
                'retry_type': 'batch',
                'priority': priority.value,
                'scheduled_at': datetime.utcnow(),
                'retry_after': retry_after,
                'status': 'scheduled',
                'attempts': 1
            }
            
            await self.database.insert('batch_retries', batch_retry_data)
            
            # Add to retry queue
            retry_task = {
                'retry_id': retry_id,
                'batch_id': batch_id,
                'type': 'batch',
                'retry_after': retry_after,
                'priority': priority.value
            }
            
            self.retry_queues[priority.value].append(retry_task)
            
            # Sort queue by retry_after time
            self.retry_queues[priority.value].sort(key=lambda x: x['retry_after'])
            
            return {
                'retry_id': retry_id,
                'batch_id': batch_id,
                'scheduled': True,
                'retry_after': retry_after.isoformat(),
                'priority': priority.value
            }

        except Exception as error:
            self.logger.error(
                "Batch retry scheduling failed",
                batch_id=batch_id,
                error=str(error)
            )
            
            return {
                'batch_id': batch_id,
                'scheduled': False,
                'error': str(error)
            }

    async def execute_pending_retries(self) -> Dict[str, Any]:
        """
        Execute all pending retries that are due
        
        Returns:
            Dictionary with execution results
        """
        try:
            current_time = datetime.utcnow()
            executed_retries = []
            failed_retries = []
            
            # Process retries by priority (highest first)
            for priority in [RetryPriority.URGENT, RetryPriority.HIGH, RetryPriority.NORMAL, RetryPriority.LOW]:
                queue = self.retry_queues[priority.value]
                
                # Find due retries
                due_retries = [r for r in queue if r['retry_after'] <= current_time]
                
                for retry_task in due_retries:
                    if len(executed_retries) >= self.max_concurrent_retries:
                        break
                    
                    try:
                        # Execute the retry
                        result = await self._execute_retry(retry_task)
                        
                        if result['success']:
                            executed_retries.append({
                                'retry_id': retry_task['retry_id'],
                                'type': retry_task['type'],
                                'batch_id': retry_task.get('batch_id'),
                                'video_id': retry_task.get('video_id')
                            })
                        else:
                            failed_retries.append({
                                'retry_id': retry_task['retry_id'],
                                'error': result.get('error', 'Unknown error')
                            })
                        
                        # Remove from queue
                        queue.remove(retry_task)
                        
                    except Exception as execution_error:
                        self.logger.error(
                            "Retry execution failed",
                            retry_id=retry_task['retry_id'],
                            error=str(execution_error)
                        )
                        
                        failed_retries.append({
                            'retry_id': retry_task['retry_id'],
                            'error': str(execution_error)
                        })
                        
                        # Remove failed retry from queue
                        queue.remove(retry_task)
            
            return {
                'executed_count': len(executed_retries),
                'failed_count': len(failed_retries),
                'executed_retries': executed_retries,
                'failed_retries': failed_retries,
                'processed_at': current_time.isoformat()
            }

        except Exception as error:
            self.logger.error(
                "Retry execution batch failed",
                error=str(error)
            )
            
            return {
                'executed_count': 0,
                'failed_count': 0,
                'error': str(error)
            }

    async def cancel_retry(self, retry_id: str, reason: str = "manual_cancellation") -> Dict[str, Any]:
        """
        Cancel a scheduled retry
        
        Args:
            retry_id: ID of the retry to cancel
            reason: Reason for cancellation
            
        Returns:
            Dictionary with cancellation results
        """
        try:
            self.logger.info(
                "Cancelling retry",
                retry_id=retry_id,
                reason=reason
            )

            # Find and remove from queues
            cancelled = False
            for priority_queue in self.retry_queues.values():
                for retry_task in priority_queue[:]:  # Copy list to avoid modification during iteration
                    if retry_task['retry_id'] == retry_id:
                        priority_queue.remove(retry_task)
                        cancelled = True
                        break
                if cancelled:
                    break
            
            # Update database
            if cancelled:
                await self.database.update(
                    'video_retries',
                    {'id': retry_id},
                    {
                        'status': 'cancelled',
                        'cancelled_at': datetime.utcnow(),
                        'cancellation_reason': reason
                    }
                )
            
            return {
                'retry_id': retry_id,
                'cancelled': cancelled,
                'reason': reason
            }

        except Exception as error:
            self.logger.error(
                "Retry cancellation failed",
                retry_id=retry_id,
                error=str(error)
            )
            
            return {
                'retry_id': retry_id,
                'cancelled': False,
                'error': str(error)
            }

    async def get_retry_statistics(self, batch_id: str = None) -> Dict[str, Any]:
        """
        Get retry statistics
        
        Args:
            batch_id: Optional batch ID to filter statistics
            
        Returns:
            Dictionary with retry statistics
        """
        try:
            # Get scheduled retries
            scheduled_retries = await self.database.get_scheduled_retries(batch_id)
            
            # Get completed retries
            completed_retries = await self.database.get_completed_retries(batch_id)
            
            # Count by status
            status_counts = {}
            for retry in scheduled_retries + completed_retries:
                status = retry.get('status', 'unknown')
                status_counts[status] = status_counts.get(status, 0) + 1
            
            # Count by priority
            priority_counts = {}
            for retry in scheduled_retries:
                priority = retry.get('priority', 'normal')
                priority_counts[priority] = priority_counts.get(priority, 0) + 1
            
            # Calculate success rate
            successful_retries = len([r for r in completed_retries if r.get('status') == 'completed'])
            total_completed = len(completed_retries)
            success_rate = (successful_retries / total_completed * 100) if total_completed > 0 else 0
            
            return {
                'batch_id': batch_id,
                'total_retries': len(scheduled_retries) + len(completed_retries),
                'scheduled_retries': len(scheduled_retries),
                'completed_retries': len(completed_retries),
                'active_retries': len([r for r in scheduled_retries if r.get('status') == 'scheduled']),
                'success_rate': round(success_rate, 2),
                'status_breakdown': status_counts,
                'priority_breakdown': priority_counts,
                'oldest_scheduled': min([r['scheduled_at'] for r in scheduled_retries], default=None),
                'newest_scheduled': max([r['scheduled_at'] for r in scheduled_retries], default=None)
            }

        except Exception as error:
            self.logger.error(
                "Failed to get retry statistics",
                batch_id=batch_id,
                error=str(error)
            )
            
            return {
                'batch_id': batch_id,
                'error': str(error)
            }

    async def _get_retry_history(self, batch_id: str, video_id: str) -> List[Dict[str, Any]]:
        """Get retry history for a video"""
        try:
            return await self.database.get_video_retry_history(batch_id, video_id)
        except Exception as error:
            self.logger.error(
                "Failed to get retry history",
                batch_id=batch_id,
                video_id=video_id,
                error=str(error)
            )
            return []

    async def _check_retry_eligibility(
        self,
        batch_id: str,
        video_id: str,
        error_category: str,
        retry_history: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Check if video is eligible for retry"""
        
        # Check maximum attempts
        max_attempts = self.max_retry_attempts.get(error_category, 3)
        current_attempts = len(retry_history)
        
        if current_attempts >= max_attempts:
            return {
                'eligible': False,
                'reason': f'Maximum retry attempts reached ({current_attempts}/{max_attempts})'
            }
        
        # Check total retry time
        if retry_history:
            first_attempt = min([r['created_at'] for r in retry_history])
            total_retry_time = datetime.utcnow() - first_attempt
            
            if total_retry_time > self.max_total_retry_time:
                return {
                    'eligible': False,
                    'reason': f'Maximum retry time exceeded ({total_retry_time})'
                }
        
        # Check if retry is allowed for this error category
        if self.retry_strategies.get(error_category) == RetryStrategy.NO_RETRY:
            return {
                'eligible': False,
                'reason': f'Retry not allowed for error category: {error_category}'
            }
        
        # Check batch health
        batch_health = await self._check_batch_health_for_retry(batch_id)
        if not batch_health['healthy']:
            return {
                'eligible': False,
                'reason': f'Batch health check failed: {batch_health["reason"]}'
            }
        
        return {'eligible': True}

    def _get_retry_strategy(
        self,
        error_category: str,
        retry_history: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> RetryStrategy:
        """Determine retry strategy based on error and history"""
        base_strategy = self.retry_strategies.get(error_category, RetryStrategy.EXPONENTIAL_BACKOFF)
        
        # Adjust strategy based on retry history
        if len(retry_history) > 2:
            # Use more conservative strategy for repeated failures
            if base_strategy == RetryStrategy.IMMEDIATE:
                return RetryStrategy.LINEAR_BACKOFF
            elif base_strategy == RetryStrategy.LINEAR_BACKOFF:
                return RetryStrategy.EXPONENTIAL_BACKOFF
        
        return base_strategy

    def _calculate_retry_delay(
        self,
        error_category: str,
        retry_history: List[Dict[str, Any]],
        strategy: RetryStrategy
    ) -> int:
        """Calculate retry delay in seconds"""
        base_delay = self.base_retry_delays.get(error_category, 120)
        attempt_number = len(retry_history) + 1
        
        if strategy == RetryStrategy.IMMEDIATE:
            return 0
        
        elif strategy == RetryStrategy.FIXED_INTERVAL:
            return base_delay
        
        elif strategy == RetryStrategy.LINEAR_BACKOFF:
            return base_delay * attempt_number
        
        elif strategy == RetryStrategy.EXPONENTIAL_BACKOFF:
            # Exponential backoff with jitter
            delay = base_delay * (2 ** (attempt_number - 1))
            jitter = random.uniform(0.8, 1.2)  # ±20% jitter
            return int(min(delay * jitter, 3600))  # Cap at 1 hour
        
        elif strategy == RetryStrategy.ADAPTIVE:
            # Adaptive strategy based on recent success rate
            recent_failures = len([h for h in retry_history[-5:] if h.get('status') == 'failed'])
            if recent_failures >= 3:
                # Use exponential backoff for high failure rate
                delay = base_delay * (2 ** attempt_number)
            else:
                # Use linear backoff for low failure rate
                delay = base_delay * attempt_number
            
            return int(min(delay, 1800))  # Cap at 30 minutes
        
        else:
            return base_delay

    def _determine_retry_priority(
        self,
        error_category: str,
        retry_history: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> RetryPriority:
        """Determine retry priority"""
        
        # High priority for critical systems
        if error_category in ['authentication_error', 'configuration_error']:
            return RetryPriority.HIGH
        
        # Urgent priority for first attempts of important videos
        if len(retry_history) == 0 and context.get('video_importance') == 'high':
            return RetryPriority.URGENT
        
        # Lower priority for repeated failures
        if len(retry_history) >= 2:
            return RetryPriority.LOW
        
        # Normal priority for most cases
        return RetryPriority.NORMAL

    async def _schedule_retry(
        self,
        batch_id: str,
        video_id: str,
        error_category: str,
        ai_system: str,
        strategy: RetryStrategy,
        delay: int,
        priority: RetryPriority,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Schedule a retry operation"""
        
        retry_id = str(uuid.uuid4())
        retry_after = datetime.utcnow() + timedelta(seconds=delay)
        attempt_number = len(await self._get_retry_history(batch_id, video_id)) + 1
        
        # Create retry record
        retry_data = {
            'id': retry_id,
            'batch_id': batch_id,
            'video_id': video_id,
            'ai_system': ai_system,
            'error_category': error_category,
            'retry_strategy': strategy.value,
            'priority': priority.value,
            'attempt_number': attempt_number,
            'scheduled_at': datetime.utcnow(),
            'retry_after': retry_after,
            'status': 'scheduled',
            'context': json.dumps(context)
        }
        
        await self.database.insert('video_retries', retry_data)
        
        # Add to retry queue
        retry_task = {
            'retry_id': retry_id,
            'batch_id': batch_id,
            'video_id': video_id,
            'ai_system': ai_system,
            'type': 'video',
            'retry_after': retry_after,
            'priority': priority.value,
            'context': context
        }
        
        self.retry_queues[priority.value].append(retry_task)
        
        # Sort queue by retry_after time
        self.retry_queues[priority.value].sort(key=lambda x: x['retry_after'])
        
        # Track active retry
        self.active_retries[video_id] = retry_task
        
        self.logger.info(
            "Retry scheduled",
            retry_id=retry_id,
            batch_id=batch_id,
            video_id=video_id,
            strategy=strategy.value,
            delay=delay,
            priority=priority.value,
            retry_after=retry_after
        )
        
        return {
            'retry_id': retry_id,
            'retry_after': retry_after,
            'attempt_number': attempt_number,
            'strategy': strategy.value,
            'priority': priority.value
        }

    async def _execute_retry(self, retry_task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a retry operation"""
        try:
            retry_id = retry_task['retry_id']
            
            self.logger.info(
                "Executing retry",
                retry_id=retry_id,
                type=retry_task['type']
            )

            # Update retry status
            await self.database.update(
                'video_retries',
                {'id': retry_id},
                {
                    'status': 'executing',
                    'started_at': datetime.utcnow()
                }
            )
            
            # Execute based on retry type
            if retry_task['type'] == 'video':
                result = await self._execute_video_retry(retry_task)
            elif retry_task['type'] == 'batch':
                result = await self._execute_batch_retry(retry_task)
            else:
                raise ValueError(f"Unknown retry type: {retry_task['type']}")
            
            # Update retry status based on result
            final_status = 'completed' if result['success'] else 'failed'
            await self.database.update(
                'video_retries',
                {'id': retry_id},
                {
                    'status': final_status,
                    'completed_at': datetime.utcnow(),
                    'result': json.dumps(result)
                }
            )
            
            # Remove from active retries
            video_id = retry_task.get('video_id')
            if video_id and video_id in self.active_retries:
                del self.active_retries[video_id]
            
            return {
                'success': True,
                'retry_id': retry_id,
                'result': result
            }

        except Exception as error:
            self.logger.error(
                "Retry execution failed",
                retry_id=retry_task['retry_id'],
                error=str(error)
            )
            
            # Update retry status to failed
            await self.database.update(
                'video_retries',
                {'id': retry_task['retry_id']},
                {
                    'status': 'failed',
                    'completed_at': datetime.utcnow(),
                    'error_message': str(error)
                }
            )
            
            return {
                'success': False,
                'retry_id': retry_task['retry_id'],
                'error': str(error)
            }

    async def _execute_video_retry(self, retry_task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute video retry"""
        # This would integrate with the AI orchestration engine
        # For now, simulate the retry process
        
        batch_id = retry_task['batch_id']
        video_id = retry_task['video_id']
        ai_system = retry_task.get('ai_system')
        
        self.logger.info(
            "Executing video retry",
            batch_id=batch_id,
            video_id=video_id,
            ai_system=ai_system
        )
        
        # Reset video status
        await self.database.update_video_status(video_id, 'pending')
        
        # Trigger reprocessing (would integrate with AI orchestration engine)
        # For now, just mark as successful
        return {
            'success': True,
            'video_id': video_id,
            'reprocessing_triggered': True
        }

    async def _execute_batch_retry(self, retry_task: Dict[str, Any]) -> Dict[str, Any]:
        """Execute batch retry"""
        batch_id = retry_task['batch_id']
        
        self.logger.info(
            "Executing batch retry",
            batch_id=batch_id
        )
        
        # Reset batch status
        await self.database.update_batch_status(batch_id, 'processing')
        
        # Trigger batch reprocessing (would integrate with batch coordinator)
        # For now, just mark as successful
        return {
            'success': True,
            'batch_id': batch_id,
            'reprocessing_triggered': True
        }

    async def _check_batch_health_for_retry(self, batch_id: str) -> Dict[str, Any]:
        """Check if batch is healthy enough for retries"""
        try:
            # Get batch statistics
            batch_stats = await self.database.get_batch_statistics(batch_id)
            
            total_videos = batch_stats.get('total_videos', 1)
            failed_videos = batch_stats.get('failed_videos', 0)
            
            failure_rate = (failed_videos / total_videos) * 100 if total_videos > 0 else 0
            
            # Consider batch healthy if failure rate is reasonable
            healthy = failure_rate < 50  # Less than 50% failure rate
            
            return {
                'healthy': healthy,
                'failure_rate': failure_rate,
                'reason': f'Failure rate: {failure_rate:.1f}%' if not healthy else 'Healthy'
            }
            
        except Exception as error:
            return {
                'healthy': False,
                'reason': f'Health check failed: {str(error)}'
            }

    async def get_pending_retries(self, batch_id: str = None) -> List[Dict[str, Any]]:
        """Get list of pending retries"""
        try:
            pending = []
            
            for priority_queue in self.retry_queues.values():
                for retry_task in priority_queue:
                    if batch_id is None or retry_task.get('batch_id') == batch_id:
                        pending.append({
                            'retry_id': retry_task['retry_id'],
                            'batch_id': retry_task.get('batch_id'),
                            'video_id': retry_task.get('video_id'),
                            'type': retry_task['type'],
                            'priority': retry_task['priority'],
                            'retry_after': retry_task['retry_after'].isoformat(),
                            'due_in_seconds': (retry_task['retry_after'] - datetime.utcnow()).total_seconds()
                        })
            
            # Sort by retry_after time
            pending.sort(key=lambda x: x['retry_after'])
            
            return pending
            
        except Exception as error:
            self.logger.error(
                "Failed to get pending retries",
                batch_id=batch_id,
                error=str(error)
            )
            return []

    async def cleanup_expired_retries(self, max_age_hours: int = 24) -> Dict[str, Any]:
        """Clean up expired retry records"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
            
            # Remove from queues
            removed_count = 0
            for priority_queue in self.retry_queues.values():
                original_length = len(priority_queue)
                priority_queue[:] = [
                    task for task in priority_queue 
                    if task['retry_after'] > cutoff_time
                ]
                removed_count += original_length - len(priority_queue)
            
            # Clean up database records
            deleted_count = await self.database.delete_expired_retries(cutoff_time)
            
            self.logger.info(
                "Cleaned up expired retries",
                removed_from_queues=removed_count,
                deleted_from_db=deleted_count,
                cutoff_time=cutoff_time
            )
            
            return {
                'success': True,
                'removed_from_queues': removed_count,
                'deleted_from_database': deleted_count,
                'cutoff_time': cutoff_time.isoformat()
            }
            
        except Exception as error:
            self.logger.error(
                "Retry cleanup failed",
                error=str(error)
            )
            
            return {
                'success': False,
                'error': str(error)
            }