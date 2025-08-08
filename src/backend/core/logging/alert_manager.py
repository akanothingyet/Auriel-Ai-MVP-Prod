"""
Advanced Alert Management System
================================

Manages log-based alerts, notifications, escalation policies,
and integrates with various notification channels.
"""

import os
import json
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import smtplib
import aiohttp
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from pathlib import Path

logger = logging.getLogger(__name__)

class AlertSeverity(Enum):
    """Alert severity levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class AlertStatus(Enum):
    """Alert status"""
    ACTIVE = "active"
    ACKNOWLEDGED = "acknowledged" 
    RESOLVED = "resolved"
    ESCALATED = "escalated"

class NotificationChannel(Enum):
    """Notification channel types"""
    EMAIL = "email"
    SLACK = "slack"
    WEBHOOK = "webhook"
    SMS = "sms"
    DISCORD = "discord"
    TEAMS = "teams"

@dataclass
class Alert:
    """Alert data structure"""
    alert_id: str
    name: str
    description: str
    severity: AlertSeverity
    status: AlertStatus
    created_at: datetime
    updated_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    source_index: Optional[str] = None
    matching_events: List[Dict[str, Any]] = None
    metadata: Dict[str, Any] = None
    escalation_level: int = 0
    notification_sent: bool = False

@dataclass
class NotificationChannel:
    """Notification channel configuration"""
    channel_type: NotificationChannel
    name: str
    enabled: bool = True
    config: Dict[str, Any] = None
    rate_limit_per_hour: int = 100
    rate_limit_per_day: int = 1000

@dataclass
class EscalationPolicy:
    """Alert escalation policy"""
    name: str
    enabled: bool = True
    escalation_rules: List[Dict[str, Any]] = None  # Rules for escalation
    max_escalation_level: int = 3
    escalation_delay_minutes: int = 30

class AlertManager:
    """Advanced alert management system"""
    
    def __init__(self,
                 alert_storage_path: str = "/var/lib/auriel-ai/alerts",
                 notification_config_path: str = "/etc/auriel-ai/notifications.json"):
        """
        Initialize alert manager.
        
        Args:
            alert_storage_path: Path to store alert data
            notification_config_path: Path to notification configuration
        """
        self.alert_storage_path = Path(alert_storage_path)
        self.notification_config_path = Path(notification_config_path)
        
        # Create storage directory
        self.alert_storage_path.mkdir(parents=True, exist_ok=True)
        
        # Active alerts
        self.active_alerts: Dict[str, Alert] = {}
        
        # Notification channels
        self.notification_channels: Dict[str, NotificationChannel] = {}
        
        # Escalation policies
        self.escalation_policies: Dict[str, EscalationPolicy] = {}
        
        # Rate limiting
        self.notification_counts = {}
        
        # Load configuration
        self._load_configuration()
        
        # Alert callbacks
        self.alert_callbacks: List[Callable] = []
        
        logger.info("Alert manager initialized")
    
    def _load_configuration(self):
        """Load notification and escalation configuration"""
        try:
            # Load notification channels
            if self.notification_config_path.exists():
                with open(self.notification_config_path, 'r') as f:
                    config = json.load(f)
                    
                for channel_config in config.get("notification_channels", []):
                    channel = NotificationChannel(
                        channel_type=NotificationChannel(channel_config["type"]),
                        name=channel_config["name"],
                        enabled=channel_config.get("enabled", True),
                        config=channel_config.get("config", {}),
                        rate_limit_per_hour=channel_config.get("rate_limit_per_hour", 100),
                        rate_limit_per_day=channel_config.get("rate_limit_per_day", 1000)
                    )
                    self.notification_channels[channel.name] = channel
                
                # Load escalation policies
                for policy_config in config.get("escalation_policies", []):
                    policy = EscalationPolicy(
                        name=policy_config["name"],
                        enabled=policy_config.get("enabled", True),
                        escalation_rules=policy_config.get("escalation_rules", []),
                        max_escalation_level=policy_config.get("max_escalation_level", 3),
                        escalation_delay_minutes=policy_config.get("escalation_delay_minutes", 30)
                    )
                    self.escalation_policies[policy.name] = policy
            else:
                # Create default configuration
                self._create_default_configuration()
                
        except Exception as e:
            logger.error(f"Error loading alert configuration: {e}")
            self._create_default_configuration()
    
    def _create_default_configuration(self):
        """Create default notification configuration"""
        default_config = {
            "notification_channels": [
                {
                    "type": "email",
                    "name": "default_email",
                    "enabled": True,
                    "config": {
                        "smtp_host": "localhost",
                        "smtp_port": 587,
                        "recipients": ["os.getenv('ADMIN_EMAIL')"]
                    },
                    "rate_limit_per_hour": 50,
                    "rate_limit_per_day": 500
                },
                {
                    "type": "slack",
                    "name": "default_slack",
                    "enabled": True,
                    "config": {
                        "webhook_url": "",
                        "channel": "#alerts"
                    },
                    "rate_limit_per_hour": 100,
                    "rate_limit_per_day": 1000
                }
            ],
            "escalation_policies": [
                {
                    "name": "default_escalation",
                    "enabled": True,
                    "escalation_rules": [
                        {
                            "level": 1,
                            "delay_minutes": 15,
                            "channels": ["default_email", "default_slack"]
                        },
                        {
                            "level": 2,
                            "delay_minutes": 30,
                            "channels": ["default_email"],
                            "recipients": ["manager@auriel-ai.com"]
                        },
                        {
                            "level": 3,
                            "delay_minutes": 60,
                            "channels": ["default_email"],
                            "recipients": ["cto@auriel-ai.com"]
                        }
                    ],
                    "max_escalation_level": 3,
                    "escalation_delay_minutes": 30
                }
            ]
        }
        
        # Save default configuration
        try:
            self.notification_config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.notification_config_path, 'w') as f:
                json.dump(default_config, f, indent=2)
            
            # Load the default configuration
            self._load_configuration()
            
        except Exception as e:
            logger.error(f"Error creating default configuration: {e}")
    
    async def create_alert(self,
                         name: str,
                         description: str,
                         severity: AlertSeverity,
                         source_index: Optional[str] = None,
                         matching_events: Optional[List[Dict[str, Any]]] = None,
                         metadata: Optional[Dict[str, Any]] = None) -> Alert:
        """
        Create a new alert.
        
        Args:
            name: Alert name
            description: Alert description
            severity: Alert severity
            source_index: Source index that triggered the alert
            matching_events: Events that matched the alert rule
            metadata: Additional metadata
            
        Returns:
            Created alert
        """
        try:
            alert_id = f"alert_{int(datetime.utcnow().timestamp())}_{len(self.active_alerts)}"
            
            alert = Alert(
                alert_id=alert_id,
                name=name,
                description=description,
                severity=severity,
                status=AlertStatus.ACTIVE,
                created_at=datetime.utcnow(),
                source_index=source_index,
                matching_events=matching_events or [],
                metadata=metadata or {}
            )
            
            # Store alert
            self.active_alerts[alert_id] = alert
            
            # Save to persistent storage
            await self._save_alert(alert)
            
            # Send notifications
            await self._send_alert_notifications(alert)
            
            # Trigger callbacks
            for callback in self.alert_callbacks:
                try:
                    if asyncio.iscoroutinefunction(callback):
                        await callback(alert)
                    else:
                        callback(alert)
                except Exception as e:
                    logger.error(f"Error in alert callback: {e}")
            
            logger.info(f"Created alert: {alert_id} ({severity.value})")
            
            return alert
            
        except Exception as e:
            logger.error(f"Error creating alert: {e}")
            raise
    
    async def acknowledge_alert(self, alert_id: str, acknowledged_by: str) -> bool:
        """
        Acknowledge an alert.
        
        Args:
            alert_id: Alert ID
            acknowledged_by: User who acknowledged the alert
            
        Returns:
            Success status
        """
        try:
            if alert_id not in self.active_alerts:
                logger.warning(f"Alert {alert_id} not found")
                return False
            
            alert = self.active_alerts[alert_id]
            alert.status = AlertStatus.ACKNOWLEDGED
            alert.acknowledged_at = datetime.utcnow()
            alert.acknowledged_by = acknowledged_by
            alert.updated_at = datetime.utcnow()
            
            # Save updated alert
            await self._save_alert(alert)
            
            # Send acknowledgment notification
            await self._send_acknowledgment_notification(alert)
            
            logger.info(f"Alert {alert_id} acknowledged by {acknowledged_by}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error acknowledging alert {alert_id}: {e}")
            return False
    
    async def resolve_alert(self, alert_id: str, resolved_by: Optional[str] = None) -> bool:
        """
        Resolve an alert.
        
        Args:
            alert_id: Alert ID
            resolved_by: User who resolved the alert
            
        Returns:
            Success status
        """
        try:
            if alert_id not in self.active_alerts:
                logger.warning(f"Alert {alert_id} not found")
                return False
            
            alert = self.active_alerts[alert_id]
            alert.status = AlertStatus.RESOLVED
            alert.resolved_at = datetime.utcnow()
            alert.updated_at = datetime.utcnow()
            
            if resolved_by:
                alert.metadata = alert.metadata or {}
                alert.metadata["resolved_by"] = resolved_by
            
            # Save updated alert
            await self._save_alert(alert)
            
            # Send resolution notification
            await self._send_resolution_notification(alert)
            
            # Remove from active alerts
            del self.active_alerts[alert_id]
            
            logger.info(f"Alert {alert_id} resolved")
            
            return True
            
        except Exception as e:
            logger.error(f"Error resolving alert {alert_id}: {e}")
            return False
    
    async def escalate_alert(self, alert_id: str) -> bool:
        """
        Escalate an alert to the next level.
        
        Args:
            alert_id: Alert ID
            
        Returns:
            Success status
        """
        try:
            if alert_id not in self.active_alerts:
                logger.warning(f"Alert {alert_id} not found")
                return False
            
            alert = self.active_alerts[alert_id]
            
            # Find applicable escalation policy
            escalation_policy = self._get_escalation_policy(alert)
            
            if not escalation_policy:
                logger.warning(f"No escalation policy found for alert {alert_id}")
                return False
            
            # Check if we can escalate further
            if alert.escalation_level >= escalation_policy.max_escalation_level:
                logger.warning(f"Alert {alert_id} already at maximum escalation level")
                return False
            
            # Escalate
            alert.escalation_level += 1
            alert.status = AlertStatus.ESCALATED
            alert.updated_at = datetime.utcnow()
            
            # Send escalation notifications
            await self._send_escalation_notifications(alert, escalation_policy)
            
            # Save updated alert
            await self._save_alert(alert)
            
            logger.info(f"Alert {alert_id} escalated to level {alert.escalation_level}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error escalating alert {alert_id}: {e}")
            return False
    
    async def get_active_alerts(self, 
                              severity_filter: Optional[List[AlertSeverity]] = None,
                              status_filter: Optional[List[AlertStatus]] = None) -> List[Alert]:
        """
        Get active alerts with optional filtering.
        
        Args:
            severity_filter: Filter by severity levels
            status_filter: Filter by status
            
        Returns:
            List of matching alerts
        """
        alerts = list(self.active_alerts.values())
        
        if severity_filter:
            alerts = [a for a in alerts if a.severity in severity_filter]
        
        if status_filter:
            alerts = [a for a in alerts if a.status in status_filter]
        
        # Sort by severity and creation time
        severity_order = {
            AlertSeverity.CRITICAL: 0,
            AlertSeverity.HIGH: 1,
            AlertSeverity.MEDIUM: 2,
            AlertSeverity.LOW: 3
        }
        
        alerts.sort(key=lambda a: (severity_order[a.severity], a.created_at))
        
        return alerts
    
    async def get_alert_statistics(self, 
                                 time_range_hours: int = 24) -> Dict[str, Any]:
        """
        Get alert statistics for the specified time range.
        
        Args:
            time_range_hours: Time range in hours
            
        Returns:
            Alert statistics
        """
        try:
            # This would typically query a database or log files
            # For now, we'll use the active alerts and stored data
            
            cutoff_time = datetime.utcnow() - timedelta(hours=time_range_hours)
            
            # Count alerts by severity
            severity_counts = {severity.value: 0 for severity in AlertSeverity}
            status_counts = {status.value: 0 for status in AlertStatus}
            
            total_alerts = 0
            resolved_alerts = 0
            average_resolution_time = 0
            
            # Analyze active alerts
            for alert in self.active_alerts.values():
                if alert.created_at >= cutoff_time:
                    total_alerts += 1
                    severity_counts[alert.severity.value] += 1
                    status_counts[alert.status.value] += 1
            
            # Load historical data (simplified)
            historical_alerts = await self._load_historical_alerts(cutoff_time)
            
            for alert_data in historical_alerts:
                total_alerts += 1
                severity_counts[alert_data.get("severity", "low")] += 1
                
                if alert_data.get("resolved_at"):
                    resolved_alerts += 1
                    
                    # Calculate resolution time
                    created_at = datetime.fromisoformat(alert_data["created_at"])
                    resolved_at = datetime.fromisoformat(alert_data["resolved_at"])
                    resolution_time = (resolved_at - created_at).total_seconds() / 60  # minutes
                    average_resolution_time += resolution_time
            
            # Calculate averages
            if resolved_alerts > 0:
                average_resolution_time = average_resolution_time / resolved_alerts
            
            resolution_rate = (resolved_alerts / total_alerts * 100) if total_alerts > 0 else 0
            
            return {
                "time_range_hours": time_range_hours,
                "total_alerts": total_alerts,
                "active_alerts": len(self.active_alerts),
                "resolved_alerts": resolved_alerts,
                "resolution_rate_percent": round(resolution_rate, 2),
                "average_resolution_time_minutes": round(average_resolution_time, 2),
                "severity_distribution": severity_counts,
                "status_distribution": status_counts,
                "generated_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error getting alert statistics: {e}")
            return {"error": str(e)}
    
    def add_alert_callback(self, callback: Callable):
        """Add a callback function for alert events"""
        self.alert_callbacks.append(callback)
    
    def remove_alert_callback(self, callback: Callable):
        """Remove a callback function"""
        if callback in self.alert_callbacks:
            self.alert_callbacks.remove(callback)
    
    async def _send_alert_notifications(self, alert: Alert):
        """Send notifications for a new alert"""
        try:
            # Determine which channels to use based on severity
            channels_to_use = self._get_notification_channels_for_severity(alert.severity)
            
            for channel_name in channels_to_use:
                if channel_name in self.notification_channels:
                    channel = self.notification_channels[channel_name]
                    
                    # Check rate limits
                    if self._check_rate_limit(channel):
                        await self._send_notification(channel, alert, "alert")
                    else:
                        logger.warning(f"Rate limit exceeded for channel {channel_name}")
            
            alert.notification_sent = True
            
        except Exception as e:
            logger.error(f"Error sending alert notifications: {e}")
    
    async def _send_acknowledgment_notification(self, alert: Alert):
        """Send acknowledgment notification"""
        try:
            # Send to fewer channels for acknowledgments
            primary_channels = ["default_email"]  # Configure as needed
            
            for channel_name in primary_channels:
                if channel_name in self.notification_channels:
                    channel = self.notification_channels[channel_name]
                    await self._send_notification(channel, alert, "acknowledgment")
                    
        except Exception as e:
            logger.error(f"Error sending acknowledgment notification: {e}")
    
    async def _send_resolution_notification(self, alert: Alert):
        """Send resolution notification"""
        try:
            # Send to primary channels for resolutions
            primary_channels = ["default_email"]  # Configure as needed
            
            for channel_name in primary_channels:
                if channel_name in self.notification_channels:
                    channel = self.notification_channels[channel_name]
                    await self._send_notification(channel, alert, "resolution")
                    
        except Exception as e:
            logger.error(f"Error sending resolution notification: {e}")
    
    async def _send_escalation_notifications(self, alert: Alert, policy: EscalationPolicy):
        """Send escalation notifications"""
        try:
            # Find escalation rule for current level
            escalation_rule = None
            for rule in policy.escalation_rules:
                if rule["level"] == alert.escalation_level:
                    escalation_rule = rule
                    break
            
            if not escalation_rule:
                logger.warning(f"No escalation rule found for level {alert.escalation_level}")
                return
            
            # Send to escalation channels
            for channel_name in escalation_rule.get("channels", []):
                if channel_name in self.notification_channels:
                    channel = self.notification_channels[channel_name]
                    await self._send_notification(channel, alert, "escalation")
                    
        except Exception as e:
            logger.error(f"Error sending escalation notifications: {e}")
    
    async def _send_notification(self, channel: NotificationChannel, alert: Alert, notification_type: str):
        """Send notification through specific channel"""
        try:
            if channel.channel_type == NotificationChannel.EMAIL:
                await self._send_email_notification(channel, alert, notification_type)
            elif channel.channel_type == NotificationChannel.SLACK:
                await self._send_slack_notification(channel, alert, notification_type)
            elif channel.channel_type == NotificationChannel.WEBHOOK:
                await self._send_webhook_notification(channel, alert, notification_type)
            else:
                logger.warning(f"Unsupported notification channel: {channel.channel_type}")
                
        except Exception as e:
            logger.error(f"Error sending {notification_type} notification via {channel.name}: {e}")
    
    async def _send_email_notification(self, channel: NotificationChannel, alert: Alert, notification_type: str):
        """Send email notification"""
        try:
            config = channel.config
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = config.get('from_addr', 'alerts@auriel-ai.com')
            msg['To'] = ', '.join(config.get('recipients', []))
            
            # Subject line based on notification type
            if notification_type == "alert":
                subject = f"🚨 ALERT: {alert.name} ({alert.severity.value.upper()})"
            elif notification_type == "acknowledgment":
                subject = f"✅ ACKNOWLEDGED: {alert.name}"
            elif notification_type == "resolution":
                subject = f"✅ RESOLVED: {alert.name}"
            elif notification_type == "escalation":
                subject = f"⚠️ ESCALATED: {alert.name} (Level {alert.escalation_level})"
            else:
                subject = f"ALERT: {alert.name}"
            
            msg['Subject'] = subject
            
            # Email body
            body = self._format_alert_for_email(alert, notification_type)
            msg.attach(MIMEText(body, 'html'))
            
            # Send email
            server = smtplib.SMTP(config.get('smtp_host', 'localhost'), config.get('smtp_port', 587))
            
            if config.get('use_tls', True):
                server.starttls()
            
            if config.get('username') and config.get('password'):
                server.login(config['username'], config['password'])
            
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Email notification sent for alert {alert.alert_id}")
            
        except Exception as e:
            logger.error(f"Error sending email notification: {e}")
    
    async def _send_slack_notification(self, channel: NotificationChannel, alert: Alert, notification_type: str):
        """Send Slack notification"""
        try:
            config = channel.config
            webhook_url = config.get('webhook_url')
            
            if not webhook_url:
                logger.error("Slack webhook URL not configured")
                return
            
            # Format message for Slack
            slack_message = self._format_alert_for_slack(alert, notification_type)
            
            # Send to Slack
            async with aiohttp.ClientSession() as session:
                async with session.post(webhook_url, json=slack_message) as response:
                    if response.status == 200:
                        logger.info(f"Slack notification sent for alert {alert.alert_id}")
                    else:
                        logger.error(f"Slack notification failed: {response.status}")
                        
        except Exception as e:
            logger.error(f"Error sending Slack notification: {e}")
    
    async def _send_webhook_notification(self, channel: NotificationChannel, alert: Alert, notification_type: str):
        """Send webhook notification"""
        try:
            config = channel.config
            webhook_url = config.get('webhook_url')
            
            if not webhook_url:
                logger.error("Webhook URL not configured")
                return
            
            # Prepare webhook payload
            payload = {
                "notification_type": notification_type,
                "alert": asdict(alert),
                "timestamp": datetime.utcnow().isoformat()
            }
            
            # Add custom fields from config
            if config.get('static_payload'):
                payload.update(config['static_payload'])
            
            # Send webhook
            async with aiohttp.ClientSession() as session:
                async with session.post(webhook_url, json=payload) as response:
                    if response.status == 200:
                        logger.info(f"Webhook notification sent for alert {alert.alert_id}")
                    else:
                        logger.error(f"Webhook notification failed: {response.status}")
                        
        except Exception as e:
            logger.error(f"Error sending webhook notification: {e}")
    
    def _format_alert_for_email(self, alert: Alert, notification_type: str) -> str:
        """Format alert for email notification"""
        html = f"""
        <html>
        <body>
        <h2>Auriel AI Alert - {notification_type.title()}</h2>
        
        <table border="1" cellpadding="5" cellspacing="0">
        <tr><td><b>Alert ID</b></td><td>{alert.alert_id}</td></tr>
        <tr><td><b>Name</b></td><td>{alert.name}</td></tr>
        <tr><td><b>Severity</b></td><td>{alert.severity.value.upper()}</td></tr>
        <tr><td><b>Status</b></td><td>{alert.status.value.upper()}</td></tr>
        <tr><td><b>Created</b></td><td>{alert.created_at}</td></tr>
        <tr><td><b>Description</b></td><td>{alert.description}</td></tr>
        """
        
        if alert.acknowledged_by:
            html += f"<tr><td><b>Acknowledged By</b></td><td>{alert.acknowledged_by}</td></tr>"
        
        if alert.escalation_level > 0:
            html += f"<tr><td><b>Escalation Level</b></td><td>{alert.escalation_level}</td></tr>"
        
        html += "</table>"
        
        # Add matching events if available
        if alert.matching_events:
            html += "<h3>Recent Events:</h3><ul>"
            for event in alert.matching_events[:5]:  # Show first 5 events
                html += f"<li>{event.get('message', 'No message')}</li>"
            html += "</ul>"
        
        html += "</body></html>"
        
        return html
    
    def _format_alert_for_slack(self, alert: Alert, notification_type: str) -> Dict[str, Any]:
        """Format alert for Slack notification"""
        # Color based on severity
        color_map = {
            AlertSeverity.CRITICAL: "danger",
            AlertSeverity.HIGH: "warning", 
            AlertSeverity.MEDIUM: "good",
            AlertSeverity.LOW: "#439FE0"
        }
        
        # Emoji based on notification type
        emoji_map = {
            "alert": "🚨",
            "acknowledgment": "✅",
            "resolution": "✅",
            "escalation": "⚠️"
        }
        
        fields = [
            {
                "title": "Alert ID",
                "value": alert.alert_id,
                "short": True
            },
            {
                "title": "Severity",
                "value": alert.severity.value.upper(),
                "short": True
            },
            {
                "title": "Status", 
                "value": alert.status.value.upper(),
                "short": True
            },
            {
                "title": "Created",
                "value": alert.created_at.strftime("%Y-%m-%d %H:%M:%S UTC"),
                "short": True
            }
        ]
        
        if alert.acknowledged_by:
            fields.append({
                "title": "Acknowledged By",
                "value": alert.acknowledged_by,
                "short": True
            })
        
        return {
            "attachments": [
                {
                    "color": color_map.get(alert.severity, "good"),
                    "title": f"{emoji_map.get(notification_type, '🔔')} {alert.name}",
                    "text": alert.description,
                    "fields": fields,
                    "ts": int(alert.created_at.timestamp())
                }
            ]
        }
    
    def _get_notification_channels_for_severity(self, severity: AlertSeverity) -> List[str]:
        """Get notification channels based on alert severity"""
        # Configure channel routing based on severity
        if severity == AlertSeverity.CRITICAL:
            return ["default_email", "default_slack"]  # All channels for critical
        elif severity == AlertSeverity.HIGH:
            return ["default_email", "default_slack"]
        elif severity == AlertSeverity.MEDIUM:
            return ["default_slack"]
        else:  # LOW
            return ["default_slack"]
    
    def _check_rate_limit(self, channel: NotificationChannel) -> bool:
        """Check if notification is within rate limits"""
        now = datetime.utcnow()
        channel_key = channel.name
        
        # Initialize counters if needed
        if channel_key not in self.notification_counts:
            self.notification_counts[channel_key] = {
                "hourly": {"count": 0, "reset_time": now + timedelta(hours=1)},
                "daily": {"count": 0, "reset_time": now + timedelta(days=1)}
            }
        
        counts = self.notification_counts[channel_key]
        
        # Reset counters if needed
        if now >= counts["hourly"]["reset_time"]:
            counts["hourly"] = {"count": 0, "reset_time": now + timedelta(hours=1)}
        
        if now >= counts["daily"]["reset_time"]:
            counts["daily"] = {"count": 0, "reset_time": now + timedelta(days=1)}
        
        # Check limits
        if counts["hourly"]["count"] >= channel.rate_limit_per_hour:
            return False
        
        if counts["daily"]["count"] >= channel.rate_limit_per_day:
            return False
        
        # Increment counters
        counts["hourly"]["count"] += 1
        counts["daily"]["count"] += 1
        
        return True
    
    def _get_escalation_policy(self, alert: Alert) -> Optional[EscalationPolicy]:
        """Get escalation policy for an alert"""
        # For now, return default policy
        # In production, this would be based on alert metadata, severity, etc.
        return self.escalation_policies.get("default_escalation")
    
    async def _save_alert(self, alert: Alert):
        """Save alert to persistent storage"""
        try:
            alert_file = self.alert_storage_path / f"{alert.alert_id}.json"
            
            # Convert alert to dict for JSON serialization
            alert_dict = asdict(alert)
            
            # Convert datetime objects to ISO format
            for field in ["created_at", "updated_at", "resolved_at", "acknowledged_at"]:
                if alert_dict[field]:
                    alert_dict[field] = alert_dict[field].isoformat()
            
            # Convert enums to strings
            alert_dict["severity"] = alert_dict["severity"].value
            alert_dict["status"] = alert_dict["status"].value
            
            with open(alert_file, 'w') as f:
                json.dump(alert_dict, f, indent=2, default=str)
                
        except Exception as e:
            logger.error(f"Error saving alert {alert.alert_id}: {e}")
    
    async def _load_historical_alerts(self, since: datetime) -> List[Dict[str, Any]]:
        """Load historical alerts from storage"""
        try:
            historical_alerts = []
            
            for alert_file in self.alert_storage_path.glob("*.json"):
                try:
                    with open(alert_file, 'r') as f:
                        alert_data = json.load(f)
                    
                    # Check if alert is within time range
                    created_at = datetime.fromisoformat(alert_data["created_at"])
                    if created_at >= since:
                        historical_alerts.append(alert_data)
                        
                except Exception as e:
                    logger.error(f"Error loading alert file {alert_file}: {e}")
            
            return historical_alerts
            
        except Exception as e:
            logger.error(f"Error loading historical alerts: {e}")
            return []

# Global alert manager instance
_alert_manager = None

def get_alert_manager() -> AlertManager:
    """Get global alert manager instance"""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager