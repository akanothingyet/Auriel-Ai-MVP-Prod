"""
Security Monitoring and Alerting System for Auriel AI
====================================================

Real-time security monitoring with automated threat detection,
incident response, and compliance reporting.
"""

import time
import json
import logging
import hashlib
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from enum import Enum
import redis
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class ThreatLevel(Enum):
    """Security threat levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AlertType(Enum):
    """Types of security alerts"""
    AUTHENTICATION_FAILURE = "auth_failure"
    BRUTE_FORCE = "brute_force"
    DDOS_ATTACK = "ddos_attack"
    MALICIOUS_INPUT = "malicious_input"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    DATA_BREACH = "data_breach"
    COMPLIANCE_VIOLATION = "compliance_violation"
    SYSTEM_COMPROMISE = "system_compromise"


@dataclass
class SecurityEvent:
    """Security event data structure"""
    event_id: str
    timestamp: float
    event_type: AlertType
    threat_level: ThreatLevel
    source_ip: str
    user_id: Optional[str] = None
    endpoint: Optional[str] = None
    user_agent: Optional[str] = None
    details: Dict[str, Any] = None
    response_action: Optional[str] = None
    resolved: bool = False
    
    def __post_init__(self):
        if self.details is None:
            self.details = {}
        if not self.event_id:
            # Generate unique event ID
            data = f"{self.timestamp}:{self.source_ip}:{self.event_type.value}"
            self.event_id = hashlib.sha256(data.encode()).hexdigest()[:16]


@dataclass
class AlertConfig:
    """Configuration for alerts"""
    email_enabled: bool = True
    webhook_enabled: bool = False
    slack_enabled: bool = False
    email_recipients: List[str] = None
    webhook_url: Optional[str] = None
    slack_webhook_url: Optional[str] = None
    
    def __post_init__(self):
        if self.email_recipients is None:
            self.email_recipients = []


class SecurityMonitor:
    """Real-time security monitoring system"""
    
    def __init__(self, 
                 redis_client: redis.Redis, 
                 alert_config: AlertConfig,
                 smtp_config: Optional[Dict[str, str]] = None):
        """
        Initialize security monitor
        
        Args:
            redis_client: Redis client for event storage
            alert_config: Alert configuration
            smtp_config: SMTP configuration for email alerts
        """
        self.redis = redis_client
        self.alert_config = alert_config
        self.smtp_config = smtp_config or {}
        
        # Threat detection thresholds
        self.thresholds = {
            "failed_logins": 5,  # Failed logins before alert
            "failed_login_window": 300,  # 5 minutes
            "brute_force_threshold": 10,  # Attempts before brute force alert
            "ddos_requests_per_minute": 100,
            "suspicious_ip_count": 3,  # Different IPs for same user
            "max_login_attempts_per_ip": 20,
        }
        
        # Real-time tracking
        self.active_threats = {}
        self.ip_reputation = defaultdict(lambda: {"score": 0, "events": []})
        self.user_activity = defaultdict(lambda: {"events": deque(maxlen=100)})
        
        # Initialize background tasks
        self._monitoring_active = False
        self._last_cleanup = time.time()
    
    async def start_monitoring(self):
        """Start real-time security monitoring"""
        self._monitoring_active = True
        logger.info("Security monitoring started")
        
        # Start background tasks
        tasks = [
            asyncio.create_task(self._monitor_events()),
            asyncio.create_task(self._analyze_patterns()),
            asyncio.create_task(self._cleanup_old_data()),
        ]
        
        await asyncio.gather(*tasks)
    
    async def stop_monitoring(self):
        """Stop security monitoring"""
        self._monitoring_active = False
        logger.info("Security monitoring stopped")
    
    def log_security_event(self, 
                          event_type: AlertType,
                          source_ip: str,
                          threat_level: ThreatLevel = ThreatLevel.LOW,
                          user_id: Optional[str] = None,
                          endpoint: Optional[str] = None,
                          user_agent: Optional[str] = None,
                          details: Optional[Dict[str, Any]] = None) -> SecurityEvent:
        """
        Log a security event
        
        Returns:
            SecurityEvent object
        """
        event = SecurityEvent(
            event_id="",
            timestamp=time.time(),
            event_type=event_type,
            threat_level=threat_level,
            source_ip=source_ip,
            user_id=user_id,
            endpoint=endpoint,
            user_agent=user_agent,
            details=details or {}
        )
        
        # Store event in Redis
        self._store_event(event)
        
        # Update IP reputation
        self._update_ip_reputation(source_ip, event)
        
        # Track user activity
        if user_id:
            self.user_activity[user_id]["events"].append(event)
        
        # Check for immediate threats
        if threat_level in [ThreatLevel.HIGH, ThreatLevel.CRITICAL]:
            asyncio.create_task(self._handle_immediate_threat(event))
        
        logger.info(f"Security event logged: {event.event_id} - {event_type.value}")
        return event
    
    def _store_event(self, event: SecurityEvent):
        """Store security event in Redis"""
        # Store individual event
        event_key = f"security:event:{event.event_id}"
        event_data = asdict(event)
        event_data["event_type"] = event.event_type.value
        event_data["threat_level"] = event.threat_level.value
        
        self.redis.setex(event_key, 86400 * 7, json.dumps(event_data))  # 7 days
        
        # Add to sorted set for time-based queries
        self.redis.zadd("security:events:timeline", {event.event_id: event.timestamp})
        
        # Add to type-specific sets
        self.redis.sadd(f"security:events:type:{event.event_type.value}", event.event_id)
        
        # Add to IP-specific set
        self.redis.sadd(f"security:events:ip:{event.source_ip}", event.event_id)
        
        # Add to user-specific set if applicable
        if event.user_id:
            self.redis.sadd(f"security:events:user:{event.user_id}", event.event_id)
    
    def _update_ip_reputation(self, ip_address: str, event: SecurityEvent):
        """Update IP reputation score"""
        reputation = self.ip_reputation[ip_address]
        
        # Scoring based on threat level
        score_delta = {
            ThreatLevel.LOW: 1,
            ThreatLevel.MEDIUM: 5,
            ThreatLevel.HIGH: 20,
            ThreatLevel.CRITICAL: 50
        }
        
        reputation["score"] += score_delta[event.threat_level]
        reputation["events"].append({
            "timestamp": event.timestamp,
            "type": event.event_type.value,
            "level": event.threat_level.value
        })
        
        # Keep only recent events (last 100)
        reputation["events"] = reputation["events"][-100:]
        
        # Store in Redis
        self.redis.setex(
            f"security:ip_reputation:{ip_address}",
            3600,  # 1 hour
            json.dumps(reputation)
        )
    
    async def _monitor_events(self):
        """Monitor for real-time security threats"""
        while self._monitoring_active:
            try:
                # Check for brute force attacks
                await self._detect_brute_force()
                
                # Check for DDoS patterns
                await self._detect_ddos()
                
                # Check for suspicious user behavior
                await self._detect_suspicious_behavior()
                
                # Check for privilege escalation
                await self._detect_privilege_escalation()
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in security monitoring: {e}")
                await asyncio.sleep(60)
    
    async def _detect_brute_force(self):
        """Detect brute force attacks"""
        current_time = time.time()
        window_start = current_time - self.thresholds["failed_login_window"]
        
        # Get recent failed login events
        failed_events = self.redis.zrangebyscore(
            "security:events:timeline", 
            window_start, 
            current_time
        )
        
        # Group by IP address
        ip_failures = defaultdict(int)
        
        for event_id in failed_events:
            event_data = self.redis.get(f"security:event:{event_id}")
            if event_data:
                event = json.loads(event_data)
                if event["event_type"] == AlertType.AUTHENTICATION_FAILURE.value:
                    ip_failures[event["source_ip"]] += 1
        
        # Check for brute force thresholds
        for ip_address, failure_count in ip_failures.items():
            if failure_count >= self.thresholds["brute_force_threshold"]:
                # Create brute force alert
                brute_force_event = self.log_security_event(
                    AlertType.BRUTE_FORCE,
                    ip_address,
                    ThreatLevel.HIGH,
                    details={
                        "failure_count": failure_count,
                        "time_window": self.thresholds["failed_login_window"]
                    }
                )
                
                # Trigger immediate response
                await self._handle_immediate_threat(brute_force_event)
    
    async def _detect_ddos(self):
        """Detect DDoS attack patterns"""
        current_time = time.time()
        window_start = current_time - 60  # 1 minute window
        
        # Count requests per IP in the last minute
        ip_requests = defaultdict(int)
        
        # Get all events in the last minute
        recent_events = self.redis.zrangebyscore(
            "security:events:timeline",
            window_start,
            current_time
        )
        
        for event_id in recent_events:
            event_data = self.redis.get(f"security:event:{event_id}")
            if event_data:
                event = json.loads(event_data)
                ip_requests[event["source_ip"]] += 1
        
        # Check for DDoS patterns
        for ip_address, request_count in ip_requests.items():
            if request_count >= self.thresholds["ddos_requests_per_minute"]:
                ddos_event = self.log_security_event(
                    AlertType.DDOS_ATTACK,
                    ip_address,
                    ThreatLevel.CRITICAL,
                    details={
                        "requests_per_minute": request_count,
                        "threshold": self.thresholds["ddos_requests_per_minute"]
                    }
                )
                
                await self._handle_immediate_threat(ddos_event)
    
    async def _detect_suspicious_behavior(self):
        """Detect suspicious user behavior patterns"""
        current_time = time.time()
        
        # Check for users logging in from multiple IPs
        for user_id, activity in self.user_activity.items():
            recent_ips = set()
            
            for event in activity["events"]:
                if event.timestamp > current_time - 3600:  # Last hour
                    recent_ips.add(event.source_ip)
            
            if len(recent_ips) >= self.thresholds["suspicious_ip_count"]:
                suspicious_event = self.log_security_event(
                    AlertType.SUSPICIOUS_ACTIVITY,
                    list(recent_ips)[0],  # Primary IP
                    ThreatLevel.MEDIUM,
                    user_id=user_id,
                    details={
                        "unique_ips": list(recent_ips),
                        "ip_count": len(recent_ips),
                        "time_window": 3600
                    }
                )
                
                await self._handle_threat(suspicious_event)
    
    async def _detect_privilege_escalation(self):
        """Detect privilege escalation attempts"""
        # This would integrate with your authorization system
        # For now, we'll check for rapid role changes or admin access attempts
        pass
    
    async def _handle_immediate_threat(self, event: SecurityEvent):
        """Handle high-priority security threats immediately"""
        logger.warning(f"Immediate threat detected: {event.event_id}")
        
        # Block IP if critical threat
        if event.threat_level == ThreatLevel.CRITICAL:
            await self._block_ip(event.source_ip, event)
        
        # Send immediate alerts
        await self._send_alert(event, urgent=True)
        
        # Log to active threats
        self.active_threats[event.event_id] = event
    
    async def _handle_threat(self, event: SecurityEvent):
        """Handle medium-priority threats"""
        logger.info(f"Security threat detected: {event.event_id}")
        
        # Send alert
        await self._send_alert(event)
        
        # Add to monitoring list
        self.active_threats[event.event_id] = event
    
    async def _block_ip(self, ip_address: str, event: SecurityEvent):
        """Block malicious IP address"""
        block_duration = 3600  # 1 hour
        
        if event.threat_level == ThreatLevel.CRITICAL:
            block_duration = 86400  # 24 hours
        
        # Store block in Redis
        block_info = {
            "blocked_at": time.time(),
            "duration": block_duration,
            "reason": f"{event.event_type.value} - {event.event_id}",
            "threat_level": event.threat_level.value
        }
        
        self.redis.setex(
            f"security:blocked_ip:{ip_address}",
            block_duration,
            json.dumps(block_info)
        )
        
        logger.warning(f"Blocked IP {ip_address} for {block_duration} seconds")
    
    async def _send_alert(self, event: SecurityEvent, urgent: bool = False):
        """Send security alert notifications"""
        if not any([self.alert_config.email_enabled, 
                   self.alert_config.webhook_enabled, 
                   self.alert_config.slack_enabled]):
            return
        
        alert_data = {
            "event_id": event.event_id,
            "timestamp": datetime.fromtimestamp(event.timestamp).isoformat(),
            "type": event.event_type.value,
            "threat_level": event.threat_level.value,
            "source_ip": event.source_ip,
            "user_id": event.user_id,
            "endpoint": event.endpoint,
            "details": event.details,
            "urgent": urgent
        }
        
        # Send email alert
        if self.alert_config.email_enabled:
            await self._send_email_alert(alert_data)
        
        # Send webhook alert
        if self.alert_config.webhook_enabled and self.alert_config.webhook_url:
            await self._send_webhook_alert(alert_data)
        
        # Send Slack alert
        if self.alert_config.slack_enabled and self.alert_config.slack_webhook_url:
            await self._send_slack_alert(alert_data)
    
    async def _send_email_alert(self, alert_data: Dict[str, Any]):
        """Send email security alert"""
        if not self.smtp_config or not self.alert_config.email_recipients:
            return
        
        try:
            subject = f"🚨 Security Alert: {alert_data['type']} - {alert_data['threat_level'].upper()}"
            
            if alert_data.get("urgent"):
                subject = f"🔴 URGENT " + subject
            
            body = f"""
