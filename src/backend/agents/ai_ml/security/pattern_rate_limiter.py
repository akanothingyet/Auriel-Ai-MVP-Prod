"""
Pattern Recognition Rate Limiter
================================

Implements rate limiting and DoS protection for pattern recognition operations.
"""

import time
import threading
from collections import defaultdict, deque
from typing import Dict, Optional, Tuple, Any, List
from datetime import datetime, timedelta, timezone
from enum import Enum
import logging
import hashlib
import psutil

from backend.python.core.security.distributed_rate_limiter import DistributedRateLimiter
from backend.core.security.audit_logger import AuditLogger, AuditEventType

logger = logging.getLogger(__name__)


class RateLimitType(Enum):
    """Types of rate limits for pattern operations"""
    API_CALLS = "api_calls"
    PATTERN_ANALYSIS = "pattern_analysis"
    BATCH_PROCESSING = "batch_processing"
    MODEL_INFERENCE = "model_inference"
    RESOURCE_USAGE = "resource_usage"


class PatternRateLimiter:
    """Advanced rate limiter for pattern recognition with DoS protection"""
    
    # Default rate limits
    DEFAULT_LIMITS = {
        RateLimitType.API_CALLS: (100, 60),  # 100 calls per 60 seconds
        RateLimitType.PATTERN_ANALYSIS: (10, 60),  # 10 analyses per minute
        RateLimitType.BATCH_PROCESSING: (5, 300),  # 5 batch jobs per 5 minutes
        RateLimitType.MODEL_INFERENCE: (50, 60),  # 50 inferences per minute
        RateLimitType.RESOURCE_USAGE: (80, 0),  # 80% resource usage threshold
    }
    
    def __init__(self,
                 enable_distributed: bool = False,
                 redis_url: Optional[str] = None,
                 custom_limits: Optional[Dict[RateLimitType, Tuple[int, int]]] = None):
        """
        Initialize pattern rate limiter.
        
        Args:
            enable_distributed: Enable distributed rate limiting
            redis_url: Redis URL for distributed mode
            custom_limits: Custom rate limits
        """
        self.enable_distributed = enable_distributed
        self.limits = self.DEFAULT_LIMITS.copy()
        
        if custom_limits:
            self.limits.update(custom_limits)
            
        # Local rate limiting
        self.request_history = defaultdict(lambda: defaultdict(deque))
        self.lock = threading.Lock()
        
        # Distributed rate limiting
        if enable_distributed:
            self.distributed_limiter = DistributedRateLimiter(redis_url)
        else:
            self.distributed_limiter = None
            
        self.audit_logger = AuditLogger()
        
        # Resource monitoring
        self.resource_monitor = ResourceMonitor()
        
        # Blacklist for repeat offenders
        self.blacklist = {}
        self.violation_counts = defaultdict(int)
        
    def check_rate_limit(self,
                        identifier: str,
                        limit_type: RateLimitType,
                        weight: int = 1) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """
        Check if request is within rate limits.
        
        Args:
            identifier: User/API key identifier
            limit_type: Type of rate limit to check
            weight: Weight of the request (for weighted rate limiting)
            
        Returns:
            Tuple of (is_allowed, limit_info)
        """
        # Check blacklist
        if self._is_blacklisted(identifier):
            return False, {'reason': 'blacklisted', 'until': self.blacklist[identifier]}
            
        # Check resource limits
        if limit_type == RateLimitType.RESOURCE_USAGE:
            return self._check_resource_limit()
            
        # Get limit configuration
        max_requests, window_seconds = self.limits[limit_type]
        
        # Use distributed limiter if enabled
        if self.enable_distributed and self.distributed_limiter:
            key = f"pattern:{limit_type.value}:{identifier}"
            is_allowed = self.distributed_limiter.check_limit(
                key, max_requests, window_seconds, weight
            )
            
            if not is_allowed:
                self._handle_violation(identifier, limit_type)
                
            return is_allowed, self._get_limit_info(identifier, limit_type)
            
        # Local rate limiting
        with self.lock:
            now = time.time()
            history = self.request_history[identifier][limit_type]
            
            # Remove old entries
            while history and history[0] < now - window_seconds:
                history.popleft()
                
            # Calculate current usage
            current_weight = sum(1 for _ in history)
            
            # Check limit
            if current_weight + weight > max_requests:
                self._handle_violation(identifier, limit_type)
                
                return False, {
                    'reason': 'rate_limit_exceeded',
                    'limit': max_requests,
                    'window': window_seconds,
                    'current': current_weight,
                    'retry_after': self._calculate_retry_after(history, window_seconds)
                }
                
            # Add request to history
            for _ in range(weight):
                history.append(now)
                
            return True, self._get_limit_info(identifier, limit_type)
            
    def _check_resource_limit(self) -> Tuple[bool, Dict[str, Any]]:
        """Check system resource limits"""
        resource_stats = self.resource_monitor.get_current_stats()
        threshold, _ = self.limits[RateLimitType.RESOURCE_USAGE]
        
        # Check CPU
        if resource_stats['cpu_percent'] > threshold:
            return False, {
                'reason': 'cpu_limit_exceeded',
                'cpu_percent': resource_stats['cpu_percent'],
                'threshold': threshold
            }
            
        # Check memory
        if resource_stats['memory_percent'] > threshold:
            return False, {
                'reason': 'memory_limit_exceeded',
                'memory_percent': resource_stats['memory_percent'],
                'threshold': threshold
            }
            
        # Check GPU if available
        if 'gpu_percent' in resource_stats and resource_stats['gpu_percent'] > threshold:
            return False, {
                'reason': 'gpu_limit_exceeded',
                'gpu_percent': resource_stats['gpu_percent'],
                'threshold': threshold
            }
            
        return True, resource_stats
        
    def _handle_violation(self, identifier: str, limit_type: RateLimitType):
        """Handle rate limit violation"""
        self.violation_counts[identifier] += 1
        
        # Log violation
        self.audit_logger.log_security_event(
            AuditEventType.RATE_LIMIT_EXCEEDED,
            {
                'identifier': hashlib.sha256(identifier.encode()).hexdigest()[:16],
                'limit_type': limit_type.value,
                'violation_count': self.violation_counts[identifier]
            }
        )
        
        # Auto-blacklist repeat offenders
        if self.violation_counts[identifier] >= 5:
            self._blacklist_identifier(identifier, duration=3600)  # 1 hour
            
    def _blacklist_identifier(self, identifier: str, duration: int):
        """Temporarily blacklist an identifier"""
        until = datetime.now(timezone.utc) + timedelta(seconds=duration)
        self.blacklist[identifier] = until
        
        logger.warning(f"Blacklisted identifier {hashlib.sha256(identifier.encode()).hexdigest()[:16]} until {until}")
        
    def _is_blacklisted(self, identifier: str) -> bool:
        """Check if identifier is blacklisted"""
        if identifier not in self.blacklist:
            return False
            
        if datetime.now(timezone.utc) > self.blacklist[identifier]:
            # Remove expired blacklist entry
            del self.blacklist[identifier]
            self.violation_counts[identifier] = 0
            return False
            
        return True
        
    def _calculate_retry_after(self, history: deque, window_seconds: int) -> float:
        """Calculate when the next request can be made"""
        if not history:
            return 0
            
        oldest_request = history[0]
        retry_after = oldest_request + window_seconds - time.time()
        
        return max(0, retry_after)
        
    def _get_limit_info(self, identifier: str, limit_type: RateLimitType) -> Dict[str, Any]:
        """Get current rate limit information"""
        max_requests, window_seconds = self.limits[limit_type]
        
        with self.lock:
            history = self.request_history[identifier][limit_type]
            current = len(history)
            
        return {
            'limit': max_requests,
            'window': window_seconds,
            'current': current,
            'remaining': max(0, max_requests - current),
            'reset_time': time.time() + window_seconds
        }
        
    def reset_limits(self, identifier: Optional[str] = None):
        """Reset rate limits for identifier or all"""
        with self.lock:
            if identifier:
                if identifier in self.request_history:
                    del self.request_history[identifier]
                if identifier in self.violation_counts:
                    del self.violation_counts[identifier]
                if identifier in self.blacklist:
                    del self.blacklist[identifier]
            else:
                self.request_history.clear()
                self.violation_counts.clear()
                self.blacklist.clear()
                
    def get_usage_stats(self, identifier: str) -> Dict[str, Any]:
        """Get usage statistics for an identifier"""
        stats = {
            'limits': {},
            'violations': self.violation_counts.get(identifier, 0),
            'blacklisted': self._is_blacklisted(identifier)
        }
        
        for limit_type in RateLimitType:
            if limit_type != RateLimitType.RESOURCE_USAGE:
                stats['limits'][limit_type.value] = self._get_limit_info(identifier, limit_type)
                
        return stats


