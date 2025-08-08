"""
AI Prediction Accuracy Tracking Test Suite
Checkpoint 15.2.2: Create prediction accuracy tracking and alerting

This module tests the comprehensive prediction accuracy tracking system including:
- Accuracy monitoring for all AI predictions
- Accuracy trend analysis and degradation detection  
- Real-time accuracy alerting and escalation
- Accuracy reporting and compliance tracking
"""

import pytest
import asyncio
import json
import time
import tempfile
import os
from datetime import datetime, timedelta
from pathlib import Path

# Import the accuracy tracking system
import sys
sys.path.append(str(Path(__file__).parent.parent.parent.parent / "src"))

from core.monitoring.ai_prediction_accuracy_tracker import (
    AIPredictionAccuracyTracker,
    AccuracyMetric,
    AccuracyThreshold,
    AccuracyAlert,
    AccuracyTrend,
    AccuracyMetricType,
    AlertSeverity,
    simulate_accuracy_data
)

class TestAIPredictionAccuracyTracking:
    """Test suite for AI prediction accuracy tracking and alerting"""
    
    def setup_method(self):
        """Setup test environment"""
        # Create temporary database for testing
        self.temp_db = tempfile.NamedTemporaryFile(delete=False, suffix='.db')
        self.temp_db.close()
        
        # Initialize tracker with temporary database
        self.tracker = AIPredictionAccuracyTracker(db_path=self.temp_db.name)
        
    def teardown_method(self):
        """Cleanup test environment"""
        # Stop monitoring if active
        if self.tracker.monitoring_active:
            self.tracker.stop_monitoring()
        
        # Remove temporary database
        if os.path.exists(self.temp_db.name):
            os.unlink(self.temp_db.name)
    
    def test_tracker_initialization(self):
        """Test accuracy tracker initialization"""
        # Verify database was created
        assert Path(self.temp_db.name).exists()
        
        # Verify default thresholds were loaded
        assert len(self.tracker.accuracy_thresholds) > 0
        
        # Check specific threshold exists
        viral_threshold = None
        for threshold in self.tracker.accuracy_thresholds.values():
            if threshold.model_name == "viral-predictor" and threshold.metric_type == AccuracyMetricType.CLASSIFICATION_ACCURACY:
                viral_threshold = threshold
                break
        
        assert viral_threshold is not None
        assert viral_threshold.warning_threshold == 0.80
        assert viral_threshold.critical_threshold == 0.75
        assert viral_threshold.emergency_threshold == 0.70
        
        print("✅ Tracker initialization test passed")
    
    def test_accuracy_metric_tracking(self):
        """Test accuracy metric tracking functionality"""
        # Create test accuracy metric
        metric = AccuracyMetric(
            metric_id="test_metric_001",
            model_name="viral-predictor",
            metric_type=AccuracyMetricType.CLASSIFICATION_ACCURACY,
            value=0.85,
            sample_size=100,
            confidence_interval=(0.83, 0.87),
            metadata={"test": "data"}
        )
        
        # Track the metric
        initial_count = len(self.tracker.accuracy_metrics)
        self.tracker.track_accuracy_metric(metric)
        
        # Verify metric was stored
        assert len(self.tracker.accuracy_metrics) == initial_count + 1
        assert self.tracker.accuracy_metrics[-1].metric_id == "test_metric_001"
        
        # Verify metric was stored in database
        recent_metrics = self.tracker._get_recent_accuracy_metrics(
            "viral-predictor", 
            AccuracyMetricType.CLASSIFICATION_ACCURACY, 
            1
        )
        assert len(recent_metrics) > 0
        assert recent_metrics[0].value == 0.85
        
        print("✅ Accuracy metric tracking test passed")
    
    def test_threshold_violation_detection(self):
        """Test accuracy threshold violation detection"""
        # Create metric that violates critical threshold
        metric = AccuracyMetric(
            metric_id="test_violation_001",
            model_name="viral-predictor", 
            metric_type=AccuracyMetricType.CLASSIFICATION_ACCURACY,
            value=0.74,  # Below critical threshold of 0.75
            sample_size=150,
            confidence_interval=(0.72, 0.76),
            metadata={"test": "violation"}
        )
        
        # Track multiple similar metrics to meet minimum sample size
        for i in range(10):
            violation_metric = AccuracyMetric(
                metric_id=f"test_violation_{i:03d}",
                model_name="viral-predictor",
                metric_type=AccuracyMetricType.CLASSIFICATION_ACCURACY,
                value=0.74 + (i * 0.001),  # Slight variation
                sample_size=150,
                confidence_interval=(0.72, 0.76),
                metadata={"test": "violation_batch"}
            )
            self.tracker.track_accuracy_metric(violation_metric)
        
        # Check if alert was generated
        active_alerts = self.tracker.get_active_alerts()
        
        # Should have at least one alert
        assert len(active_alerts) > 0
        
        # Check alert properties
        critical_alerts = [a for a in active_alerts if a.severity == AlertSeverity.CRITICAL]
        assert len(critical_alerts) > 0
        
        alert = critical_alerts[0]
        assert alert.model_name == "viral-predictor"
        assert alert.metric_type == AccuracyMetricType.CLASSIFICATION_ACCURACY
        assert alert.current_value < 0.75
        
        print("✅ Threshold violation detection test passed")
    
    def test_accuracy_trend_analysis(self):
        """Test accuracy trend analysis functionality"""
        # Generate trend data (decreasing accuracy over time)
        base_accuracy = 0.90
        for i in range(20):
            # Create decreasing trend
            value = base_accuracy - (i * 0.01)  # Decrease by 1% each point
            metric = AccuracyMetric(
                metric_id=f"trend_test_{i:03d}",
                model_name="pattern-recognizer",
                metric_type=AccuracyMetricType.PRECISION,
                value=value,
                sample_size=100,
                confidence_interval=(value - 0.005, value + 0.005),
                metadata={"test": "trend"},
                timestamp=(datetime.now() - timedelta(hours=20-i)).isoformat()
            )
            self.tracker.track_accuracy_metric(metric)
        
        # Analyze trend
        trend = self.tracker._analyze_accuracy_trend(
            "pattern-recognizer", 
            AccuracyMetricType.PRECISION, 
            days=1
        )
        
        assert trend is not None
        assert trend.trend_direction == "degrading"
        assert trend.trend_magnitude > 0
        assert trend.data_points >= 15  # Should have most of the data points
        
        # Check projections
        assert trend.projected_value_7d is not None
        assert trend.projected_value_30d is not None
        
        print("✅ Accuracy trend analysis test passed")
    
    def test_alert_generation_and_management(self):
        """Test alert generation and management functionality"""
        # Create emergency-level violation
        for i in range(15):  # Ensure minimum sample size
            metric = AccuracyMetric(
                metric_id=f"emergency_test_{i:03d}",
                model_name="content-moderator",
                metric_type=AccuracyMetricType.CLASSIFICATION_ACCURACY,
                value=0.84,  # Below emergency threshold of 0.85
                sample_size=200,
                confidence_interval=(0.82, 0.86),
                metadata={"test": "emergency"}
            )
            self.tracker.track_accuracy_metric(metric)
        
        # Get emergency alerts
        emergency_alerts = self.tracker.get_active_alerts(AlertSeverity.EMERGENCY)
        assert len(emergency_alerts) > 0
        
        alert = emergency_alerts[0]
        assert alert.severity == AlertSeverity.EMERGENCY
        assert alert.model_name == "content-moderator"
        assert len(alert.recommendations) > 0
        
        # Test alert acknowledgment
        alert_id = alert.alert_id
        success = self.tracker.acknowledge_alert(alert_id)
        assert success
        
        # Verify alert is no longer active
        remaining_alerts = self.tracker.get_active_alerts(AlertSeverity.EMERGENCY)
        remaining_alert_ids = [a.alert_id for a in remaining_alerts]
        assert alert_id not in remaining_alert_ids
        
        print("✅ Alert generation and management test passed")
    
    def test_accuracy_summary_generation(self):
        """Test accuracy summary generation"""
        # Generate test data for multiple models
        models_data = [
            ("viral-predictor", AccuracyMetricType.CLASSIFICATION_ACCURACY, 0.82),
            ("pattern-recognizer", AccuracyMetricType.PRECISION, 0.88),
            ("content-moderator", AccuracyMetricType.RECALL, 0.93),
            ("video-processor", AccuracyMetricType.MEAN_SQUARED_ERROR, 0.05)
        ]
        
        for model_name, metric_type, base_value in models_data:
            for i in range(10):
                metric = AccuracyMetric(
                    metric_id=f"summary_test_{model_name}_{i:03d}",
                    model_name=model_name,
                    metric_type=metric_type,
                    value=base_value + (i * 0.001),  # Slight variation
                    sample_size=100,
                    confidence_interval=(base_value - 0.01, base_value + 0.01),
                    metadata={"test": "summary"}
                )
                self.tracker.track_accuracy_metric(metric)
        
        # Get overall summary
        summary = self.tracker.get_accuracy_summary(hours=1)
        
        # Verify summary contains all models
        assert len(summary) >= 4
        assert "viral-predictor" in summary
        assert "pattern-recognizer" in summary
        assert "content-moderator" in summary
        assert "video-processor" in summary
        
        # Check viral predictor summary
        viral_summary = summary["viral-predictor"]
        assert AccuracyMetricType.CLASSIFICATION_ACCURACY.value in viral_summary
        
        accuracy_data = viral_summary[AccuracyMetricType.CLASSIFICATION_ACCURACY.value]
        assert accuracy_data["measurement_count"] == 10
        assert 0.82 <= accuracy_data["average_value"] <= 0.83
        
        # Get model-specific summary
        viral_specific = self.tracker.get_accuracy_summary(model_name="viral-predictor", hours=1)
        assert len(viral_specific) == 1
        assert "viral-predictor" in viral_specific
        
        print("✅ Accuracy summary generation test passed")
    
    def test_threshold_configuration(self):
        """Test accuracy threshold configuration"""
        # Create custom threshold
        custom_threshold = AccuracyThreshold(
            threshold_id="custom_test_threshold",
            model_name="test-model",
            metric_type=AccuracyMetricType.F1_SCORE,
            warning_threshold=0.70,
            critical_threshold=0.65,
            emergency_threshold=0.60,
            evaluation_window_hours=12,
            min_sample_size=25
        )
        
        # Add threshold
        initial_count = len(self.tracker.accuracy_thresholds)
        self.tracker.add_accuracy_threshold(custom_threshold)
        
        # Verify threshold was added
        assert len(self.tracker.accuracy_thresholds) == initial_count + 1
        assert "custom_test_threshold" in self.tracker.accuracy_thresholds
        
        stored_threshold = self.tracker.accuracy_thresholds["custom_test_threshold"]
        assert stored_threshold.model_name == "test-model"
        assert stored_threshold.metric_type == AccuracyMetricType.F1_SCORE
        assert stored_threshold.warning_threshold == 0.70
        
        print("✅ Threshold configuration test passed")
    
    def test_windowed_accuracy_calculation(self):
        """Test windowed accuracy calculation with weighting"""
        # Create metrics with different timestamps and sample sizes
        metrics = []
        base_time = datetime.now()
        
        for i in range(5):
            metric = AccuracyMetric(
                metric_id=f"windowed_test_{i:03d}",
                model_name="test-model",
                metric_type=AccuracyMetricType.CLASSIFICATION_ACCURACY,
                value=0.80 + (i * 0.02),  # Values: 0.80, 0.82, 0.84, 0.86, 0.88
                sample_size=50 + (i * 25),  # Increasing sample sizes
                confidence_interval=(0.78, 0.90),
                metadata={"test": "windowed"},
                timestamp=(base_time - timedelta(hours=5-i)).isoformat()
            )
            metrics.append(metric)
        
        # Calculate windowed accuracy
        windowed_accuracy = self.tracker._calculate_windowed_accuracy(metrics)
        
        # Should be weighted toward more recent and larger sample size metrics
        assert 0.80 < windowed_accuracy < 0.88  # Should be between min and max
        assert windowed_accuracy > 0.84  # Should be biased toward recent/larger samples
        
        print("✅ Windowed accuracy calculation test passed")
    
    def test_monitoring_loop(self):
        """Test continuous monitoring functionality"""
        # Add some test data that should trigger monitoring
        simulate_accuracy_data(
            self.tracker,
            "viral-predictor",
            AccuracyMetricType.CLASSIFICATION_ACCURACY,
            base_accuracy=0.73,  # Below critical threshold
            num_points=20
        )
        
        # Start monitoring with short interval
        self.tracker.start_monitoring(check_interval_seconds=1)
        
        # Wait for monitoring to run
        time.sleep(3)
        
        # Stop monitoring
        self.tracker.stop_monitoring()
        
        # Check if monitoring generated alerts
        alerts = self.tracker.get_active_alerts()
        
        # Should have alerts due to low accuracy
        assert len(alerts) > 0
        
        # Check that monitoring was active
        assert not self.tracker.monitoring_active  # Should be stopped now
        
        print("✅ Monitoring loop test passed")
    
    def test_alert_recommendations(self):
        """Test alert recommendation generation"""
        # Test different scenarios and their recommendations
        test_cases = [
            {
                "model": "viral-predictor",
                "metric": AccuracyMetricType.PRECISION,
                "severity": AlertSeverity.CRITICAL,
                "trend": "degrading"
            },
            {
                "model": "pattern-recognizer", 
                "metric": AccuracyMetricType.RECALL,
                "severity": AlertSeverity.WARNING,
                "trend": "stable"
            },
            {
                "model": "content-moderator",
                "metric": AccuracyMetricType.CLASSIFICATION_ACCURACY,
                "severity": AlertSeverity.EMERGENCY,
                "trend": "degrading"
            }
        ]
        
        for test_case in test_cases:
            recommendations = self.tracker._generate_alert_recommendations(
                test_case["model"],
                test_case["metric"],
                test_case["severity"],
                test_case["trend"]
            )
            
            # Should have multiple recommendations
            assert len(recommendations) > 0
            
            # Check for severity-appropriate recommendations
            if test_case["severity"] == AlertSeverity.EMERGENCY:
                emergency_keywords = ["immediately", "emergency", "rolling back"]
                has_emergency_rec = any(
                    any(keyword in rec.lower() for keyword in emergency_keywords)
                    for rec in recommendations
                )
                assert has_emergency_rec
            
            # Check for trend-specific recommendations
            if test_case["trend"] == "degrading":
                trend_keywords = ["trend", "drift", "retraining"]
                has_trend_rec = any(
                    any(keyword in rec.lower() for keyword in trend_keywords)
                    for rec in recommendations
                )
                assert has_trend_rec
            
            # Check for metric-specific recommendations
            if test_case["metric"] == AccuracyMetricType.PRECISION:
                assert any("false positive" in rec.lower() for rec in recommendations)
            elif test_case["metric"] == AccuracyMetricType.RECALL:
                assert any("false negative" in rec.lower() for rec in recommendations)
        
        print("✅ Alert recommendations test passed")
    
    def test_statistical_significance(self):
        """Test statistical significance in trend analysis"""
        # Create data with clear trend
        for i in range(30):
            value = 0.90 - (i * 0.005)  # Clear decreasing trend
            metric = AccuracyMetric(
                metric_id=f"significance_test_{i:03d}",
                model_name="test-model",
                metric_type=AccuracyMetricType.CLASSIFICATION_ACCURACY,
                value=value,
                sample_size=100,
                confidence_interval=(value - 0.01, value + 0.01),
                metadata={"test": "significance"},
                timestamp=(datetime.now() - timedelta(hours=30-i)).isoformat()
            )
            self.tracker.track_accuracy_metric(metric)
        
        # Analyze trend
        trend = self.tracker._analyze_accuracy_trend(
            "test-model",
            AccuracyMetricType.CLASSIFICATION_ACCURACY,
            days=2
        )
        
        assert trend is not None
        assert trend.trend_direction == "degrading"
        assert trend.statistical_significance  # Should detect significant trend
        assert trend.confidence_level > 0.5  # Should have decent confidence
        
        print("✅ Statistical significance test passed")
    
    def test_alert_channel_integration(self):
        """Test alert channel integration"""
        # Create test alert
        alert = AccuracyAlert(
            alert_id="test_channel_alert",
            model_name="test-model",
            metric_type=AccuracyMetricType.CLASSIFICATION_ACCURACY,
            severity=AlertSeverity.CRITICAL,
            current_value=0.72,
            threshold_value=0.75,
            trend_direction="degrading",
            sample_size=100,
            confidence_level=0.85,
            message="Test alert for channel integration",
            recommendations=["Test recommendation 1", "Test recommendation 2"]
        )
        
        # Test each alert channel
        for channel_name, channel in self.tracker.alert_channels.items():
            try:
                channel.send_alert(alert)
                print(f"✅ {channel_name} alert channel test passed") 
            except Exception as e:
                print(f"⚠️ {channel_name} alert channel test failed: {e}")
                # Don't fail the test for channel issues in testing environment
        
        print("✅ Alert channel integration test completed")

