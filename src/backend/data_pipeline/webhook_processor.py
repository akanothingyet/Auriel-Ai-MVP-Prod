"""
Webhook Processing Engine for Auriel AI MVP
Handles webhook events from various platforms and processes them into the data pipeline
"""

import os
import json
import logging
import asyncio
import hmac
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Callable
import uuid
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
import base64
from urllib.parse import urlparse, parse_qs

try:
    from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
    from fastapi.responses import JSONResponse
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    logging.warning("FastAPI not available - webhook server functionality limited")

try:
    import aiohttp
    AIOHTTP_AVAILABLE = True
except ImportError:
    AIOHTTP_AVAILABLE = False
    logging.warning("aiohttp not available - webhook client functionality limited")


class WebhookEventType(Enum):
    VIDEO_UPLOADED = "video_uploaded"
    VIDEO_UPDATED = "video_updated"
    VIDEO_DELETED = "video_deleted"
    USER_SUBSCRIBED = "user_subscribed"
    USER_UNSUBSCRIBED = "user_unsubscribed"
    COMMENT_ADDED = "comment_added"
    LIKE_ADDED = "like_added"
    VIEW_COUNTED = "view_counted"
    LIVE_STREAM_START = "live_stream_start"
    LIVE_STREAM_END = "live_stream_end"


class PlatformWebhookType(Enum):
    YOUTUBE_PUBSUBHUBBUB = "youtube_pubsubhubbub"
    YOUTUBE_API_WEBHOOK = "youtube_api_webhook"
    TIKTOK_WEBHOOK = "tiktok_webhook"
    INSTAGRAM_WEBHOOK = "instagram_webhook"
    TWITTER_WEBHOOK = "twitter_webhook"
    CUSTOM_WEBHOOK = "custom_webhook"


@dataclass
class WebhookEvent:
    """Standardized webhook event data structure"""
    event_id: str
    event_type: WebhookEventType
    platform: str
    platform_webhook_type: PlatformWebhookType
    timestamp: datetime
    payload: Dict[str, Any]
    headers: Dict[str, str]
    source_ip: str
    verified: bool = False
    processed: bool = False
    retry_count: int = 0
    error_message: Optional[str] = None
    processing_result: Optional[Dict] = None


@dataclass
class WebhookEndpoint:
    """Webhook endpoint configuration"""
    endpoint_id: str
    platform: str
    webhook_type: PlatformWebhookType
    url_path: str
    secret_key: Optional[str] = None
    verification_method: str = "hmac_sha256"
    enabled: bool = True
    rate_limit_per_minute: int = 100
    max_payload_size_mb: int = 10