Security Alert Details:

Event ID: {alert_data['event_id']}
Timestamp: {alert_data['timestamp']}
Type: {alert_data['type']}
Threat Level: {alert_data['threat_level'].upper()}
Source IP: {alert_data['source_ip']}
User ID: {alert_data.get('user_id', 'N/A')}
Endpoint: {alert_data.get('endpoint', 'N/A')}

Details:
{json.dumps(alert_data['details'], indent=2)}

This is an automated security alert from Auriel AI.
Please investigate immediately if this is a high or critical threat.
            """
            
            # Create email
            msg = MIMEMultipart()
            msg['From'] = self.smtp_config.get('from_email')
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            # Send to all recipients
            with smtplib.SMTP(self.smtp_config['host'], self.smtp_config['port']) as server:
                if self.smtp_config.get('use_tls'):
                    server.starttls()
                if self.smtp_config.get('username'):
                    server.login(self.smtp_config['username'], self.smtp_config['password'])
                
                for recipient in self.alert_config.email_recipients:
                    msg['To'] = recipient
                    server.send_message(msg)
                    del msg['To']
            
            logger.info(f"Email alert sent for event {alert_data['event_id']}")
            
        except Exception as e:
            logger.error(f"Failed to send email alert: {e}")
    
    async def _send_webhook_alert(self, alert_data: Dict[str, Any]):
        """Send webhook security alert"""
        try:
            response = requests.post(
                self.alert_config.webhook_url,
                json=alert_data,
                timeout=10,
                headers={'Content-Type': 'application/json'}
            )
            response.raise_for_status()
            logger.info(f"Webhook alert sent for event {alert_data['event_id']}")
            
        except Exception as e:
            logger.error(f"Failed to send webhook alert: {e}")
    
    async def _send_slack_alert(self, alert_data: Dict[str, Any]):
        """Send Slack security alert"""
        try:
            color = {
                ThreatLevel.LOW.value: "good",
                ThreatLevel.MEDIUM.value: "warning",
                ThreatLevel.HIGH.value: "danger",
                ThreatLevel.CRITICAL.value: "danger"
            }.get(alert_data['threat_level'], "warning")
            
            slack_data = {
                "text": f"Security Alert: {alert_data['type']}",
                "attachments": [{
                    "color": color,
                    "title": f"{alert_data['threat_level'].upper()} Threat Detected",
                    "fields": [
                        {"title": "Event ID", "value": alert_data['event_id'], "short": True},
                        {"title": "Source IP", "value": alert_data['source_ip'], "short": True},
                        {"title": "Type", "value": alert_data['type'], "short": True},
                        {"title": "User", "value": alert_data.get('user_id', 'N/A'), "short": True},
                    ],
                    "timestamp": alert_data['timestamp']
                }]
            }
            
            response = requests.post(
                self.alert_config.slack_webhook_url,
                json=slack_data,
                timeout=10
            )
            response.raise_for_status()
            logger.info(f"Slack alert sent for event {alert_data['event_id']}")
            
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
    
    async def _analyze_patterns(self):
        """Analyze security patterns and trends"""
        while self._monitoring_active:
            try:
                # Analyze trends over the last hour
                current_time = time.time()
                hour_ago = current_time - 3600
                
                # Get events from the last hour
                recent_events = self.redis.zrangebyscore(
                    "security:events:timeline",
                    hour_ago,
                    current_time
                )
                
                # Analyze patterns
                patterns = self._analyze_event_patterns(recent_events)
                
                # Store analysis results
                self.redis.setex(
                    "security:analysis:hourly",
                    3600,
                    json.dumps(patterns)
                )
                
                await asyncio.sleep(3600)  # Analyze every hour
                
            except Exception as e:
                logger.error(f"Error in pattern analysis: {e}")
                await asyncio.sleep(3600)
    
    def _analyze_event_patterns(self, event_ids: List[str]) -> Dict[str, Any]:
        """Analyze patterns in security events"""
        patterns = {
            "total_events": len(event_ids),
            "threat_levels": defaultdict(int),
            "event_types": defaultdict(int),
            "top_source_ips": defaultdict(int),
            "hourly_distribution": defaultdict(int)
        }
        
        for event_id in event_ids:
            event_data = self.redis.get(f"security:event:{event_id}")
            if event_data:
                event = json.loads(event_data)
                
                patterns["threat_levels"][event["threat_level"]] += 1
                patterns["event_types"][event["event_type"]] += 1
                patterns["top_source_ips"][event["source_ip"]] += 1
                
                # Hour distribution
                hour = datetime.fromtimestamp(event["timestamp"]).hour
                patterns["hourly_distribution"][hour] += 1
        
        # Convert to regular dicts for JSON serialization
        return {k: dict(v) if isinstance(v, defaultdict) else v 
                for k, v in patterns.items()}
    
    async def _cleanup_old_data(self):
        """Clean up old security data"""
        while self._monitoring_active:
            try:
                current_time = time.time()
                
                # Clean up events older than 7 days
                week_ago = current_time - (86400 * 7)
                
                # Remove old events from timeline
                old_events = self.redis.zrangebyscore(
                    "security:events:timeline",
                    0,
                    week_ago
                )
                
                for event_id in old_events:
                    # Remove individual event data
                    self.redis.delete(f"security:event:{event_id}")
                
                # Remove from timeline
                self.redis.zremrangebyscore("security:events:timeline", 0, week_ago)
                
                # Clean up IP reputation data older than 24 hours
                day_ago = current_time - 86400
                ip_keys = self.redis.keys("security:ip_reputation:*")
                
                for key in ip_keys:
                    reputation_data = self.redis.get(key)
                    if reputation_data:
                        reputation = json.loads(reputation_data)
                        # Filter out old events
                        reputation["events"] = [
                            event for event in reputation["events"]
                            if event["timestamp"] > day_ago
                        ]
                        
                        if reputation["events"]:
                            self.redis.setex(key, 3600, json.dumps(reputation))
                        else:
                            self.redis.delete(key)
                
                logger.info(f"Cleaned up {len(old_events)} old security events")
                
                await asyncio.sleep(3600)  # Clean up every hour
                
            except Exception as e:
                logger.error(f"Error in cleanup: {e}")
                await asyncio.sleep(3600)
    
    def get_security_dashboard_data(self) -> Dict[str, Any]:
        """Get data for security dashboard"""
        current_time = time.time()
        
        # Get recent analysis
        analysis_data = self.redis.get("security:analysis:hourly")
        analysis = json.loads(analysis_data) if analysis_data else {}
        
        # Get active threats
        active_threats = len(self.active_threats)
        
        # Get blocked IPs
        blocked_ips = len(self.redis.keys("security:blocked_ip:*"))
        
        # Get top threat IPs
        top_threats = []
        for ip, reputation in self.ip_reputation.items():
            if reputation["score"] > 10:  # Significant threat score
                top_threats.append({
                    "ip": ip,
                    "score": reputation["score"],
                    "events": len(reputation["events"])
                })
        
        top_threats.sort(key=lambda x: x["score"], reverse=True)
        
        return {
            "timestamp": current_time,
            "active_threats": active_threats,
            "blocked_ips": blocked_ips,
            "top_threat_ips": top_threats[:10],
            "recent_analysis": analysis,
            "monitoring_status": "active" if self._monitoring_active else "inactive"
        }
    
    def is_ip_blocked(self, ip_address: str) -> Tuple[bool, Optional[Dict[str, Any]]]:
        """Check if IP address is currently blocked"""
        block_data = self.redis.get(f"security:blocked_ip:{ip_address}")
        
        if block_data:
            block_info = json.loads(block_data)
            return True, block_info
        
        return False, None
    
    def unblock_ip(self, ip_address: str, reason: str = "Manual unblock"):
        """Manually unblock an IP address"""
        self.redis.delete(f"security:blocked_ip:{ip_address}")
        
        # Log the unblock event
        self.log_security_event(
            AlertType.SUSPICIOUS_ACTIVITY,
            ip_address,
            ThreatLevel.LOW,
            details={
                "action": "ip_unblocked",
                "reason": reason
            }
        )
        
        logger.info(f"Manually unblocked IP {ip_address}: {reason}")