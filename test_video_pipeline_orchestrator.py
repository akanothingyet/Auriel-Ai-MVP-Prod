#!/usr/bin/env python3
"""
Test Video Pipeline Orchestrator
================================

Comprehensive test of the video pipeline orchestrator that demonstrates:
1. Automatic discovery and execution of all AI systems
2. Parallel processing and aggregation of AI insights
3. Intelligent clip generation based on aggregated analysis
4. Detailed reporting of AI contributions and decisions
5. Performance monitoring and error handling

Usage:
    python test_video_pipeline_orchestrator.py [video_path]
"""

import asyncio
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, List

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.backend.core.video_pipeline_orchestrator import (
    get_video_pipeline_orchestrator, VideoPipelineOrchestrator
)


class VideoProcessingDemo:
    """Demonstration of the video pipeline orchestrator capabilities"""
    
    def __init__(self):
        self.orchestrator = get_video_pipeline_orchestrator()
        self.demo_results = []
    
    async def run_comprehensive_demo(self, video_path: str = None):
        """Run comprehensive demonstration of video pipeline orchestrator"""
        print("🎬 Auriel AI Video Pipeline Orchestrator Demo")
        print("=" * 60)
        
        # Use demo video if none provided
        if not video_path:
            video_path = await self._create_demo_video()
        
        if not Path(video_path).exists():
            print(f"❌ Video file not found: {video_path}")
            print("Please provide a valid video file path")
            return
        
        print(f"📹 Processing video: {video_path}")
        print(f"📊 File size: {Path(video_path).stat().st_size / (1024*1024):.1f} MB")
        print()
        
        # Create progress callback
        async def progress_callback(stage: str, progress: float, systems_complete: int, clips_generated: int):
            bar_length = 30
            filled_length = int(bar_length * progress / 100)
            bar = '█' * filled_length + '-' * (bar_length - filled_length)
            
            print(f"\r🔄 {stage}: |{bar}| {progress:.1f}% | Systems: {systems_complete} | Clips: {clips_generated}", end='', flush=True)
        
        # Start processing
        print("🚀 Starting comprehensive AI video processing...")
        print()
        
        start_time = time.time()
        
        # Process video through all AI systems
        result = await self.orchestrator.process_video_complete(
            video_path=video_path,
            options={
                'max_clips': 5,
                'quality_preset': 'high',
                'platform_optimization': True
            },
            progress_callback=progress_callback
        )
        
        processing_time = time.time() - start_time
        print(f"\n\n✅ Processing completed in {processing_time:.2f} seconds")
        print()
        
        # Display comprehensive results
        await self._display_comprehensive_results(result)
        
        # Store results
        self.demo_results.append(result)
        
        return result
    
    async def _create_demo_video(self) -> str:
        """Create or locate a demo video for testing"""
        # Look for common video files in current directory
        video_extensions = ['.mp4', '.avi', '.mov', '.mkv']
        current_dir = Path.cwd()
        
        for ext in video_extensions:
            for video_file in current_dir.glob(f"*{ext}"):
                if video_file.stat().st_size > 1024 * 1024:  # At least 1MB
                    print(f"📁 Found demo video: {video_file.name}")
                    return str(video_file)
        
        # Create a simple test video using ffmpeg if available
        try:
            import subprocess
            demo_path = current_dir / "demo_video.mp4"
            
            if not demo_path.exists():
                print("🎥 Creating demo video for testing...")
                # Create a 30-second test video with moving text
                subprocess.run([
                    'ffmpeg', '-f', 'lavfi', 
                    '-i', 'testsrc2=duration=30:size=1920x1080:rate=30',
                    '-f', 'lavfi', '-i', 'sine=frequency=1000:duration=30',
                    '-c:v', 'libx264', '-preset', 'fast', '-crf', '23',
                    '-c:a', 'aac', '-b:a', '128k',
                    '-y', str(demo_path)
                ], check=True, capture_output=True)
                
                print(f"✅ Demo video created: {demo_path}")
            
            return str(demo_path)
            
        except (subprocess.CalledProcessError, FileNotFoundError):
            print("⚠️ Could not create demo video. Please provide a video file path.")
            return "demo_video.mp4"  # Return path anyway for error handling
    
    async def _display_comprehensive_results(self, result):
        """Display comprehensive results from video processing"""
        print("📊 COMPREHENSIVE PROCESSING RESULTS")
        print("=" * 60)
        
        # Processing Overview
        print(f"🎯 Processing Success: {'✅ YES' if result.success else '❌ NO'}")
        print(f"⏱️ Total Processing Time: {result.total_processing_time:.2f} seconds")
        print(f"🤖 AI Systems Used: {len(result.ai_systems_used)}")
        print(f"✅ Systems Successful: {result.systems_successful}")
        print(f"❌ Systems Failed: {result.systems_failed}")
        print(f"🎬 Clips Generated: {len(result.clips_generated)}")
        print(f"⚡ Edit Decisions Made: {len(result.edit_decisions)}")
        print()
        
        # Viral Score and Insights
        print("🚀 VIRAL POTENTIAL ANALYSIS")
        print("-" * 30)
        print(f"📈 Overall Viral Score: {result.viral_score:.3f}")
        
        # Display platform recommendations
        platform_recs = result.platform_recommendations
        for platform, data in platform_recs.items():
            status = "✅ Recommended" if data.get('recommended') else "⚠️ Not Recommended"
            performance = data.get('predicted_performance', 'unknown')
            print(f"  {platform.upper()}: {status} ({performance} performance)")
        print()
        
        # AI System Contributions
        print("🤖 AI SYSTEM CONTRIBUTIONS")
        print("-" * 30)
        successful_systems = [name for name, contrib in result.ai_contributions.items() if contrib.success]
        failed_systems = [name for name, contrib in result.ai_contributions.items() if not contrib.success]
        
        if successful_systems:
            print("✅ Successful Systems:")
            for system_name in successful_systems[:10]:  # Show first 10
                contrib = result.ai_contributions[system_name]
                print(f"   • {system_name} ({contrib.system_tier}) - "
                      f"Confidence: {contrib.confidence:.2f} - "
                      f"Time: {contrib.processing_time:.2f}s")
            
            if len(successful_systems) > 10:
                print(f"   ... and {len(successful_systems) - 10} more systems")
        
        if failed_systems:
            print(f"\n❌ Failed Systems ({len(failed_systems)}):")
            for system_name in failed_systems[:5]:  # Show first 5 failures
                contrib = result.ai_contributions[system_name]
                print(f"   • {system_name}: {contrib.error_message or 'Unknown error'}")
        
        print()
        
        # Generated Clips Details
        if result.clips_generated:
            print("🎬 GENERATED CLIPS")
            print("-" * 30)
            for i, clip in enumerate(result.clips_generated):
                print(f"Clip {i+1}: {clip.get('id', 'unknown')}")
                print(f"   📂 File: {Path(clip.get('output_path', '')).name}")
                print(f"   ⏱️ Duration: {clip.get('start_time', 0):.1f}s - {clip.get('end_time', 0):.1f}s "
                      f"({clip.get('duration', 0):.1f}s)")
                print(f"   🚀 Viral Score: {clip.get('viral_score', 0):.3f}")
                print(f"   📏 Format: {clip.get('format', 'unknown')}")
                print(f"   💾 Size: {clip.get('file_size', 0) / (1024*1024):.1f} MB")
                
                # Show AI analysis for clip
                if 'ai_analysis' in clip:
                    ai_analysis = clip['ai_analysis']
                    systems_used = ai_analysis.get('contributing_systems', [])
                    print(f"   🤖 AI Systems: {len(systems_used)} contributing")
                    
                    # Show top AI recommendations
                    recommendations = ai_analysis.get('ai_recommendations', [])[:3]
                    if recommendations:
                        print(f"   💡 AI Recommendations:")
                        for rec in recommendations:
                            print(f"      - {rec}")
                
                print()
        
        # Edit Decisions
        if result.edit_decisions:
            print("✂️ EDIT DECISIONS MADE")
            print("-" * 30)
            for decision in result.edit_decisions[:5]:  # Show first 5 decisions
                print(f"Decision: {decision.decision_type.upper()}")
                print(f"   ⏱️ Timestamp: {decision.timestamp[0]:.1f}s - {decision.timestamp[1]:.1f}s")
                print(f"   🎯 Confidence: {decision.confidence:.3f}")
                print(f"   🤖 Contributing Systems: {len(decision.contributing_systems)}")
                print(f"   💭 Reasoning: {decision.reasoning}")
                print()
        
        # Aggregated Insights Summary
        insights = result.aggregated_insights
        if insights:
            print("🧠 AGGREGATED AI INSIGHTS")
            print("-" * 30)
            
            # Show key insights
            if 'viral_indicators' in insights:
                viral_info = insights['viral_indicators']
                if 'aggregated_viral_score' in viral_info:
                    print(f"📊 Aggregated Viral Score: {viral_info['aggregated_viral_score']:.3f}")
            
            # Show top recommendations
            recommendations = insights.get('recommendations', [])[:5]
            if recommendations:
                print("💡 Top AI Recommendations:")
                for rec in recommendations:
                    system = rec.get('system', 'unknown')
                    confidence = rec.get('confidence', 0)
                    recommendation = rec.get('recommendation', '')
                    print(f"   • {recommendation} (by {system}, confidence: {confidence:.2f})")
            print()
        
        # Performance Metrics
        metrics = result.performance_metrics
        if metrics:
            print("⚡ PERFORMANCE METRICS")
            print("-" * 30)
            print(f"🕒 Total Processing Time: {metrics.get('total_processing_time', 0):.2f}s")
            print(f"🤖 AI Systems Processed: {metrics.get('ai_systems_processed', 0)}")
            print(f"🎬 Clips Generated: {metrics.get('clips_generated', 0)}")
            print(f"✂️ Decisions Made: {metrics.get('decisions_made', 0)}")
            print(f"📈 Success Rate: {metrics.get('success_rate', 0)*100:.1f}%")
            
            avg_time = metrics.get('average_system_time', 0)
            if avg_time > 0:
                print(f"⏱️ Average System Time: {avg_time:.2f}s")
            print()
        
        # Error Summary
        if result.error_summary:
            print("⚠️ ERROR SUMMARY")
            print("-" * 30)
            for error in result.error_summary[:5]:  # Show first 5 errors
                print(f"   ❌ {error}")
            print()
    
    async def demonstrate_ai_contributions(self):
        """Demonstrate specific AI system contributions"""
        print("\n🔍 AI SYSTEM CONTRIBUTION ANALYSIS")
        print("=" * 60)
        
        if not self.demo_results:
            print("⚠️ No demo results available. Run comprehensive demo first.")
            return
        
        result = self.demo_results[-1]
        contributions = result.ai_contributions
        
        # Group contributions by tier
        tier_groups = {}
        for system_name, contrib in contributions.items():
            if contrib.success:
                tier = contrib.system_tier
                if tier not in tier_groups:
                    tier_groups[tier] = []
                tier_groups[tier].append((system_name, contrib))
        
        # Display by tier
        for tier in ['production', 'tier-1', 'tier-2', 'tier-3']:
            if tier in tier_groups:
                print(f"\n🏆 {tier.upper()} SYSTEMS")
                print("-" * 30)
                
                tier_systems = tier_groups[tier]
                tier_systems.sort(key=lambda x: x[1].confidence, reverse=True)
                
                for system_name, contrib in tier_systems:
                    print(f"System: {system_name}")
                    print(f"   🎯 Confidence: {contrib.confidence:.3f}")
                    print(f"   ⏱️ Processing Time: {contrib.processing_time:.2f}s")
                    print(f"   💡 Recommendations: {len(contrib.recommendations)}")
                    
                    # Show key insights
                    if contrib.insights:
                        key_insights = []
                        for key, value in contrib.insights.items():
                            if isinstance(value, (int, float)):
                                key_insights.append(f"{key}: {value}")
                            elif isinstance(value, str) and len(value) < 50:
                                key_insights.append(f"{key}: {value}")
                        
                        if key_insights:
                            print(f"   🔍 Key Insights: {', '.join(key_insights[:3])}")
                    
                    # Show recommendations
                    if contrib.recommendations:
                        print(f"   📋 Recommendations:")
                        for rec in contrib.recommendations[:2]:
                            print(f"      - {rec}")
                    print()
    
    def export_results_json(self, filename: str = "pipeline_results.json"):
        """Export results to JSON for analysis"""
        if not self.demo_results:
            print("⚠️ No results to export")
            return
        
        # Convert results to serializable format
        export_data = []
        for result in self.demo_results:
            export_item = {
                'video_id': result.video_id,
                'input_path': result.input_path,
                'processing_time': result.total_processing_time,
                'success': result.success,
                'clips_generated': len(result.clips_generated),
                'ai_systems_used': result.ai_systems_used,
                'viral_score': result.viral_score,
                'platform_recommendations': result.platform_recommendations,
                'performance_metrics': result.performance_metrics,
                'timestamp': result.processing_start.isoformat()
            }
            export_data.append(export_item)
        
        # Save to file
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(export_data, f, indent=2, ensure_ascii=False)
        
        print(f"📄 Results exported to: {filename}")


async def main():
    """Main demo function"""
    demo = VideoProcessingDemo()
    
    # Get video path from command line or use demo
    video_path = sys.argv[1] if len(sys.argv) > 1 else None
    
    try:
        # Run comprehensive demo
        result = await demo.run_comprehensive_demo(video_path)
        
        if result and result.success:
            # Show AI contributions analysis
            await demo.demonstrate_ai_contributions()
            
            # Export results
            demo.export_results_json()
            
            print("\n🎉 Demo completed successfully!")
            print("📁 Check the generated clips in the video_pipeline/generated_clips directory")
            print("📊 Results exported to pipeline_results.json")
        else:
            print("\n❌ Demo failed. Check error messages above.")
    
    except KeyboardInterrupt:
        print("\n⏹️ Demo interrupted by user")
    except Exception as e:
        print(f"\n💥 Demo failed with error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        # Cleanup
        await demo.orchestrator.shutdown()


if __name__ == "__main__":
    # Run the demo
    asyncio.run(main())