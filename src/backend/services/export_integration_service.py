"""
Export Integration Service
=========================

This service connects processed clips from the AI pipeline to the export functionality.
Handles platform preset selection, watermarking, and API endpoint management.
"""

import os
import json
import asyncio
import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from pathlib import Path
import aiohttp
from dataclasses import dataclass, asdict

# Import export engine and AI coordinator
import sys
sys.path.append(str(Path(__file__).parent.parent))

from agents.ai_ml.video_processing.viral_clips_export_engine import (
    ViralClipsExportEngine,
    Platform,
    ExportOptions,
    ExportQuality,
    WatermarkConfig,
    ExportResult
)
from agents.ai_ml.video_processing.ai_integrated_export_coordinator import (
    AIIntegratedExportCoordinator,
    ClipExportRequest,
    AIExportConfiguration
)

logger = logging.getLogger(__name__)


@dataclass
class ExportRequest:
    """Export request data structure."""
    clip_id: str
    clip_path: str
    platform: Platform
    watermark_config: Optional[WatermarkConfig] = None
    quality: ExportQuality = ExportQuality.STANDARD
    custom_settings: Dict[str, Any] = None


class ExportIntegrationService:
    """
    Service that integrates AI-processed clips with export functionality.
    
    Features:
    - Connect AI pipeline outputs to export engine
    - Platform preset management
    - Watermark configuration
    - API endpoint handling
    - Progress tracking and notifications
    """
    
    def __init__(self, 
                 supabase_url: str,
                 supabase_key: str,
                 working_directory: Optional[str] = None):
        """Initialize export integration service."""
        self.supabase_url = supabase_url
        self.supabase_key = supabase_key
        
        # Initialize working directory
        self.working_dir = Path(working_directory) if working_directory else Path.cwd() / "export_integration"
        self.working_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize export components
        self.export_engine = ViralClipsExportEngine(
            working_directory=str(self.working_dir / "exports"),
            enable_gpu_acceleration=True
        )
        
        self.ai_coordinator = AIIntegratedExportCoordinator(
            working_directory=str(self.working_dir / "ai_exports"),
            enable_gpu_acceleration=True
        )
        
        # Session for API calls
        self.session = None
        
        logger.info("Export Integration Service initialized")
        
    async def __aenter__(self):
        """Async context manager entry."""
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        if self.session:
            await self.session.close()
            
    async def process_clip_export(self, 
                                 clip_id: str,
                                 clip_path: str,
                                 platform: Platform,
                                 user_id: str,
                                 team_id: str,
                                 watermark_config: Optional[Dict[str, Any]] = None,
                                 quality: str = "standard",
                                 custom_settings: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Process export request for an AI-processed clip.
        
        Args:
            clip_id: ID of the clip in database
            clip_path: Path to the clip file
            platform: Target platform for export
            user_id: ID of the user requesting export
            team_id: ID of the team
            watermark_config: Optional watermark configuration
            quality: Export quality level
            custom_settings: Additional custom export settings
            
        Returns:
            Export result with job ID and status
        """
        try:
            logger.info(f"Processing export for clip {clip_id} to platform {platform.value}")
            
            # Convert quality string to enum
            quality_enum = ExportQuality[quality.upper()]
            
            # Create watermark config if provided
            watermark = None
            if watermark_config:
                watermark = WatermarkConfig(
                    enabled=watermark_config.get('enabled', False),
                    text=watermark_config.get('text'),
                    image_path=watermark_config.get('image_path'),
                    position=watermark_config.get('position', 'bottom_right'),
                    opacity=watermark_config.get('opacity', 0.7),
                    scale=watermark_config.get('scale', 0.1),
                    margin=watermark_config.get('margin', 20)
                )
                
            # Create export options
            export_options = ExportOptions(
                platform=platform,
                quality=quality_enum,
                watermark=watermark,
                optimize_audio=custom_settings.get('optimize_audio', True) if custom_settings else True,
                enhance_quality=custom_settings.get('enhance_quality', False) if custom_settings else False,
                metadata=custom_settings.get('metadata', {}) if custom_settings else {}
            )
            
            # Execute export
            export_result = await self.export_engine.export_clip(
                clip_path=clip_path,
                options=export_options
            )
            
            if export_result.success:
                # Create export job record in database
                export_job_id = await self._create_export_job_record(
                    clip_id=clip_id,
                    platform=platform,
                    user_id=user_id,
                    team_id=team_id,
                    export_result=export_result,
                    settings={
                        'quality': quality,
                        'watermark': watermark_config,
                        'custom_settings': custom_settings
                    }
                )
                
                return {
                    'success': True,
                    'export_job_id': export_job_id,
                    'output_path': export_result.output_path,
                    'file_size': export_result.file_size,
                    'duration': export_result.duration,
                    'resolution': export_result.resolution,
                    'quality_score': export_result.quality_score,
                    'processing_time': export_result.processing_time,
                    'download_url': await self._generate_download_url(export_result.output_path)
                }
            else:
                return {
                    'success': False,
                    'error': export_result.error_message
                }
                
        except Exception as e:
            logger.error(f"Export processing failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
            
    async def batch_export_clips(self,
                               clips: List[Dict[str, Any]],
                               default_platform: Platform,
                               user_id: str,
                               team_id: str,
                               watermark_config: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Export multiple clips in batch.
        
        Args:
            clips: List of clip data with id and path
            default_platform: Default platform for all clips
            user_id: User requesting export
            team_id: Team ID
            watermark_config: Optional watermark for all clips
            
        Returns:
            List of export results
        """
        logger.info(f"Starting batch export for {len(clips)} clips")
        
        results = []
        for clip in clips:
            result = await self.process_clip_export(
                clip_id=clip['id'],
                clip_path=clip['path'],
                platform=clip.get('platform', default_platform),
                user_id=user_id,
                team_id=team_id,
                watermark_config=watermark_config,
                quality=clip.get('quality', 'standard')
            )
            results.append(result)
            
        return results
        
    async def get_platform_presets(self) -> Dict[str, Dict[str, Any]]:
        """Get available platform export presets."""
        return self.export_engine.get_platform_presets()
        
    async def get_export_status(self, export_job_id: str) -> Optional[Dict[str, Any]]:
        """Get status of an export job."""
        status = self.export_engine.get_job_status(export_job_id)
        
        if status:
            # Enhance with database information
            db_status = await self._get_export_job_from_db(export_job_id)
            if db_status:
                status.update(db_status)
                
        return status
        
    async def _create_export_job_record(self,
                                      clip_id: str,
                                      platform: Platform,
                                      user_id: str,
                                      team_id: str,
                                      export_result: ExportResult,
                                      settings: Dict[str, Any]) -> str:
        """Create export job record in database."""
        if not self.session:
            self.session = aiohttp.ClientSession()
            
        headers = {
            'apikey': self.supabase_key,
            'Authorization': f'Bearer {self.supabase_key}',
            'Content-Type': 'application/json'
        }
        
        export_job_data = {
            'id': export_result.job_id,
            'clip_id': clip_id,
            'platform': platform.value,
            'export_settings': settings,
            'status': 'completed' if export_result.success else 'failed',
            'output_path': export_result.output_path,
            'file_size': export_result.file_size,
            'duration': export_result.duration,
            'resolution': f"{export_result.resolution[0]}x{export_result.resolution[1]}" if export_result.resolution else None,
            'quality_score': export_result.quality_score,
            'processing_time': export_result.processing_time,
            'created_by': user_id,
            'team_id': team_id,
            'error_message': export_result.error_message
        }
        
        async with self.session.post(
            f"{self.supabase_url}/rest/v1/export_jobs",
            headers=headers,
            json=export_job_data
        ) as response:
            if response.status == 201:
                return export_result.job_id
            else:
                logger.error(f"Failed to create export job record: {await response.text()}")
                return export_result.job_id
                
    async def _get_export_job_from_db(self, export_job_id: str) -> Optional[Dict[str, Any]]:
        """Get export job from database."""
        if not self.session:
            self.session = aiohttp.ClientSession()
            
        headers = {
            'apikey': self.supabase_key,
            'Authorization': f'Bearer {self.supabase_key}'
        }
        
        async with self.session.get(
            f"{self.supabase_url}/rest/v1/export_jobs?id=eq.{export_job_id}",
            headers=headers
        ) as response:
            if response.status == 200:
                data = await response.json()
                return data[0] if data else None
            return None
            
    async def _generate_download_url(self, file_path: str) -> str:
        """Generate download URL for exported file."""
        # In production, this would upload to cloud storage and return a signed URL
        # For now, return a placeholder
        file_name = Path(file_path).name
        return f"/api/exports/download/{file_name}"
        
    def register_progress_callback(self, callback):
        """Register callback for export progress updates."""
        self.export_engine.add_progress_callback(callback)
        
    def unregister_progress_callback(self, callback):
        """Unregister progress callback."""
        self.export_engine.remove_progress_callback(callback)
        

# API endpoint handlers for integration with FastAPI/Flask
class ExportAPIHandlers:
    """API endpoint handlers for export functionality."""
    
    def __init__(self, export_service: ExportIntegrationService):
        self.export_service = export_service
        
    async def handle_export_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle export request from API."""
        try:
            # Extract required fields
            clip_id = request_data.get('clip_id')
            clip_path = request_data.get('clip_path')
            platform = Platform(request_data.get('platform', 'tiktok'))
            user_id = request_data.get('user_id')
            team_id = request_data.get('team_id')
            
            # Validate required fields
            if not all([clip_id, clip_path, user_id, team_id]):
                return {
                    'success': False,
                    'error': 'Missing required fields'
                }
                
            # Process export
            result = await self.export_service.process_clip_export(
                clip_id=clip_id,
                clip_path=clip_path,
                platform=platform,
                user_id=user_id,
                team_id=team_id,
                watermark_config=request_data.get('watermark'),
                quality=request_data.get('quality', 'standard'),
                custom_settings=request_data.get('custom_settings')
            )
            
            return result
            
        except Exception as e:
            logger.error(f"API export request failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
            
    async def handle_batch_export(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Handle batch export request."""
        try:
            clips = request_data.get('clips', [])
            platform = Platform(request_data.get('platform', 'tiktok'))
            user_id = request_data.get('user_id')
            team_id = request_data.get('team_id')
            
            if not clips or not user_id or not team_id:
                return {
                    'success': False,
                    'error': 'Missing required fields'
                }
                
            results = await self.export_service.batch_export_clips(
                clips=clips,
                default_platform=platform,
                user_id=user_id,
                team_id=team_id,
                watermark_config=request_data.get('watermark')
            )
            
            return {
                'success': True,
                'results': results,
                'total': len(results),
                'successful': sum(1 for r in results if r.get('success'))
            }
            
        except Exception as e:
            logger.error(f"API batch export failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
            
    async def handle_status_request(self, export_job_id: str) -> Dict[str, Any]:
        """Handle export status request."""
        try:
            status = await self.export_service.get_export_status(export_job_id)
            
            if status:
                return {
                    'success': True,
                    'status': status
                }
            else:
                return {
                    'success': False,
                    'error': 'Export job not found'
                }
                
        except Exception as e:
            logger.error(f"API status request failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }
            
    async def handle_platform_presets_request(self) -> Dict[str, Any]:
        """Handle platform presets request."""
        try:
            presets = await self.export_service.get_platform_presets()
            
            return {
                'success': True,
                'presets': presets
            }
            
        except Exception as e:
            logger.error(f"API presets request failed: {e}")
            return {
                'success': False,
                'error': str(e)
            }


# Example usage
async def main():
    """Example usage of export integration service."""
    # Initialize service
    async with ExportIntegrationService(
        supabase_url=os.getenv('SUPABASE_URL', 'http://localhost:8000'),
        supabase_key=os.getenv('SUPABASE_SERVICE_ROLE_KEY', 'test-key'),
        working_directory='./export_test'
    ) as service:
        
        # Example: Export a single clip
        result = await service.process_clip_export(
            clip_id='clip-123',
            clip_path='/path/to/clip.mp4',
            platform=Platform.TIKTOK,
            user_id='user-456',
            team_id='team-789',
            watermark_config={
                'enabled': True,
                'text': 'Auriel AI',
                'position': 'bottom_right',
                'opacity': 0.7
            },
            quality='high'
        )
        
        print(f"Export result: {result}")
        
        # Example: Get platform presets
        presets = await service.get_platform_presets()
        print(f"Available presets: {json.dumps(presets, indent=2)}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())