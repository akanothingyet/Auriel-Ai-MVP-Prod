#!/usr/bin/env python3
"""
Video Pipeline Orchestrator Usage Example
=========================================

Simple example showing how to use the video pipeline orchestrator 
to automatically run all AI systems and generate intelligent clips.

This example demonstrates the core functionality:
1. Upload a video
2. Automatically run ALL available AI systems
3. Get aggregated insights and intelligent editing decisions
4. Generate clips with AI attribution
5. Review detailed results
"""

import asyncio
import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.backend.core.video_pipeline_orchestrator import get_video_pipeline_orchestrator


async def simple_video_processing_example():
    """Simple example of video processing with all AI systems"""
    
    print("🎬 Auriel AI Video Pipeline - Simple Example")
    print("=" * 50)
    
    # Get the orchestrator instance
    orchestrator = get_video_pipeline_orchestrator()
    
    # Example video path (replace with your video)
    video_path = "test_video.mp4"  # Replace with actual video path
    
    if not Path(video_path).exists():
        print(f"❌ Video file not found: {video_path}")
        print("Please update the video_path variable with a valid video file")
        return
    
    print(f"📹 Processing: {video_path}")
    
    # Simple progress callback
    async def show_progress(stage, progress, systems_done, clips_generated):
        print(f"🔄 {stage}: {progress:.1f}% | Systems: {systems_done} | Clips: {clips_generated}")
    
    try:
        # Process the video with all AI systems
        result = await orchestrator.process_video_complete(
            video_path=video_path,
            options={'max_clips': 3},  # Generate up to 3 clips
            progress_callback=show_progress
        )
        
        # Display results
        print("\n✅ Processing Complete!")
        print(f"🤖 AI Systems Used: {len(result.ai_systems_used)}")
        print(f"🎬 Clips Generated: {len(result.clips_generated)}")
        print(f"🚀 Viral Score: {result.viral_score:.3f}")
        print(f"⏱️ Processing Time: {result.total_processing_time:.2f}s")
        
        # Show AI contributions
        print("\n🤖 AI System Contributions:")
        for system_name, contribution in result.ai_contributions.items():
            if contribution.success:
                status = "✅"
                detail = f"Confidence: {contribution.confidence:.2f}"
            else:
                status = "❌"
                detail = f"Error: {contribution.error_message or 'Unknown'}"
            
            print(f"   {status} {system_name}: {detail}")
        
        # Show generated clips
        print(f"\n🎬 Generated Clips:")
        for i, clip in enumerate(result.clips_generated, 1):
            print(f"   Clip {i}: {Path(clip['output_path']).name}")
            print(f"      Duration: {clip['start_time']:.1f}s - {clip['end_time']:.1f}s")
            print(f"      Viral Score: {clip['viral_score']:.3f}")
            print(f"      Size: {clip['file_size'] / (1024*1024):.1f} MB")
        
        # Show platform recommendations
        print(f"\n📱 Platform Recommendations:")
        for platform, rec in result.platform_recommendations.items():
            status = "✅ Recommended" if rec['recommended'] else "⚠️ Not Recommended"
            print(f"   {platform.upper()}: {status} ({rec['predicted_performance']} performance)")
        
        return result
        
    except Exception as e:
        print(f"❌ Error: {e}")
        return None
    finally:
        await orchestrator.shutdown()


async def detailed_ai_analysis_example():
    """Example showing detailed AI analysis and decision tracking"""
    
    print("\n🧠 Detailed AI Analysis Example")
    print("=" * 40)
    
    orchestrator = get_video_pipeline_orchestrator()
    video_path = "test_video.mp4"  # Replace with actual video
    
    if not Path(video_path).exists():
        print("❌ Video file not found for detailed analysis")
        return
    
    # Process with detailed options
    result = await orchestrator.process_video_complete(
        video_path=video_path,
        options={
            'max_clips': 5,
            'quality_preset': 'high',
            'platform_optimization': True,
            'detailed_analysis': True
        }
    )
    
    if not result or not result.success:
        print("❌ Detailed analysis failed")
        return
    
    # Show edit decisions with AI attribution
    print("✂️ AI Edit Decisions:")
    for decision in result.edit_decisions:
        print(f"\nDecision: {decision.decision_type.upper()}")
        print(f"   Time: {decision.timestamp[0]:.1f}s - {decision.timestamp[1]:.1f}s")
        print(f"   Confidence: {decision.confidence:.3f}")
        print(f"   Reasoning: {decision.reasoning}")
        print(f"   Contributing AI Systems: {', '.join(decision.contributing_systems)}")
    
    # Show aggregated insights
    insights = result.aggregated_insights
    print(f"\n🔍 Aggregated AI Insights:")
    
    # Show viral indicators
    if 'viral_indicators' in insights:
        viral = insights['viral_indicators']
        print(f"   📈 Viral Score: {viral.get('aggregated_viral_score', 0):.3f}")
    
    # Show top recommendations from all AI systems
    recommendations = insights.get('recommendations', [])[:5]
    if recommendations:
        print(f"   💡 Top Recommendations:")
        for rec in recommendations:
            system = rec.get('system', 'unknown')
            confidence = rec.get('confidence', 0)
            text = rec.get('recommendation', '')
            print(f"      • {text} (by {system}, confidence: {confidence:.2f})")
    
    await orchestrator.shutdown()


