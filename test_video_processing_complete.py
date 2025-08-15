#!/usr/bin/env python3
"""
Complete Video Processing Test
=============================

This script tests the complete video processing pipeline with the provided
test video, verifying that all systems work correctly and clips are generated.
"""

import asyncio
import logging
import sys
import json
from pathlib import Path
from datetime import datetime

# Add the src directory to the path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from backend.core.ai_orchestrator import AIOrchestrator, get_orchestrator, ProcessingPriority

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(f'video_processing_test_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    ]
)

logger = logging.getLogger(__name__)

class VideoProcessingTester:
    """Comprehensive tester for video processing pipeline"""
    
    def __init__(self):
        self.test_video_path = r"c:\Users\Tony\Documents\GitHub\Auriel AI - Repositories\auriel-ai-mvp\Video to test with\I Tried to Hit a Hole-in-One at an Iowa Bar [K1XUzFpTByc].mp4"
        self.orchestrator = None
        self.test_results = {
            'test_started': datetime.now().isoformat(),
            'video_path': self.test_video_path,
            'orchestrator_initialized': False,
            'systems_discovered': 0,
            'systems_loaded': 0,
            'systems_healthy': 0,
            'video_processed': False,
            'clips_generated': 0,
            'processing_time': 0,
            'errors': [],
            'success': False
        }
    
    async def run_complete_test(self) -> Dict[str, Any]:
        """Run complete video processing test"""
        logger.info("=" * 60)
        logger.info("STARTING COMPLETE VIDEO PROCESSING TEST")
        logger.info("=" * 60)
        
        try:
            # Step 1: Verify test video exists
            await self._verify_test_video()
            
            # Step 2: Initialize orchestrator
            await self._initialize_orchestrator()
            
            # Step 3: Discover and load systems
            await self._test_system_discovery()
            
            # Step 4: Load all systems
            await self._test_system_loading()
            
            # Step 5: Check system health
            await self._test_system_health()
            
            # Step 6: Process the test video
            await self._test_video_processing()
            
            # Step 7: Verify clips were generated
            await self._verify_clip_generation()
            
            # Step 8: Generate final report
            await self._generate_final_report()
            
            self.test_results['success'] = (
                self.test_results['systems_loaded'] >= 40 and
                self.test_results['video_processed'] and
                self.test_results['clips_generated'] > 0
            )
            
        except Exception as e:
            logger.error(f"Test failed with exception: {e}")
            self.test_results['errors'].append(f"Test exception: {str(e)}")
        
        finally:
            self.test_results['test_completed'] = datetime.now().isoformat()
            logger.info("=" * 60)
            logger.info("TEST COMPLETED")
            logger.info("=" * 60)
        
        return self.test_results
    
    async def _verify_test_video(self):
        """Verify the test video exists and is readable"""
        logger.info("Step 1: Verifying test video...")
        
        video_path = Path(self.test_video_path)
        if not video_path.exists():
            raise FileNotFoundError(f"Test video not found: {self.test_video_path}")
        
        file_size = video_path.stat().st_size
        logger.info(f"✓ Test video found: {video_path.name}")
        logger.info(f"  Size: {file_size / (1024*1024):.1f} MB")
        
        self.test_results['video_size_mb'] = round(file_size / (1024*1024), 1)
    
    async def _initialize_orchestrator(self):
        """Initialize the AI orchestrator"""
        logger.info("Step 2: Initializing orchestrator...")
        
        try:
            self.orchestrator = get_orchestrator()
            
            # Give it time to initialize
            await asyncio.sleep(2)
            
            status = self.orchestrator.get_orchestrator_status()
            logger.info(f"✓ Orchestrator initialized")
            logger.info(f"  Max concurrent requests: {status['max_concurrent_requests']}")
            logger.info(f"  Available pipelines: {status['available_pipelines']}")
            
            self.test_results['orchestrator_initialized'] = True
            
        except Exception as e:
            logger.error(f"✗ Failed to initialize orchestrator: {e}")
            self.test_results['errors'].append(f"Orchestrator initialization failed: {str(e)}")
            raise
    
    async def _test_system_discovery(self):
        """Test system discovery"""
        logger.info("Step 3: Testing system discovery...")
        
        try:
            registry = self.orchestrator.registry
            
            # Force discovery
            discovered_count = await registry.discover_systems()
            
            logger.info(f"✓ Systems discovered: {discovered_count}")
            self.test_results['systems_discovered'] = discovered_count
            
            if discovered_count == 0:
                raise Exception("No systems discovered!")
            
            # List discovered systems
            systems = registry.list_systems()
            logger.info(f"  System types found:")
            type_counts = {}
            for system in systems:
                system_type = system.system_type.value
                type_counts[system_type] = type_counts.get(system_type, 0) + 1
            
            for system_type, count in type_counts.items():
                logger.info(f"    {system_type}: {count}")
                
        except Exception as e:
            logger.error(f"✗ System discovery failed: {e}")
            self.test_results['errors'].append(f"System discovery failed: {str(e)}")
            raise
    
    async def _test_system_loading(self):
        """Test loading all systems"""
        logger.info("Step 4: Testing system loading...")
        
        try:
            registry = self.orchestrator.registry
            
            # Load all systems
            load_results = await registry.load_all_systems()
            
            successful_loads = sum(1 for success in load_results.values() if success)
            total_systems = len(load_results)
            
            logger.info(f"✓ Systems loaded: {successful_loads}/{total_systems}")
            self.test_results['systems_loaded'] = successful_loads
            self.test_results['total_systems'] = total_systems
            
            # Show which systems loaded successfully
            loaded_systems = [sid for sid, success in load_results.items() if success]
            failed_systems = [sid for sid, success in load_results.items() if not success]
            
            logger.info(f"  Loaded systems: {', '.join(loaded_systems[:10])}" + 
                       (f" ... and {len(loaded_systems)-10} more" if len(loaded_systems) > 10 else ""))
            
            if failed_systems:
                logger.warning(f"  Failed systems: {', '.join(failed_systems[:5])}" + 
                              (f" ... and {len(failed_systems)-5} more" if len(failed_systems) > 5 else ""))
            
            self.test_results['loaded_systems'] = loaded_systems
            self.test_results['failed_systems'] = failed_systems
            
        except Exception as e:
            logger.error(f"✗ System loading failed: {e}")
            self.test_results['errors'].append(f"System loading failed: {str(e)}")
            raise
    
    async def _test_system_health(self):
        """Test system health checks"""
        logger.info("Step 5: Testing system health...")
        
        try:
            registry = self.orchestrator.registry
            
            # Run health checks
            health_results = await registry.health_check_all()
            
            healthy_systems = sum(1 for healthy in health_results.values() if healthy)
            total_checked = len(health_results)
            
            logger.info(f"✓ Healthy systems: {healthy_systems}/{total_checked}")
            self.test_results['systems_healthy'] = healthy_systems
            
            # Show health details
            healthy = [sid for sid, healthy in health_results.items() if healthy]
            unhealthy = [sid for sid, healthy in health_results.items() if not healthy]
            
            if unhealthy:
                logger.warning(f"  Unhealthy systems: {', '.join(unhealthy[:5])}" + 
                              (f" ... and {len(unhealthy)-5} more" if len(unhealthy) > 5 else ""))
                
            self.test_results['healthy_systems'] = healthy
            self.test_results['unhealthy_systems'] = unhealthy
            
        except Exception as e:
            logger.error(f"✗ System health check failed: {e}")
            self.test_results['errors'].append(f"System health check failed: {str(e)}")
            # Don't raise - health check failures shouldn't stop the test
    
    async def _test_video_processing(self):
        """Test video processing with progress tracking"""
        logger.info("Step 6: Testing video processing...")
        
        processing_start = datetime.now()
        
        async def progress_callback(message, percentage, systems_completed, clips_generated):
            logger.info(f"  Progress: {percentage:5.1f}% - {message} - Systems: {systems_completed}, Clips: {clips_generated}")
        
        try:
            # Process video with progress tracking
            results = await self.orchestrator.process_video_with_progress(
                video_path=self.test_video_path,
                user_id="test_user",
                progress_callback=progress_callback
            )
            
            processing_time = (datetime.now() - processing_start).total_seconds()
            
            self.test_results['video_processed'] = results.get('success', False)
            self.test_results['processing_time'] = processing_time
            self.test_results['systems_processed'] = results.get('systems_processed', 0)
            self.test_results['clips_generated'] = results.get('clips_generated', 0)
            
            if results.get('success', False):
                logger.info(f"✓ Video processing completed successfully")
                logger.info(f"  Processing time: {processing_time:.2f} seconds")
                logger.info(f"  Systems processed: {results.get('systems_processed', 0)}")
                logger.info(f"  Clips generated: {results.get('clips_generated', 0)}")
                
                # Store detailed results
                self.test_results['processing_results'] = results
                
            else:
                logger.error(f"✗ Video processing failed")
                if 'errors' in results:
                    for error_key, error_msg in results['errors'].items():
                        logger.error(f"  {error_key}: {error_msg}")
                        self.test_results['errors'].append(f"{error_key}: {error_msg}")
            
        except Exception as e:
            logger.error(f"✗ Video processing exception: {e}")
            self.test_results['errors'].append(f"Video processing exception: {str(e)}")
    
    async def _verify_clip_generation(self):
        """Verify that clips were actually generated"""
        logger.info("Step 7: Verifying clip generation...")
        
        try:
            clips_dir = Path("storage/clips")
            
            if clips_dir.exists():
                clip_files = list(clips_dir.glob("*.mp4"))
                logger.info(f"✓ Found {len(clip_files)} clip files in storage/clips")
                
                total_size = 0
                for clip_file in clip_files:
                    size = clip_file.stat().st_size
                    total_size += size
                    logger.info(f"  {clip_file.name}: {size / (1024*1024):.2f} MB")
                
                self.test_results['clip_files_found'] = len(clip_files)
                self.test_results['clips_total_size_mb'] = round(total_size / (1024*1024), 2)
                
                # Also check orchestrator's clip tracking
                if hasattr(self.orchestrator, 'get_all_clips'):
                    tracked_clips = self.orchestrator.get_all_clips()
                    logger.info(f"  Orchestrator tracking: {len(tracked_clips)} clips")
                
            else:
                logger.warning("✗ Clips directory not found")
                self.test_results['clip_files_found'] = 0
                
        except Exception as e:
            logger.error(f"✗ Clip verification failed: {e}")
            self.test_results['errors'].append(f"Clip verification failed: {str(e)}")
    
    async def _generate_final_report(self):
        """Generate final test report"""
        logger.info("Step 8: Generating final report...")
        
        # Success criteria check
        meets_criteria = (
            self.test_results['systems_loaded'] >= 40 and
            self.test_results['video_processed'] and
            self.test_results['clips_generated'] > 0
        )
        
        logger.info("=" * 50)
        logger.info("FINAL TEST REPORT")
        logger.info("=" * 50)
        logger.info(f"Video Processing: {'✓ PASS' if self.test_results['video_processed'] else '✗ FAIL'}")
        logger.info(f"Systems Loaded: {self.test_results['systems_loaded']}/52 {'✓ PASS' if self.test_results['systems_loaded'] >= 40 else '✗ FAIL'}")
        logger.info(f"Systems Healthy: {self.test_results['systems_healthy']}")
        logger.info(f"Clips Generated: {self.test_results['clips_generated']} {'✓ PASS' if self.test_results['clips_generated'] > 0 else '✗ FAIL'}")
        logger.info(f"Processing Time: {self.test_results['processing_time']:.2f} seconds")
        logger.info(f"Overall Result: {'✓ SUCCESS' if meets_criteria else '✗ FAILURE'}")
        
        if self.test_results['errors']:
            logger.warning(f"Errors encountered: {len(self.test_results['errors'])}")
            for i, error in enumerate(self.test_results['errors'][:5], 1):
                logger.warning(f"  {i}. {error}")
            if len(self.test_results['errors']) > 5:
                logger.warning(f"  ... and {len(self.test_results['errors'])-5} more errors")
        
        logger.info("=" * 50)
        
        # Save detailed results to file
        results_file = f"video_processing_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        with open(results_file, 'w') as f:
            json.dump(self.test_results, f, indent=2, default=str)
        
        logger.info(f"Detailed results saved to: {results_file}")

async def main():
    """Main test function"""
    print("\n" + "=" * 80)
    print("AURIEL AI - COMPLETE VIDEO PROCESSING TEST")
    print("=" * 80)
    
    tester = VideoProcessingTester()
    results = await tester.run_complete_test()
    
    print("\n" + "=" * 80)
    print("TEST SUMMARY")
    print("=" * 80)
    print(f"Success: {results['success']}")
    print(f"Systems Loaded: {results['systems_loaded']}")
    print(f"Video Processed: {results['video_processed']}")
    print(f"Clips Generated: {results['clips_generated']}")
    print(f"Processing Time: {results['processing_time']:.2f}s")
    print("=" * 80)
    
    return 0 if results['success'] else 1

if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print("\nTest interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\nTest failed with exception: {e}")
        sys.exit(1)