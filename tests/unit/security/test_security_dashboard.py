"""
Unit tests for Security Dashboard
Tests security monitoring, threat detection, and compliance reporting
"""

import pytest
import json
import time
import sqlite3
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock
from collections import defaultdict

from backend.core.security.security_dashboard import (
    SecurityDashboard,
    SecurityMetrics,
    ThreatIntelligence,
    ComplianceReport,
    AlertSeverity,
    SecurityEvent
)


class TestSecurityDashboard:
    """Test suite for Security Dashboard"""
    
    @pytest.fixture
    def dashboard(self, temp_directory):
        """Create SecurityDashboard instance for testing"""
        db_path = f"{temp_directory}/security_test.db"
        return SecurityDashboard(database_path=db_path)
    
    @pytest.fixture
    def sample_security_event(self):
        """Create sample security event"""
        return SecurityEvent(
            event_id="evt_123",
            event_type="input_validation_failure",
            severity=AlertSeverity.HIGH,
            source_ip="192.168.1.100",
            user_id="test_user",
            timestamp=datetime.now(),
            details={
                "attack_type": "sql_injection",
                "payload": "'; DROP TABLE users; --",
                "blocked": True
            }
        )
    
    @pytest.fixture
    def sample_metrics(self):
        """Create sample security metrics"""
        return SecurityMetrics(
            total_requests=10000,
            blocked_requests=150,
            attack_attempts=75,
            unique_attackers=25,
            avg_risk_score=0.15,
            success_rate=98.5,
            response_time_p95=120.0,
            critical_incidents=3
        )
    
    def test_dashboard_initialization(self, dashboard):
        """Test SecurityDashboard initialization"""
        assert dashboard is not None
        assert hasattr(dashboard, 'log_security_event')
        assert hasattr(dashboard, 'generate_metrics')
        assert hasattr(dashboard, 'get_threat_intelligence')
        assert dashboard.database_path is not None
    
    @pytest.mark.unit
    def test_security_event_creation(self, sample_security_event):
        """Test SecurityEvent object creation"""
        assert sample_security_event.event_id == "evt_123"
        assert sample_security_event.event_type == "input_validation_failure"
        assert sample_security_event.severity == AlertSeverity.HIGH
        assert sample_security_event.source_ip == "192.168.1.100"
        assert sample_security_event.user_id == "test_user"
        assert isinstance(sample_security_event.timestamp, datetime)
        assert "attack_type" in sample_security_event.details
    
    @pytest.mark.unit
    def test_security_metrics_creation(self, sample_metrics):
        """Test SecurityMetrics object creation"""
        assert sample_metrics.total_requests == 10000
        assert sample_metrics.blocked_requests == 150
        assert sample_metrics.attack_attempts == 75
        assert sample_metrics.unique_attackers == 25
        assert sample_metrics.avg_risk_score == 0.15
        assert sample_metrics.success_rate == 98.5
        assert sample_metrics.response_time_p95 == 120.0
        assert sample_metrics.critical_incidents == 3
    
    @pytest.mark.unit
    def test_alert_severity_enum(self):
        """Test AlertSeverity enum values"""
        assert AlertSeverity.LOW.value == "low"
        assert AlertSeverity.MEDIUM.value == "medium"
        assert AlertSeverity.HIGH.value == "high"
        assert AlertSeverity.CRITICAL.value == "critical"
    
    @pytest.mark.unit
    def test_database_initialization(self, dashboard):
        """Test security database initialization"""
        # Database should be created and tables initialized
        with sqlite3.connect(dashboard.database_path) as conn:
            cursor = conn.cursor()
            
            # Check if security_events table exists
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='security_events'
            """)
            assert cursor.fetchone() is not None
            
            # Check if metrics table exists
            cursor.execute("""
                SELECT name FROM sqlite_master 
                WHERE type='table' AND name='security_metrics'
            """)
            assert cursor.fetchone() is not None
    
    @pytest.mark.unit
    def test_log_security_event(self, dashboard, sample_security_event):
        """Test logging security events"""
        success = dashboard.log_security_event(sample_security_event)
        
        assert success is True
        
        # Verify event was stored
        events = dashboard.get_recent_events(limit=1)
        assert len(events) == 1
        assert events[0]['event_id'] == "evt_123"
        assert events[0]['event_type'] == "input_validation_failure"
        assert events[0]['severity'] == "high"
    
    @pytest.mark.unit
    def test_log_multiple_events(self, dashboard):
        """Test logging multiple security events"""
        events = []
        for i in range(5):
            event = SecurityEvent(
                event_id=f"evt_{i}",
                event_type="brute_force_attempt",
                severity=AlertSeverity.MEDIUM,
                source_ip=f"192.168.1.{100 + i}",
                user_id=f"user_{i}",
                timestamp=datetime.now(),
                details={"attempt_count": i + 1}
            )
            events.append(event)
            dashboard.log_security_event(event)
        
        # Verify all events were stored
        stored_events = dashboard.get_recent_events(limit=10)
        assert len(stored_events) == 5
        
        # Verify events are ordered by timestamp (newest first)
        timestamps = [event['timestamp'] for event in stored_events]
        assert timestamps == sorted(timestamps, reverse=True)
    
    @pytest.mark.unit
    def test_generate_security_metrics(self, dashboard):
        """Test security metrics generation"""
        # Add some test events
        for i in range(10):
            event = SecurityEvent(
                event_id=f"test_evt_{i}",
                event_type="input_validation" if i % 2 == 0 else "brute_force",
                severity=AlertSeverity.HIGH if i < 3 else AlertSeverity.MEDIUM,
                source_ip=f"192.168.1.{100 + (i % 3)}",  # 3 unique IPs
                user_id=f"user_{i}",
                timestamp=datetime.now() - timedelta(minutes=i),
                details={"blocked": i % 3 != 0}  # ~67% blocked
            )
            dashboard.log_security_event(event)
        
        metrics = dashboard.generate_metrics(time_window_hours=24)
        
        assert isinstance(metrics, SecurityMetrics)
        assert metrics.total_requests > 0
        assert metrics.blocked_requests > 0
        assert metrics.attack_attempts > 0
        assert metrics.unique_attackers == 3  # 3 unique IPs
        assert 0 <= metrics.avg_risk_score <= 1
        assert 0 <= metrics.success_rate <= 100
    
    @pytest.mark.unit
    def test_threat_intelligence_generation(self, dashboard):
        """Test threat intelligence generation"""
        # Add diverse attack events
        attack_types = ["sql_injection", "xss", "brute_force", "sql_injection", "csrf"]
        source_ips = ["10.0.0.1", "10.0.0.2", "10.0.0.1", "10.0.0.3", "10.0.0.1"]
        
        for i, (attack_type, ip) in enumerate(zip(attack_types, source_ips)):
            event = SecurityEvent(
                event_id=f"threat_{i}",
                event_type=attack_type,
                severity=AlertSeverity.HIGH,
                source_ip=ip,
                user_id=f"user_{i}",
                timestamp=datetime.now() - timedelta(minutes=i),
                details={"attack_type": attack_type}
            )
            dashboard.log_security_event(event)
        
        threat_intel = dashboard.get_threat_intelligence(time_window_hours=24)
        
        assert isinstance(threat_intel, ThreatIntelligence)
        assert len(threat_intel.top_attack_types) > 0
        assert len(threat_intel.top_attacking_ips) > 0
        
        # SQL injection should be top attack type (appears 2 times)
        top_attack = threat_intel.top_attack_types[0]
        assert top_attack['attack_type'] == 'sql_injection'
        assert top_attack['count'] == 2
        
        # 10.0.0.1 should be top attacking IP (appears 3 times)
        top_ip = threat_intel.top_attacking_ips[0]
        assert top_ip['ip_address'] == '10.0.0.1'
        assert top_ip['attack_count'] == 3
    
    @pytest.mark.unit
    def test_compliance_report_generation(self, dashboard):
        """Test compliance report generation"""
        # Add events with various compliance implications
        compliance_events = [
            ("data_access_violation", AlertSeverity.CRITICAL, "GDPR"),
            ("unauthorized_data_export", AlertSeverity.HIGH, "HIPAA"),
            ("weak_authentication", AlertSeverity.MEDIUM, "SOX"),
            ("data_retention_violation", AlertSeverity.HIGH, "GDPR")
        ]
        
        for i, (event_type, severity, regulation) in enumerate(compliance_events):
            event = SecurityEvent(
                event_id=f"compliance_{i}",
                event_type=event_type,
                severity=severity,
                source_ip="internal",
                user_id=f"employee_{i}",
                timestamp=datetime.now() - timedelta(hours=i),
                details={
                    "regulation": regulation,
                    "compliance_impact": "violation"
                }
            )
            dashboard.log_security_event(event)
        
        report = dashboard.generate_compliance_report(time_window_hours=24)
        
        assert isinstance(report, ComplianceReport)
        assert report.total_violations > 0
        assert report.critical_violations > 0
        assert len(report.violations_by_regulation) > 0
        
        # Check GDPR violations (should be 2)
        gdpr_violations = next(
            (reg['violation_count'] for reg in report.violations_by_regulation 
             if reg['regulation'] == 'GDPR'), 0
        )
        assert gdpr_violations == 2
    
    @pytest.mark.unit
    def test_real_time_monitoring(self, dashboard):
        """Test real-time security monitoring"""
        events = []
        
        def event_callback(event):
            events.append(event)
        
        # Register callback
        dashboard.register_real_time_callback(event_callback)
        
        # Log new event
        test_event = SecurityEvent(
            event_id="realtime_test",
            event_type="suspicious_activity",
            severity=AlertSeverity.HIGH,
            source_ip="192.168.1.999",
            user_id="test_user",
            timestamp=datetime.now(),
            details={"anomaly_score": 0.95}
        )
        
        dashboard.log_security_event(test_event)
        
        # Callback should have been triggered
        assert len(events) == 1
        assert events[0].event_id == "realtime_test"
    
    @pytest.mark.unit
    def test_alert_threshold_configuration(self, dashboard):
        """Test configurable alert thresholds"""
        # Configure custom thresholds
        thresholds = {
            "failed_login_attempts": 5,
            "suspicious_ip_requests": 100,
            "data_access_anomalies": 10
        }
        
        dashboard.configure_alert_thresholds(thresholds)
        
        # Simulate events that should trigger alerts
        for i in range(6):  # Exceeds failed_login_attempts threshold
            event = SecurityEvent(
                event_id=f"login_fail_{i}",
                event_type="authentication_failure",
                severity=AlertSeverity.MEDIUM,
                source_ip="192.168.1.50",
                user_id="target_user",
                timestamp=datetime.now() - timedelta(seconds=i),
                details={"login_attempt": True}
            )
            dashboard.log_security_event(event)
        
        # Check if alert was generated
        alerts = dashboard.get_active_alerts()
        assert len(alerts) > 0
        
        alert = alerts[0]
        assert alert['alert_type'] == 'threshold_exceeded'
        assert alert['threshold_name'] == 'failed_login_attempts'
        assert alert['current_value'] >= 6
    
    @pytest.mark.unit
    def test_security_dashboard_api(self, dashboard):
        """Test security dashboard API endpoints"""
        # Add test data
        for i in range(20):
            event = SecurityEvent(
                event_id=f"api_test_{i}",
                event_type="api_abuse" if i % 3 == 0 else "normal_request",
                severity=AlertSeverity.LOW,
                source_ip=f"10.0.0.{i % 5}",
                user_id=f"api_user_{i}",
                timestamp=datetime.now() - timedelta(minutes=i),
                details={"endpoint": f"/api/v1/resource_{i}"}
            )
            dashboard.log_security_event(event)
        
        # Test dashboard data API
        dashboard_data = dashboard.get_dashboard_data()
        
        assert 'metrics' in dashboard_data
        assert 'threat_intelligence' in dashboard_data
        assert 'recent_events' in dashboard_data
        assert 'active_alerts' in dashboard_data
        
        # Verify data structure
        assert isinstance(dashboard_data['metrics'], dict)
        assert isinstance(dashboard_data['recent_events'], list)
        assert len(dashboard_data['recent_events']) <= 50  # Default limit
    
    @pytest.mark.performance
    def test_large_dataset_performance(self, dashboard, performance_timer):
        """Test dashboard performance with large datasets"""
        # Generate large number of events
        num_events = 1000
        
        performance_timer.start()
        
        for i in range(num_events):
            event = SecurityEvent(
                event_id=f"perf_test_{i}",
                event_type="load_test",
                severity=AlertSeverity.LOW,
                source_ip=f"10.{i//256}.{(i%256)//16}.{i%16}",
                user_id=f"load_user_{i%100}",  # 100 unique users
                timestamp=datetime.now() - timedelta(seconds=i),
                details={"test_data": f"performance_test_{i}"}
            )
            dashboard.log_security_event(event)
        
        performance_timer.stop()
        
        # Should handle 1000 events quickly
        performance_timer.assert_under(5.0)
        
        # Test query performance
        query_timer = performance_timer.__class__()
        query_timer.start()
        
        metrics = dashboard.generate_metrics(time_window_hours=24)
        threat_intel = dashboard.get_threat_intelligence(time_window_hours=24)
        
        query_timer.stop()
        query_timer.assert_under(2.0)  # Queries should be fast even with 1000 events
        
        # Verify data integrity
        assert metrics.total_requests >= num_events
    
    @pytest.mark.unit
    def test_data_retention_policy(self, dashboard):
        """Test security data retention policies"""
        # Add old events (beyond retention period)
        old_event = SecurityEvent(
            event_id="old_event",
            event_type="legacy_attack",
            severity=AlertSeverity.MEDIUM,
            source_ip="192.168.1.1",
            user_id="old_user",
            timestamp=datetime.now() - timedelta(days=400),  # Very old
            details={"legacy": True}
        )
        dashboard.log_security_event(old_event)
        
        # Add recent event
        recent_event = SecurityEvent(
            event_id="recent_event",
            event_type="current_attack",
            severity=AlertSeverity.HIGH,
            source_ip="192.168.1.2",
            user_id="current_user",
            timestamp=datetime.now(),
            details={"current": True}
        )
        dashboard.log_security_event(recent_event)
        
        # Apply retention policy (e.g., keep only last 365 days)
        dashboard.apply_retention_policy(retention_days=365)
        
        # Old event should be archived/deleted, recent event should remain
        recent_events = dashboard.get_recent_events(limit=100)
        event_ids = [event['event_id'] for event in recent_events]
        
        assert "recent_event" in event_ids
        assert "old_event" not in event_ids
    
    @pytest.mark.unit
    def test_security_metrics_aggregation(self, dashboard):
        """Test security metrics aggregation over time periods"""
        # Add events across different time periods
        base_time = datetime.now()
        
        # Last hour events
        for i in range(5):
            event = SecurityEvent(
                event_id=f"hour_evt_{i}",
                event_type="recent_attack",
                severity=AlertSeverity.MEDIUM,
                source_ip="192.168.1.10",
                user_id="user_hour",
                timestamp=base_time - timedelta(minutes=i * 10),
                details={"period": "hour"}
            )
            dashboard.log_security_event(event)
        
        # Last day events (but not in last hour)
        for i in range(3):
            event = SecurityEvent(
                event_id=f"day_evt_{i}",
                event_type="daily_attack",
                severity=AlertSeverity.LOW,
                source_ip="192.168.1.11",
                user_id="user_day",
                timestamp=base_time - timedelta(hours=i + 2),
                details={"period": "day"}
            )
            dashboard.log_security_event(event)
        
        # Test different time window aggregations
        hourly_metrics = dashboard.generate_metrics(time_window_hours=1)
        daily_metrics = dashboard.generate_metrics(time_window_hours=24)
        
        # Hourly should have fewer events than daily
        assert hourly_metrics.total_requests < daily_metrics.total_requests
        assert hourly_metrics.attack_attempts <= daily_metrics.attack_attempts
    
    @pytest.mark.integration
    def test_dashboard_export_functionality(self, dashboard, temp_directory):
        """Test dashboard data export functionality"""
        # Add test data
        for i in range(10):
            event = SecurityEvent(
                event_id=f"export_test_{i}",
                event_type="export_test_event",
                severity=AlertSeverity.MEDIUM,
                source_ip=f"192.168.1.{100 + i}",
                user_id=f"export_user_{i}",
                timestamp=datetime.now() - timedelta(minutes=i),
                details={"export_test": True, "index": i}
            )
            dashboard.log_security_event(event)
        
        # Export to JSON
        export_path = f"{temp_directory}/security_export.json"
        success = dashboard.export_data(
            export_path=export_path,
            format="json",
            time_window_hours=24
        )
        
        assert success is True
        
        # Verify exported data
        with open(export_path, 'r') as f:
            exported_data = json.load(f)
        
        assert 'events' in exported_data
        assert 'metrics' in exported_data
        assert 'threat_intelligence' in exported_data
        assert len(exported_data['events']) == 10
    
    @pytest.mark.security
    def test_sql_injection_prevention(self, dashboard):
        """Test SQL injection prevention in dashboard queries"""
        # Attempt SQL injection in various parameters
        malicious_inputs = [
            "'; DROP TABLE security_events; --",
            "1 OR 1=1",
            "UNION SELECT * FROM users",
            "<script>alert('xss')</script>"
        ]
        
        for malicious_input in malicious_inputs:
            # These should not cause SQL errors or data corruption
            try:
                # Test in event logging
                event = SecurityEvent(
                    event_id=f"sql_test",
                    event_type=malicious_input,  # Malicious input
                    severity=AlertSeverity.LOW,
                    source_ip="192.168.1.1",
                    user_id=malicious_input,  # Malicious input
                    timestamp=datetime.now(),
                    details={"test": malicious_input}
                )
                dashboard.log_security_event(event)
                
                # Test in queries
                dashboard.get_events_by_type(malicious_input)
                dashboard.get_events_by_user(malicious_input)
                
            except Exception as e:
                # Should not raise SQL-related exceptions
                assert "SQL" not in str(e).upper()
                assert "sqlite" not in str(e).lower()
        
        # Database should still be functional
        test_event = SecurityEvent(
            event_id="post_injection_test",
            event_type="normal_event",
            severity=AlertSeverity.LOW,
            source_ip="192.168.1.1",
            user_id="normal_user",
            timestamp=datetime.now(),
            details={"test": "normal"}
        )
        
        success = dashboard.log_security_event(test_event)
        assert success is True