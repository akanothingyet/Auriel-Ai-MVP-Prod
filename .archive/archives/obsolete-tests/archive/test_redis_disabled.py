#!/usr/bin/env python3
"""
Test script to verify that the system works properly with Redis disabled.
"""

import os
import sys
import logging

# Set environment variable to disable Redis
os.environ['REDIS_ENABLED'] = 'false'

# Add backend to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'backend'))

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_redis_connection_pool():
    """Test Redis connection pool with Redis disabled"""
    try:
        from backend.core.cache.redis_connection_pool import redis_pool_manager, CacheTier
        
        logger.info("Testing Redis connection pool with Redis disabled...")
        
        # Test getting connections for all tiers
        for tier in CacheTier:
            logger.info(f"Testing {tier.value} tier...")
            
            # Test read connection
            conn = redis_pool_manager.get_connection(tier, operation="read")
            logger.info(f"✓ {tier.value} read connection: {type(conn).__name__}")
            
            # Test write connection  
            conn = redis_pool_manager.get_connection(tier, operation="write")
            logger.info(f"✓ {tier.value} write connection: {type(conn).__name__}")
            
            # Test basic operations
            result = conn.ping()
            logger.info(f"✓ {tier.value} ping: {result}")
            
            conn.set("test_key", "test_value")
            logger.info(f"✓ {tier.value} set operation completed")
            
            value = conn.get("test_key")
            logger.info(f"✓ {tier.value} get operation: {value}")
        
        # Test pipeline
        with redis_pool_manager.get_pipeline(CacheTier.SESSION) as pipeline:
            pipeline.set("test_pipeline", "value")
            pipeline.get("test_pipeline")
            logger.info("✓ Pipeline operations completed")
        
        # Test pubsub
        pubsub = redis_pool_manager.get_pubsub(CacheTier.SESSION)
        pubsub.subscribe("test_channel")
        logger.info("✓ PubSub operations completed")
        
        # Test stats
        stats = redis_pool_manager.get_stats()
        logger.info(f"✓ Stats retrieved: {type(stats)}")
        
        logger.info("✅ All Redis connection pool tests passed!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Redis connection pool test failed: {e}")
        return False

def test_redis_health_monitor():
    """Test Redis health monitor with Redis disabled"""
    try:
        from backend.core.monitoring.redis_health_monitor import start_health_monitoring, get_cluster_health
        
        logger.info("Testing Redis health monitoring with Redis disabled...")
        
        # Test starting health monitoring
        start_health_monitoring()
        logger.info("✓ Health monitoring start completed")
        
        # Test getting cluster health
        health = get_cluster_health()
        logger.info(f"✓ Cluster health retrieved: {type(health)}")
        
        logger.info("✅ All Redis health monitor tests passed!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Redis health monitor test failed: {e}")
        return False

def main():
    """Run all tests"""
    logger.info("🧪 Starting Redis disabled tests...")
    logger.info(f"REDIS_ENABLED environment variable: {os.getenv('REDIS_ENABLED')}")
    
    tests = [
        test_redis_connection_pool,
        test_redis_health_monitor
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        try:
            if test():
                passed += 1
            else:
                failed += 1
        except Exception as e:
            logger.error(f"❌ Test {test.__name__} failed with exception: {e}")
            failed += 1
    
    logger.info(f"\n📊 Test Results:")
    logger.info(f"✅ Passed: {passed}")
    logger.info(f"❌ Failed: {failed}")
    
    if failed == 0:
        logger.info("🎉 All tests passed! System works properly with Redis disabled.")
        return 0
    else:
        logger.error("💥 Some tests failed. System may not work properly with Redis disabled.")
        return 1

if __name__ == "__main__":
    sys.exit(main())