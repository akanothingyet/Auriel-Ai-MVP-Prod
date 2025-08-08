"""
Viral Clips Export - Complete Integration Example
===============================================

Comprehensive example demonstrating the complete viral clips export functionality:
- AI-powered video analysis and clip selection
- Platform-specific export optimization
- Social media publishing integration
- Performance tracking and analytics

This example shows how to use all components together for a complete
video-to-viral-clips workflow.
"""

import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Any
from datetime import datetime, timedelta

# Import our viral export components
from .ai_integrated_export_coordinator import (
    AIIntegratedExportCoordinator, ClipExportRequest, AIExportConfiguration
)
from .viral_clips_export_engine import Platform, ExportQuality
from .social_media_publisher import PlatformAPI, PlatformCredentials
from .metadata_seo_optimizer import VideoMetadata

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ViralExportDemo:
    """
    Demonstration class for the complete viral clips export functionality.
    
    This shows how to integrate all components for a production-ready
    video processing and publishing pipeline.
    """
    
    def __init__(self):
        """Initialize the viral export demonstration."""
        self.coordinator = AIIntegratedExportCoordinator(
            working_directory="./demo_viral_export",
            enable_gpu_acceleration=True
        )
        
        # Setup mock social media credentials for demo
        self._setup_demo_credentials()
        
        logger.info("🚀 Viral Export Demo initialized")
        
    def _setup_demo_credentials(self):
        """Setup demo credentials for social media platforms."""
        # In production, these would be real API credentials
        demo_credentials = {
            PlatformAPI.TIKTOK: PlatformCredentials(
                platform=PlatformAPI.TIKTOK,
                client_id="demo_tiktok_client",
                client_secret="demo_tiktok_secret",
                access_token="demo_tiktok_token"
            ),
            PlatformAPI.YOUTUBE: PlatformCredentials(
                platform=PlatformAPI.YOUTUBE,
                client_id="demo_youtube_client",
                client_secret="demo_youtube_secret",
                access_token="demo_youtube_token"
            ),
            PlatformAPI.INSTAGRAM: PlatformCredentials(
                platform=PlatformAPI.INSTAGRAM,
                client_id="demo_instagram_client",
                client_secret="demo_instagram_secret",
                access_token="demo_instagram_token"
            ),
            PlatformAPI.TWITTER: PlatformCredentials(
                platform=PlatformAPI.TWITTER,
                client_id="demo_twitter_client",
                client_secret="demo_twitter_secret",
                access_token="demo_twitter_token"
            ),
            PlatformAPI.LINKEDIN: PlatformCredentials(
                platform=PlatformAPI.LINKEDIN,
                client_id="demo_linkedin_client",
                client_secret="demo_linkedin_secret",
                access_token="demo_linkedin_token"
            )
        }
        
        self.coordinator.set_publisher_credentials(demo_credentials)
        
    async def demo_complete_workflow(self, video_path: str) -> Dict[str, Any]:
        """
        Demonstrate the complete viral export workflow.
        
        Args:
            video_path: Path to the source video file
            
        Returns:
            Dictionary with demo results and analytics
        """
        logger.info("🎬 Starting Complete Viral Export Workflow Demo")
        logger.info(f"📁 Source video: {video_path}")
        
        # Create demo video metadata
        demo_metadata = VideoMetadata(
            title="Amazing Tutorial: How to Create Viral Content",
            description="Learn the secrets of creating viral content that gets millions of views! This comprehensive tutorial covers everything from ideation to optimization. Perfect for content creators, marketers, and anyone looking to grow their social media presence.",
            duration=180.0,  # 3 minutes
            resolution=(1920, 1080),
            fps=30.0,
            file_size=50 * 1024 * 1024,  # 50MB
            format="mp4",
            codec="h264",
            language="en",
            category="education",
            topics=["tutorial", "viral content", "social media", "marketing", "content creation"],
            entities=["YouTube", "TikTok", "Instagram", "content creator"],
            custom_fields={
                "target_audience": "content creators",
                "difficulty_level": "beginner",
                "estimated_watch_time": "3-5 minutes"
            }
        )
        
        # Configure AI export settings
        ai_config = AIExportConfiguration(
            enable_ai_optimization=True,
            enable_quality_enhancement=True,
            enable_trend_analysis=True,
            enable_performance_prediction=True,
            enable_auto_scheduling=True,
            enable_ab_testing=False,  # Disable for demo
            learning_enabled=True,
            quality_threshold=0.8,
            viral_potential_threshold=0.7,
            max_export_variants=2
        )
        
        # Define target platforms
        target_platforms = [
            Platform.TIKTOK,
            Platform.YOUTUBE_SHORTS,
            Platform.INSTAGRAM_REELS,
            Platform.TWITTER,
            Platform.LINKEDIN
        ]
        
        # Create export request
        export_request = ClipExportRequest(
            video_path=video_path,
            target_platforms=target_platforms,
            base_metadata=demo_metadata,
            export_config=ai_config,
            publish_immediately=False,  # Don't actually publish in demo
            user_preferences={
                "content_style": "educational",
                "brand_voice": "friendly and professional",
                "target_demographics": "18-35",
                "preferred_hashtags": ["#tutorial", "#education", "#contentcreator"]
            },
            custom_instructions="Focus on creating highly engaging clips that showcase the best moments of the tutorial. Optimize for maximum viral potential while maintaining educational value."
        )
        
        # Process the complete workflow
        logger.info("🤖 Processing with AI-Integrated Export Coordinator...")
        result = await self.coordinator.process_export_request(export_request)
        
        # Display results
        await self._display_results(result)
        
        # Get performance analytics
        analytics = self.coordinator.get_performance_analytics()
        
        return {
            'export_result': result,
            'analytics': analytics,
            'demo_completed': True,
            'timestamp': datetime.now().isoformat()
        }
        
    async def _display_results(self, result):
        """Display formatted results of the export process."""
        logger.info("=" * 60)
        logger.info("🎯 VIRAL EXPORT RESULTS")
        logger.info("=" * 60)
        
        if result.success:
            logger.info(f"✅ Export Status: SUCCESS")
            logger.info(f"📊 Processing Time: {result.processing_time:.2f} seconds")
            logger.info(f"🎬 Clips Generated: {result.clips_generated}")
            logger.info(f"📤 Exports Completed: {result.exports_completed}")
            logger.info(f"🚀 Publications: {result.publications_successful}")
            
            logger.info("\n🤖 AI Optimizations Applied:")
            for optimization in result.ai_optimizations_applied:
                logger.info(f"  • {optimization}")
                
            logger.info("\n📈 Performance Predictions:")
            for platform, predictions in result.performance_predictions.items():
                logger.info(f"  {platform.upper()}:")
                for metric, score in predictions.items():
                    logger.info(f"    • {metric}: {score:.2%}")
                    
            logger.info("\n🎯 Quality Scores:")
            for clip_platform, score in result.quality_scores.items():
                logger.info(f"  • {clip_platform}: {score:.2%}")
                
            logger.info("\n💡 Recommendations:")
            for recommendation in result.recommendations:
                logger.info(f"  • {recommendation}")
                
        else:
            logger.error(f"❌ Export Status: FAILED")
            logger.error(f"❌ Error: {result.error_message}")
            
        logger.info("=" * 60)
        
    async def demo_platform_specific_optimization(self, video_path: str):
        """Demonstrate platform-specific optimization capabilities."""
        logger.info("🎯 Demonstrating Platform-Specific Optimization")
        
        # Create different configurations for different platforms
        platform_configs = {
            Platform.TIKTOK: {
                "target_audience": "Gen Z",
                "content_style": "trendy and fast-paced",
                "duration_preference": "15-30 seconds",
                "hashtag_strategy": "trending and viral"
            },
            Platform.YOUTUBE_SHORTS: {
                "target_audience": "broad audience",
                "content_style": "informative and engaging",
                "duration_preference": "30-60 seconds",
                "hashtag_strategy": "searchable and niche"
            },
            Platform.LINKEDIN: {
                "target_audience": "professionals",
                "content_style": "professional and educational",
                "duration_preference": "60-120 seconds",
                "hashtag_strategy": "industry-specific"
            }
        }
        
        results = {}
        
        for platform, config in platform_configs.items():
            logger.info(f"\n🔧 Optimizing for {platform.value.upper()}")
            
            # Create platform-specific metadata
            platform_metadata = VideoMetadata(
                title=f"Professional Tutorial - {platform.value.title()} Optimized",
                description=f"Content optimized specifically for {platform.value} audience and format.",
                duration=180.0,
                resolution=(1920, 1080),
                fps=30.0,
                file_size=50 * 1024 * 1024,
                format="mp4",
                codec="h264",
                custom_fields=config
            )
            
            # Create platform-specific request
            request = ClipExportRequest(
                video_path=video_path,
                target_platforms=[platform],
                base_metadata=platform_metadata,
                export_config=AIExportConfiguration(
                    enable_ai_optimization=True,
                    enable_trend_analysis=True,
                    viral_potential_threshold=0.6  # Lower threshold for diverse platforms
                ),
                user_preferences=config
            )
            
            # Process request
            result = await self.coordinator.process_export_request(request)
            results[platform.value] = result
            
            # Display platform-specific results
            if result.success:
                logger.info(f"  ✅ {platform.value}: {result.clips_generated} clips, {result.exports_completed} exports")
                
                # Show platform-specific predictions
                if platform.value in result.performance_predictions:
                    predictions = result.performance_predictions[platform.value]
                    viral_score = predictions.get('virality_potential', 0)
                    engagement_score = predictions.get('engagement_rate', 0)
                    logger.info(f"  📊 Viral Potential: {viral_score:.2%}, Engagement: {engagement_score:.2%}")
            else:
                logger.error(f"  ❌ {platform.value}: {result.error_message}")
                
        return results
        
    async def demo_batch_processing(self, video_paths: List[str]):
        """Demonstrate batch processing capabilities."""
        logger.info("📦 Demonstrating Batch Processing")
        logger.info(f"📹 Processing {len(video_paths)} videos")
        
        batch_results = []
        
        # Process videos in parallel
        tasks = []
        for i, video_path in enumerate(video_paths):
            # Create unique metadata for each video
            metadata = VideoMetadata(
                title=f"Batch Video {i+1}: Viral Content Creation",
                description=f"This is batch video #{i+1} demonstrating automated viral content processing.",
                duration=120.0,
                resolution=(1920, 1080),
                fps=30.0,
                file_size=30 * 1024 * 1024,
                format="mp4",
                codec="h264"
            )
            
            request = ClipExportRequest(
                video_path=video_path,
                target_platforms=[Platform.TIKTOK, Platform.INSTAGRAM_REELS],
                base_metadata=metadata,
                export_config=AIExportConfiguration(
                    enable_ai_optimization=True,
                    quality_threshold=0.7
                )
            )
            
            # Add to batch processing
            task = self.coordinator.process_export_request(request)
            tasks.append(task)
            
        # Wait for all to complete
        logger.info("⏳ Processing batch requests...")
        results = await asyncio.gather(*tasks)
        
        # Analyze batch results
        successful_batches = sum(1 for r in results if r.success)
        total_clips = sum(r.clips_generated for r in results)
        total_exports = sum(r.exports_completed for r in results)
        avg_processing_time = sum(r.processing_time for r in results) / len(results)
        
        logger.info(f"📊 Batch Processing Results:")
        logger.info(f"  • Videos Processed: {len(video_paths)}")
        logger.info(f"  • Successful: {successful_batches}")
        logger.info(f"  • Total Clips Generated: {total_clips}")
        logger.info(f"  • Total Exports: {total_exports}")
        logger.info(f"  • Average Processing Time: {avg_processing_time:.2f}s")
        
        return results
        
    async def demo_performance_analytics(self):
        """Demonstrate performance analytics and insights."""
        logger.info("📈 Demonstrating Performance Analytics")
        
        analytics = self.coordinator.get_performance_analytics()
        
        logger.info("📊 System Performance Overview:")
        logger.info(f"  • Total Requests Processed: {analytics['total_requests']}")
        logger.info(f"  • Success Rate: {analytics['success_rate']:.2%}")
        logger.info(f"  • AI Systems Available: {analytics['ai_systems_available']}")
        logger.info(f"  • Learning Data Points: {analytics['learning_data_points']}")
        
        logger.info("\n🎯 Platform Performance:")
        for platform, stats in analytics['platform_statistics'].items():
            logger.info(f"  {platform.upper()}:")
            logger.info(f"    • Success Rate: {stats['success_rate']:.2%}")
            logger.info(f"    • Average Quality: {stats['avg_quality']:.2%}")
            logger.info(f"    • Total Exports: {stats['total']}")
            
        return analytics
        
    def create_demo_video_file(self, filename: str = "demo_video.mp4") -> str:
        """Create a demo video file for testing (creates a small placeholder file)."""
        demo_path = Path("./demo_viral_export") / filename
        demo_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create a small placeholder file for demo purposes
        # In production, this would be a real video file
        with open(demo_path, 'wb') as f:
            # Write minimal MP4 header (not a real video, just for demo)
            f.write(b'\x00\x00\x00\x20ftypmp41\x00\x00\x00\x00mp41isom\x00\x00\x00\x08free')
            f.write(b'\x00' * 1024)  # 1KB placeholder
            
        logger.info(f"📁 Created demo video file: {demo_path}")
        return str(demo_path)


