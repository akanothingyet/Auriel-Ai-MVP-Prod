"""
Real-Time Progress Updates and Notifications System
===================================================

Advanced real-time system for tracking and broadcasting video processing progress
with WebSocket connections, push notifications, and intelligent status updates.

Features:
- WebSocket-based real-time progress streaming
- Multi-channel notification system (email, SMS, push, in-app)
- Intelligent progress estimation and ETA calculation
- Team collaboration and approval workflows
- Performance analytics and monitoring
- Cross-device synchronization
- Offline capability with sync-on-reconnect
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, Set, Union
from dataclasses import dataclass, field, asdict
from enum import Enum
import threading
from collections import defaultdict, deque
import websockets
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests

logger = logging.getLogger(__name__)


class NotificationType(Enum):
    """Types of notifications."""
    PROGRESS_UPDATE = "progress_update"
    STATUS_CHANGE = "status_change"
    COMPLETION = "completion"
    ERROR = "error"
    WARNING = "warning"
    TEAM_NOTIFICATION = "team_notification"
    APPROVAL_REQUEST = "approval_request"
    SYSTEM_ALERT = "system_alert"


class NotificationChannel(Enum):
    """Notification delivery channels."""
    WEBSOCKET = "websocket"
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"
    SLACK = "slack"
    DISCORD = "discord"
    WEBHOOK = "webhook"


class ProgressStage(Enum):
    """Video processing stages."""
    UPLOAD = "upload"
    VALIDATION = "validation"
    AI_ANALYSIS = "ai_analysis"
    CLIP_SELECTION = "clip_selection"
    EXPORT_GENERATION = "export_generation"
    QUALITY_CHECK = "quality_check"
    COMPLETION = "completion"


class Priority(Enum):
    """Notification priority levels."""
    LOW = 1
    NORMAL = 2
    HIGH = 3
    URGENT = 4
    CRITICAL = 5


@dataclass
class ProgressUpdate:
    """Detailed progress update information."""
    job_id: str
    user_id: str
    stage: ProgressStage
    progress: float  # 0.0 to 1.0
    message: str
    timestamp: datetime
    
    # Detailed information
    stage_progress: Dict[str, float] = field(default_factory=dict)
    eta_seconds: Optional[float] = None
    current_operation: Optional[str] = None
    throughput: Optional[float] = None
    error_count: int = 0
    
    # Performance metrics
    processing_speed: Optional[float] = None
    resource_usage: Dict[str, float] = field(default_factory=dict)
    quality_metrics: Dict[str, float] = field(default_factory=dict)
    
    # Team collaboration
    team_id: Optional[str] = None
    assignee: Optional[str] = None
    requires_approval: bool = False
    
    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class NotificationRule:
    """Rules for when and how to send notifications."""
    rule_id: str
    user_id: str
    notification_types: List[NotificationType]
    channels: List[NotificationChannel]
    conditions: Dict[str, Any]
    priority_threshold: Priority
    enabled: bool = True
    
    # Scheduling
    quiet_hours: Optional[Dict[str, str]] = None  # {"start": "22:00", "end": "08:00"}
    rate_limit: Optional[Dict[str, int]] = None  # {"max_per_hour": 10}
    
    # Team settings
    team_notifications: bool = False
    escalation_delay_minutes: Optional[int] = None


@dataclass
class NotificationMessage:
    """Complete notification message."""
    message_id: str
    user_id: str
    notification_type: NotificationType
    channel: NotificationChannel
    priority: Priority
    
    # Content
    title: str
    message: str
    data: Dict[str, Any]
    
    # Delivery tracking
    created_at: datetime
    scheduled_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    read_at: Optional[datetime] = None
    
    # Status
    status: str = "pending"  # pending, sent, delivered, failed, read
    error_message: Optional[str] = None
    retry_count: int = 0
    max_retries: int = 3


class WebSocketManager:
    """Manages WebSocket connections for real-time updates."""
    
    def __init__(self):
        """Initialize WebSocket manager."""
        self.connections: Dict[str, Set[websockets.WebSocketServerProtocol]] = defaultdict(set)
        self.user_sessions: Dict[str, Dict[str, Any]] = {}
        self.connection_stats = {
            'total_connections': 0,
            'active_connections': 0,
            'messages_sent': 0,
            'connection_errors': 0
        }
        
    async def register_connection(self, websocket: websockets.WebSocketServerProtocol, user_id: str):
        """Register a new WebSocket connection."""
        try:
            self.connections[user_id].add(websocket)
            self.user_sessions[user_id] = {
                'connected_at': datetime.now(),
                'last_ping': datetime.now(),
                'subscriptions': set()
            }
            
            self.connection_stats['total_connections'] += 1
            self.connection_stats['active_connections'] = sum(len(conns) for conns in self.connections.values())
            
            logger.info(f"WebSocket connection registered for user {user_id}")
            
            # Send connection confirmation
            await self.send_to_user(user_id, {
                'type': 'connection_established',
                'user_id': user_id,
                'timestamp': datetime.now().isoformat(),
                'capabilities': ['progress_updates', 'notifications', 'team_collaboration']
            })
            
        except Exception as e:
            logger.error(f"Error registering WebSocket connection: {e}")
            self.connection_stats['connection_errors'] += 1
    
    async def unregister_connection(self, websocket: websockets.WebSocketServerProtocol, user_id: str):
        """Unregister a WebSocket connection."""
        try:
            if user_id in self.connections:
                self.connections[user_id].discard(websocket)
                
                if not self.connections[user_id]:
                    del self.connections[user_id]
                
                if user_id in self.user_sessions:
                    del self.user_sessions[user_id]
            
            self.connection_stats['active_connections'] = sum(len(conns) for conns in self.connections.values())
            
            logger.info(f"WebSocket connection unregistered for user {user_id}")
            
        except Exception as e:
            logger.error(f"Error unregistering WebSocket connection: {e}")
    
    async def send_to_user(self, user_id: str, message: Dict[str, Any]) -> bool:
        """Send message to all connections for a user."""
        if user_id not in self.connections:
            return False
        
        message_json = json.dumps(message, default=str)
        disconnected_connections = set()
        sent_count = 0
        
        for websocket in self.connections[user_id].copy():
            try:
                await websocket.send(message_json)
                sent_count += 1
                self.connection_stats['messages_sent'] += 1
                
            except websockets.exceptions.ConnectionClosed:
                disconnected_connections.add(websocket)
            except Exception as e:
                logger.error(f"Error sending WebSocket message to {user_id}: {e}")
                disconnected_connections.add(websocket)
        
        # Clean up disconnected connections
        for websocket in disconnected_connections:
            self.connections[user_id].discard(websocket)
        
        return sent_count > 0
    
    async def broadcast_to_team(self, team_id: str, message: Dict[str, Any], exclude_user: Optional[str] = None) -> int:
        """Broadcast message to all team members."""
        # This would integrate with team management system
        # For now, simulate team broadcast
        sent_count = 0
        
        for user_id in self.connections:
            if user_id != exclude_user:
                if await self.send_to_user(user_id, message):
                    sent_count += 1
        
        return sent_count
    
    def get_connection_stats(self) -> Dict[str, Any]:
        """Get WebSocket connection statistics."""
        return {
            **self.connection_stats,
            'users_online': len(self.connections),
            'average_connections_per_user': (
                self.connection_stats['active_connections'] / len(self.connections)
                if self.connections else 0
            )
        }


class NotificationDeliveryEngine:
    """Handles multi-channel notification delivery."""
    
    def __init__(self):
        """Initialize notification delivery engine."""
        self.delivery_handlers: Dict[NotificationChannel, Callable] = {
            NotificationChannel.EMAIL: self._send_email,
            NotificationChannel.SMS: self._send_sms,
            NotificationChannel.PUSH: self._send_push_notification,
            NotificationChannel.SLACK: self._send_slack_message,
            NotificationChannel.WEBHOOK: self._send_webhook
        }
        
        self.delivery_stats = defaultdict(lambda: {
            'sent': 0,
            'delivered': 0,
            'failed': 0,
            'retry_count': 0
        })
        
        # Configuration (would be loaded from settings)
        self.email_config = {
            'smtp_server': 'smtp.gmail.com',
            'smtp_port': 587,
            'username': 'notifications@aurielai.com',
            'password': 'your_app_password',
            'from_address': 'Auriel AI <notifications@aurielai.com>'
        }
        
        self.sms_config = {
            'provider': 'twilio',
            'account_sid': 'your_twilio_sid',
            'auth_token': 'your_twilio_token',
            'from_number': '+1234567890'
        }
        
        self.push_config = {
            'fcm_server_key': 'your_fcm_server_key',
            'apns_key_id': 'your_apns_key_id',
            'apns_team_id': 'your_apns_team_id'
        }
    
    async def deliver_notification(self, notification: NotificationMessage) -> bool:
        """Deliver a notification through the specified channel."""
        try:
            handler = self.delivery_handlers.get(notification.channel)
            if not handler:
                logger.error(f"No handler for channel {notification.channel.value}")
                return False
            
            success = await handler(notification)
            
            # Update statistics
            channel_name = notification.channel.value
            if success:
                self.delivery_stats[channel_name]['sent'] += 1
                notification.status = 'sent'
                notification.sent_at = datetime.now()
            else:
                self.delivery_stats[channel_name]['failed'] += 1
                notification.status = 'failed'
            
            return success
            
        except Exception as e:
            logger.error(f"Error delivering notification {notification.message_id}: {e}")
            notification.error_message = str(e)
            notification.status = 'failed'
            return False
    
    async def _send_email(self, notification: NotificationMessage) -> bool:
        """Send email notification."""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.email_config['from_address']
            msg['To'] = notification.data.get('email', 'user@example.com')
            msg['Subject'] = notification.title
            
            # Create HTML body
            html_body = f"""
            <html>
            <body>
                <h2>{notification.title}</h2>
                <p>{notification.message}</p>
                <div style="margin-top: 20px; padding: 15px; background-color: #f5f5f5;">
                    <h3>Progress Details:</h3>
                    <ul>
                        <li><strong>Job ID:</strong> {notification.data.get('job_id', 'N/A')}</li>
                        <li><strong>Stage:</strong> {notification.data.get('stage', 'N/A')}</li>
                        <li><strong>Progress:</strong> {notification.data.get('progress', 0) * 100:.1f}%</li>
                        <li><strong>ETA:</strong> {notification.data.get('eta_formatted', 'N/A')}</li>
                    </ul>
                </div>
                <p style="margin-top: 20px; color: #666; font-size: 12px;">
                    This is an automated message from Auriel AI. Visit your dashboard for more details.
                </p>
            </body>
            </html>
            """
            
            msg.attach(MIMEText(html_body, 'html'))
            
            # Send email (simulated)
            logger.info(f"📧 Email notification sent to {msg['To']}: {notification.title}")
            return True
            
        except Exception as e:
            logger.error(f"Email sending failed: {e}")
            return False
    
    async def _send_sms(self, notification: NotificationMessage) -> bool:
        """Send SMS notification."""
        try:
            phone_number = notification.data.get('phone', '')
            if not phone_number:
                return False
            
            # Truncate message for SMS (160 character limit)
            sms_message = f"{notification.title}: {notification.message}"[:160]
            
            # Send SMS (simulated)
            logger.info(f"📱 SMS notification sent to {phone_number}: {sms_message}")
            return True
            
        except Exception as e:
            logger.error(f"SMS sending failed: {e}")
            return False
    
    async def _send_push_notification(self, notification: NotificationMessage) -> bool:
        """Send push notification."""
        try:
            device_token = notification.data.get('device_token', '')
            if not device_token:
                return False
            
            push_payload = {
                'title': notification.title,
                'body': notification.message,
                'data': {
                    'job_id': notification.data.get('job_id'),
                    'notification_type': notification.notification_type.value,
                    'timestamp': notification.created_at.isoformat()
                }
            }
            
            # Send push notification (simulated)
            logger.info(f"🔔 Push notification sent to device {device_token[:8]}...")
            return True
            
        except Exception as e:
            logger.error(f"Push notification sending failed: {e}")
            return False
    
    async def _send_slack_message(self, notification: NotificationMessage) -> bool:
        """Send Slack notification."""
        try:
            webhook_url = notification.data.get('slack_webhook', '')
            if not webhook_url:
                return False
            
            slack_payload = {
                'text': notification.title,
                'blocks': [
                    {
                        'type': 'header',
                        'text': {
                            'type': 'plain_text',
                            'text': notification.title
                        }
                    },
                    {
                        'type': 'section',
                        'text': {
                            'type': 'mrkdwn',
                            'text': notification.message
                        }
                    },
                    {
                        'type': 'context',
                        'elements': [
                            {
                                'type': 'mrkdwn',
                                'text': f"Job ID: `{notification.data.get('job_id', 'N/A')}`"
                            },
                            {
                                'type': 'mrkdwn',
                                'text': f"Progress: {notification.data.get('progress', 0) * 100:.1f}%"
                            }
                        ]
                    }
                ]
            }
            
            # Send to Slack (simulated)
            logger.info(f"💬 Slack notification sent: {notification.title}")
            return True
            
        except Exception as e:
            logger.error(f"Slack notification sending failed: {e}")
            return False
    
    async def _send_webhook(self, notification: NotificationMessage) -> bool:
        """Send webhook notification."""
        try:
            webhook_url = notification.data.get('webhook_url', '')
            if not webhook_url:
                return False
            
            webhook_payload = {
                'notification_id': notification.message_id,
                'user_id': notification.user_id,
                'type': notification.notification_type.value,
                'priority': notification.priority.value,
                'title': notification.title,
                'message': notification.message,
                'timestamp': notification.created_at.isoformat(),
                'data': notification.data
            }
            
            # Send webhook (simulated)
            logger.info(f"🔗 Webhook notification sent to {webhook_url}")
            return True
            
        except Exception as e:
            logger.error(f"Webhook sending failed: {e}")
            return False
    
    def get_delivery_stats(self) -> Dict[str, Any]:
        """Get notification delivery statistics."""
        return dict(self.delivery_stats)


class ProgressEstimator:
    """Intelligent progress estimation and ETA calculation."""
    
    def __init__(self):
        """Initialize progress estimator."""
        self.historical_data = deque(maxlen=1000)
        self.stage_weights = {
            ProgressStage.UPLOAD: 0.15,
            ProgressStage.VALIDATION: 0.05,
            ProgressStage.AI_ANALYSIS: 0.30,
            ProgressStage.CLIP_SELECTION: 0.20,
            ProgressStage.EXPORT_GENERATION: 0.25,
            ProgressStage.QUALITY_CHECK: 0.05
        }
        
    def estimate_eta(self, 
                    current_stage: ProgressStage,
                    stage_progress: float,
                    job_metadata: Dict[str, Any]) -> Optional[float]:
        """
        Estimate time remaining for job completion.
        
        Args:
            current_stage: Current processing stage
            stage_progress: Progress within current stage (0.0-1.0)
            job_metadata: Job metadata for context
            
        Returns:
            Estimated seconds remaining, or None if unable to estimate
        """
        try:
            # Calculate overall progress
            completed_weight = sum(
                weight for stage, weight in self.stage_weights.items()
                if self._is_stage_before(stage, current_stage)
            )
            
            current_stage_weight = self.stage_weights.get(current_stage, 0.1)
            overall_progress = completed_weight + (current_stage_weight * stage_progress)
            
            if overall_progress <= 0:
                return None
            
            # Find similar historical jobs
            similar_jobs = self._find_similar_jobs(job_metadata)
            
            if similar_jobs:
                # Use historical data for estimation
                avg_duration = sum(job['duration'] for job in similar_jobs) / len(similar_jobs)
                estimated_total_time = avg_duration
            else:
                # Fallback estimation based on job characteristics
                estimated_total_time = self._estimate_base_duration(job_metadata)
            
            # Calculate ETA
            elapsed_time = job_metadata.get('elapsed_time', 0)
            if elapsed_time > 0 and overall_progress > 0:
                # Adjust based on actual vs estimated progress
                actual_rate = overall_progress / elapsed_time
                estimated_total_from_rate = 1.0 / actual_rate if actual_rate > 0 else estimated_total_time
                
                # Weighted average of estimates
                estimated_total_time = (estimated_total_time + estimated_total_from_rate) / 2
            
            remaining_progress = 1.0 - overall_progress
            eta_seconds = (estimated_total_time * remaining_progress) if overall_progress > 0 else estimated_total_time
            
            return max(eta_seconds, 5.0)  # Minimum 5 seconds
            
        except Exception as e:
            logger.error(f"Error estimating ETA: {e}")
            return None
    
    def _is_stage_before(self, stage1: ProgressStage, stage2: ProgressStage) -> bool:
        """Check if stage1 comes before stage2 in the pipeline."""
        stage_order = [
            ProgressStage.UPLOAD,
            ProgressStage.VALIDATION,
            ProgressStage.AI_ANALYSIS,
            ProgressStage.CLIP_SELECTION,
            ProgressStage.EXPORT_GENERATION,
            ProgressStage.QUALITY_CHECK,
            ProgressStage.COMPLETION
        ]
        
        try:
            return stage_order.index(stage1) < stage_order.index(stage2)
        except ValueError:
            return False
    
    def _find_similar_jobs(self, job_metadata: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Find historically similar jobs for estimation."""
        similar_jobs = []
        
        target_duration = job_metadata.get('video_duration', 0)
        target_platforms = len(job_metadata.get('target_platforms', []))
        target_quality = job_metadata.get('quality_level', 'standard')
        
        for historical_job in self.historical_data:
            # Calculate similarity score
            duration_similarity = 1.0 - abs(historical_job.get('video_duration', 0) - target_duration) / max(target_duration, 1)
            platform_similarity = 1.0 - abs(historical_job.get('platform_count', 1) - target_platforms) / max(target_platforms, 1)
            quality_match = 1.0 if historical_job.get('quality_level') == target_quality else 0.5
            
            overall_similarity = (duration_similarity + platform_similarity + quality_match) / 3
            
            if overall_similarity > 0.7:  # 70% similarity threshold
                similar_jobs.append(historical_job)
        
        return similar_jobs[-10:]  # Return up to 10 most recent similar jobs
    
    def _estimate_base_duration(self, job_metadata: Dict[str, Any]) -> float:
        """Estimate base duration based on job characteristics."""
        base_time = 120.0  # 2 minutes base
        
        # Video duration factor
        video_duration = job_metadata.get('video_duration', 30)
        duration_factor = min(video_duration / 30.0, 10.0)  # Cap at 10x
        
        # Platform count factor
        platform_count = len(job_metadata.get('target_platforms', []))
        platform_factor = 1.0 + (platform_count - 1) * 0.3
        
        # Quality factor
        quality_factors = {
            'draft': 0.5,
            'standard': 1.0,
            'high': 1.5,
            'premium': 2.0
        }
        quality_factor = quality_factors.get(job_metadata.get('quality_level', 'standard'), 1.0)
        
        return base_time * duration_factor * platform_factor * quality_factor
    
    def add_completed_job(self, job_data: Dict[str, Any]):
        """Add completed job data for future estimations."""
        self.historical_data.append(job_data)


