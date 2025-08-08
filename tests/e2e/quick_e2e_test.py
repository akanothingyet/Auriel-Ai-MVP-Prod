#!/usr/bin/env python3
"""
Quick E2E Test Runner for Auriel AI
===================================

Allows running specific tests or a quick smoke test of the video processing pipeline.
"""

import asyncio
import argparse
import sys
import os
from typing import List, Optional

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tests.comprehensive_e2e_video_pipeline_test import VideoProcessingE2ETest, TestStatus


async def run_quick_test():
    """Run a quick smoke test of critical functionality"""
    print("\n🚀 Running Quick Smoke Test")
    print("=" * 60)
    
    test_suite = VideoProcessingE2ETest()
    
    try:
        await test_suite.setup()
        
        # Run only critical tests
        print("\n1. Checking service health...")
        health_result = await test_suite.test_1_service_health_check()
        test_suite.test_results.append(health_result)
        
        if health_result.status == TestStatus.SUCCESS:
            print("\n2. Testing video upload...")
            upload_result = await test_suite.test_2_video_upload()
            test_suite.test_results.append(upload_result)
            
            if upload_result.status == TestStatus.SUCCESS:
                print("\n3. Testing WebSocket connectivity...")
                ws_result = await test_suite.test_5_websocket_updates()
                test_suite.test_results.append(ws_result)
        
        # Print quick summary
        print("\n" + "=" * 60)
        print("QUICK TEST SUMMARY")
        print("=" * 60)
        
        for result in test_suite.test_results:
            status_icon = "✅" if result.status == TestStatus.SUCCESS else "❌"
            print(f"{status_icon} {result.test_name}: {result.status.value}")
        
        all_passed = all(r.status == TestStatus.SUCCESS for r in test_suite.test_results)
        
        if all_passed:
            print("\n✅ All quick tests passed! Basic functionality is working.")
            return 0
        else:
            print("\n❌ Some tests failed. Run full test suite for details.")
            return 1
            
    except Exception as e:
        print(f"\n💥 Error during quick test: {e}")
        return 2
    finally:
        await test_suite.teardown()


async def run_specific_test(test_name: str):
    """Run a specific test by name"""
    test_suite = VideoProcessingE2ETest()
    
    # Map test names to methods
    test_methods = {
        "health": test_suite.test_1_service_health_check,
        "upload": test_suite.test_2_video_upload,
        "ai": test_suite.test_3_ai_processing,
        "export": test_suite.test_4_clip_generation,
        "websocket": test_suite.test_5_websocket_updates,
        "errors": test_suite.test_6_error_handling,
        "performance": test_suite.test_7_performance_metrics
    }
    
    if test_name not in test_methods:
        print(f"❌ Unknown test: {test_name}")
        print(f"Available tests: {', '.join(test_methods.keys())}")
        return 1
    
    try:
        await test_suite.setup()
        
        print(f"\n🧪 Running test: {test_name}")
        print("=" * 60)
        
        result = await test_methods[test_name]()
        
        print("\n" + "=" * 60)
        print("TEST RESULT")
        print("=" * 60)
        print(f"Test: {result.test_name}")
        print(f"Status: {result.status.value}")
        print(f"Duration: {result.duration:.2f}s")
        print(f"Message: {result.message}")
        
        if result.details:
            print("\nDetails:")
            for key, value in result.details.items():
                if isinstance(value, dict):
                    print(f"  {key}:")
                    for k, v in value.items():
                        print(f"    {k}: {v}")
                else:
                    print(f"  {key}: {value}")
        
        return 0 if result.status == TestStatus.SUCCESS else 1
        
    except Exception as e:
        print(f"\n💥 Error running test: {e}")
        return 2
    finally:
        await test_suite.teardown()


async def run_continuous_test(interval: int = 300):
    """Run tests continuously at specified interval"""
    print(f"\n🔄 Starting continuous testing (every {interval}s)")
    print("Press Ctrl+C to stop")
    
    iteration = 0
    while True:
        iteration += 1
        print(f"\n\n{'='*60}")
        print(f"ITERATION {iteration}")
        print(f"{'='*60}")
        
        result = await run_quick_test()
        
        print(f"\nWaiting {interval}s until next test...")
        try:
            await asyncio.sleep(interval)
        except KeyboardInterrupt:
            print("\n\n⏹️  Continuous testing stopped")
            break
    
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Quick E2E Test Runner for Auriel AI Video Processing"
    )
    
    parser.add_argument(
        "command",
        choices=["quick", "specific", "continuous", "all"],
        help="Test command to run"
    )
    
    parser.add_argument(
        "--test",
        "-t",
        help="Specific test to run (for 'specific' command)",
        choices=["health", "upload", "ai", "export", "websocket", "errors", "performance"]
    )
    
    parser.add_argument(
        "--interval",
        "-i",
        type=int,
        default=300,
        help="Interval for continuous testing in seconds (default: 300)"
    )
    
    args = parser.parse_args()
    
    if args.command == "quick":
        exit_code = asyncio.run(run_quick_test())
    elif args.command == "specific":
        if not args.test:
            print("❌ Must specify --test for specific command")
            parser.print_help()
            exit_code = 1
        else:
            exit_code = asyncio.run(run_specific_test(args.test))
    elif args.command == "continuous":
        exit_code = asyncio.run(run_continuous_test(args.interval))
    elif args.command == "all":
        # Import and run the full test suite
        from tests.comprehensive_e2e_video_pipeline_test import main as run_full_test
        exit_code = asyncio.run(run_full_test())
    
    sys.exit(exit_code)


if __name__ == "__main__":
    main()