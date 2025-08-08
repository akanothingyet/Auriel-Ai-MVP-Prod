"""
API webhook receivers for automated data collection.
"""

from typing import Dict, Any, Optional, List, Callable
from datetime import datetime
import logging
import hmac
import hashlib
import json
from uuid import uuid4
from enum import Enum

from ..storage.database import get_session
from ..storage.schema import ImportJob, PerformanceMetric, VideoClip
from ..core.validation import validate_platform, sanitize_input
from ..processing.platform_mapping import PlatformMetricMapper
from ..input.bulk_import import BulkPerformanceImporter

logger = logging.getLogger(__name__)


class WebhookProvider(Enum):
    """Supported webhook providers."""
    CUSTOM = "custom"
    ZAPIER = "zapier"
    IFTTT = "ifttt"
    MAKE = "make"
    N8N = "n8n"


class WebhookReceiver:
    """Base webhook receiver for external data."""
    
    def __init__(self, provider: WebhookProvider = WebhookProvider.CUSTOM):
        """Initialize webhook receiver.
        
        Args:
            provider: Webhook provider type
        """
        self.provider = provider
        self.logger = logging.getLogger(f"{self.__class__.__name__}.{provider.value}")
        self.platform_mapper = PlatformMetricMapper()
        self.bulk_importer = BulkPerformanceImporter()
        
        # Webhook handlers by provider
        self.handlers: Dict[WebhookProvider, Callable] = {
            WebhookProvider.CUSTOM: self._handle_custom_webhook,
            WebhookProvider.ZAPIER: self._handle_zapier_webhook,
            WebhookProvider.IFTTT: self._handle_ifttt_webhook,
            WebhookProvider.MAKE: self._handle_make_webhook,
            WebhookProvider.N8N: self._handle_n8n_webhook
        }
    
    def process_webhook(
        self,
        payload: Dict[str, Any],
        headers: Dict[str, str],
        secret: Optional[str] = None,
        verify_signature: bool = True
    ) -> Dict[str, Any]:
        """Process incoming webhook data.
        
        Args:
            payload: Webhook payload data
            headers: HTTP headers
            secret: Webhook secret for verification
            verify_signature: Whether to verify webhook signature
            
        Returns:
            Processing results
        """
        try:
            # Verify webhook if required
            if verify_signature and secret:
                if not self._verify_webhook_signature(payload, headers, secret):
                    raise ValueError("Invalid webhook signature")
            
            # Get appropriate handler
            handler = self.handlers.get(self.provider, self._handle_custom_webhook)
            
            # Process webhook data
            performance_data = handler(payload, headers)
            
            if not performance_data:
                return {
                    'status': 'success',
                    'message': 'No data to process',
                    'records_processed': 0
                }
            
            # Import data
            results = self.bulk_importer.import_performance_data(
                performance_data,
                job_type=f'webhook_{self.provider.value}'
            )
            
            self.logger.info(
                f"Processed webhook from {self.provider.value}: "
                f"{results['successful']} records"
            )
            
            return {
                'status': 'success',
                'job_id': results['job_id'],
                'records_processed': results['successful'],
                'records_failed': results['failed']
            }
            
        except Exception as e:
            self.logger.error(f"Webhook processing failed: {e}")
            return {
                'status': 'error',
                'error': str(e)
            }
    
    def _verify_webhook_signature(
        self,
        payload: Dict[str, Any],
        headers: Dict[str, str],
        secret: str
    ) -> bool:
        """Verify webhook signature.
        
        Args:
            payload: Webhook payload
            headers: HTTP headers
            secret: Webhook secret
            
        Returns:
            True if signature is valid
        """
        # Get signature from headers (provider-specific)
        signature_header = None
        
        if self.provider == WebhookProvider.CUSTOM:
            signature_header = headers.get('X-Webhook-Signature')
        elif self.provider == WebhookProvider.ZAPIER:
            signature_header = headers.get('X-Hook-Signature')
        elif self.provider == WebhookProvider.MAKE:
            signature_header = headers.get('X-Make-Signature')
        
        if not signature_header:
            self.logger.warning("No signature header found")
            return False
        
        # Calculate expected signature
        payload_str = json.dumps(payload, sort_keys=True)
        expected_signature = hmac.new(
            secret.encode(),
            payload_str.encode(),
            hashlib.sha256
        ).hexdigest()
        
        # Compare signatures
        return hmac.compare_digest(signature_header, expected_signature)
    
    def _handle_custom_webhook(
        self,
        payload: Dict[str, Any],
        headers: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Handle custom webhook format.
        
        Expected format:
        {
            "video_clip_id": "uuid",
            "platform": "youtube",
            "metrics": {
                "views": 1000,
                "likes": 50
            },
            "timestamp": "2024-01-07T12:00:00Z"
        }
        """
        # Handle single record or array
        if isinstance(payload, list):
            records = payload
        else:
            records = [payload]
        
        performance_data = []
        for record in records:
            try:
                # Validate required fields
                if not all(k in record for k in ['video_clip_id', 'platform', 'metrics']):
                    self.logger.warning(f"Skipping invalid record: {record}")
                    continue
                
                # Parse timestamp
                recorded_at = None
                if 'timestamp' in record:
                    try:
                        recorded_at = datetime.fromisoformat(
                            record['timestamp'].replace('Z', '+00:00')
                        )
                    except ValueError:
                        pass
                
                performance_data.append({
                    'video_clip_id': record['video_clip_id'],
                    'platform': record['platform'],
                    'metrics': record['metrics'],
                    'recorded_at': recorded_at
                })
                
            except Exception as e:
                self.logger.warning(f"Error processing record: {e}")
        
        return performance_data
    
    def _handle_zapier_webhook(
        self,
        payload: Dict[str, Any],
        headers: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Handle Zapier webhook format."""
        # Zapier typically sends data in a specific structure
        performance_data = []
        
        # Extract video clip ID
        video_clip_id = payload.get('video_id') or payload.get('clip_id')
        if not video_clip_id:
            raise ValueError("No video clip ID found in Zapier webhook")
        
        # Extract platform
        platform = payload.get('platform', 'unknown').lower()
        
        # Extract metrics
        metrics = {}
        for key, value in payload.items():
            if key in ['views', 'likes', 'comments', 'shares', 'impressions']:
                try:
                    metrics[key] = float(value)
                except (ValueError, TypeError):
                    pass
        
        if metrics:
            performance_data.append({
                'video_clip_id': video_clip_id,
                'platform': platform,
                'metrics': metrics,
                'recorded_at': datetime.utcnow()
            })
        
        return performance_data
    
    def _handle_ifttt_webhook(
        self,
        payload: Dict[str, Any],
        headers: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Handle IFTTT webhook format."""
        # IFTTT sends data in value1, value2, value3 format
        performance_data = []
        
        # Parse IFTTT values
        video_clip_id = payload.get('value1')
        platform = payload.get('value2')
        metrics_str = payload.get('value3')
        
        if not all([video_clip_id, platform, metrics_str]):
            raise ValueError("Missing required IFTTT values")
        
        # Parse metrics from string (e.g., "views:1000,likes:50")
        metrics = {}
        try:
            for pair in metrics_str.split(','):
                key, value = pair.split(':')
                metrics[key.strip()] = float(value.strip())
        except ValueError:
            self.logger.warning(f"Invalid metrics format: {metrics_str}")
        
        if metrics:
            performance_data.append({
                'video_clip_id': video_clip_id,
                'platform': platform.lower(),
                'metrics': metrics,
                'recorded_at': datetime.utcnow()
            })
        
        return performance_data
    
    def _handle_make_webhook(
        self,
        payload: Dict[str, Any],
        headers: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Handle Make (Integromat) webhook format."""
        # Make can send custom structures, similar to custom webhook
        return self._handle_custom_webhook(payload, headers)
    
    def _handle_n8n_webhook(
        self,
        payload: Dict[str, Any],
        headers: Dict[str, str]
    ) -> List[Dict[str, Any]]:
        """Handle n8n webhook format."""
        # n8n typically wraps data in a body object
        data = payload.get('body', payload)
        return self._handle_custom_webhook(data, headers)


class WebhookManager:
    """Manages webhook endpoints and configurations."""
    
    def __init__(self):
        """Initialize webhook manager."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.receivers: Dict[str, WebhookReceiver] = {}
        self.webhook_secrets: Dict[str, str] = {}
    
    def register_webhook(
        self,
        endpoint: str,
        provider: WebhookProvider,
        secret: Optional[str] = None
    ) -> str:
        """Register a webhook endpoint.
        
        Args:
            endpoint: Unique endpoint identifier
            provider: Webhook provider type
            secret: Optional webhook secret
            
        Returns:
            Webhook URL path
        """
        if endpoint in self.receivers:
            raise ValueError(f"Endpoint {endpoint} already registered")
        
        self.receivers[endpoint] = WebhookReceiver(provider)
        
        if secret:
            self.webhook_secrets[endpoint] = secret
        
        webhook_url = f"/api/webhooks/{endpoint}"
        self.logger.info(f"Registered webhook: {webhook_url} ({provider.value})")
        
        return webhook_url
    
    def process_webhook(
        self,
        endpoint: str,
        payload: Dict[str, Any],
        headers: Dict[str, str]
    ) -> Dict[str, Any]:
        """Process webhook for a specific endpoint.
        
        Args:
            endpoint: Webhook endpoint
            payload: Webhook payload
            headers: HTTP headers
            
        Returns:
            Processing results
        """
        if endpoint not in self.receivers:
            return {
                'status': 'error',
                'error': f'Unknown webhook endpoint: {endpoint}'
            }
        
        receiver = self.receivers[endpoint]
        secret = self.webhook_secrets.get(endpoint)
        
        return receiver.process_webhook(
            payload,
            headers,
            secret=secret,
            verify_signature=bool(secret)
        )
    
    def list_webhooks(self) -> List[Dict[str, str]]:
        """List all registered webhooks.
        
        Returns:
            List of webhook configurations
        """
        return [
            {
                'endpoint': endpoint,
                'provider': receiver.provider.value,
                'url': f"/api/webhooks/{endpoint}",
                'has_secret': endpoint in self.webhook_secrets
            }
            for endpoint, receiver in self.receivers.items()
        ]
    
    def remove_webhook(self, endpoint: str) -> bool:
        """Remove a webhook endpoint.
        
        Args:
            endpoint: Webhook endpoint to remove
            
        Returns:
            True if removed, False if not found
        """
        if endpoint in self.receivers:
            del self.receivers[endpoint]
            self.webhook_secrets.pop(endpoint, None)
            self.logger.info(f"Removed webhook: {endpoint}")
            return True
        return False