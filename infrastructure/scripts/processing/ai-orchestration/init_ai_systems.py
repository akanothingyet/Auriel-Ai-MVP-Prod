#!/usr/bin/env python3
"""
AI Systems Initialization Script
Automatically initializes all 52 AI systems on container startup
"""

import os
import sys
import time
import logging
import requests
import json
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def wait_for_service(url, max_retries=30, delay=2):
    """Wait for a service to become available"""
    for i in range(max_retries):
        try:
            response = requests.get(url, timeout=5)
            if response.status_code == 200:
                return True
        except requests.exceptions.RequestException:
            pass
        
        logger.info(f"Waiting for service at {url}... ({i+1}/{max_retries})")
        time.sleep(delay)
    
    return False

def initialize_ai_systems():
    """Initialize all AI systems by calling the orchestration service"""
    orchestrator_url = os.getenv('AI_ORCHESTRATOR_URL', 'http://localhost:8001')
    
    # Wait for the orchestration service to be ready
    health_url = f"{orchestrator_url}/health"
    if not wait_for_service(health_url):
        logger.error("AI Orchestration service failed to start")
        return False
    
    logger.info("AI Orchestration service is ready")
    
    # Check system status
    try:
        status_response = requests.get(f"{orchestrator_url}/ai/orchestration/status")
        if status_response.status_code == 200:
            status_data = status_response.json()
            logger.info(f"System Status: {status_data.get('status', 'unknown')}")
            logger.info(f"Active Systems: {status_data.get('active_systems', 0)}/{status_data.get('total_systems', 0)}")
            
            # If systems are already initialized, skip
            if status_data.get('active_systems', 0) >= 52:
                logger.info("All AI systems are already initialized")
                return True
    except Exception as e:
        logger.warning(f"Failed to get system status: {e}")
    
    # Trigger system initialization using the dedicated endpoint
    logger.info("Triggering AI systems initialization...")
    try:
        init_response = requests.post(
            f"{orchestrator_url}/ai/orchestration/initialize",
            timeout=120  # Allow 2 minutes for initialization
        )
        
        if init_response.status_code == 200:
            init_data = init_response.json()
            logger.info(f"Initialization response: {init_data.get('message', 'Success')}")
            logger.info(f"Active systems: {init_data.get('active_systems', 0)}/{init_data.get('total_systems', 0)}")
            
            if init_data.get('success', False):
                return True
        else:
            logger.error(f"Failed to trigger initialization: {init_response.status_code}")
            if init_response.text:
                logger.error(f"Error details: {init_response.text}")
            return False
            
    except requests.exceptions.Timeout:
        logger.error("Initialization request timed out")
        return False
    except Exception as e:
        logger.error(f"Error during initialization: {e}")
        return False
    
    # Wait for systems to initialize
    logger.info("Waiting for AI systems to initialize...")
    time.sleep(10)
    
    # Check final status
    try:
        final_status = requests.get(f"{orchestrator_url}/ai/orchestration/status")
        if final_status.status_code == 200:
            final_data = final_status.json()
            active_systems = final_data.get('active_systems', 0)
            total_systems = final_data.get('total_systems', 0)
            
            logger.info(f"Final Status: {active_systems}/{total_systems} systems active")
            logger.info(f"Availability: {final_data.get('availability_percentage', 0):.1f}%")
            
            # List all systems
            systems_response = requests.get(f"{orchestrator_url}/ai/orchestration/systems")
            if systems_response.status_code == 200:
                systems_data = systems_response.json()
                active_count = sum(1 for s in systems_data.get('systems', {}).values() if s.get('status') == 'active')
                logger.info(f"Successfully initialized {active_count} AI systems")
                
                return active_count >= 40  # Success if at least 40 systems are active
        
    except Exception as e:
        logger.error(f"Error checking final status: {e}")
    
    return False

def main():
    """Main initialization function"""
    logger.info("=== AI Systems Initialization Script ===")
    logger.info("Initializing 52 AI Intelligence Systems...")
    
    # Set up environment
    os.environ['PYTHONUNBUFFERED'] = '1'
    
    # Wait a bit for dependent services to start
    time.sleep(5)
    
    # Initialize AI systems
    success = initialize_ai_systems()
    
    if success:
        logger.info("✅ AI systems initialization completed successfully")
        return 0
    else:
        logger.error("❌ AI systems initialization failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())