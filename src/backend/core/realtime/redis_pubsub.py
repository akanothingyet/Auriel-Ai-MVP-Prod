"""
Redis Pub/Sub Implementation for Real-time Features in Auriel AI
Provides real-time event broadcasting, notifications, and live updates
"""

import redis
import json
import asyncio
import threading
from typing import Dict, Any, Callable, List, Optional, Set
from dataclasses import dataclass, asdict
from datetime import datetime
from enum import Enum
import logging
from abc import ABC, abstractmethod
import time
import uuid

logger = logging.getLogger(__name__)


class EventType(Enum):
    """Types of real-time events"""
    # Video processing events
    VIDEO_UPLOAD_STARTED = "video.upload.started"
    VIDEO_PROCESSING_PROGRESS = "video.processing.progress"
    VIDEO_PROCESSING_COMPLETED = "video.processing.completed"
    VIDEO_PROCESSING_FAILED = "video.processing.failed"
    
    # Pattern detection events
    PATTERN_DETECTED = "pattern.detected"
    PATTERN_ANALYSIS_COMPLETED = "pattern.analysis.completed"
    
    # User activity events
    USER_ONLINE = "user.online"
    USER_OFFLINE = "user.offline"
    USER_ACTIVITY = "user.activity"
    
    # System events
    SYSTEM_ALERT = "system.alert"
    SYSTEM_METRIC = "system.metric"
    JOB_STATUS_CHANGED = "job.status.changed"
    
    # Collaboration events
    PROJECT_UPDATED = "project.updated"
    COMMENT_ADDED = "comment.added"
    
    # Analytics events
    ANALYTICS_UPDATE = "analytics.update"
    PERFORMANCE_MILESTONE = "performance.milestone"


@dataclass
class Event:
    """Real-time event structure"""
    id: str
    type: EventType
    timestamp: float
    user_id: Optional[str]
    data: Dict[str, Any]
    target_users: Optional[List[str]] = None  # Specific users to notify
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "type": self.type.value,
            "timestamp": self.timestamp,
            "user_id": self.user_id,
            "data": self.data,
            "target_users": self.target_users
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Event':
        return cls(
            id=data["id"],
            type=EventType(data["type"]),
            timestamp=data["timestamp"],
            user_id=data.get("user_id"),
            data=data["data"],
            target_users=data.get("target_users")
        )


class EventHandler(ABC):
    """Abstract base class for event handlers"""
    
    @abstractmethod
    async def handle(self, event: Event) -> None:
        """Handle an event"""
        pass