async def main():
    """Run the complete viral export demonstration."""
    logger.info("🎬 Starting Viral Clips Export Complete Demo")
    logger.info("=" * 60)
    
    # Initialize demo
    demo = ViralExportDemo()
    
    # Create demo video file
    demo_video_path = demo.create_demo_video_file("tutorial_video.mp4")
    
    try:
        # Demo 1: Complete workflow
        logger.info("\n🚀 DEMO 1: Complete Viral Export Workflow")
        complete_result = await demo.demo_complete_workflow(demo_video_path)
        
        # Demo 2: Platform-specific optimization
        logger.info("\n🎯 DEMO 2: Platform-Specific Optimization")
        platform_results = await demo.demo_platform_specific_optimization(demo_video_path)
        
        # Demo 3: Batch processing
        logger.info("\n📦 DEMO 3: Batch Processing")
        batch_videos = [
            demo.create_demo_video_file(f"batch_video_{i}.mp4") 
            for i in range(3)
        ]
        batch_results = await demo.demo_batch_processing(batch_videos)
        
        # Demo 4: Performance analytics
        logger.info("\n📈 DEMO 4: Performance Analytics")
        analytics = await demo.demo_performance_analytics()
        
        # Final summary
        logger.info("\n" + "=" * 60)
        logger.info("🎉 DEMO COMPLETION SUMMARY")
        logger.info("=" * 60)
        logger.info("✅ All demonstrations completed successfully!")
        logger.info(f"📊 Total processing time: {complete_result['export_result'].processing_time:.2f}s")
        logger.info(f"🎬 Total clips generated across all demos: {sum(r.clips_generated for r in [complete_result['export_result']] + list(platform_results.values()) + batch_results)}")
        logger.info("💡 Key Features Demonstrated:")
        logger.info("   • AI-powered video analysis and clip selection")
        logger.info("   • Platform-specific export optimization")
        logger.info("   • Social media publishing integration")
        logger.info("   • Batch processing capabilities")
        logger.info("   • Performance tracking and analytics")
        logger.info("   • Quality enhancement and viral optimization")
        
        return {
            'complete_workflow': complete_result,
            'platform_optimization': platform_results,
            'batch_processing': batch_results,
            'analytics': analytics,
            'demo_status': 'completed'
        }
        
    except Exception as e:
        logger.error(f"❌ Demo failed: {e}")
        return {'demo_status': 'failed', 'error': str(e)}


if __name__ == "__main__":
    # Run the demonstration
    import sys
    
    # Check if running in async context
    try:
        # Try to get current event loop
        loop = asyncio.get_event_loop()
        if loop.is_running():
            # Already in async context, create task
            asyncio.create_task(main())
        else:
            # Not running, start new loop
            asyncio.run(main())
    except RuntimeError:
        # No event loop, start new one
        asyncio.run(main())