"""
Learning trigger system for automated model retraining.
"""

from typing import Dict, Any, List, Optional, Callable, Tuple
from datetime import datetime, timedelta
from enum import Enum
import logging
import json
from uuid import uuid4

from ..storage.database import get_session
from ..storage.schema import LearningTrigger, TriggerEvent, PerformanceMetric
from ..analytics.outlier_detection import OutlierDetector
from ..analytics.trend_analysis import TrendAnalyzer

logger = logging.getLogger(__name__)


class TriggerType(Enum):
    """Types of learning triggers."""
    THRESHOLD = "threshold"
    SCHEDULED = "scheduled"
    EVENT = "event"
    MANUAL = "manual"
    EMERGENCY = "emergency"


class ThresholdTrigger:
    """Threshold-based learning trigger."""
    
    def __init__(
        self,
        name: str,
        metric_type: str,
        threshold_value: float,
        comparison: str = 'below',
        consecutive_violations: int = 3,
        time_window_hours: int = 24
    ):
        """Initialize threshold trigger.
        
        Args:
            name: Trigger name
            metric_type: Metric to monitor
            threshold_value: Threshold value
            comparison: 'below', 'above', or 'outside_range'
            consecutive_violations: Required consecutive violations
            time_window_hours: Time window for violations
        """
        self.name = name
        self.metric_type = metric_type
        self.threshold_value = threshold_value
        self.comparison = comparison
        self.consecutive_violations = consecutive_violations
        self.time_window_hours = time_window_hours
        self.logger = logging.getLogger(f"{self.__class__.__name__}.{name}")
    
    def check_trigger(self) -> Tuple[bool, Optional[str]]:
        """Check if trigger conditions are met.
        
        Returns:
            Tuple of (should_trigger, reason)
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=self.time_window_hours)
        
        with get_session() as session:
            # Get recent metrics
            metrics = session.query(
                PerformanceMetric.value,
                PerformanceMetric.recorded_at
            ).filter(
                PerformanceMetric.metric_type == self.metric_type,
                PerformanceMetric.recorded_at >= cutoff_time
            ).order_by(PerformanceMetric.recorded_at.desc()).all()
            
            if len(metrics) < self.consecutive_violations:
                return False, None
            
            # Check violations
            violations = 0
            for value, _ in metrics[:self.consecutive_violations]:
                if self._check_violation(value):
                    violations += 1
            
            if violations >= self.consecutive_violations:
                reason = (
                    f"{self.metric_type} {self.comparison} {self.threshold_value} "
                    f"for {violations} consecutive readings"
                )
                return True, reason
            
            return False, None
    
    def _check_violation(self, value: float) -> bool:
        """Check if value violates threshold."""
        if self.comparison == 'below':
            return value < self.threshold_value
        elif self.comparison == 'above':
            return value > self.threshold_value
        elif self.comparison == 'outside_range':
            # Threshold value should be tuple (min, max)
            if isinstance(self.threshold_value, (list, tuple)):
                return value < self.threshold_value[0] or value > self.threshold_value[1]
        return False
    
    def get_configuration(self) -> Dict[str, Any]:
        """Get trigger configuration."""
        return {
            'metric_type': self.metric_type,
            'threshold_value': self.threshold_value,
            'comparison': self.comparison,
            'consecutive_violations': self.consecutive_violations,
            'time_window_hours': self.time_window_hours
        }


class ScheduledTrigger:
    """Scheduled learning trigger."""
    
    def __init__(
        self,
        name: str,
        schedule_type: str = 'daily',
        hour: int = 2,
        day_of_week: Optional[int] = None,
        day_of_month: Optional[int] = None
    ):
        """Initialize scheduled trigger.
        
        Args:
            name: Trigger name
            schedule_type: 'hourly', 'daily', 'weekly', 'monthly'
            hour: Hour of day (0-23)
            day_of_week: Day of week (0-6, Monday is 0)
            day_of_month: Day of month (1-31)
        """
        self.name = name
        self.schedule_type = schedule_type
        self.hour = hour
        self.day_of_week = day_of_week
        self.day_of_month = day_of_month
        self.logger = logging.getLogger(f"{self.__class__.__name__}.{name}")
    
    def check_trigger(self, last_triggered: Optional[datetime] = None) -> Tuple[bool, Optional[str]]:
        """Check if scheduled trigger should fire.
        
        Args:
            last_triggered: Last trigger time
            
        Returns:
            Tuple of (should_trigger, reason)
        """
        now = datetime.utcnow()
        
        if self.schedule_type == 'hourly':
            if last_triggered and (now - last_triggered).total_seconds() < 3600:
                return False, None
            return True, "Hourly schedule"
        
        elif self.schedule_type == 'daily':
            if last_triggered and last_triggered.date() == now.date():
                return False, None
            if now.hour >= self.hour:
                return True, f"Daily schedule at {self.hour}:00 UTC"
        
        elif self.schedule_type == 'weekly':
            if self.day_of_week is not None and now.weekday() == self.day_of_week:
                if last_triggered and last_triggered.date() == now.date():
                    return False, None
                if now.hour >= self.hour:
                    return True, f"Weekly schedule on day {self.day_of_week} at {self.hour}:00 UTC"
        
        elif self.schedule_type == 'monthly':
            if self.day_of_month is not None and now.day == self.day_of_month:
                if last_triggered and last_triggered.date() == now.date():
                    return False, None
                if now.hour >= self.hour:
                    return True, f"Monthly schedule on day {self.day_of_month} at {self.hour}:00 UTC"
        
        return False, None
    
    def get_configuration(self) -> Dict[str, Any]:
        """Get trigger configuration."""
        return {
            'schedule_type': self.schedule_type,
            'hour': self.hour,
            'day_of_week': self.day_of_week,
            'day_of_month': self.day_of_month
        }


class EventTrigger:
    """Event-driven learning trigger."""
    
    def __init__(
        self,
        name: str,
        event_type: str,
        event_threshold: int = 1,
        time_window_hours: int = 1
    ):
        """Initialize event trigger.
        
        Args:
            name: Trigger name
            event_type: Type of event to monitor
            event_threshold: Number of events to trigger
            time_window_hours: Time window for events
        """
        self.name = name
        self.event_type = event_type
        self.event_threshold = event_threshold
        self.time_window_hours = time_window_hours
        self.logger = logging.getLogger(f"{self.__class__.__name__}.{name}")
        self._event_queue = []
    
    def record_event(self, event_data: Dict[str, Any]) -> None:
        """Record an event."""
        self._event_queue.append({
            'timestamp': datetime.utcnow(),
            'data': event_data
        })
        
        # Clean old events
        cutoff = datetime.utcnow() - timedelta(hours=self.time_window_hours)
        self._event_queue = [
            e for e in self._event_queue 
            if e['timestamp'] > cutoff
        ]
    
    def check_trigger(self) -> Tuple[bool, Optional[str]]:
        """Check if trigger conditions are met."""
        if len(self._event_queue) >= self.event_threshold:
            reason = f"{len(self._event_queue)} {self.event_type} events in {self.time_window_hours} hours"
            return True, reason
        return False, None
    
    def get_configuration(self) -> Dict[str, Any]:
        """Get trigger configuration."""
        return {
            'event_type': self.event_type,
            'event_threshold': self.event_threshold,
            'time_window_hours': self.time_window_hours,
            'queued_events': len(self._event_queue)
        }


class LearningTriggerManager:
    """Manages all learning triggers."""
    
    def __init__(self):
        """Initialize trigger manager."""
        self.logger = logging.getLogger(self.__class__.__name__)
        self.triggers: Dict[str, Any] = {}
        self.outlier_detector = OutlierDetector()
        self.trend_analyzer = TrendAnalyzer()
        self._load_triggers()
    
    def _load_triggers(self) -> None:
        """Load triggers from database."""
        with get_session() as session:
            db_triggers = session.query(LearningTrigger).filter(
                LearningTrigger.is_active == True
            ).all()
            
            for db_trigger in db_triggers:
                try:
                    if db_trigger.trigger_type == TriggerType.THRESHOLD.value:
                        config = db_trigger.configuration or {}
                        trigger = ThresholdTrigger(
                            name=db_trigger.trigger_name,
                            **config
                        )
                    elif db_trigger.trigger_type == TriggerType.SCHEDULED.value:
                        config = db_trigger.configuration or {}
                        trigger = ScheduledTrigger(
                            name=db_trigger.trigger_name,
                            **config
                        )
                    elif db_trigger.trigger_type == TriggerType.EVENT.value:
                        config = db_trigger.configuration or {}
                        trigger = EventTrigger(
                            name=db_trigger.trigger_name,
                            **config
                        )
                    else:
                        continue
                    
                    self.triggers[db_trigger.trigger_name] = {
                        'trigger': trigger,
                        'db_id': db_trigger.id,
                        'last_triggered': db_trigger.last_triggered
                    }
                    
                except Exception as e:
                    self.logger.error(f"Failed to load trigger {db_trigger.trigger_name}: {e}")
    
    def register_trigger(
        self,
        trigger_type: TriggerType,
        name: str,
        configuration: Dict[str, Any]
    ) -> bool:
        """Register a new trigger.
        
        Args:
            trigger_type: Type of trigger
            name: Unique trigger name
            configuration: Trigger configuration
            
        Returns:
            Success status
        """
        try:
            with get_session() as session:
                # Check if trigger already exists
                existing = session.query(LearningTrigger).filter_by(
                    trigger_name=name
                ).first()
                
                if existing:
                    # Update existing trigger
                    existing.trigger_type = trigger_type.value
                    existing.configuration = configuration
                    existing.is_active = True
                else:
                    # Create new trigger
                    db_trigger = LearningTrigger(
                        trigger_type=trigger_type.value,
                        trigger_name=name,
                        configuration=configuration,
                        is_active=True
                    )
                    session.add(db_trigger)
                
                session.commit()
                
                # Reload triggers
                self._load_triggers()
                
                self.logger.info(f"Registered trigger: {name} ({trigger_type.value})")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to register trigger {name}: {e}")
            return False
    
    def check_all_triggers(self) -> List[Dict[str, Any]]:
        """Check all active triggers.
        
        Returns:
            List of triggers that should fire
        """
        triggered = []
        
        for name, trigger_info in self.triggers.items():
            try:
                trigger = trigger_info['trigger']
                last_triggered = trigger_info['last_triggered']
                
                # Check based on trigger type
                if isinstance(trigger, ThresholdTrigger):
                    should_trigger, reason = trigger.check_trigger()
                elif isinstance(trigger, ScheduledTrigger):
                    should_trigger, reason = trigger.check_trigger(last_triggered)
                elif isinstance(trigger, EventTrigger):
                    should_trigger, reason = trigger.check_trigger()
                else:
                    continue
                
                if should_trigger:
                    triggered.append({
                        'name': name,
                        'type': type(trigger).__name__,
                        'reason': reason,
                        'db_id': trigger_info['db_id']
                    })
                    
            except Exception as e:
                self.logger.error(f"Error checking trigger {name}: {e}")
        
        return triggered
    
    def fire_trigger(
        self,
        trigger_name: str,
        reason: str,
        callback: Optional[Callable] = None
    ) -> str:
        """Fire a trigger and record the event.
        
        Args:
            trigger_name: Name of trigger to fire
            reason: Reason for firing
            callback: Optional callback function
            
        Returns:
            Learning job ID
        """
        if trigger_name not in self.triggers:
            raise ValueError(f"Unknown trigger: {trigger_name}")
        
        trigger_info = self.triggers[trigger_name]
        job_id = str(uuid4())
        
        try:
            with get_session() as session:
                # Get current metrics snapshot
                metrics_snapshot = self._get_metrics_snapshot()
                
                # Create trigger event
                event = TriggerEvent(
                    trigger_id=trigger_info['db_id'],
                    trigger_reason=reason,
                    metrics_snapshot=metrics_snapshot,
                    learning_job_id=job_id,
                    status='initiated'
                )
                session.add(event)
                
                # Update trigger
                trigger = session.query(LearningTrigger).filter_by(
                    id=trigger_info['db_id']
                ).first()
                if trigger:
                    trigger.last_triggered = datetime.utcnow()
                    trigger.trigger_count += 1
                
                session.commit()
            
            # Execute callback if provided
            if callback:
                try:
                    callback(job_id, trigger_name, reason)
                except Exception as e:
                    self.logger.error(f"Callback failed for trigger {trigger_name}: {e}")
            
            self.logger.info(f"Fired trigger {trigger_name}: {reason}")
            return job_id
            
        except Exception as e:
            self.logger.error(f"Failed to fire trigger {trigger_name}: {e}")
            raise
    
    def _get_metrics_snapshot(self) -> Dict[str, Any]:
        """Get current metrics snapshot."""
        with get_session() as session:
            # Get recent metric averages
            recent_metrics = session.query(
                PerformanceMetric.platform,
                PerformanceMetric.metric_type,
                func.avg(PerformanceMetric.value).label('avg_value'),
                func.count(PerformanceMetric.id).label('count')
            ).filter(
                PerformanceMetric.recorded_at >= datetime.utcnow() - timedelta(days=7)
            ).group_by(
                PerformanceMetric.platform,
                PerformanceMetric.metric_type
            ).all()
            
            snapshot = {
                'timestamp': datetime.utcnow().isoformat(),
                'metrics': [
                    {
                        'platform': platform,
                        'metric_type': metric_type,
                        'avg_value': float(avg_value),
                        'sample_count': count
                    }
                    for platform, metric_type, avg_value, count in recent_metrics
                ]
            }
            
            return snapshot
    
    def manual_trigger(
        self,
        reason: str,
        user_id: Optional[str] = None,
        callback: Optional[Callable] = None
    ) -> str:
        """Manually trigger learning.
        
        Args:
            reason: Reason for manual trigger
            user_id: User initiating trigger
            callback: Optional callback function
            
        Returns:
            Learning job ID
        """
        # Create or get manual trigger
        manual_trigger_name = f"manual_{user_id or 'system'}"
        
        if manual_trigger_name not in self.triggers:
            self.register_trigger(
                TriggerType.MANUAL,
                manual_trigger_name,
                {'user_id': user_id}
            )
        
        return self.fire_trigger(
            manual_trigger_name,
            f"Manual trigger: {reason}",
            callback
        )
    
    def emergency_trigger(
        self,
        reason: str,
        severity: str = 'high',
        callback: Optional[Callable] = None
    ) -> str:
        """Emergency learning trigger.
        
        Args:
            reason: Emergency reason
            severity: 'high', 'critical'
            callback: Optional callback function
            
        Returns:
            Learning job ID
        """
        # Create emergency trigger
        emergency_trigger_name = "emergency_system"
        
        if emergency_trigger_name not in self.triggers:
            self.register_trigger(
                TriggerType.EMERGENCY,
                emergency_trigger_name,
                {'severity': severity}
            )
        
        return self.fire_trigger(
            emergency_trigger_name,
            f"EMERGENCY ({severity}): {reason}",
            callback
        )
    
    def get_trigger_history(
        self,
        trigger_name: Optional[str] = None,
        days_back: int = 30
    ) -> List[Dict[str, Any]]:
        """Get trigger history.
        
        Args:
            trigger_name: Optional specific trigger
            days_back: Days of history
            
        Returns:
            List of trigger events
        """
        cutoff_date = datetime.utcnow() - timedelta(days=days_back)
        
        with get_session() as session:
            query = session.query(
                TriggerEvent,
                LearningTrigger.trigger_name
            ).join(
                LearningTrigger
            ).filter(
                TriggerEvent.triggered_at >= cutoff_date
            )
            
            if trigger_name:
                query = query.filter(LearningTrigger.trigger_name == trigger_name)
            
            events = query.order_by(TriggerEvent.triggered_at.desc()).all()
            
            return [
                {
                    'trigger_name': trigger_name,
                    'triggered_at': event.triggered_at,
                    'reason': event.trigger_reason,
                    'job_id': event.learning_job_id,
                    'status': event.status,
                    'metrics_snapshot': event.metrics_snapshot
                }
                for event, trigger_name in events
            ]


# Import sqlalchemy func
from sqlalchemy import func