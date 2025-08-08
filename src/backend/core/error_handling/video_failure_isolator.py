"""
Video Failure Isolator
Isolates individual video failures to prevent batch processing disruption
Provides granular failure handling and recovery mechanisms
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Set
from enum import Enum
import json
import uuid

from ..database.batch_database import BatchDatabase
from ..logging.structured_logger import StructuredLogger


class IsolationStrategy(Enum):
    """Video isolation strategies"""
    QUARANTINE = "quarantine"        # Remove from processing temporarily
    SKIP = "skip"                    # Skip this video, continue with others
    RETRY_LATER = "retry_later"      # Retry after other videos complete
    PERMANENT_EXCLUDE = "permanent_exclude"  # Permanently exclude from batch


class VideoFailureIsolator:
    """
    Isolates individual video failures to maintain batch processing continuity
    Implements various isolation strategies based on failure type and severity
    """

    def __init__(self, database: BatchDatabase, logger: StructuredLogger):
        self.database = database
        self.logger = logger
        
        # Isolation tracking
        self.isolated_videos = {}  # batch_id -> set of video_ids
        self.isolation_history = {}  # video_id -> isolation events
        self.quarantine_queues = {}  # batch_id -> quarantined videos
        
        # Configuration
        self.max_isolation_per_batch = 20  # Maximum videos to isolate per batch
        self.quarantine_duration = timedelta(minutes=30)
        self.max_retry_attempts = 3
        self.isolation_cooldown = timedelta(minutes=5)
        
        self._initialize_isolation_strategies()

    def _initialize_isolation_strategies(self):
        """Initialize isolation strategies based on error types"""
        self.isolation_strategies = {
            'video_corruption': IsolationStrategy.PERMANENT_EXCLUDE,
            'resource_exhaustion': IsolationStrategy.RETRY_LATER,
            'network_error': IsolationStrategy.QUARANTINE,
            'ai_processing_error': IsolationStrategy.SKIP,
            'storage_error': IsolationStrategy.QUARANTINE,
            'authentication_error': IsolationStrategy.RETRY_LATER,
            'configuration_error': IsolationStrategy.QUARANTINE,
            'system_error': IsolationStrategy.QUARANTINE
        }

    async def isolate_video_failure(
        self,
        batch_id: str,
        video_id: str,
        error_category: str,
        severity: str,
        ai_system: str = None,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Isolate a failed video to prevent batch disruption
        
        Args:
            batch_id: ID of the batch
            video_id: ID of the failed video
            error_category: Category of the error
            severity: Severity level of the error
            ai_system: AI system that failed (if applicable)
            context: Additional context information
            
        Returns:
            Dictionary with isolation results
        """
        try:
            isolation_id = str(uuid.uuid4())
            context = context or {}
            
            self.logger.info(
                "Isolating video failure",
                batch_id=batch_id,
                video_id=video_id,
                error_category=error_category,
                severity=severity,
                ai_system=ai_system,
                isolation_id=isolation_id
            )

            # Check if already isolated
            if await self._is_video_isolated(batch_id, video_id):
                return await self._handle_already_isolated(batch_id, video_id, isolation_id)
            
            # Determine isolation strategy
            strategy = self._determine_isolation_strategy(error_category, severity, context)
            
            # Execute isolation
            isolation_result = await self._execute_isolation(
                batch_id, video_id, strategy, isolation_id, ai_system, context
            )
            
            # Record isolation in database
            await self._record_isolation(
                batch_id, video_id, isolation_id, strategy, error_category, severity, ai_system, context
            )
            
            # Update batch processing state
            await self._update_batch_after_isolation(batch_id, video_id, strategy)
            
            # Check if batch health is still good
            batch_health = await self._assess_batch_health_after_isolation(batch_id)
            
            return {
                'isolation_id': isolation_id,
                'video_id': video_id,
                'strategy': strategy.value,
                'isolated': isolation_result['success'],
                'can_retry': isolation_result.get('can_retry', False),
                'retry_after': isolation_result.get('retry_after'),
                'batch_health': batch_health,
                'continue_processing': batch_health['should_continue']
            }

        except Exception as error:
            self.logger.error(
                "Video isolation failed",
                batch_id=batch_id,
                video_id=video_id,
                error=str(error)
            )
            
            # Emergency isolation
            await self.emergency_isolate_video(batch_id, video_id)
            
            return {
                'isolation_id': 'emergency',
                'video_id': video_id,
                'strategy': IsolationStrategy.QUARANTINE.value,
                'isolated': True,
                'emergency': True,
                'continue_processing': True
            }

    async def emergency_isolate_video(self, batch_id: str, video_id: str) -> bool:
        """
        Emergency isolation for critical failures
        
        Args:
            batch_id: ID of the batch
            video_id: ID of the video to isolate
            
        Returns:
            True if isolation successful
        """
        try:
            self.logger.warning(
                "Emergency video isolation",
                batch_id=batch_id,
                video_id=video_id
            )

            # Immediately mark video as isolated
            await self.database.update_video_status(video_id, 'isolated_emergency')
            
            # Add to isolation tracking
            if batch_id not in self.isolated_videos:
                self.isolated_videos[batch_id] = set()
            self.isolated_videos[batch_id].add(video_id)
            
            # Record emergency isolation
            isolation_data = {
                'id': str(uuid.uuid4()),
                'batch_id': batch_id,
                'video_id': video_id,
                'isolation_strategy': IsolationStrategy.QUARANTINE.value,
                'isolation_reason': 'emergency',
                'error_category': 'system_error',
                'severity': 'critical',
                'isolated_at': datetime.utcnow(),
                'can_retry': False,
                'emergency': True
            }
            
            await self.database.insert('video_isolations', isolation_data)
            
            # Notify batch coordinator
            await self._notify_batch_coordinator(batch_id, video_id, 'emergency_isolation')
            
            return True

        except Exception as error:
            self.logger.critical(
                "Emergency isolation failed",
                batch_id=batch_id,
                video_id=video_id,
                error=str(error)
            )
            return False

    async def release_isolated_video(
        self,
        batch_id: str,
        video_id: str,
        reason: str = "manual_release"
    ) -> Dict[str, Any]:
        """
        Release a video from isolation
        
        Args:
            batch_id: ID of the batch
            video_id: ID of the video to release
            reason: Reason for release
            
        Returns:
            Dictionary with release results
        """
        try:
            self.logger.info(
                "Releasing isolated video",
                batch_id=batch_id,
                video_id=video_id,
                reason=reason
            )

            # Check if video is actually isolated
            if not await self._is_video_isolated(batch_id, video_id):
                return {
                    'success': False,
                    'reason': 'Video is not isolated',
                    'video_id': video_id
                }
            
            # Get isolation record
            isolation_record = await self.database.get_video_isolation(batch_id, video_id)
            
            if not isolation_record:
                return {
                    'success': False,
                    'reason': 'No isolation record found',
                    'video_id': video_id
                }
            
            # Release from isolation
            release_result = await self._execute_release(batch_id, video_id, reason, isolation_record)
            
            # Update database
            await self._record_release(batch_id, video_id, reason, isolation_record['id'])
            
            # Remove from tracking
            if batch_id in self.isolated_videos:
                self.isolated_videos[batch_id].discard(video_id)
            
            # Notify batch coordinator
            await self._notify_batch_coordinator(batch_id, video_id, 'video_released')
            
            return {
                'success': True,
                'video_id': video_id,
                'released_at': datetime.utcnow().isoformat(),
                'reason': reason,
                'can_resume_processing': release_result.get('can_resume', True)
            }

        except Exception as error:
            self.logger.error(
                "Video release failed",
                batch_id=batch_id,
                video_id=video_id,
                error=str(error)
            )
            
            return {
                'success': False,
                'video_id': video_id,
                'error': str(error)
            }

    async def get_isolated_videos(self, batch_id: str) -> List[Dict[str, Any]]:
        """
        Get list of isolated videos for a batch
        
        Args:
            batch_id: ID of the batch
            
        Returns:
            List of isolated video information
        """
        try:
            isolated_videos = await self.database.get_isolated_videos(batch_id)
            
            # Enrich with additional information
            enriched_videos = []
            for video in isolated_videos:
                video_info = await self._enrich_isolated_video_info(video)
                enriched_videos.append(video_info)
            
            return enriched_videos

        except Exception as error:
            self.logger.error(
                "Failed to get isolated videos",
                batch_id=batch_id,
                error=str(error)
            )
            return []

    async def get_isolation_statistics(self, batch_id: str) -> Dict[str, Any]:
        """
        Get isolation statistics for a batch
        
        Args:
            batch_id: ID of the batch
            
        Returns:
            Dictionary with isolation statistics
        """
        try:
            # Get isolation records
            isolations = await self.database.get_batch_isolations(batch_id)
            
            if not isolations:
                return {
                    'total_isolations': 0,
                    'active_isolations': 0,
                    'released_isolations': 0,
                    'isolation_strategies': {},
                    'error_categories': {},
                    'can_release_count': 0
                }
            
            # Analyze isolations
            active_isolations = [i for i in isolations if not i.get('released_at')]
            released_isolations = [i for i in isolations if i.get('released_at')]
            
            # Count by strategy
            strategy_counts = {}
            for isolation in isolations:
                strategy = isolation.get('isolation_strategy', 'unknown')
                strategy_counts[strategy] = strategy_counts.get(strategy, 0) + 1
            
            # Count by error category
            category_counts = {}
            for isolation in isolations:
                category = isolation.get('error_category', 'unknown')
                category_counts[category] = category_counts.get(category, 0) + 1
            
            # Count releasable videos
            can_release_count = len([i for i in active_isolations if i.get('can_retry', False)])
            
            return {
                'total_isolations': len(isolations),
                'active_isolations': len(active_isolations),
                'released_isolations': len(released_isolations),
                'isolation_strategies': strategy_counts,
                'error_categories': category_counts,
                'can_release_count': can_release_count,
                'oldest_isolation': min([i['isolated_at'] for i in active_isolations], default=None),
                'newest_isolation': max([i['isolated_at'] for i in active_isolations], default=None)
            }

        except Exception as error:
            self.logger.error(
                "Failed to get isolation statistics",
                batch_id=batch_id,
                error=str(error)
            )
            return {'error': str(error)}

    async def check_quarantine_releases(self, batch_id: str) -> List[Dict[str, Any]]:
        """
        Check for videos that can be released from quarantine
        
        Args:
            batch_id: ID of the batch
            
        Returns:
            List of videos eligible for release
        """
        try:
            # Get quarantined videos
            quarantined = await self.database.get_quarantined_videos(batch_id)
            
            releasable = []
            current_time = datetime.utcnow()
            
            for video in quarantined:
                isolated_at = video.get('isolated_at')
                if not isolated_at:
                    continue
                
                # Check if quarantine period has expired
                quarantine_end = isolated_at + self.quarantine_duration
                
                if current_time >= quarantine_end:
                    # Check if conditions for release are met
                    if await self._can_release_from_quarantine(batch_id, video['video_id']):
                        releasable.append({
                            'video_id': video['video_id'],
                            'isolated_at': isolated_at,
                            'quarantine_end': quarantine_end,
                            'reason': 'quarantine_expired'
                        })
            
            return releasable

        except Exception as error:
            self.logger.error(
                "Failed to check quarantine releases",
                batch_id=batch_id,
                error=str(error)
            )
            return []

    async def auto_release_quarantined(self, batch_id: str) -> Dict[str, Any]:
        """
        Automatically release videos from quarantine when appropriate
        
        Args:
            batch_id: ID of the batch
            
        Returns:
            Dictionary with release results
        """
        try:
            releasable_videos = await self.check_quarantine_releases(batch_id)
            
            results = {
                'total_checked': len(releasable_videos),
                'released': [],
                'failed_releases': []
            }
            
            for video_info in releasable_videos:
                video_id = video_info['video_id']
                
                try:
                    release_result = await self.release_isolated_video(
                        batch_id, 
                        video_id, 
                        'auto_quarantine_release'
                    )
                    
                    if release_result['success']:
                        results['released'].append(video_id)
                    else:
                        results['failed_releases'].append({
                            'video_id': video_id,
                            'reason': release_result.get('reason', 'Unknown')
                        })
                        
                except Exception as release_error:
                    results['failed_releases'].append({
                        'video_id': video_id,
                        'error': str(release_error)
                    })
            
            if results['released']:
                self.logger.info(
                    "Auto-released quarantined videos",
                    batch_id=batch_id,
                    released_count=len(results['released']),
                    video_ids=results['released']
                )
            
            return results

        except Exception as error:
            self.logger.error(
                "Auto-release failed",
                batch_id=batch_id,
                error=str(error)
            )
            return {'error': str(error)}

    def _determine_isolation_strategy(
        self,
        error_category: str,
        severity: str,
        context: Dict[str, Any]
    ) -> IsolationStrategy:
        """Determine appropriate isolation strategy"""
        # Get base strategy for error category
        base_strategy = self.isolation_strategies.get(
            error_category, 
            IsolationStrategy.QUARANTINE
        )
        
        # Adjust based on severity
        if severity == 'critical':
            if base_strategy == IsolationStrategy.RETRY_LATER:
                return IsolationStrategy.QUARANTINE
            elif base_strategy == IsolationStrategy.SKIP:
                return IsolationStrategy.PERMANENT_EXCLUDE
        
        # Adjust based on context
        retry_count = context.get('retry_count', 0)
        if retry_count >= self.max_retry_attempts:
            if base_strategy in [IsolationStrategy.RETRY_LATER, IsolationStrategy.QUARANTINE]:
                return IsolationStrategy.PERMANENT_EXCLUDE
        
        return base_strategy

    async def _execute_isolation(
        self,
        batch_id: str,
        video_id: str,
        strategy: IsolationStrategy,
        isolation_id: str,
        ai_system: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute the isolation strategy"""
        results = {'success': False, 'can_retry': False}
        
        try:
            if strategy == IsolationStrategy.QUARANTINE:
                # Temporarily remove from processing
                await self.database.update_video_status(video_id, 'quarantined')
                await self._add_to_quarantine(batch_id, video_id, isolation_id)
                results = {
                    'success': True,
                    'can_retry': True,
                    'retry_after': datetime.utcnow() + self.quarantine_duration
                }
                
            elif strategy == IsolationStrategy.SKIP:
                # Skip this video but continue with others
                await self.database.update_video_status(video_id, 'skipped')
                results = {
                    'success': True,
                    'can_retry': True,
                    'retry_after': None
                }
                
            elif strategy == IsolationStrategy.RETRY_LATER:
                # Retry after current batch completes
                await self.database.update_video_status(video_id, 'retry_pending')
                results = {
                    'success': True,
                    'can_retry': True,
                    'retry_after': 'batch_completion'
                }
                
            elif strategy == IsolationStrategy.PERMANENT_EXCLUDE:
                # Permanently exclude from batch
                await self.database.update_video_status(video_id, 'permanently_excluded')
                results = {
                    'success': True,
                    'can_retry': False,
                    'retry_after': None
                }
            
            # Track isolation
            if batch_id not in self.isolated_videos:
                self.isolated_videos[batch_id] = set()
            self.isolated_videos[batch_id].add(video_id)
            
        except Exception as error:
            self.logger.error(
                "Isolation execution failed",
                batch_id=batch_id,
                video_id=video_id,
                strategy=strategy.value,
                error=str(error)
            )
            results['error'] = str(error)
        
        return results

    async def _is_video_isolated(self, batch_id: str, video_id: str) -> bool:
        """Check if video is already isolated"""
        if batch_id in self.isolated_videos:
            return video_id in self.isolated_videos[batch_id]
        
        # Check database
        isolation_record = await self.database.get_video_isolation(batch_id, video_id)
        return isolation_record is not None and not isolation_record.get('released_at')

    async def _handle_already_isolated(
        self,
        batch_id: str,
        video_id: str,
        isolation_id: str
    ) -> Dict[str, Any]:
        """Handle case where video is already isolated"""
        existing_isolation = await self.database.get_video_isolation(batch_id, video_id)
        
        return {
            'isolation_id': isolation_id,
            'video_id': video_id,
            'already_isolated': True,
            'existing_strategy': existing_isolation.get('isolation_strategy'),
            'isolated_since': existing_isolation.get('isolated_at'),
            'isolated': True,
            'continue_processing': True
        }

    async def _record_isolation(
        self,
        batch_id: str,
        video_id: str,
        isolation_id: str,
        strategy: IsolationStrategy,
        error_category: str,
        severity: str,
        ai_system: str,
        context: Dict[str, Any]
    ):
        """Record isolation in database"""
        try:
            isolation_data = {
                'id': isolation_id,
                'batch_id': batch_id,
                'video_id': video_id,
                'isolation_strategy': strategy.value,
                'error_category': error_category,
                'severity': severity,
                'ai_system': ai_system,
                'isolation_reason': context.get('isolation_reason', 'error_recovery'),
                'context': json.dumps(context),
                'isolated_at': datetime.utcnow(),
                'can_retry': strategy in [
                    IsolationStrategy.QUARANTINE,
                    IsolationStrategy.SKIP,
                    IsolationStrategy.RETRY_LATER
                ]
            }
            
            await self.database.insert('video_isolations', isolation_data)
            
        except Exception as error:
            self.logger.error(
                "Failed to record isolation",
                batch_id=batch_id,
                video_id=video_id,
                isolation_id=isolation_id,
                error=str(error)
            )

    async def _update_batch_after_isolation(
        self,
        batch_id: str,
        video_id: str,
        strategy: IsolationStrategy
    ):
        """Update batch processing state after isolation"""
        try:
            # Update batch statistics
            await self.database.increment_batch_counter(batch_id, 'isolated_videos', 1)
            
            # If permanent exclusion, update total video count
            if strategy == IsolationStrategy.PERMANENT_EXCLUDE:
                await self.database.increment_batch_counter(batch_id, 'excluded_videos', 1)
            
            # Notify batch coordinator about the isolation
            await self._notify_batch_coordinator(batch_id, video_id, f'isolated_{strategy.value}')
            
        except Exception as error:
            self.logger.error(
                "Failed to update batch after isolation",
                batch_id=batch_id,
                video_id=video_id,
                error=str(error)
            )

    async def _assess_batch_health_after_isolation(self, batch_id: str) -> Dict[str, Any]:
        """Assess batch health after video isolation"""
        try:
            # Get current isolation count
            isolation_count = len(self.isolated_videos.get(batch_id, set()))
            
            # Get batch statistics
            batch_stats = await self.database.get_batch_statistics(batch_id)
            total_videos = batch_stats.get('total_videos', 1)
            
            isolation_rate = (isolation_count / total_videos) * 100 if total_videos > 0 else 0
            
            should_continue = isolation_count < self.max_isolation_per_batch
            health_status = 'healthy'
            
            if isolation_rate >= 50:
                health_status = 'critical'
                should_continue = False
            elif isolation_rate >= 25:
                health_status = 'degraded'
            elif isolation_rate >= 10:
                health_status = 'warning'
            
            return {
                'batch_id': batch_id,
                'health_status': health_status,
                'should_continue': should_continue,
                'isolation_count': isolation_count,
                'total_videos': total_videos,
                'isolation_rate': isolation_rate
            }
            
        except Exception as error:
            self.logger.error(
                "Failed to assess batch health",
                batch_id=batch_id,
                error=str(error)
            )
            return {
                'health_status': 'unknown',
                'should_continue': True,
                'error': str(error)
            }

    async def _add_to_quarantine(self, batch_id: str, video_id: str, isolation_id: str):
        """Add video to quarantine queue"""
        if batch_id not in self.quarantine_queues:
            self.quarantine_queues[batch_id] = {}
        
        self.quarantine_queues[batch_id][video_id] = {
            'isolation_id': isolation_id,
            'quarantined_at': datetime.utcnow(),
            'release_after': datetime.utcnow() + self.quarantine_duration
        }

    async def _can_release_from_quarantine(self, batch_id: str, video_id: str) -> bool:
        """Check if video can be released from quarantine"""
        try:
            # Check system health
            system_healthy = await self._check_system_health()
            if not system_healthy:
                return False
            
            # Check batch health
            batch_health = await self._assess_batch_health_after_isolation(batch_id)
            if not batch_health.get('should_continue', True):
                return False
            
            # Check if the original error condition has been resolved
            # This would involve checking system resources, network, etc.
            return True
            
        except Exception as error:
            self.logger.error(
                "Failed to check quarantine release eligibility",
                batch_id=batch_id,
                video_id=video_id,
                error=str(error)
            )
            return False

    async def _execute_release(
        self,
        batch_id: str,
        video_id: str,
        reason: str,
        isolation_record: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute video release from isolation"""
        try:
            # Update video status back to pending
            await self.database.update_video_status(video_id, 'pending')
            
            # Remove from quarantine if applicable
            if batch_id in self.quarantine_queues:
                self.quarantine_queues[batch_id].pop(video_id, None)
            
            return {
                'success': True,
                'can_resume': True,
                'released_at': datetime.utcnow()
            }
            
        except Exception as error:
            self.logger.error(
                "Failed to execute video release",
                batch_id=batch_id,
                video_id=video_id,
                error=str(error)
            )
            return {
                'success': False,
                'error': str(error)
            }

    async def _record_release(
        self,
        batch_id: str,
        video_id: str,
        reason: str,
        isolation_id: str
    ):
        """Record video release in database"""
        try:
            await self.database.update(
                'video_isolations',
                {'id': isolation_id},
                {
                    'released_at': datetime.utcnow(),
                    'release_reason': reason
                }
            )
            
        except Exception as error:
            self.logger.error(
                "Failed to record video release",
                batch_id=batch_id,
                video_id=video_id,
                error=str(error)
            )

    async def _notify_batch_coordinator(self, batch_id: str, video_id: str, event: str):
        """Notify batch coordinator of isolation/release events"""
        try:
            # This would integrate with the batch coordinator
            # For now, just log the event
            self.logger.info(
                "Batch coordinator notification",
                batch_id=batch_id,
                video_id=video_id,
                event=event
            )
            
        except Exception as error:
            self.logger.error(
                "Failed to notify batch coordinator",
                batch_id=batch_id,
                video_id=video_id,
                event=event,
                error=str(error)
            )

    async def _enrich_isolated_video_info(self, video: Dict[str, Any]) -> Dict[str, Any]:
        """Enrich isolated video information with additional context"""
        try:
            # Add time calculations
            isolated_at = video.get('isolated_at')
            if isolated_at:
                video['isolation_duration'] = (datetime.utcnow() - isolated_at).total_seconds()
            
            # Add retry eligibility
            video['can_retry_now'] = await self._can_release_from_quarantine(
                video['batch_id'], 
                video['video_id']
            )
            
            return video
            
        except Exception as error:
            self.logger.error(
                "Failed to enrich video info",
                video_id=video.get('video_id'),
                error=str(error)
            )
            return video

    async def _check_system_health(self) -> bool:
        """Check overall system health for release decisions"""
        try:
            # This would check various system metrics
            # For now, return True (system healthy)
            return True
            
        except Exception as error:
            self.logger.error("System health check failed", error=str(error))
            return False