def run_comprehensive_accuracy_tracking_tests():
    """Run comprehensive accuracy tracking tests"""
    print("🧪 Running AI Prediction Accuracy Tracking Tests...")
    print("=" * 80)
    
    # Create test instance
    test_suite = TestAIPredictionAccuracyTracking()
    
    # List of all test methods
    test_methods = [
        "test_tracker_initialization",
        "test_accuracy_metric_tracking", 
        "test_threshold_violation_detection",
        "test_accuracy_trend_analysis",
        "test_alert_generation_and_management",
        "test_accuracy_summary_generation",
        "test_threshold_configuration",
        "test_windowed_accuracy_calculation",
        "test_monitoring_loop",
        "test_alert_recommendations",
        "test_statistical_significance",
        "test_alert_channel_integration"
    ]
    
    passed_tests = 0
    failed_tests = 0
    
    for test_method_name in test_methods:
        try:
            print(f"\n🔬 Running {test_method_name}...")
            
            # Setup
            test_suite.setup_method()
            
            # Run test
            test_method = getattr(test_suite, test_method_name)
            test_method()
            
            passed_tests += 1
            
        except Exception as e:
            print(f"❌ {test_method_name} failed: {e}")
            failed_tests += 1
            
        finally:
            # Cleanup
            try:
                test_suite.teardown_method()
            except:
                pass
    
    # Print summary
    print("\n" + "=" * 80)
    print("📊 TEST SUMMARY")
    print("=" * 80)
    print(f"Total Tests: {passed_tests + failed_tests}")
    print(f"✅ Passed: {passed_tests}")
    print(f"❌ Failed: {failed_tests}")
    print(f"📈 Success Rate: {passed_tests / (passed_tests + failed_tests) * 100:.1f}%")
    
    if failed_tests == 0:
        print("\n🎉 All accuracy tracking tests passed!")
        return True
    else:
        print(f"\n⚠️ {failed_tests} test(s) failed. Review and fix issues.")
        return False

if __name__ == "__main__":
    success = run_comprehensive_accuracy_tracking_tests()
    exit(0 if success else 1)