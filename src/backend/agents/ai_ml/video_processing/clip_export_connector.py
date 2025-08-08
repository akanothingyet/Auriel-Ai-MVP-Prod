"""
Clip Export Connector
====================

This module connects AI-processed clips to the export pipeline,
handling the flow from AI analysis to platform-specific exports.
"""

import os
import json
import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from pathlib import Path
import aiohttp

from .viral_clips_export_engine import (
    ViralClipsExportEngine,
    Platform,
    ExportOptions,
    ExportQuality,
    WatermarkConfig
)

logger = logging.getLogger(__name__)


class ClipExportConnector:
    """
    Connects AI-processed clips to the export pipeline.
    
    This class handles:
    - Retrieving processed clips from AI pipeline
    - Preparing clips for export
    - Managing export requests
    - Tracking export status
    """
    
    def __init__(self,
                 supabase_url: str,
                 supabase_key: str,
                 export_engine: Optional[ViralClipsExportEngine] = None):
        """Initialize clip export connector."""
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
        
        # Initialize export engine if not provided
        self.export_engine = export_engine or ViralClipsExportEngine(
            working_directory="./exports",
            enable_gpu_acceleration=True
        )
        
        # Track active exports
        self.active_exports: Dict[str, Dict[str, Any]] = {}
        
        logger.info("Clip Export Connector initialized")
        
    async def export_ai_processed_clips(self,
                                      video_id: str,
                                      ai_processing_result: Dict[str, Any],
                                      export_configs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Export clips that have been processed by the AI pipeline.
        
        Args:
            video_id: ID of the source video
            ai_processing_result: Results from AI processing containing clip information
            export_configs: List of export configurations (platform, quality, watermark, etc.)
            
        Returns:
            List of export results
        """
        logger.info(f"Starting export for AI-processed clips from video {video_id}")
        
        # Extract clips from AI processing result
        clips = self._extract_clips_from_ai_result(ai_processing_result)
        
        if not clips:
            logger.warning(f"No clips found in AI processing result for video {video_id}")
            return []
            
        # Store clips in database
        stored_clips = await self._store_clips_in_database(video_id, clips)
        
        # Process exports for each clip and configuration
        export_results = []
        
        for clip in stored_clips:
            for config in export_configs:
                try:
                    # Create export options
                    export_options = self._create_export_options(config)
                    
                    # Execute export
                    result = await self.export_engine.export_clip(
                        clip_path=clip['file_path'],
                        options=export_options
                    )
                    
                    # Store export result
                    export_data = {
                        'clip_id': clip['id'],
                        'platform': config['platform'],
                        'export_job_id': result.job_id,
                        'success': result.success,
                        'output_path': result.output_path,
                        'file_size': result.file_size,
                        'quality_score': result.quality_score,
                        'error': result.error_message
                    }
                    
                    # Update database with export information
                    await self._update_export_in_database(export_data)
                    
                    export_results.append(export_data)
                    
                except Exception as e:
                    logger.error(f"Failed to export clip {clip['id']} to {config['platform']}: {e}")
                    export_results.append({
                        'clip_id': clip['id'],
                        'platform': config['platform'],
                        'success': False,
                        'error': str(e)
                    })
                    
        return export_results
        
    def _extract_clips_from_ai_result(self, ai_result: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Extract clip information from AI processing result."""
        clips = []
        
        # Handle different AI result formats
        if 'intelligent_clips' in ai_result:
            # From video intelligence stage
            for clip in ai_result['intelligent_clips']:
                clips.append({
                    'start_time': clip.get('start_time', 0),
                    'end_time': clip.get('end_time', 30),
                    'duration': clip.get('duration', 30),
                    'viral_score': clip.get('viral_score', 0.5),
                    'confidence': clip.get('confidence', 0.8),
                    'highlights': clip.get('highlights', []),
                    'metadata': clip
                })
                
        elif 'clips' in ai_result:
            # From generic AI result
            clips = ai_result['clips']
            
        elif 'selected_clips' in ai_result:
            # From clip selector
            clips = ai_result['selected_clips']
            
        return clips
        
    async def _store_clips_in_database(self, video_id: str, clips: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Store extracted clips in database."""
        stored_clips = []
        
        async with aiohttp.ClientSession() as session:
            headers = {
                'apikey': self.supabase_key,
                'Authorization': f'Bearer {self.supabase_key}',
                'Content-Type': 'application/json'
            }
            
            for i, clip in enumerate(clips):
                # Generate clip file path (in production, this would be the actual extracted clip)
                clip_filename = f"clip_{video_id}_{i:03d}_{int(clip['start_time'])}_{int(clip['end_time'])}.mp4"
                clip_path = f"/storage/clips/{clip_filename}"
                
                clip_data = {
                    'video_id': video_id,
                    'title': f"Clip {i+1}",
                    'start_time': clip['start_time'],
                    'end_time': clip['end_time'],
                    'duration': clip['duration'],
                    'file_path': clip_path,
                    'viral_score': clip.get('viral_score', 0.5),
                    'ai_metadata': {
                        'confidence': clip.get('confidence', 0.8),
                        'highlights': clip.get('highlights', []),
                        'processing_metadata': clip.get('metadata', {})
                    },
                    'status': 'ready'
                }
                
                # Insert clip into database
                async with session.post(
                    f"{self.supabase_url}/rest/v1/video_clips",
                    headers=headers,
                    json=clip_data
                ) as response:
                    if response.status == 201:
                        result = await response.json()
                        clip_data['id'] = result[0]['id'] if isinstance(result, list) else result['id']
                        stored_clips.append(clip_data)
                    else:
                        logger.error(f"Failed to store clip in database: {await response.text()}")
                        
        return stored_clips
        
    def _create_export_options(self, config: Dict[str, Any]) -> ExportOptions:
        """Create export options from configuration."""
        # Platform
        platform = Platform(config.get('platform', 'tiktok'))
        
        # Quality
        quality_map = {
            'draft': ExportQuality.DRAFT,
            'standard': ExportQuality.STANDARD,
            'high': ExportQuality.HIGH,
            'premium': ExportQuality.PREMIUM
        }
        quality = quality_map.get(config.get('quality', 'standard'), ExportQuality.STANDARD)
        
        # Watermark
        watermark = None
        if config.get('watermark'):
            wm_config = config['watermark']
            watermark = WatermarkConfig(
                enabled=wm_config.get('enabled', False),
                text=wm_config.get('text'),
                image_path=wm_config.get('image_path'),
                position=wm_config.get('position', 'bottom_right'),
                opacity=wm_config.get('opacity', 0.7),
                scale=wm_config.get('scale', 0.1),
                margin=wm_config.get('margin', 20)
            )
            
        return ExportOptions(
            platform=platform,
            quality=quality,
            watermark=watermark,
            optimize_audio=config.get('optimize_audio', True),
            enhance_quality=config.get('enhance_quality', False),
            add_captions=config.get('add_captions', False),
            metadata=config.get('metadata', {})
        )
        
    async def _update_export_in_database(self, export_data: Dict[str, Any]):
        """Update export information in database."""
        async with aiohttp.ClientSession() as session:
            headers = {
                'apikey': self.supabase_key,
                'Authorization': f'Bearer {self.supabase_key}',
                'Content-Type': 'application/json'
            }
            
            # Create export job record
            job_data = {
                'id': export_data.get('export_job_id'),
                'clip_id': export_data['clip_id'],
                'platform': export_data['platform'],
                'status': 'completed' if export_data['success'] else 'failed',
                'output_path': export_data.get('output_path'),
                'file_size': export_data.get('file_size'),
                'quality_score': export_data.get('quality_score'),
                'error_message': export_data.get('error')
            }
            
            async with session.post(
                f"{self.supabase_url}/rest/v1/export_jobs",
                headers=headers,
                json=job_data
            ) as response:
                if response.status != 201:
                    logger.error(f"Failed to update export in database: {await response.text()}")
                    
    async def get_clip_export_status(self, clip_id: str) -> Dict[str, Any]:
        """Get export status for a specific clip."""
        async with aiohttp.ClientSession() as session:
            headers = {
                'apikey': self.supabase_key,
                'Authorization': f'Bearer {self.supabase_key}'
            }
            
            # Get all exports for the clip
            async with session.get(
                f"{self.supabase_url}/rest/v1/export_jobs?clip_id=eq.{clip_id}",
                headers=headers
            ) as response:
                if response.status == 200:
                    exports = await response.json()
                    
                    return {
                        'clip_id': clip_id,
                        'total_exports': len(exports),
                        'successful': sum(1 for e in exports if e['status'] == 'completed'),
                        'failed': sum(1 for e in exports if e['status'] == 'failed'),
                        'pending': sum(1 for e in exports if e['status'] == 'pending'),
                        'exports': exports
                    }
                else:
                    return {
                        'clip_id': clip_id,
                        'error': 'Failed to fetch export status'
                    }
                    
    async def batch_export_with_ai_optimization(self,
                                              video_id: str,
                                              target_platforms: List[str],
                                              optimization_settings: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Perform batch export with AI optimization for multiple platforms.
        
        This method:
        1. Retrieves AI-processed clips for the video
        2. Optimizes export settings based on platform requirements
        3. Executes batch export with progress tracking
        
        Args:
            video_id: Source video ID
            target_platforms: List of target platforms
            optimization_settings: Optional optimization preferences
            
        Returns:
            Batch export results with optimization details
        """
        logger.info(f"Starting batch export with AI optimization for video {video_id}")
        
        # Get AI-processed clips from database
        clips = await self._get_ai_processed_clips(video_id)
        
        if not clips:
            return {
                'success': False,
                'error': 'No AI-processed clips found for video'
            }
            
        # Prepare optimized export configurations for each platform
        export_configs = []
        for platform in target_platforms:
            config = {
                'platform': platform,
                'quality': self._determine_optimal_quality(platform, optimization_settings),
                'watermark': optimization_settings.get('watermark') if optimization_settings else None,
                'optimize_audio': True,
                'enhance_quality': platform in ['youtube_shorts', 'instagram_reels'],
                'metadata': {
                    'source_video_id': video_id,
                    'ai_optimized': True,
                    'optimization_timestamp': datetime.utcnow().isoformat()
                }
            }
            export_configs.append(config)
            
        # Execute batch export
        export_tasks = []
        for clip in clips:
            for config in export_configs:
                task = self._export_single_clip_async(clip, config)
                export_tasks.append(task)
                
        # Process exports concurrently
        export_results = await asyncio.gather(*export_tasks, return_exceptions=True)
        
        # Compile results
        successful_exports = [r for r in export_results if isinstance(r, dict) and r.get('success')]
        failed_exports = [r for r in export_results if not isinstance(r, dict) or not r.get('success')]
        
        return {
            'success': True,
            'video_id': video_id,
            'total_clips': len(clips),
            'total_platforms': len(target_platforms),
            'total_exports': len(export_results),
            'successful_exports': len(successful_exports),
            'failed_exports': len(failed_exports),
            'export_details': {
                'successful': successful_exports,
                'failed': failed_exports
            }
        }
        
    async def _get_ai_processed_clips(self, video_id: str) -> List[Dict[str, Any]]:
        """Get AI-processed clips for a video from database."""
        async with aiohttp.ClientSession() as session:
            headers = {
                'apikey': self.supabase_key,
                'Authorization': f'Bearer {self.supabase_key}'
            }
            
            async with session.get(
                f"{self.supabase_url}/rest/v1/video_clips?video_id=eq.{video_id}&status=eq.ready",
                headers=headers
            ) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    logger.error(f"Failed to fetch clips: {await response.text()}")
                    return []
                    
    def _determine_optimal_quality(self, platform: str, settings: Optional[Dict[str, Any]]) -> str:
        """Determine optimal export quality based on platform and settings."""
        # Default quality preferences by platform
        platform_quality = {
            'tiktok': 'standard',
            'youtube_shorts': 'high',
            'instagram_reels': 'high',
            'instagram_story': 'standard',
            'twitter': 'standard',
            'linkedin': 'high',
            'facebook': 'standard'
        }
        
        # Override with user preference if provided
        if settings and 'quality' in settings:
            return settings['quality']
            
        return platform_quality.get(platform, 'standard')
        
    async def _export_single_clip_async(self, clip: Dict[str, Any], config: Dict[str, Any]) -> Dict[str, Any]:
        """Export a single clip asynchronously."""
        try:
            export_options = self._create_export_options(config)
            
            result = await self.export_engine.export_clip(
                clip_path=clip['file_path'],
                options=export_options
            )
            
            return {
                'success': result.success,
                'clip_id': clip['id'],
                'platform': config['platform'],
                'export_job_id': result.job_id,
                'output_path': result.output_path,
                'file_size': result.file_size,
                'quality_score': result.quality_score,
                'error': result.error_message
            }
            
        except Exception as e:
            logger.error(f"Export failed for clip {clip['id']}: {e}")
            return {
                'success': False,
                'clip_id': clip['id'],
                'platform': config['platform'],
                'error': str(e)
            }


# Example usage
async def main():
    """Example usage of clip export connector."""
    # Initialize connector
    connector = ClipExportConnector(
        supabase_url=os.getenv('SUPABASE_URL', 'http://localhost:8000'),
        supabase_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY', 'test-key')
    )
    
    # Example AI processing result
    ai_result = {
        'intelligent_clips': [
            {
                'start_time': 10,
                'end_time': 40,
                'duration': 30,
                'viral_score': 0.92,
                'confidence': 0.88,
                'highlights': ['engaging_opening', 'emotional_peak', 'call_to_action']
            },
            {
                'start_time': 60,
                'end_time': 90,
                'duration': 30,
                'viral_score': 0.85,
                'confidence': 0.82,
                'highlights': ['visual_appeal', 'trending_audio']
            }
        ]
    }
    
    # Export configurations
    export_configs = [
        {
            'platform': 'tiktok',
            'quality': 'high',
            'watermark': {
                'enabled': True,
                'text': 'Auriel AI'
            }
        },
        {
            'platform': 'instagram_reels',
            'quality': 'premium',
            'enhance_quality': True
        }
    ]
    
    # Export clips
    results = await connector.export_ai_processed_clips(
        video_id='video-123',
        ai_processing_result=ai_result,
        export_configs=export_configs
    )
    
    print(f"Export results: {json.dumps(results, indent=2)}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())