def example_output_format():
    """Show the expected output format from the video pipeline orchestrator"""
    
    print("\n📋 Expected Output Format")
    print("=" * 30)
    
    example_result = {
        "clips_generated": [
            {
                "id": "clip_1_abc123",
                "start_time": 15.5,
                "end_time": 35.2,
                "viral_score": 0.87,
                "output_path": "storage/clips/ai_clip_1_abc123.mp4",
                "ai_analysis": {
                    "contributing_systems": ["emotion_detector", "clip_selector", "viral_predictor"],
                    "viral_prediction": 0.87,
                    "ai_recommendations": [
                        "Strong emotional peak detected",
                        "Optimal length for TikTok",
                        "High engagement predicted"
                    ]
                }
            }
        ],
        "ai_contributions": {
            "emotion_detector": "Identified high-emotion moments at 0:32, 1:45",
            "object_tracker": "Tracked viral-worthy objects throughout", 
            "scene_analyzer": "Found optimal scene transitions",
            "viral_predictor": "Predicted 87% viral potential",
            "audio_analyzer": "Detected trending audio patterns"
        },
        "edits_applied": [
            {
                "timestamp": "15.5-35.2",
                "type": "highlight_clip",
                "reason": "Peak emotional intensity detected by emotion_detector",
                "confidence": 0.92,
                "contributing_systems": ["emotion_detector", "clip_selector"]
            }
        ],
        "performance_summary": {
            "total_processing_time": 45.2,
            "ai_systems_used": 24,
            "clips_generated": 3,
            "viral_score": 0.78,
            "platform_recommendations": {
                "tiktok": {"recommended": True, "predicted_performance": "high"},
                "youtube_shorts": {"recommended": True, "predicted_performance": "medium"},
                "instagram_reels": {"recommended": True, "predicted_performance": "high"}
            }
        }
    }
    
    print("Expected result structure:")
    print("- clips_generated: List of generated video clips with AI analysis")
    print("- ai_contributions: What each AI system contributed")  
    print("- edits_applied: Specific editing decisions made")
    print("- performance_summary: Overall metrics and recommendations")
    print()
    print("Each clip includes:")
    print("- AI system attributions")
    print("- Viral score predictions")
    print("- Platform optimization data")
    print("- Detailed reasoning for selection")


async def main():
    """Run all examples"""
    
    print("🤖 Auriel AI Video Pipeline Orchestrator Examples")
    print("=" * 60)
    
    # Show expected output format
    example_output_format()
    
    # Run simple example
    result = await simple_video_processing_example()
    
    if result and result.success:
        # Run detailed analysis example
        await detailed_ai_analysis_example()
    
    print("\n🎯 Key Benefits:")
    print("✅ Automatically runs ALL available AI systems")
    print("✅ Parallel processing for maximum performance")
    print("✅ Intelligent aggregation of AI insights")
    print("✅ Detailed attribution of AI contributions")
    print("✅ Smart editing decisions based on multiple AI inputs")
    print("✅ Comprehensive reporting and analysis")
    
    print("\n📝 To use in your application:")
    print("from src.backend.core.video_pipeline_orchestrator import get_video_pipeline_orchestrator")
    print("orchestrator = get_video_pipeline_orchestrator()")
    print("result = await orchestrator.process_video_complete('your_video.mp4')")


if __name__ == "__main__":
    asyncio.run(main())