class WebhookProcessor:
    """
    Comprehensive webhook processing engine that handles webhook events
    from various platforms and processes them into the Auriel AI data pipeline
    """
    
    def __init__(self, database_client=None, cache_client=None, 
                 video_metadata_extractor=None, platform_api_integrator=None):
        """
        Initialize the webhook processor
        
        Args:
            database_client: Database client for storing events
            cache_client: Redis cache client for rate limiting and caching
            video_metadata_extractor: Video metadata extraction service
            platform_api_integrator: Platform API integration service
        """
        self.db = database_client
        self.cache = cache_client
        self.video_extractor = video_metadata_extractor
        self.platform_api = platform_api_integrator
        self.logger = logging.getLogger(__name__)
        
        # Webhook endpoint configurations
        self.webhook_endpoints: Dict[str, WebhookEndpoint] = {}
        
        # Event handlers registry
        self.event_handlers: Dict[WebhookEventType, List[Callable]] = {}
        
        # Processing queue for async event handling
        self.processing_queue = asyncio.Queue()
        self.worker_tasks = []
        
        # Rate limiting tracking
        self.rate_limit_tracking = {}
        
        # Processing statistics
        self.processing_stats = {
            'total_events_received': 0,
            'total_events_processed': 0,
            'total_events_failed': 0,
            'events_by_platform': {},
            'events_by_type': {},
            'verification_failures': 0,
            'rate_limit_hits': 0,
            'average_processing_time': 0.0
        }
        
        # Retry configuration
        self.retry_config = {
            'max_retries': 3,
            'retry_delays': [1, 5, 15],  # seconds
            'exponential_backoff': True
        }
        
        # Initialize FastAPI app if available
        if FASTAPI_AVAILABLE:
            self.app = FastAPI(title="Auriel AI Webhook Processor")
            self._setup_webhook_routes()
        else:
            self.app = None
            self.logger.warning("FastAPI not available - webhook server disabled")
    
    def register_webhook_endpoint(self, endpoint: WebhookEndpoint) -> bool:
        """
        Register a new webhook endpoint
        
        Args:
            endpoint: Webhook endpoint configuration
            
        Returns:
            Success status
        """
        try:
            self.webhook_endpoints[endpoint.endpoint_id] = endpoint
            
            # Initialize rate limiting tracking
            self.rate_limit_tracking[endpoint.endpoint_id] = {
                'requests': [],
                'last_cleanup': datetime.now()
            }
            
            self.logger.info(f"Registered webhook endpoint: {endpoint.endpoint_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error registering webhook endpoint: {e}")
            return False
    
    def register_event_handler(self, event_type: WebhookEventType, 
                             handler: Callable[[WebhookEvent], None]) -> None:
        """
        Register an event handler for specific webhook event types
        
        Args:
            event_type: Type of webhook event to handle
            handler: Async function to handle the event
        """
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        
        self.event_handlers[event_type].append(handler)
        self.logger.info(f"Registered handler for event type: {event_type.value}")
    
    async def start_processing_workers(self, num_workers: int = 3) -> None:
        """
        Start background workers to process webhook events
        
        Args:
            num_workers: Number of worker tasks to start
        """
        for i in range(num_workers):
            worker_task = asyncio.create_task(self._process_webhook_events())
            self.worker_tasks.append(worker_task)
            
        self.logger.info(f"Started {num_workers} webhook processing workers")
    
    async def stop_processing_workers(self) -> None:
        """Stop all background processing workers"""
        for task in self.worker_tasks:
            task.cancel()
        
        await asyncio.gather(*self.worker_tasks, return_exceptions=True)
        self.worker_tasks.clear()
        self.logger.info("Stopped all webhook processing workers")
    
    async def process_webhook(self, endpoint_id: str, request_data: Dict[str, Any],
                            headers: Dict[str, str], source_ip: str) -> Dict[str, Any]:
        """
        Process an incoming webhook request
        
        Args:
            endpoint_id: ID of the webhook endpoint
            request_data: Webhook payload data
            headers: HTTP headers from the request
            source_ip: Source IP address
            
        Returns:
            Processing result dictionary
        """
        start_time = datetime.now()
        
        try:
            # Get endpoint configuration
            if endpoint_id not in self.webhook_endpoints:
                raise ValueError(f"Unknown webhook endpoint: {endpoint_id}")
            
            endpoint = self.webhook_endpoints[endpoint_id]
            
            # Check if endpoint is enabled
            if not endpoint.enabled:
                raise ValueError(f"Webhook endpoint disabled: {endpoint_id}")
            
            # Check rate limits
            if not await self._check_rate_limit(endpoint_id):
                self.processing_stats['rate_limit_hits'] += 1
                raise ValueError("Rate limit exceeded")
            
            # Verify webhook authenticity
            verified = await self._verify_webhook(endpoint, request_data, headers)
            
            # Parse webhook event
            webhook_event = await self._parse_webhook_event(
                endpoint, request_data, headers, source_ip, verified
            )
            
            # Add to processing queue
            await self.processing_queue.put(webhook_event)
            
            # Update statistics
            self.processing_stats['total_events_received'] += 1
            platform = webhook_event.platform
            event_type = webhook_event.event_type.value
            
            if platform not in self.processing_stats['events_by_platform']:
                self.processing_stats['events_by_platform'][platform] = 0
            self.processing_stats['events_by_platform'][platform] += 1
            
            if event_type not in self.processing_stats['events_by_type']:
                self.processing_stats['events_by_type'][event_type] = 0
            self.processing_stats['events_by_type'][event_type] += 1
            
            processing_time = (datetime.now() - start_time).total_seconds()
            
            return {
                'status': 'accepted',
                'event_id': webhook_event.event_id,
                'verified': verified,
                'processing_time_ms': processing_time * 1000,
                'queued_for_processing': True
            }
            
        except Exception as e:
            self.logger.error(f"Error processing webhook from {endpoint_id}: {e}")
            return {
                'status': 'error',
                'error': str(e),
                'processing_time_ms': (datetime.now() - start_time).total_seconds() * 1000
            }
    
    async def _process_webhook_events(self) -> None:
        """Background worker to process webhook events from the queue"""
        while True:
            try:
                # Get event from queue with timeout
                webhook_event = await asyncio.wait_for(
                    self.processing_queue.get(), timeout=1.0
                )
                
                await self._handle_webhook_event(webhook_event)
                
            except asyncio.TimeoutError:
                # No events in queue, continue
                continue
            except Exception as e:
                self.logger.error(f"Error in webhook event processing worker: {e}")
                await asyncio.sleep(1)
    
    async def _handle_webhook_event(self, event: WebhookEvent) -> None:
        """
        Handle a single webhook event
        
        Args:
            event: Webhook event to process
        """
        start_time = datetime.now()
        
        try:
            # Log event processing start
            self.logger.info(f"Processing webhook event {event.event_id} of type {event.event_type.value}")
            
            # Platform-specific event processing
            if event.platform_webhook_type == PlatformWebhookType.YOUTUBE_PUBSUBHUBBUB:
                await self._handle_youtube_pubsubhubbub_event(event)
            elif event.platform_webhook_type == PlatformWebhookType.TIKTOK_WEBHOOK:
                await self._handle_tiktok_webhook_event(event)
            elif event.platform_webhook_type == PlatformWebhookType.INSTAGRAM_WEBHOOK:
                await self._handle_instagram_webhook_event(event)
            else:
                await self._handle_generic_webhook_event(event)
            
            # Call registered event handlers
            if event.event_type in self.event_handlers:
                for handler in self.event_handlers[event.event_type]:
                    try:
                        await handler(event)
                    except Exception as e:
                        self.logger.error(f"Event handler failed: {e}")
            
            # Mark event as processed
            event.processed = True
            event.processing_result = {
                'status': 'success',
                'processing_time_seconds': (datetime.now() - start_time).total_seconds()
            }
            
            # Store in database
            if self.db:
                await self._store_webhook_event(event)
            
            self.processing_stats['total_events_processed'] += 1
            
            # Update average processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            current_avg = self.processing_stats['average_processing_time']
            total_processed = self.processing_stats['total_events_processed']
            self.processing_stats['average_processing_time'] = (
                (current_avg * (total_processed - 1) + processing_time) / total_processed
            )
            
        except Exception as e:
            self.logger.error(f"Error handling webhook event {event.event_id}: {e}")
            
            # Handle retry logic
            if event.retry_count < self.retry_config['max_retries']:
                event.retry_count += 1
                event.error_message = str(e)
                
                # Calculate retry delay
                if self.retry_config['exponential_backoff']:
                    delay = self.retry_config['retry_delays'][min(event.retry_count - 1, 
                                                                len(self.retry_config['retry_delays']) - 1)]
                else:
                    delay = self.retry_config['retry_delays'][0]
                
                self.logger.info(f"Scheduling retry {event.retry_count} for event {event.event_id} in {delay}s")
                
                # Schedule retry
                asyncio.create_task(self._schedule_retry(event, delay))
            else:
                # Max retries exceeded
                event.processed = True
                event.processing_result = {
                    'status': 'failed',
                    'error': str(e),
                    'retry_count': event.retry_count
                }
                
                if self.db:
                    await self._store_webhook_event(event)
                
                self.processing_stats['total_events_failed'] += 1
    
    async def _schedule_retry(self, event: WebhookEvent, delay: int) -> None:
        """Schedule a retry for a failed webhook event"""
        await asyncio.sleep(delay)
        await self.processing_queue.put(event)
    
    # Platform-specific event handlers
    async def _handle_youtube_pubsubhubbub_event(self, event: WebhookEvent) -> None:
        """Handle YouTube PubSubHubbub webhook events"""
        try:
            # Parse Atom feed format
            payload = event.payload
            
            if 'feed' in payload and 'entry' in payload['feed']:
                entry = payload['feed']['entry']
                
                # Extract video information
                video_id = entry.get('yt:videoId')
                channel_id = entry.get('yt:channelId')
                
                if video_id and self.platform_api:
                    # Fetch detailed video metadata using Platform API
                    from .platform_api_integrator import PlatformType
                    videos = await self.platform_api.fetch_videos_by_query(
                        PlatformType.YOUTUBE, 
                        f"id:{video_id}", 
                        max_results=1
                    )
                    
                    if videos:
                        video_metadata = videos[0]
                        
                        # Store video metadata in database
                        if self.db:
                            await self.db.store_video_metadata(video_metadata.__dict__)
                        
                        # Extract additional metadata if video file is accessible
                        if self.video_extractor and video_metadata.url:
                            try:
                                # This would require downloading the video first
                                # Implementation depends on your video download strategy
                                pass
                            except Exception as e:
                                self.logger.warning(f"Could not extract metadata for video {video_id}: {e}")
            
        except Exception as e:
            self.logger.error(f"Error handling YouTube PubSubHubbub event: {e}")
            raise
    
    async def _handle_tiktok_webhook_event(self, event: WebhookEvent) -> None:
        """Handle TikTok webhook events"""
        try:
            # TikTok webhook format varies by event type
            payload = event.payload
            
            if event.event_type == WebhookEventType.VIDEO_UPLOADED:
                video_data = payload.get('video', {})
                video_id = video_data.get('id')
                
                if video_id and self.platform_api:
                    # Use Platform API to get full video details
                    # Implementation depends on TikTok API availability
                    pass
            
        except Exception as e:
            self.logger.error(f"Error handling TikTok webhook event: {e}")
            raise
    
    async def _handle_instagram_webhook_event(self, event: WebhookEvent) -> None:
        """Handle Instagram webhook events"""
        try:
            # Instagram webhook format
            payload = event.payload
            
            if 'entry' in payload:
                for entry in payload['entry']:
                    if 'changes' in entry:
                        for change in entry['changes']:
                            field = change.get('field')
                            
                            if field == 'media' and self.platform_api:
                                # Handle media changes
                                media_id = change.get('value', {}).get('media_id')
                                if media_id:
                                    # Fetch media details using Platform API
                                    pass
            
        except Exception as e:
            self.logger.error(f"Error handling Instagram webhook event: {e}")
            raise
    
    async def _handle_generic_webhook_event(self, event: WebhookEvent) -> None:
        """Handle generic webhook events"""
        try:
            # Generic event handling - can be customized based on payload structure
            self.logger.info(f"Handling generic webhook event: {event.event_type.value}")
            
            # Store raw event data
            if self.db:
                await self.db.store_raw_webhook_event(event.__dict__)
            
        except Exception as e:
            self.logger.error(f"Error handling generic webhook event: {e}")
            raise
    
    # Verification and parsing methods
    async def _verify_webhook(self, endpoint: WebhookEndpoint, 
                            payload: Dict[str, Any], headers: Dict[str, str]) -> bool:
        """
        Verify webhook authenticity
        
        Args:
            endpoint: Webhook endpoint configuration
            payload: Webhook payload
            headers: HTTP headers
            
        Returns:
            Verification status
        """
        try:
            if not endpoint.secret_key:
                return True  # No verification required
            
            if endpoint.verification_method == "hmac_sha256":
                return self._verify_hmac_sha256(endpoint.secret_key, payload, headers)
            elif endpoint.verification_method == "hmac_sha1":
                return self._verify_hmac_sha1(endpoint.secret_key, payload, headers)
            else:
                self.logger.warning(f"Unknown verification method: {endpoint.verification_method}")
                return False
                
        except Exception as e:
            self.logger.error(f"Webhook verification failed: {e}")
            self.processing_stats['verification_failures'] += 1
            return False
    
    def _verify_hmac_sha256(self, secret: str, payload: Dict[str, Any], 
                          headers: Dict[str, str]) -> bool:
        """Verify HMAC SHA256 signature"""
        signature_header = headers.get('x-hub-signature-256', '')
        if not signature_header.startswith('sha256='):
            return False
        
        expected_signature = signature_header[7:]  # Remove 'sha256=' prefix
        payload_bytes = json.dumps(payload, separators=(',', ':')).encode('utf-8')
        
        calculated_signature = hmac.new(
            secret.encode('utf-8'), 
            payload_bytes, 
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(expected_signature, calculated_signature)
    
    def _verify_hmac_sha1(self, secret: str, payload: Dict[str, Any], 
                        headers: Dict[str, str]) -> bool:
        """Verify HMAC SHA1 signature"""
        signature_header = headers.get('x-hub-signature', '')
        if not signature_header.startswith('sha1='):
            return False
        
        expected_signature = signature_header[5:]  # Remove 'sha1=' prefix
        payload_bytes = json.dumps(payload, separators=(',', ':')).encode('utf-8')
        
        calculated_signature = hmac.new(
            secret.encode('utf-8'), 
            payload_bytes, 
            hashlib.sha1
        ).hexdigest()
        
        return hmac.compare_digest(expected_signature, calculated_signature)
    
    async def _parse_webhook_event(self, endpoint: WebhookEndpoint, 
                                 payload: Dict[str, Any], headers: Dict[str, str], 
                                 source_ip: str, verified: bool) -> WebhookEvent:
        """
        Parse webhook payload into standardized event structure
        
        Args:
            endpoint: Webhook endpoint configuration
            payload: Webhook payload
            headers: HTTP headers
            source_ip: Source IP address
            verified: Verification status
            
        Returns:
            Parsed webhook event
        """
        # Determine event type based on platform and payload
        event_type = self._determine_event_type(endpoint.webhook_type, payload)
        
        return WebhookEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            platform=endpoint.platform,
            platform_webhook_type=endpoint.webhook_type,
            timestamp=datetime.now(),
            payload=payload,
            headers=headers,
            source_ip=source_ip,
            verified=verified
        )
    
    def _determine_event_type(self, webhook_type: PlatformWebhookType, 
                            payload: Dict[str, Any]) -> WebhookEventType:
        """Determine event type from webhook payload"""
        # Platform-specific event type detection
        if webhook_type == PlatformWebhookType.YOUTUBE_PUBSUBHUBBUB:
            # YouTube PubSubHubbub events are typically video uploads/updates
            return WebhookEventType.VIDEO_UPLOADED
        
        elif webhook_type == PlatformWebhookType.INSTAGRAM_WEBHOOK:
            # Instagram webhook field determines event type
            if 'entry' in payload:
                for entry in payload['entry']:
                    if 'changes' in entry:
                        for change in entry['changes']:
                            field = change.get('field')
                            if field == 'media':
                                return WebhookEventType.VIDEO_UPLOADED
                            elif field == 'comments':
                                return WebhookEventType.COMMENT_ADDED
        
        # Default to generic video event
        return WebhookEventType.VIDEO_UPLOADED
    
    async def _check_rate_limit(self, endpoint_id: str) -> bool:
        """Check rate limits for webhook endpoint"""
        current_time = datetime.now()
        
        if endpoint_id not in self.rate_limit_tracking:
            return True
        
        tracking = self.rate_limit_tracking[endpoint_id]
        endpoint = self.webhook_endpoints[endpoint_id]
        
        # Clean up old requests (older than 1 minute)
        cutoff_time = current_time - timedelta(minutes=1)
        tracking['requests'] = [
            req_time for req_time in tracking['requests'] 
            if req_time > cutoff_time
        ]
        
        # Check if under rate limit
        if len(tracking['requests']) >= endpoint.rate_limit_per_minute:
            return False
        
        # Add current request
        tracking['requests'].append(current_time)
        return True
    
    async def _store_webhook_event(self, event: WebhookEvent) -> None:
        """Store webhook event in database"""
        try:
            if self.db:
                await self.db.store_webhook_event(event.__dict__)
        except Exception as e:
            self.logger.error(f"Failed to store webhook event: {e}")
    
    def _setup_webhook_routes(self) -> None:
        """Set up FastAPI routes for webhook endpoints"""
        if not self.app:
            return
        
        @self.app.post("/webhook/{endpoint_id}")
        async def webhook_handler(endpoint_id: str, request: Request, 
                                background_tasks: BackgroundTasks):
            """Generic webhook endpoint handler"""
            try:
                # Get request data
                payload = await request.json()
                headers = dict(request.headers)
                source_ip = request.client.host
                
                # Process webhook
                result = await self.process_webhook(endpoint_id, payload, headers, source_ip)
                
                if result['status'] == 'error':
                    raise HTTPException(status_code=400, detail=result['error'])
                
                return JSONResponse(content=result)
                
            except Exception as e:
                self.logger.error(f"Webhook handler error: {e}")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/webhook/{endpoint_id}/verify")
        async def webhook_verification_handler(endpoint_id: str, request: Request):
            """Handle webhook verification challenges (e.g., for Facebook/Instagram)"""
            try:
                # Get query parameters
                params = dict(request.query_params)
                
                # Handle verification challenge
                if 'hub.challenge' in params and 'hub.verify_token' in params:
                    if endpoint_id in self.webhook_endpoints:
                        endpoint = self.webhook_endpoints[endpoint_id]
                        
                        # Verify token matches
                        if params.get('hub.verify_token') == endpoint.secret_key:
                            return params['hub.challenge']
                    
                    raise HTTPException(status_code=403, detail="Invalid verification token")
                
                return {"status": "ok"}
                
            except Exception as e:
                self.logger.error(f"Webhook verification error: {e}")
                raise HTTPException(status_code=500, detail=str(e))
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics"""
        return {
            **self.processing_stats,
            'queue_size': self.processing_queue.qsize(),
            'active_workers': len(self.worker_tasks),
            'registered_endpoints': len(self.webhook_endpoints)
        }
    
    def get_webhook_endpoints(self) -> Dict[str, Dict[str, Any]]:
        """Get all registered webhook endpoints"""
        return {
            endpoint_id: {
                'platform': endpoint.platform,
                'webhook_type': endpoint.webhook_type.value,
                'url_path': endpoint.url_path,
                'enabled': endpoint.enabled,
                'rate_limit_per_minute': endpoint.rate_limit_per_minute
            }
            for endpoint_id, endpoint in self.webhook_endpoints.items()
        }