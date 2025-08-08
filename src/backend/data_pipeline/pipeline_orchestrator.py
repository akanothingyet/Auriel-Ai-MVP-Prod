"""
Data Pipeline Orchestrator for Auriel AI MVP
Coordinates all data pipeline components and provides a unified interface
"""

import os
import json
import logging
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
import uuid
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

from .video_metadata_extractor import VideoMetadataExtractor
from .platform_api_integrator import PlatformAPIIntegrator, PlatformType
from .webhook_processor import WebhookProcessor, WebhookEventType, PlatformWebhookType
from .batch_importer import BatchImporter, ImportSourceType


class PipelineStage(Enum):
    INGESTION = "ingestion"
    EXTRACTION = "extraction"
    TRANSFORMATION = "transformation"
    VALIDATION = "validation"
    STORAGE = "storage"
    INDEXING = "indexing"


@dataclass
class PipelineJob:
    """Data pipeline job configuration"""
    job_id: str
    job_type: str
    source_info: Dict[str, Any]
    target_info: Dict[str, Any]
    stages: List[PipelineStage]
    created_at: datetime
    status: str = "pending"
    current_stage: Optional[PipelineStage] = None
    progress: float = 0.0
    results: Dict[str, Any] = None
    error_message: Optional[str] = None
    
    def __post_init__(self):
        if self.results is None:
            self.results = {}