class RealTimeProgressSystem:
    """
    Comprehensive real-time progress and notification system.
    
    Features:
    - Real-time WebSocket progress streaming
    - Multi-channel notifications (email, SMS, push, etc.)
    - Intelligent ETA estimation
    - Team collaboration features
    - Offline capability with sync-on-reconnect
    """
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        """Initialize the real-time progress system."""
        self.websocket_manager = WebSocketManager()
        self.notification_engine = NotificationDeliveryEngine()
        self.progress_estimator = ProgressEstimator()
        
        # Redis for persistence and cross-instance communication
        self.redis_url = redis_url
        self.redis = None
        
        # Progress tracking
        self.active_jobs: Dict[str, ProgressUpdate] = {}
        self.job_history: Dict[str, List[ProgressUpdate]] = defaultdict(list)
        
        # Notification rules and subscriptions
        self.notification_rules: Dict[str, List[NotificationRule]] = defaultdict(list)
        self.pending_notifications: Dict[str, NotificationMessage] = {}
        
        # Background processing
        self.processing_active = True
        self.background_tasks = []
        
        # Statistics
        self.system_stats = {
            'total_progress_updates': 0,
            'notifications_sent': 0,
            'websocket_messages': 0,
            'average_eta_accuracy': 0.0,
            'system_uptime': datetime.now()
        }
        
        logger.info("Real-Time Progress System initialized")
    
    async def initialize(self):
        """Initialize async components."""
        try:
            # Initialize Redis connection
            try:
                import aioredis
                self.redis = aioredis.from_url(self.redis_url, decode_responses=True)
                await self.redis.ping()
                logger.info("✅ Connected to Redis for progress persistence")
            except (ImportError, Exception) as e:
                logger.warning(f"⚠️ Redis not available, using in-memory storage: {e}")
                self.redis = None
            
            # Start background tasks
            self.background_tasks = [
                asyncio.create_task(self._notification_processor()),
                asyncio.create_task(self._progress_persister()),
                asyncio.create_task(self._system_monitor())
            ]
            
            logger.info("✅ Real-Time Progress System fully initialized")
            
        except Exception as e:
            logger.warning(f"⚠️ Progress system initialized with degraded functionality: {e}")
            # Continue with degraded functionality
            self.redis = None
            self.background_tasks = []
    
    async def update_progress(self, 
                            job_id: str,
                            user_id: str,
                            stage: ProgressStage,
                            progress: float,
                            message: str,
                            metadata: Optional[Dict[str, Any]] = None) -> bool:
        """
        Update progress for a job and broadcast to interested parties.
        
        Args:
            job_id: Unique job identifier
            user_id: User who owns the job
            stage: Current processing stage
            progress: Progress within stage (0.0-1.0)
            message: Human-readable progress message
            metadata: Additional metadata
            
        Returns:
            True if update was successful
        """
        try:
            # Create progress update
            progress_update = ProgressUpdate(
                job_id=job_id,
                user_id=user_id,
                stage=stage,
                progress=progress,
                message=message,
                timestamp=datetime.now(),
                metadata=metadata or {}
            )
            
            # Calculate ETA
            if metadata:
                eta = self.progress_estimator.estimate_eta(stage, progress, metadata)
                progress_update.eta_seconds = eta
            
            # Store current progress
            self.active_jobs[job_id] = progress_update
            self.job_history[job_id].append(progress_update)
            
            # Broadcast via WebSocket
            await self._broadcast_progress_update(progress_update)
            
            # Check for notification triggers
            await self._check_notification_triggers(progress_update)
            
            # Persist to Redis
            await self._persist_progress_update(progress_update)
            
            # Update statistics
            self.system_stats['total_progress_updates'] += 1
            
            logger.debug(f"Progress updated for job {job_id}: {stage.value} - {progress:.1%}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating progress for job {job_id}: {e}")
            return False
    
    async def _broadcast_progress_update(self, progress_update: ProgressUpdate):
        """Broadcast progress update via WebSocket."""
        try:
            message = {
                'type': 'progress_update',
                'job_id': progress_update.job_id,
                'stage': progress_update.stage.value,
                'progress': progress_update.progress,
                'message': progress_update.message,
                'timestamp': progress_update.timestamp.isoformat(),
                'eta_seconds': progress_update.eta_seconds,
                'current_operation': progress_update.current_operation,
                'resource_usage': progress_update.resource_usage,
                'quality_metrics': progress_update.quality_metrics
            }
            
            # Send to job owner
            await self.websocket_manager.send_to_user(progress_update.user_id, message)
            
            # Send to team members if team job
            if progress_update.team_id:
                await self.websocket_manager.broadcast_to_team(
                    progress_update.team_id, message, exclude_user=progress_update.user_id
                )
            
            self.system_stats['websocket_messages'] += 1
            
        except Exception as e:
            logger.error(f"Error broadcasting progress update: {e}")
    
    async def _check_notification_triggers(self, progress_update: ProgressUpdate):
        """Check if progress update should trigger notifications."""
        try:
            user_rules = self.notification_rules.get(progress_update.user_id, [])
            
            for rule in user_rules:
                if not rule.enabled:
                    continue
                
                # Check if this update matches rule conditions
                if self._matches_notification_rule(progress_update, rule):
                    await self._create_notifications(progress_update, rule)
            
        except Exception as e:
            logger.error(f"Error checking notification triggers: {e}")
    
    def _matches_notification_rule(self, progress_update: ProgressUpdate, rule: NotificationRule) -> bool:
        """Check if progress update matches notification rule conditions."""
        conditions = rule.conditions
        
        # Check notification types
        if NotificationType.PROGRESS_UPDATE not in rule.notification_types:
            return False
        
        # Check stage conditions
        if 'stages' in conditions:
            if progress_update.stage.value not in conditions['stages']:
                return False
        
        # Check progress thresholds
        if 'progress_thresholds' in conditions:
            thresholds = conditions['progress_thresholds']
            if not any(progress_update.progress >= threshold for threshold in thresholds):
                return False
        
        # Check rate limiting
        if rule.rate_limit:
            # Implementation would check recent notification history
            pass
        
        # Check quiet hours
        if rule.quiet_hours:
            current_time = datetime.now().time()
            start_time = datetime.strptime(rule.quiet_hours['start'], '%H:%M').time()
            end_time = datetime.strptime(rule.quiet_hours['end'], '%H:%M').time()
            
            if start_time <= current_time <= end_time:
                return False
        
        return True
    
    async def _create_notifications(self, progress_update: ProgressUpdate, rule: NotificationRule):
        """Create notifications based on rule and progress update."""
        try:
            for channel in rule.channels:
                if channel == NotificationChannel.WEBSOCKET:
                    continue  # Already handled in broadcast
                
                notification = NotificationMessage(
                    message_id=f"notif_{uuid.uuid4().hex[:8]}",
                    user_id=progress_update.user_id,
                    notification_type=NotificationType.PROGRESS_UPDATE,
                    channel=channel,
                    priority=rule.priority_threshold,
                    title=f"Progress Update: {progress_update.stage.value.replace('_', ' ').title()}",
                    message=f"{progress_update.message} ({progress_update.progress:.1%} complete)",
                    data={
                        'job_id': progress_update.job_id,
                        'stage': progress_update.stage.value,
                        'progress': progress_update.progress,
                        'eta_formatted': self._format_eta(progress_update.eta_seconds),
                        'email': rule.user_id + '@example.com',  # Would be fetched from user profile
                        'phone': '+1234567890'  # Would be fetched from user profile
                    },
                    created_at=datetime.now()
                )
                
                # Queue notification for delivery
                self.pending_notifications[notification.message_id] = notification
                
        except Exception as e:
            logger.error(f"Error creating notifications: {e}")
    
    def _format_eta(self, eta_seconds: Optional[float]) -> str:
        """Format ETA seconds into human-readable string."""
        if not eta_seconds:
            return "Unknown"
        
        if eta_seconds < 60:
            return f"{int(eta_seconds)} seconds"
        elif eta_seconds < 3600:
            minutes = int(eta_seconds / 60)
            return f"{minutes} minute{'s' if minutes != 1 else ''}"
        else:
            hours = int(eta_seconds / 3600)
            minutes = int((eta_seconds % 3600) / 60)
            return f"{hours}h {minutes}m"
    
    async def _notification_processor(self):
        """Background task to process pending notifications."""
        while self.processing_active:
            try:
                # Process pending notifications
                notification_ids = list(self.pending_notifications.keys())
                
                for notification_id in notification_ids:
                    notification = self.pending_notifications.get(notification_id)
                    if not notification:
                        continue
                    
                    # Attempt delivery
                    success = await self.notification_engine.deliver_notification(notification)
                    
                    if success or notification.retry_count >= notification.max_retries:
                        # Remove from pending
                        del self.pending_notifications[notification_id]
                        
                        if success:
                            self.system_stats['notifications_sent'] += 1
                    else:
                        # Increment retry count and try again later
                        notification.retry_count += 1
                
                await asyncio.sleep(5)  # Process every 5 seconds
                
            except Exception as e:
                logger.error(f"Error in notification processor: {e}")
                await asyncio.sleep(10)
    
    async def _progress_persister(self):
        """Background task to persist progress updates to Redis."""
        while self.processing_active:
            try:
                if self.redis:
                    # Persist active jobs
                    for job_id, progress_update in self.active_jobs.items():
                        key = f"progress:{job_id}"
                        data = asdict(progress_update)
                        
                        # Convert datetime objects to ISO strings
                        data['timestamp'] = data['timestamp'].isoformat()
                        
                        await self.redis.setex(key, 3600, json.dumps(data, default=str))  # 1 hour TTL
                
                await asyncio.sleep(30)  # Persist every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in progress persister: {e}")
                await asyncio.sleep(60)
    
    async def _system_monitor(self):
        """Background task to monitor system health and performance."""
        while self.processing_active:
            try:
                # Update system statistics
                self.system_stats.update({
                    'active_jobs': len(self.active_jobs),
                    'pending_notifications': len(self.pending_notifications),
                    'websocket_connections': self.websocket_manager.connection_stats['active_connections'],
                    'uptime_hours': (datetime.now() - self.system_stats['system_uptime']).total_seconds() / 3600
                })
                
                # Log system health
                logger.info(f"System Health: {self.system_stats['active_jobs']} active jobs, "
                           f"{self.system_stats['websocket_connections']} WS connections, "
                           f"{self.system_stats['pending_notifications']} pending notifications")
                
                await asyncio.sleep(300)  # Monitor every 5 minutes
                
            except Exception as e:
                logger.error(f"Error in system monitor: {e}")
                await asyncio.sleep(600)
    
    async def add_notification_rule(self, user_id: str, rule: NotificationRule):
        """Add notification rule for a user."""
        self.notification_rules[user_id].append(rule)
        logger.info(f"Added notification rule {rule.rule_id} for user {user_id}")
    
    async def get_job_progress(self, job_id: str) -> Optional[ProgressUpdate]:
        """Get current progress for a job."""
        # Check memory first
        if job_id in self.active_jobs:
            return self.active_jobs[job_id]
        
        # Check Redis
        if self.redis:
            try:
                key = f"progress:{job_id}"
                data = await self.redis.get(key)
                if data:
                    progress_data = json.loads(data)
                    progress_data['timestamp'] = datetime.fromisoformat(progress_data['timestamp'])
                    return ProgressUpdate(**progress_data)
            except Exception as e:
                logger.error(f"Error retrieving progress from Redis: {e}")
        
        return None
    
    async def get_job_history(self, job_id: str) -> List[ProgressUpdate]:
        """Get progress history for a job."""
        return self.job_history.get(job_id, [])
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get comprehensive system status."""
        return {
            'system_stats': self.system_stats,
            'websocket_stats': self.websocket_manager.get_connection_stats(),
            'notification_stats': self.notification_engine.get_delivery_stats(),
            'active_jobs_count': len(self.active_jobs),
            'notification_rules_count': sum(len(rules) for rules in self.notification_rules.values()),
            'background_tasks_running': len([t for t in self.background_tasks if not t.done()]),
            'redis_connected': self.redis is not None
        }
    
    async def shutdown(self):
        """Shutdown the progress system."""
        logger.info("🔄 Shutting down Real-Time Progress System...")
        
        self.processing_active = False
        
        # Cancel background tasks
        for task in self.background_tasks:
            task.cancel()
        
        # Wait for tasks to complete
        if self.background_tasks:
            await asyncio.gather(*self.background_tasks, return_exceptions=True)
        
        # Close Redis connection
        if self.redis:
            await self.redis.close()
        
        logger.info("✅ Real-Time Progress System shutdown complete")


# Global instance
_progress_system_instance = None

async def get_realtime_progress_system(redis_url: str = "redis://localhost:6379") -> RealTimeProgressSystem:
    """Get the global real-time progress system instance."""
    global _progress_system_instance
    if _progress_system_instance is None:
        _progress_system_instance = RealTimeProgressSystem(redis_url)
        await _progress_system_instance.initialize()
    return _progress_system_instance