class ResourceMonitor:
    """Monitor system resources for DoS protection"""
    
    def __init__(self):
        self.cpu_threshold = 80.0
        self.memory_threshold = 80.0
        self.gpu_threshold = 90.0
        
    def get_current_stats(self) -> Dict[str, float]:
        """Get current resource usage statistics"""
        stats = {
            'cpu_percent': psutil.cpu_percent(interval=0.1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent,
            'network_connections': len(psutil.net_connections()),
            'process_count': len(psutil.pids())
        }
        
        # Check GPU if available
        try:
            import GPUtil
            gpus = GPUtil.getGPUs()
            if gpus:
                stats['gpu_percent'] = gpus[0].load * 100
                stats['gpu_memory_percent'] = gpus[0].memoryUtil * 100
        except:
            pass
            
        return stats
        
    def check_resource_health(self) -> Tuple[bool, List[str]]:
        """Check if system resources are healthy"""
        stats = self.get_current_stats()
        issues = []
        
        if stats['cpu_percent'] > self.cpu_threshold:
            issues.append(f"High CPU usage: {stats['cpu_percent']:.1f}%")
            
        if stats['memory_percent'] > self.memory_threshold:
            issues.append(f"High memory usage: {stats['memory_percent']:.1f}%")
            
        if 'gpu_percent' in stats and stats['gpu_percent'] > self.gpu_threshold:
            issues.append(f"High GPU usage: {stats['gpu_percent']:.1f}%")
            
        return len(issues) == 0, issues


class AdaptiveRateLimiter(PatternRateLimiter):
    """Adaptive rate limiter that adjusts limits based on system load"""
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.adjustment_factor = 1.0
        self.last_adjustment = time.time()
        self.adjustment_interval = 60  # seconds
        
    def check_rate_limit(self, identifier: str, limit_type: RateLimitType, 
                        weight: int = 1) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Check rate limit with adaptive adjustments"""
        # Update adjustment factor if needed
        if time.time() - self.last_adjustment > self.adjustment_interval:
            self._update_adjustment_factor()
            
        # Apply adjustment to limits
        original_limit = self.limits[limit_type]
        adjusted_limit = (
            int(original_limit[0] * self.adjustment_factor),
            original_limit[1]
        )
        
        # Temporarily update limit
        self.limits[limit_type] = adjusted_limit
        
        # Check with adjusted limit
        result = super().check_rate_limit(identifier, limit_type, weight)
        
        # Restore original limit
        self.limits[limit_type] = original_limit
        
        # Add adjustment info to response
        if result[1]:
            result[1]['adjustment_factor'] = self.adjustment_factor
            
        return result
        
    def _update_adjustment_factor(self):
        """Update adjustment factor based on system load"""
        stats = self.resource_monitor.get_current_stats()
        
        # Calculate load score (0-1)
        load_factors = []
        
        if stats['cpu_percent'] < 50:
            load_factors.append(1.2)  # Increase limits
        elif stats['cpu_percent'] > 80:
            load_factors.append(0.7)  # Decrease limits
        else:
            load_factors.append(1.0)
            
        if stats['memory_percent'] < 50:
            load_factors.append(1.1)
        elif stats['memory_percent'] > 80:
            load_factors.append(0.8)
        else:
            load_factors.append(1.0)
            
        # Average adjustment
        self.adjustment_factor = sum(load_factors) / len(load_factors)
        self.adjustment_factor = max(0.5, min(1.5, self.adjustment_factor))  # Clamp
        
        self.last_adjustment = time.time()
        
        logger.info(f"Adjusted rate limit factor to {self.adjustment_factor:.2f}")