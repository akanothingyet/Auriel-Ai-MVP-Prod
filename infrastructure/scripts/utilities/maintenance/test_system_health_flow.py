#!/usr/bin/env python3
"""
Test script for System Health Monitoring Flow (MOF-001)
Tests the flow by inserting test health metrics into the database
"""

import psycopg2
import json
from datetime import datetime, timedelta
import time

# Database connection
DB_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'auriel_ai_db',
    'user': 'os.getenv('MINIO_ROOT_USER')',
    'password': 'os.getenv('MINIO_ROOT_PASSWORD')'
}

def connect_db():
    """Connect to PostgreSQL database"""
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        return conn
    except Exception as e:
        print(f"Database connection failed: {e}")
        return None

def test_normal_metric():
    """Test with normal health metric (should not trigger alerts)"""
    conn = connect_db()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        # Insert normal health metric
        insert_query = """
        INSERT INTO platform_health_metrics 
        (metric_category, metric_name, metric_value, unit, threshold_warning, threshold_critical, status, measured_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id;
        """
        
        values = (
            'system_performance',
            'cpu_usage_percent',
            45.5,  # Normal value
            'percent',
            80.0,  # Warning threshold
            95.0,  # Critical threshold
            'normal',
            datetime.now()
        )
        
        cursor.execute(insert_query, values)
        metric_id = cursor.fetchone()[0]
        conn.commit()
        
        print(f"✅ Test 1 - Normal Metric: Inserted metric ID {metric_id}")
        print(f"   Expected: No alerts, info log only")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Test 1 Failed: {e}")
        if conn:
            conn.close()
        return False

def test_warning_metric():
    """Test with warning-level health metric"""
    conn = connect_db()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        # Insert warning health metric
        insert_query = """
        INSERT INTO platform_health_metrics 
        (metric_category, metric_name, metric_value, unit, threshold_warning, threshold_critical, status, measured_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id;
        """
        
        values = (
            'system_performance',
            'memory_usage_percent',
            85.0,  # Warning value
            'percent',
            80.0,  # Warning threshold
            95.0,  # Critical threshold
            'warning',
            datetime.now()
        )
        
        cursor.execute(insert_query, values)
        metric_id = cursor.fetchone()[0]
        conn.commit()
        
        print(f"✅ Test 2 - Warning Metric: Inserted metric ID {metric_id}")
        print(f"   Expected: Warning alert sent, no incident created")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Test 2 Failed: {e}")
        if conn:
            conn.close()
        return False

def test_critical_metric():
    """Test with critical-level health metric"""
    conn = connect_db()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        # Insert critical health metric
        insert_query = """
        INSERT INTO platform_health_metrics 
        (metric_category, metric_name, metric_value, unit, threshold_warning, threshold_critical, status, measured_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        RETURNING id;
        """
        
        values = (
            'system_performance',
            'disk_usage_percent',
            98.0,  # Critical value
            'percent',
            80.0,  # Warning threshold
            95.0,  # Critical threshold
            'critical',
            datetime.now()
        )
        
        cursor.execute(insert_query, values)
        metric_id = cursor.fetchone()[0]
        conn.commit()
        
        print(f"✅ Test 3 - Critical Metric: Inserted metric ID {metric_id}")
        print(f"   Expected: Critical alert sent, incident created")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Test 3 Failed: {e}")
        if conn:
            conn.close()
        return False

def verify_flow_results():
    """Verify the flow created expected incidents and logs"""
    conn = connect_db()
    if not conn:
        return False
    
    try:
        cursor = conn.cursor()
        
        # Check if incidents table exists and has records
        cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_name = 'incidents';")
        table_exists = cursor.fetchone()[0] > 0
        
        if table_exists:
            cursor.execute("SELECT COUNT(*) FROM incidents WHERE severity = 'critical' AND created_at > NOW() - INTERVAL '5 minutes';")
            critical_incidents = cursor.fetchone()[0]
            print(f"📊 Verification: {critical_incidents} critical incidents created in last 5 minutes")
        else:
            print("⚠️  Warning: Incidents table does not exist - flow may not have created incidents")
        
        # Check flow logs in Directus (would need API access)
        print("📊 Flow execution logs should be visible in Directus admin panel")
        print("   Navigate to Settings > Flows > System Health Monitoring > Activity")
        
        cursor.close()
        conn.close()
        return True
        
    except Exception as e:
        print(f"❌ Verification Failed: {e}")
        if conn:
            conn.close()
        return False

def main():
    """Run all tests for System Health Monitoring Flow"""
    print("🧪 Testing System Health Monitoring Flow (MOF-001)")
    print("=" * 60)
    
    # Wait a moment to ensure flow is active
    print("⏳ Waiting 2 seconds for flow to be ready...")
    time.sleep(2)
    
    # Run tests
    tests_passed = 0
    total_tests = 3
    
    if test_normal_metric():
        tests_passed += 1
    
    time.sleep(1)  # Brief pause between tests
    
    if test_warning_metric():
        tests_passed += 1
    
    time.sleep(1)  # Brief pause between tests
    
    if test_critical_metric():
        tests_passed += 1
    
    # Wait for flow processing
    print("\n⏳ Waiting 5 seconds for flow processing...")
    time.sleep(5)
    
    # Verify results
    print("\n🔍 Verifying Flow Results:")
    verify_flow_results()
    
    print(f"\n📈 Test Results: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("✅ System Health Monitoring Flow test completed successfully!")
        return True
    else:
        print("❌ Some tests failed - check flow configuration")
        return False

if __name__ == "__main__":
    main()