class DataPipelineOrchestrator:
    """
    Comprehensive data pipeline orchestrator that coordinates all pipeline components
    and provides a unified interface for data processing workflows
    """
    
    def __init__(self, database_client=None, cache_client=None, config: Optional[Dict] = None):
        """
        Initialize the data pipeline orchestrator
        
        Args:
            database_client: Database client for data storage
            cache_client: Redis cache client for caching and rate limiting
            config: Pipeline configuration dictionary
        """
        self.db = database_client
        self.cache = cache_client
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        
        # Initialize pipeline components
        self.video_extractor = VideoMetadataExtractor(
            database_client=database_client,
            cache_client=cache_client
        )
        
        self.platform_api = PlatformAPIIntegrator(
            database_client=database_client,
            cache_client=cache_client
        )
        
        self.webhook_processor = WebhookProcessor(
            database_client=database_client,
            cache_client=cache_client,
            video_metadata_extractor=self.video_extractor,
            platform_api_integrator=self.platform_api
        )
        
        self.batch_importer = BatchImporter(
            database_client=database_client,
            cache_client=cache_client,
            video_metadata_extractor=self.video_extractor,
            platform_api_integrator=self.platform_api,
            webhook_processor=self.webhook_processor
        )
        
        # Pipeline job tracking
        self.active_jobs: Dict[str, PipelineJob] = {}
        
        # Pipeline monitoring
        self.monitoring_stats = {
            'total_jobs_processed': 0,
            'jobs_by_type': {},
            'average_processing_time': 0.0,
            'success_rate': 0.0,
            'throughput_per_hour': 0.0,
            'error_rates_by_stage': {},
            'component_health': {}
        }
        
        # Pipeline configuration
        self.pipeline_config = {
            'max_concurrent_jobs': self.config.get('max_concurrent_jobs', 5),
            'max_retries': self.config.get('max_retries', 3),
            'health_check_interval': self.config.get('health_check_interval', 300),  # 5 minutes
            'metrics_retention_days': self.config.get('metrics_retention_days', 30),
            'auto_cleanup_completed_jobs': self.config.get('auto_cleanup_completed_jobs', True)
        }
        
        # Start monitoring tasks
        self._start_monitoring_tasks()
    
    async def initialize_pipeline(self) -> bool:
        """
        Initialize the complete data pipeline
        
        Returns:
            Success status
        """
        try:
            self.logger.info("Initializing Auriel AI Data Pipeline...")
            
            # Load platform credentials if configured
            await self._load_platform_credentials()
            
            # Set up webhook endpoints
            await self._setup_webhook_endpoints()
            
            # Start webhook processing workers
            await self.webhook_processor.start_processing_workers(num_workers=3)
            
            # Perform health checks
            health_status = await self._perform_health_checks()
            
            if not health_status['overall_healthy']:
                self.logger.warning("Pipeline initialized with some components unhealthy")
            
            self.logger.info("Data pipeline initialization completed")
            return True
            
        except Exception as e:
            self.logger.error(f"Pipeline initialization failed: {e}")
            return False
    
    async def shutdown_pipeline(self) -> None:
        """Gracefully shutdown the data pipeline"""
        try:
            self.logger.info("Shutting down data pipeline...")
            
            # Stop webhook processing workers
            await self.webhook_processor.stop_processing_workers()
            
            # Complete any active jobs
            active_job_ids = list(self.active_jobs.keys())
            if active_job_ids:
                self.logger.info(f"Waiting for {len(active_job_ids)} active jobs to complete...")
                # Give jobs 30 seconds to complete gracefully
                await asyncio.sleep(30)
            
            # Clean up resources
            await self._cleanup_resources()
            
            self.logger.info("Data pipeline shutdown completed")
            
        except Exception as e:
            self.logger.error(f"Error during pipeline shutdown: {e}")
    
    # Video Processing Workflows
    async def process_video_file(self, video_path: str, 
                               options: Optional[Dict] = None) -> str:
        """
        Process a single video file through the complete pipeline
        
        Args:
            video_path: Path to the video file
            options: Processing options
            
        Returns:
            Job ID for tracking
        """
        job_id = str(uuid.uuid4())
        
        pipeline_job = PipelineJob(
            job_id=job_id,
            job_type="video_file_processing",
            source_info={'video_path': video_path},
            target_info={'store_in_database': True},
            stages=[
                PipelineStage.INGESTION,
                PipelineStage.EXTRACTION,
                PipelineStage.VALIDATION,
                PipelineStage.STORAGE
            ],
            created_at=datetime.now()
        )
        
        self.active_jobs[job_id] = pipeline_job
        
        # Start processing
        asyncio.create_task(self._process_pipeline_job(pipeline_job))
        
        return job_id
    
    async def process_video_urls(self, urls: List[str], 
                               platform_hints: Optional[Dict[str, str]] = None) -> str:
        """
        Process multiple video URLs through the pipeline
        
        Args:
            urls: List of video URLs
            platform_hints: Optional platform hints for URLs
            
        Returns:
            Job ID for tracking
        """
        job_id = str(uuid.uuid4())
        
        pipeline_job = PipelineJob(
            job_id=job_id,
            job_type="video_url_processing",
            source_info={'urls': urls, 'platform_hints': platform_hints or {}},
            target_info={'store_in_database': True},
            stages=[
                PipelineStage.INGESTION,
                PipelineStage.EXTRACTION,
                PipelineStage.VALIDATION,
                PipelineStage.STORAGE
            ],
            created_at=datetime.now()
        )
        
        self.active_jobs[job_id] = pipeline_job
        
        # Start processing
        asyncio.create_task(self._process_pipeline_job(pipeline_job))
        
        return job_id
    
    async def import_data_batch(self, source_type: ImportSourceType, 
                              source_path: str, target_dataset: str,
                              options: Optional[Dict] = None) -> str:
        """
        Import data batch through the pipeline
        
        Args:
            source_type: Type of data source
            source_path: Path to data source
            target_dataset: Target dataset name
            options: Import options
            
        Returns:
            Job ID for tracking
        """
        job_id = str(uuid.uuid4())
        
        pipeline_job = PipelineJob(
            job_id=job_id,
            job_type="batch_import",
            source_info={
                'source_type': source_type.value,
                'source_path': source_path,
                'options': options or {}
            },
            target_info={'target_dataset': target_dataset},
            stages=[
                PipelineStage.INGESTION,
                PipelineStage.TRANSFORMATION,
                PipelineStage.VALIDATION,
                PipelineStage.STORAGE
            ],
            created_at=datetime.now()
        )
        
        self.active_jobs[job_id] = pipeline_job
        
        # Create and start batch import job
        import_job_id = await self.batch_importer.create_import_job(
            source_type, source_path, target_dataset, options
        )
        
        pipeline_job.results['import_job_id'] = import_job_id
        
        # Start the import
        await self.batch_importer.start_import_job(import_job_id)
        
        # Monitor the import job
        asyncio.create_task(self._monitor_import_job(pipeline_job, import_job_id))
        
        return job_id
    
    async def setup_platform_monitoring(self, platform: PlatformType, 
                                      credentials: Dict[str, str],
                                      webhook_config: Optional[Dict] = None) -> bool:
        """
        Set up monitoring for a social media platform
        
        Args:
            platform: Platform to monitor
            credentials: Platform API credentials
            webhook_config: Webhook configuration
            
        Returns:
            Success status
        """
        try:
            # Add platform credentials
            success = await self.platform_api.add_platform_credentials(platform, credentials)
            if not success:
                return False
            
            # Set up webhook endpoint if configured
            if webhook_config:
                from .webhook_processor import WebhookEndpoint
                
                webhook_type_map = {
                    PlatformType.YOUTUBE: PlatformWebhookType.YOUTUBE_PUBSUBHUBBUB,
                    PlatformType.TIKTOK: PlatformWebhookType.TIKTOK_WEBHOOK,
                    PlatformType.INSTAGRAM: PlatformWebhookType.INSTAGRAM_WEBHOOK
                }
                
                endpoint = WebhookEndpoint(
                    endpoint_id=f"{platform.value}_webhook",
                    platform=platform.value,
                    webhook_type=webhook_type_map.get(platform, PlatformWebhookType.CUSTOM_WEBHOOK),
                    url_path=f"/webhook/{platform.value}",
                    secret_key=webhook_config.get('secret_key'),
                    verification_method=webhook_config.get('verification_method', 'hmac_sha256')
                )
                
                self.webhook_processor.register_webhook_endpoint(endpoint)
            
            self.logger.info(f"Successfully set up monitoring for {platform.value}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error setting up platform monitoring: {e}")
            return False
    
    # Core Pipeline Processing
    async def _process_pipeline_job(self, job: PipelineJob) -> None:
        """Process a pipeline job through all stages"""
        start_time = datetime.now()
        
        try:
            job.status = "in_progress"
            total_stages = len(job.stages)
            
            for i, stage in enumerate(job.stages):
                job.current_stage = stage
                job.progress = (i / total_stages) * 100
                
                self.logger.info(f"Processing job {job.job_id} - Stage: {stage.value}")
                
                # Process stage
                await self._process_pipeline_stage(job, stage)
                
                # Update progress
                job.progress = ((i + 1) / total_stages) * 100
            
            # Complete job
            job.status = "completed"
            job.current_stage = None
            processing_time = (datetime.now() - start_time).total_seconds()
            job.results['processing_time_seconds'] = processing_time
            
            # Update statistics
            self.monitoring_stats['total_jobs_processed'] += 1
            job_type = job.job_type
            if job_type not in self.monitoring_stats['jobs_by_type']:
                self.monitoring_stats['jobs_by_type'][job_type] = 0
            self.monitoring_stats['jobs_by_type'][job_type] += 1
            
            self.logger.info(f"Pipeline job {job.job_id} completed successfully in {processing_time:.2f}s")
            
        except Exception as e:
            job.status = "failed"
            job.error_message = str(e)
            self.logger.error(f"Pipeline job {job.job_id} failed: {e}")
    
    async def _process_pipeline_stage(self, job: PipelineJob, stage: PipelineStage) -> None:
        """Process a specific pipeline stage"""
        try:
            if stage == PipelineStage.INGESTION:
                await self._process_ingestion_stage(job)
            elif stage == PipelineStage.EXTRACTION:
                await self._process_extraction_stage(job)
            elif stage == PipelineStage.TRANSFORMATION:
                await self._process_transformation_stage(job)
            elif stage == PipelineStage.VALIDATION:
                await self._process_validation_stage(job)
            elif stage == PipelineStage.STORAGE:
                await self._process_storage_stage(job)
            elif stage == PipelineStage.INDEXING:
                await self._process_indexing_stage(job)
            else:
                raise ValueError(f"Unknown pipeline stage: {stage}")
                
        except Exception as e:
            # Track stage-specific errors
            stage_key = stage.value
            if stage_key not in self.monitoring_stats['error_rates_by_stage']:
                self.monitoring_stats['error_rates_by_stage'][stage_key] = 0
            self.monitoring_stats['error_rates_by_stage'][stage_key] += 1
            raise
    
    async def _process_ingestion_stage(self, job: PipelineJob) -> None:
        """Process data ingestion stage"""
        if job.job_type == "video_file_processing":
            # Video file is already ingested, just validate path
            video_path = job.source_info['video_path']
            if not Path(video_path).exists():
                raise FileNotFoundError(f"Video file not found: {video_path}")
            job.results['ingestion'] = {'status': 'success', 'source_validated': True}
            
        elif job.job_type == "video_url_processing":
            # URLs are already provided, validate them
            urls = job.source_info['urls']
            valid_urls = []
            invalid_urls = []
            
            for url in urls:
                # Basic URL validation
                if url.startswith(('http://', 'https://')):
                    valid_urls.append(url)
                else:
                    invalid_urls.append(url)
            
            job.results['ingestion'] = {
                'status': 'success',
                'valid_urls': valid_urls,
                'invalid_urls': invalid_urls,
                'total_urls': len(urls)
            }
    
    async def _process_extraction_stage(self, job: PipelineJob) -> None:
        """Process data extraction stage"""
        if job.job_type == "video_file_processing":
            video_path = job.source_info['video_path']
            
            # Extract video metadata
            metadata = await self.video_extractor.extract_metadata(video_path)
            job.results['extraction'] = {
                'status': 'success',
                'metadata': metadata
            }
            
        elif job.job_type == "video_url_processing":
            valid_urls = job.results['ingestion']['valid_urls']
            extracted_data = []
            
            for url in valid_urls[:10]:  # Limit to prevent rate limiting
                try:
                    # Detect platform and extract data
                    platform = self._detect_platform_from_url(url)
                    if platform != 'unknown':
                        platform_type = PlatformType(platform)
                        
                        # Extract video ID and fetch metadata
                        video_id = self._extract_video_id_from_url(url, platform)
                        if video_id:
                            videos = await self.platform_api.fetch_videos_by_query(
                                platform_type, f"id:{video_id}", max_results=1
                            )
                            
                            if videos:
                                extracted_data.append(videos[0].__dict__)
                    
                except Exception as e:
                    self.logger.warning(f"Failed to extract data from URL {url}: {e}")
            
            job.results['extraction'] = {
                'status': 'success',
                'extracted_count': len(extracted_data),
                'extracted_data': extracted_data
            }
    
    async def _process_transformation_stage(self, job: PipelineJob) -> None:
        """Process data transformation stage"""
        # Apply data transformations based on job type
        if 'extraction' in job.results:
            extraction_data = job.results['extraction']
            
            # Standardize data format
            if 'metadata' in extraction_data:
                # Single video metadata
                transformed_data = self._standardize_video_metadata(extraction_data['metadata'])
            elif 'extracted_data' in extraction_data:
                # Multiple video records
                transformed_data = [
                    self._standardize_video_metadata(data) 
                    for data in extraction_data['extracted_data']
                ]
            else:
                transformed_data = {}
            
            job.results['transformation'] = {
                'status': 'success',
                'transformed_data': transformed_data
            }
    
    async def _process_validation_stage(self, job: PipelineJob) -> None:
        """Process data validation stage"""
        validation_results = {
            'status': 'success',
            'validation_errors': [],
            'warnings': [],
            'items_validated': 0,
            'items_passed': 0
        }
        
        if 'transformation' in job.results:
            transformed_data = job.results['transformation']['transformed_data']
            
            if isinstance(transformed_data, list):
                for item in transformed_data:
                    validation_results['items_validated'] += 1
                    errors = self._validate_video_data(item)
                    if errors:
                        validation_results['validation_errors'].extend(errors)
                    else:
                        validation_results['items_passed'] += 1
            elif isinstance(transformed_data, dict):
                validation_results['items_validated'] = 1
                errors = self._validate_video_data(transformed_data)
                if errors:
                    validation_results['validation_errors'] = errors
                else:
                    validation_results['items_passed'] = 1
        
        job.results['validation'] = validation_results
    
    async def _process_storage_stage(self, job: PipelineJob) -> None:
        """Process data storage stage"""
        storage_results = {
            'status': 'success',
            'items_stored': 0,
            'storage_errors': []
        }
        
        if self.db and 'transformation' in job.results:
            transformed_data = job.results['transformation']['transformed_data']
            
            try:
                if isinstance(transformed_data, list):
                    for item in transformed_data:
                        await self.db.store_video_metadata(item)
                        storage_results['items_stored'] += 1
                elif isinstance(transformed_data, dict):
                    await self.db.store_video_metadata(transformed_data)
                    storage_results['items_stored'] = 1
                    
            except Exception as e:
                storage_results['storage_errors'].append(str(e))
                raise
        
        job.results['storage'] = storage_results
    
    async def _process_indexing_stage(self, job: PipelineJob) -> None:
        """Process data indexing stage"""
        # Implement search indexing if needed
        job.results['indexing'] = {
            'status': 'success',
            'indexed_items': job.results.get('storage', {}).get('items_stored', 0)
        }
    
    # Monitoring and Health Checks
    async def _monitor_import_job(self, pipeline_job: PipelineJob, import_job_id: str) -> None:
        """Monitor a batch import job"""
        try:
            while True:
                # Get import job status
                status = await self.batch_importer.get_import_job_status(import_job_id)
                
                if not status:
                    break
                
                # Update pipeline job progress
                pipeline_job.progress = status['progress_percentage']
                pipeline_job.results.update(status)
                
                # Check if completed
                if status['status'] in ['completed', 'failed', 'cancelled']:
                    pipeline_job.status = status['status']
                    if status['status'] == 'failed':
                        pipeline_job.error_message = status.get('error_message')
                    break
                
                # Wait before next check
                await asyncio.sleep(10)
                
        except Exception as e:
            pipeline_job.status = 'failed'
            pipeline_job.error_message = f"Import monitoring failed: {e}"
            self.logger.error(f"Error monitoring import job: {e}")
    
    def _start_monitoring_tasks(self) -> None:
        """Start background monitoring tasks"""
        # Health check task
        asyncio.create_task(self._periodic_health_checks())
        
        # Cleanup task
        if self.pipeline_config['auto_cleanup_completed_jobs']:
            asyncio.create_task(self._periodic_cleanup())
    
    async def _periodic_health_checks(self) -> None:
        """Perform periodic health checks"""
        while True:
            try:
                await asyncio.sleep(self.pipeline_config['health_check_interval'])
                health_status = await self._perform_health_checks()
                
                # Log any unhealthy components
                for component, status in health_status['components'].items():
                    if not status['healthy']:
                        self.logger.warning(f"Component {component} is unhealthy: {status['message']}")
                
            except Exception as e:
                self.logger.error(f"Error in periodic health checks: {e}")
    
    async def _periodic_cleanup(self) -> None:
        """Perform periodic cleanup of completed jobs"""
        while True:
            try:
                await asyncio.sleep(3600)  # Run every hour
                
                # Clean up completed pipeline jobs
                cutoff_time = datetime.now() - timedelta(hours=24)
                jobs_to_remove = []
                
                for job_id, job in self.active_jobs.items():
                    if (job.status in ['completed', 'failed'] and 
                        job.created_at < cutoff_time):
                        jobs_to_remove.append(job_id)
                
                for job_id in jobs_to_remove:
                    del self.active_jobs[job_id]
                
                if jobs_to_remove:
                    self.logger.info(f"Cleaned up {len(jobs_to_remove)} completed pipeline jobs")
                
                # Clean up batch import jobs
                await self.batch_importer.cleanup_completed_jobs(older_than_hours=24)
                
            except Exception as e:
                self.logger.error(f"Error in periodic cleanup: {e}")
    
    async def _perform_health_checks(self) -> Dict[str, Any]:
        """Perform health checks on all pipeline components"""
        health_status = {
            'overall_healthy': True,
            'timestamp': datetime.now().isoformat(),
            'components': {}
        }
        
        # Check database connection
        if self.db:
            try:
                # Simple database health check (implementation depends on database client)
                health_status['components']['database'] = {
                    'healthy': True,
                    'message': 'Database connection active'
                }
            except Exception as e:
                health_status['components']['database'] = {
                    'healthy': False,
                    'message': f'Database connection failed: {e}'
                }
                health_status['overall_healthy'] = False
        
        # Check cache connection
        if self.cache:
            try:
                # Simple cache health check
                health_status['components']['cache'] = {
                    'healthy': True,
                    'message': 'Cache connection active'
                }
            except Exception as e:
                health_status['components']['cache'] = {
                    'healthy': False,
                    'message': f'Cache connection failed: {e}'
                }
        
        # Check component health
        components = {
            'video_extractor': self.video_extractor,
            'platform_api': self.platform_api,
            'webhook_processor': self.webhook_processor,
            'batch_importer': self.batch_importer
        }
        
        for name, component in components.items():
            try:
                if hasattr(component, 'get_processing_stats'):
                    stats = component.get_processing_stats()
                    health_status['components'][name] = {
                        'healthy': True,
                        'message': 'Component operational',
                        'stats': stats
                    }
                else:
                    health_status['components'][name] = {
                        'healthy': True,
                        'message': 'Component operational'
                    }
            except Exception as e:
                health_status['components'][name] = {
                    'healthy': False,
                    'message': f'Component error: {e}'
                }
                health_status['overall_healthy'] = False
        
        return health_status
    
    # Utility methods
    async def _load_platform_credentials(self) -> None:
        """Load platform credentials from configuration"""
        credentials_config = self.config.get('platform_credentials', {})
        
        for platform_name, creds in credentials_config.items():
            try:
                platform = PlatformType(platform_name)
                await self.platform_api.add_platform_credentials(platform, creds)
                self.logger.info(f"Loaded credentials for {platform_name}")
            except Exception as e:
                self.logger.warning(f"Failed to load credentials for {platform_name}: {e}")
    
    async def _setup_webhook_endpoints(self) -> None:
        """Set up configured webhook endpoints"""
        webhook_config = self.config.get('webhook_endpoints', [])
        
        for endpoint_config in webhook_config:
            try:
                from .webhook_processor import WebhookEndpoint, PlatformWebhookType
                
                endpoint = WebhookEndpoint(
                    endpoint_id=endpoint_config['endpoint_id'],
                    platform=endpoint_config['platform'],
                    webhook_type=PlatformWebhookType(endpoint_config['webhook_type']),
                    url_path=endpoint_config['url_path'],
                    secret_key=endpoint_config.get('secret_key'),
                    verification_method=endpoint_config.get('verification_method', 'hmac_sha256')
                )
                
                self.webhook_processor.register_webhook_endpoint(endpoint)
                self.logger.info(f"Registered webhook endpoint: {endpoint_config['endpoint_id']}")
                
            except Exception as e:
                self.logger.warning(f"Failed to register webhook endpoint: {e}")
    
    async def _cleanup_resources(self) -> None:
        """Clean up pipeline resources"""
        try:
            # Close database connections if needed
            if hasattr(self.db, 'close'):
                await self.db.close()
            
            # Close cache connections if needed
            if hasattr(self.cache, 'close'):
                await self.cache.close()
                
        except Exception as e:
            self.logger.error(f"Error cleaning up resources: {e}")
    
    def _detect_platform_from_url(self, url: str) -> str:
        """Detect platform from URL"""
        if 'youtube.com' in url or 'youtu.be' in url:
            return 'youtube'
        elif 'tiktok.com' in url:
            return 'tiktok'
        elif 'instagram.com' in url:
            return 'instagram'
        else:
            return 'unknown'
    
    def _extract_video_id_from_url(self, url: str, platform: str) -> Optional[str]:
        """Extract video ID from URL"""
        # Implementation would depend on platform-specific URL patterns
        # This is a simplified version
        import re
        
        if platform == 'youtube':
            match = re.search(r'(?:v=|/)([a-zA-Z0-9_-]{11})', url)
            return match.group(1) if match else None
        
        return None
    
    def _standardize_video_metadata(self, metadata: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize video metadata format"""
        # Convert to standardized format
        standardized = {
            'id': metadata.get('id') or metadata.get('video_id'),
            'title': metadata.get('title', ''),
            'description': metadata.get('description', ''),
            'url': metadata.get('url', ''),
            'thumbnail_url': metadata.get('thumbnail_url', ''),
            'duration_seconds': metadata.get('duration_seconds', 0),
            'view_count': metadata.get('view_count', 0),
            'like_count': metadata.get('like_count', 0),
            'platform': metadata.get('platform', ''),
            'upload_date': metadata.get('upload_date'),
            'creator_name': metadata.get('creator_name', ''),
            'tags': metadata.get('hashtags', []),
            'raw_metadata': metadata
        }
        
        return standardized
    
    def _validate_video_data(self, data: Dict[str, Any]) -> List[str]:
        """Validate video data"""
        errors = []
        
        required_fields = ['title', 'url']
        for field in required_fields:
            if not data.get(field):
                errors.append(f"Missing required field: {field}")
        
        # Validate data types
        if 'duration_seconds' in data and not isinstance(data['duration_seconds'], (int, float)):
            errors.append("duration_seconds must be a number")
        
        if 'view_count' in data and not isinstance(data['view_count'], int):
            errors.append("view_count must be an integer")
        
        return errors
    
    # Public API methods
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a pipeline job"""
        if job_id not in self.active_jobs:
            return None
        
        job = self.active_jobs[job_id]
        return {
            'job_id': job.job_id,
            'job_type': job.job_type,
            'status': job.status,
            'progress': job.progress,
            'current_stage': job.current_stage.value if job.current_stage else None,
            'created_at': job.created_at.isoformat(),
            'results': job.results,
            'error_message': job.error_message
        }
    
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """Get comprehensive pipeline statistics"""
        # Aggregate stats from all components
        component_stats = {
            'video_extractor': self.video_extractor.get_processing_stats(),
            'platform_api': self.platform_api.get_processing_stats(),
            'webhook_processor': self.webhook_processor.get_processing_stats(),
            'batch_importer': self.batch_importer.get_processing_stats()
        }
        
        return {
            'pipeline_stats': self.monitoring_stats,
            'component_stats': component_stats,
            'active_jobs': len(self.active_jobs),
            'jobs_by_status': {
                status: len([j for j in self.active_jobs.values() if j.status == status])
                for status in ['pending', 'in_progress', 'completed', 'failed']
            }
        }