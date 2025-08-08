#!/usr/bin/env python3
"""
Auriel AI - Universal Entry Point
Cross-platform AI-powered video processing and social media automation tool.
"""

import sys
import asyncio
import argparse
import logging
from pathlib import Path

# Add src to Python path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from backend.core.startup.startup_orchestrator import StartupOrchestrator


def parse_arguments():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Auriel AI - Intelligent Viral Creation Engine"
    )
    
    parser.add_argument(
        "--config",
        type=str,
        help="Path to configuration file",
        default=None
    )
    
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug mode"
    )
    
    parser.add_argument(
        "--no-gpu",
        action="store_true",
        help="Disable GPU acceleration"
    )
    
    parser.add_argument(
        "--no-restore",
        action="store_true",
        help="Don't restore previous state"
    )
    
    parser.add_argument(
        "--no-monitoring",
        action="store_true",
        help="Disable health monitoring"
    )
    
    return parser.parse_args()


async def main():
    """Main entry point for Auriel AI."""
    # Parse arguments
    args = parse_arguments()
    
    # Configure logging
    log_level = logging.DEBUG if args.debug else logging.INFO
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # Create startup orchestrator
    orchestrator = StartupOrchestrator(config_path=args.config)
    
    # Apply command line overrides
    if args.debug:
        orchestrator.config_manager.set_override("debug_mode", True)
    if args.no_gpu:
        orchestrator.config_manager.set_override("learning.use_gpu", False)
    if args.no_restore:
        orchestrator.config_manager.set_override("auto_restore_state", False)
    if args.no_monitoring:
        orchestrator.config_manager.set_override("start_health_monitoring", False)
    
    try:
        # Execute startup
        success = await orchestrator.startup()
        
        if success:
            print("\nAuriel AI is ready!")
            print("Press Ctrl+C to shutdown...\n")
            
            # Keep running until interrupted
            try:
                while True:
                    await asyncio.sleep(1)
            except KeyboardInterrupt:
                print("\nShutdown requested...")
        else:
            print("Startup failed!")
            return 1
            
    finally:
        # Ensure clean shutdown
        await orchestrator.shutdown()
    
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))