class RedisPubSubManager:
    """Manages Redis pub/sub for real-time features"""
    
    def __init__(self,
                 redis_client: redis.Redis,
                 channel_prefix: str = "auriel",
                 enable_persistence: bool = True,
                 event_ttl: int = 3600):
        """
        Initialize pub/sub manager
        
        Args:
            redis_client: Redis client instance
            channel_prefix: Prefix for channel names
            enable_persistence: Store events for offline users
            event_ttl: TTL for persisted events
        """
        self.redis = redis_client
        self.channel_prefix = channel_prefix
        self.enable_persistence = enable_persistence
        self.event_ttl = event_ttl
        
        # Event handlers
        self.handlers: Dict[EventType, List[EventHandler]] = {}
        
        # Active subscriptions
        self.subscriptions: Dict[str, redis.client.PubSub] = {}
        
        # User presence tracking
        self.online_users: Set[str] = set()
        
        # Start background tasks
        self._start_background_tasks()
    
    def _get_channel_name(self, channel: str) -> str:
        """Get full channel name with prefix"""
        return f"{self.channel_prefix}:{channel}"
    
    def _get_user_channel(self, user_id: str) -> str:
        """Get user-specific channel name"""
        return self._get_channel_name(f"user:{user_id}")
    
    def _get_event_key(self, user_id: str) -> str:
        """Get Redis key for user's event queue"""
        return f"events:queue:{user_id}"
    
    def publish_event(self, event: Event) -> int:
        """
        Publish an event to appropriate channels
        
        Returns:
            Number of subscribers that received the event
        """
        event_data = json.dumps(event.to_dict())
        subscribers = 0
        
        # Publish to event type channel
        channel = self._get_channel_name(event.type.value)
        subscribers += self.redis.publish(channel, event_data)
        
        # Publish to user-specific channels if specified
        if event.target_users:
            for user_id in event.target_users:
                user_channel = self._get_user_channel(user_id)
                subscribers += self.redis.publish(user_channel, event_data)
                
                # Persist for offline users
                if self.enable_persistence and user_id not in self.online_users:
                    self._persist_event_for_user(user_id, event)
        
        # Publish to global channel
        global_channel = self._get_channel_name("global")
        subscribers += self.redis.publish(global_channel, event_data)
        
        # Log event
        logger.info(f"Published event {event.id} to {subscribers} subscribers")
        
        # Track event metrics
        self._track_event_metrics(event)
        
        return subscribers
    
    def _persist_event_for_user(self, user_id: str, event: Event):
        """Persist event for offline user"""
        event_key = self._get_event_key(user_id)
        
        # Add to user's event queue
        self.redis.zadd(
            event_key,
            {json.dumps(event.to_dict()): event.timestamp}
        )
        
        # Set TTL
        self.redis.expire(event_key, self.event_ttl)
        
        # Limit queue size
        self.redis.zremrangebyrank(event_key, 0, -101)  # Keep last 100 events
    
    def get_persisted_events(self, user_id: str, since_timestamp: float = 0) -> List[Event]:
        """Get persisted events for user"""
        event_key = self._get_event_key(user_id)
        
        # Get events since timestamp
        event_data = self.redis.zrangebyscore(
            event_key,
            since_timestamp,
            '+inf'
        )
        
        events = []
        for data in event_data:
            try:
                event_dict = json.loads(data)
                events.append(Event.from_dict(event_dict))
            except Exception as e:
                logger.error(f"Error parsing persisted event: {e}")
        
        # Clear retrieved events
        if events:
            self.redis.zremrangebyscore(event_key, since_timestamp, '+inf')
        
        return events
    
    def subscribe_to_events(self,
                           event_types: List[EventType],
                           handler: EventHandler,
                           user_id: Optional[str] = None) -> str:
        """
        Subscribe to specific event types
        
        Returns:
            Subscription ID
        """
        subscription_id = str(uuid.uuid4())
        
        # Create pubsub instance
        pubsub = self.redis.pubsub()
        
        # Subscribe to channels
        channels = []
        for event_type in event_types:
            channel = self._get_channel_name(event_type.value)
            channels.append(channel)
        
        # Add user channel if specified
        if user_id:
            user_channel = self._get_user_channel(user_id)
            channels.append(user_channel)
        
        pubsub.subscribe(*channels)
        
        # Store subscription
        self.subscriptions[subscription_id] = pubsub
        
        # Register handler
        for event_type in event_types:
            if event_type not in self.handlers:
                self.handlers[event_type] = []
            self.handlers[event_type].append(handler)
        
        # Start listening
        self._start_subscription_listener(subscription_id, pubsub, handler)
        
        logger.info(f"Created subscription {subscription_id} for {len(event_types)} event types")
        
        return subscription_id
    
    def _start_subscription_listener(self,
                                   subscription_id: str,
                                   pubsub: redis.client.PubSub,
                                   handler: EventHandler):
        """Start background listener for subscription"""
        def listen():
            try:
                for message in pubsub.listen():
                    if message['type'] == 'message':
                        try:
                            event_dict = json.loads(message['data'])
                            event = Event.from_dict(event_dict)
                            
                            # Run handler
                            asyncio.run(handler.handle(event))
                            
                        except Exception as e:
                            logger.error(f"Error handling event: {e}")
                            
            except Exception as e:
                logger.error(f"Subscription {subscription_id} error: {e}")
            finally:
                # Cleanup
                self.unsubscribe(subscription_id)
        
        # Start in background thread
        thread = threading.Thread(target=listen, daemon=True)
        thread.start()
    
    def unsubscribe(self, subscription_id: str):
        """Unsubscribe from events"""
        if subscription_id in self.subscriptions:
            pubsub = self.subscriptions[subscription_id]
            pubsub.unsubscribe()
            pubsub.close()
            del self.subscriptions[subscription_id]
            logger.info(f"Unsubscribed {subscription_id}")
    
    def broadcast_video_progress(self,
                               video_id: str,
                               user_id: str,
                               progress: float,
                               stage: str,
                               eta_seconds: Optional[int] = None):
        """Broadcast video processing progress"""
        event = Event(
            id=str(uuid.uuid4()),
            type=EventType.VIDEO_PROCESSING_PROGRESS,
            timestamp=time.time(),
            user_id=user_id,
            data={
                "video_id": video_id,
                "progress": progress,
                "stage": stage,
                "eta_seconds": eta_seconds
            },
            target_users=[user_id]
        )
        
        self.publish_event(event)
    
    def broadcast_pattern_detected(self,
                                 video_id: str,
                                 pattern_id: str,
                                 pattern_name: str,
                                 confidence: float,
                                 timestamp_start: float,
                                 timestamp_end: float,
                                 user_id: str):
        """Broadcast pattern detection event"""
        event = Event(
            id=str(uuid.uuid4()),
            type=EventType.PATTERN_DETECTED,
            timestamp=time.time(),
            user_id=user_id,
            data={
                "video_id": video_id,
                "pattern_id": pattern_id,
                "pattern_name": pattern_name,
                "confidence": confidence,
                "timestamp_start": timestamp_start,
                "timestamp_end": timestamp_end
            },
            target_users=[user_id]
        )
        
        self.publish_event(event)
    
    def broadcast_system_alert(self,
                             alert_level: str,
                             message: str,
                             details: Optional[Dict[str, Any]] = None,
                             target_users: Optional[List[str]] = None):
        """Broadcast system alert"""
        event = Event(
            id=str(uuid.uuid4()),
            type=EventType.SYSTEM_ALERT,
            timestamp=time.time(),
            user_id=None,
            data={
                "alert_level": alert_level,
                "message": message,
                "details": details or {}
            },
            target_users=target_users
        )
        
        self.publish_event(event)
    
    def set_user_online(self, user_id: str):
        """Mark user as online"""
        self.online_users.add(user_id)
        
        # Store in Redis for distributed tracking
        self.redis.sadd("users:online", user_id)
        self.redis.setex(f"user:online:{user_id}", 300, "1")  # 5 min TTL
        
        # Broadcast online event
        event = Event(
            id=str(uuid.uuid4()),
            type=EventType.USER_ONLINE,
            timestamp=time.time(),
            user_id=user_id,
            data={"status": "online"}
        )
        
        self.publish_event(event)
    
    def set_user_offline(self, user_id: str):
        """Mark user as offline"""
        self.online_users.discard(user_id)
        
        # Remove from Redis
        self.redis.srem("users:online", user_id)
        self.redis.delete(f"user:online:{user_id}")
        
        # Broadcast offline event
        event = Event(
            id=str(uuid.uuid4()),
            type=EventType.USER_OFFLINE,
            timestamp=time.time(),
            user_id=user_id,
            data={"status": "offline"}
        )
        
        self.publish_event(event)
    
    def get_online_users(self) -> Set[str]:
        """Get set of online users"""
        return set(self.redis.smembers("users:online"))
    
    def _track_event_metrics(self, event: Event):
        """Track event metrics"""
        # Increment counters
        self.redis.hincrby("events:stats", "total", 1)
        self.redis.hincrby("events:stats", event.type.value, 1)
        
        # Track by hour
        hour_key = datetime.fromtimestamp(event.timestamp).strftime("%Y-%m-%d-%H")
        self.redis.hincrby(f"events:hourly:{hour_key}", event.type.value, 1)
        self.redis.expire(f"events:hourly:{hour_key}", 86400 * 7)  # 7 days
    
    def get_event_stats(self) -> Dict[str, Any]:
        """Get event statistics"""
        stats = self.redis.hgetall("events:stats")
        return {k: int(v) for k, v in stats.items()}
    
    def _start_background_tasks(self):
        """Start background maintenance tasks"""
        def heartbeat():
            """Update online user heartbeats"""
            while True:
                try:
                    # Update heartbeats for online users
                    for user_id in list(self.online_users):
                        self.redis.setex(f"user:online:{user_id}", 300, "1")
                    
                    # Clean up stale online users
                    redis_online = self.get_online_users()
                    for user_id in redis_online:
                        if not self.redis.exists(f"user:online:{user_id}"):
                            self.set_user_offline(user_id)
                    
                    time.sleep(60)  # Run every minute
                    
                except Exception as e:
                    logger.error(f"Heartbeat error: {e}")
                    time.sleep(60)
        
        # Start heartbeat thread
        thread = threading.Thread(target=heartbeat, daemon=True)
        thread.start()


# Example event handlers
class VideoProgressHandler(EventHandler):
    """Handles video processing progress events"""
    
    async def handle(self, event: Event) -> None:
        if event.type == EventType.VIDEO_PROCESSING_PROGRESS:
            logger.info(f"Video {event.data['video_id']} progress: {event.data['progress']}%")
            # Update UI, send notifications, etc.


class SystemAlertHandler(EventHandler):
    """Handles system alerts"""
    
    async def handle(self, event: Event) -> None:
        if event.type == EventType.SYSTEM_ALERT:
            logger.warning(f"System alert: {event.data['message']}")