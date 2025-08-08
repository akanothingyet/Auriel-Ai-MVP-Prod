"""
Batch Import System for Auriel AI MVP
Handles batch importing of video data from various sources with progress tracking and error handling
"""

import os
import json
import logging
import asyncio
import csv
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, AsyncGenerator
import uuid
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum
import tempfile
import shutil
from concurrent.futures import ThreadPoolExecutor
import zipfile
import tarfile

try:
    import pandas as pd
    PANDAS_AVAILABLE = True
except ImportError:
    PANDAS_AVAILABLE = False
    logging.warning("Pandas not available - CSV/Excel import functionality limited")

try:
    import aiofiles
    AIOFILES_AVAILABLE = True
except ImportError:
    AIOFILES_AVAILABLE = False
    logging.warning("aiofiles not available - async file operations limited")


class ImportSourceType(Enum):
    CSV_FILE = "csv_file"
    JSON_FILE = "json_file"
    EXCEL_FILE = "excel_file"
    ZIP_ARCHIVE = "zip_archive"
    TAR_ARCHIVE = "tar_archive"
    DIRECTORY = "directory"
    URL_LIST = "url_list"
    API_EXPORT = "api_export"
    DATABASE_DUMP = "database_dump"


class ImportStatus(Enum):
    PENDING = "pending"
    PREPARING = "preparing"
    IN_PROGRESS = "in_progress"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ImportJob:
    """Batch import job configuration and status"""
    job_id: str
    source_type: ImportSourceType
    source_path: str
    target_dataset: str
    created_at: datetime
    status: ImportStatus = ImportStatus.PENDING
    total_items: int = 0
    processed_items: int = 0
    failed_items: int = 0
    success_items: int = 0
    current_item: Optional[str] = None
    error_message: Optional[str] = None
    progress_percentage: float = 0.0
    estimated_completion: Optional[datetime] = None
    processing_rate_per_minute: float = 0.0
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    options: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.options is None:
            self.options = {}


@dataclass
class ImportItem:
    """Individual item to be imported"""
    item_id: str
    source_reference: str
    item_type: str
    data: Dict[str, Any]
    metadata: Dict[str, Any] = None
    validation_errors: List[str] = None
    processing_result: Optional[Dict] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
        if self.validation_errors is None:
            self.validation_errors = []


class BatchImporter:
    """
    Comprehensive batch import system for processing large datasets
    with progress tracking, error handling, and resume capabilities
    """
    
    def __init__(self, database_client=None, cache_client=None, 
                 video_metadata_extractor=None, platform_api_integrator=None,
                 webhook_processor=None):
        """
        Initialize the batch importer
        
        Args:
            database_client: Database client for storing data
            cache_client: Redis cache client for progress tracking
            video_metadata_extractor: Video metadata extraction service
            platform_api_integrator: Platform API integration service
            webhook_processor: Webhook processing service
        """
        self.db = database_client
        self.cache = cache_client
        self.video_extractor = video_metadata_extractor
        self.platform_api = platform_api_integrator
        self.webhook_processor = webhook_processor
        self.logger = logging.getLogger(__name__)
        
        # Active import jobs
        self.active_jobs: Dict[str, ImportJob] = {}
        
        # Worker configuration
        self.max_concurrent_jobs = 3
        self.max_concurrent_items_per_job = 5
        self.worker_pool = ThreadPoolExecutor(max_workers=10)
        
        # Processing statistics
        self.processing_stats = {
            'total_jobs_created': 0,
            'total_jobs_completed': 0,
            'total_jobs_failed': 0,
            'total_items_processed': 0,
            'total_processing_time_hours': 0.0,
            'average_items_per_minute': 0.0,
            'jobs_by_source_type': {},
            'common_error_types': {}
        }
        
        # Validation rules
        self.validation_rules = {
            'video_metadata': {
                'required_fields': ['title', 'url', 'platform'],
                'field_types': {
                    'title': str,
                    'url': str,
                    'platform': str,
                    'duration_seconds': (int, float),
                    'view_count': int,
                    'upload_date': (str, datetime)
                },
                'url_patterns': [
                    r'https?://(?:www\.)?youtube\.com/watch\?v=[\w-]+',
                    r'https?://(?:www\.)?tiktok\.com/@[\w\.]+/video/\d+',
                    r'https?://(?:www\.)?instagram\.com/p/[\w-]+/'
                ]
            }
        }
        
        # Error handling configuration
        self.error_handling = {
            'max_retries': 3,
            'retry_delays': [1, 5, 15],  # seconds
            'skip_on_validation_error': True,
            'continue_on_item_failure': True,
            'create_error_log': True
        }
    
    async def create_import_job(self, source_type: ImportSourceType, 
                              source_path: str, target_dataset: str,
                              options: Optional[Dict] = None) -> str:
        """
        Create a new batch import job
        
        Args:
            source_type: Type of import source
            source_path: Path or URL to the data source
            target_dataset: Target dataset name
            options: Additional import options
            
        Returns:
            Job ID for the created import job
        """
        job_id = str(uuid.uuid4())
        
        import_job = ImportJob(
            job_id=job_id,
            source_type=source_type,
            source_path=source_path,
            target_dataset=target_dataset,
            created_at=datetime.now(),
            options=options or {}
        )
        
        self.active_jobs[job_id] = import_job
        self.processing_stats['total_jobs_created'] += 1
        
        # Update source type statistics
        source_type_key = source_type.value
        if source_type_key not in self.processing_stats['jobs_by_source_type']:
            self.processing_stats['jobs_by_source_type'][source_type_key] = 0
        self.processing_stats['jobs_by_source_type'][source_type_key] += 1
        
        self.logger.info(f"Created import job {job_id} for {source_type.value}: {source_path}")
        
        return job_id
    
    async def start_import_job(self, job_id: str) -> bool:
        """
        Start processing an import job
        
        Args:
            job_id: ID of the import job to start
            
        Returns:
            Success status
        """
        if job_id not in self.active_jobs:
            self.logger.error(f"Import job not found: {job_id}")
            return False
        
        job = self.active_jobs[job_id]
        
        if job.status != ImportStatus.PENDING:
            self.logger.error(f"Import job {job_id} is not in pending status: {job.status}")
            return False
        
        try:
            # Start the import process in background
            asyncio.create_task(self._process_import_job(job))
            
            self.logger.info(f"Started import job {job_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error starting import job {job_id}: {e}")
            job.status = ImportStatus.FAILED
            job.error_message = str(e)
            return False
    
    async def pause_import_job(self, job_id: str) -> bool:
        """Pause an active import job"""
        if job_id not in self.active_jobs:
            return False
        
        job = self.active_jobs[job_id]
        if job.status == ImportStatus.IN_PROGRESS:
            job.status = ImportStatus.PAUSED
            self.logger.info(f"Paused import job {job_id}")
            return True
        
        return False
    
    async def resume_import_job(self, job_id: str) -> bool:
        """Resume a paused import job"""
        if job_id not in self.active_jobs:
            return False
        
        job = self.active_jobs[job_id]
        if job.status == ImportStatus.PAUSED:
            job.status = ImportStatus.IN_PROGRESS
            # Resume processing
            asyncio.create_task(self._process_import_job(job))
            self.logger.info(f"Resumed import job {job_id}")
            return True
        
        return False
    
    async def cancel_import_job(self, job_id: str) -> bool:
        """Cancel an import job"""
        if job_id not in self.active_jobs:
            return False
        
        job = self.active_jobs[job_id]
        job.status = ImportStatus.CANCELLED
        self.logger.info(f"Cancelled import job {job_id}")
        return True
    
    async def get_import_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get the current status of an import job"""
        if job_id not in self.active_jobs:
            return None
        
        job = self.active_jobs[job_id]
        return {
            'job_id': job.job_id,
            'status': job.status.value,
            'progress_percentage': job.progress_percentage,
            'total_items': job.total_items,
            'processed_items': job.processed_items,
            'success_items': job.success_items,
            'failed_items': job.failed_items,
            'current_item': job.current_item,
            'processing_rate_per_minute': job.processing_rate_per_minute,
            'estimated_completion': job.estimated_completion.isoformat() if job.estimated_completion else None,
            'error_message': job.error_message,
            'started_at': job.started_at.isoformat() if job.started_at else None,
            'created_at': job.created_at.isoformat()
        }
    
    async def list_import_jobs(self) -> List[Dict[str, Any]]:
        """List all import jobs"""
        jobs = []
        for job in self.active_jobs.values():
            jobs.append(await self.get_import_job_status(job.job_id))
        
        return jobs
    
    async def _process_import_job(self, job: ImportJob) -> None:
        """
        Process an import job
        
        Args:
            job: Import job to process
        """
        job.status = ImportStatus.PREPARING
        job.started_at = datetime.now()
        
        try:
            # Prepare data source
            items = await self._prepare_data_source(job)
            job.total_items = len(items)
            
            if job.total_items == 0:
                job.status = ImportStatus.COMPLETED
                job.completed_at = datetime.now()
                self.logger.info(f"Import job {job.job_id} completed with no items to process")
                return
            
            job.status = ImportStatus.IN_PROGRESS
            
            # Process items in batches
            semaphore = asyncio.Semaphore(self.max_concurrent_items_per_job)
            
            async def process_item_with_semaphore(item: ImportItem):
                async with semaphore:
                    if job.status in [ImportStatus.CANCELLED, ImportStatus.PAUSED]:
                        return
                    
                    await self._process_import_item(job, item)
            
            # Create tasks for all items
            tasks = [process_item_with_semaphore(item) for item in items]
            
            # Process with progress tracking
            await self._process_with_progress_tracking(job, tasks)
            
            # Complete the job
            job.status = ImportStatus.COMPLETED
            job.completed_at = datetime.now()
            job.progress_percentage = 100.0
            
            # Update statistics
            self.processing_stats['total_jobs_completed'] += 1
            processing_time_hours = (job.completed_at - job.started_at).total_seconds() / 3600
            self.processing_stats['total_processing_time_hours'] += processing_time_hours
            
            self.logger.info(f"Import job {job.job_id} completed successfully")
            
        except Exception as e:
            job.status = ImportStatus.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now()
            self.processing_stats['total_jobs_failed'] += 1
            
            self.logger.error(f"Import job {job.job_id} failed: {e}")
    
    async def _prepare_data_source(self, job: ImportJob) -> List[ImportItem]:
        """
        Prepare data source and extract import items
        
        Args:
            job: Import job to prepare
            
        Returns:
            List of import items
        """
        items = []
        
        try:
            if job.source_type == ImportSourceType.CSV_FILE:
                items = await self._prepare_csv_source(job)
            elif job.source_type == ImportSourceType.JSON_FILE:
                items = await self._prepare_json_source(job)
            elif job.source_type == ImportSourceType.EXCEL_FILE:
                items = await self._prepare_excel_source(job)
            elif job.source_type == ImportSourceType.ZIP_ARCHIVE:
                items = await self._prepare_zip_source(job)
            elif job.source_type == ImportSourceType.DIRECTORY:
                items = await self._prepare_directory_source(job)
            elif job.source_type == ImportSourceType.URL_LIST:
                items = await self._prepare_url_list_source(job)
            else:
                raise ValueError(f"Unsupported source type: {job.source_type}")
            
            self.logger.info(f"Prepared {len(items)} items from {job.source_type.value}")
            return items
            
        except Exception as e:
            self.logger.error(f"Error preparing data source: {e}")
            raise
    
    async def _prepare_csv_source(self, job: ImportJob) -> List[ImportItem]:
        """Prepare CSV file source"""
        items = []
        
        if not PANDAS_AVAILABLE:
            raise ValueError("Pandas required for CSV import but not available")
        
        try:
            # Read CSV file
            df = pd.read_csv(job.source_path)
            
            for index, row in df.iterrows():
                item_data = row.to_dict()
                
                # Handle NaN values
                for key, value in item_data.items():
                    if pd.isna(value):
                        item_data[key] = None
                
                item = ImportItem(
                    item_id=str(uuid.uuid4()),
                    source_reference=f"row_{index}",
                    item_type="csv_row",
                    data=item_data,
                    metadata={'source_row': index}
                )
                
                items.append(item)
            
            return items
            
        except Exception as e:
            raise ValueError(f"Error reading CSV file: {e}")
    
    async def _prepare_json_source(self, job: ImportJob) -> List[ImportItem]:
        """Prepare JSON file source"""
        items = []
        
        try:
            if AIOFILES_AVAILABLE:
                async with aiofiles.open(job.source_path, 'r') as f:
                    content = await f.read()
            else:
                with open(job.source_path, 'r') as f:
                    content = f.read()
            
            data = json.loads(content)
            
            # Handle different JSON structures
            if isinstance(data, list):
                # Array of objects
                for index, item_data in enumerate(data):
                    item = ImportItem(
                        item_id=str(uuid.uuid4()),
                        source_reference=f"item_{index}",
                        item_type="json_object",
                        data=item_data,
                        metadata={'source_index': index}
                    )
                    items.append(item)
            
            elif isinstance(data, dict):
                # Single object or structured data
                if 'items' in data:
                    # Structured format with items array
                    for index, item_data in enumerate(data['items']):
                        item = ImportItem(
                            item_id=str(uuid.uuid4()),
                            source_reference=f"item_{index}",
                            item_type="json_object",
                            data=item_data,
                            metadata={'source_index': index, 'parent_data': data}
                        )
                        items.append(item)
                else:
                    # Single object
                    item = ImportItem(
                        item_id=str(uuid.uuid4()),
                        source_reference="single_object",
                        item_type="json_object",
                        data=data,
                        metadata={}
                    )
                    items.append(item)
            
            return items
            
        except Exception as e:
            raise ValueError(f"Error reading JSON file: {e}")
    
    async def _prepare_excel_source(self, job: ImportJob) -> List[ImportItem]:
        """Prepare Excel file source"""
        if not PANDAS_AVAILABLE:
            raise ValueError("Pandas required for Excel import but not available")
        
        items = []
        
        try:
            # Read Excel file
            sheet_name = job.options.get('sheet_name', 0)  # First sheet by default
            df = pd.read_excel(job.source_path, sheet_name=sheet_name)
            
            for index, row in df.iterrows():
                item_data = row.to_dict()
                
                # Handle NaN values
                for key, value in item_data.items():
                    if pd.isna(value):
                        item_data[key] = None
                
                item = ImportItem(
                    item_id=str(uuid.uuid4()),
                    source_reference=f"row_{index}",
                    item_type="excel_row",
                    data=item_data,
                    metadata={'source_row': index, 'sheet_name': sheet_name}
                )
                
                items.append(item)
            
            return items
            
        except Exception as e:
            raise ValueError(f"Error reading Excel file: {e}")
    
    async def _prepare_zip_source(self, job: ImportJob) -> List[ImportItem]:
        """Prepare ZIP archive source"""
        items = []
        
        try:
            # Extract ZIP to temporary directory
            with tempfile.TemporaryDirectory() as temp_dir:
                with zipfile.ZipFile(job.source_path, 'r') as zip_ref:
                    zip_ref.extractall(temp_dir)
                
                # Process extracted files
                temp_path = Path(temp_dir)
                for file_path in temp_path.rglob('*'):
                    if file_path.is_file():
                        # Determine file type and create import item
                        if file_path.suffix.lower() in ['.mp4', '.avi', '.mov', '.mkv']:
                            # Video file
                            item = ImportItem(
                                item_id=str(uuid.uuid4()),
                                source_reference=str(file_path.relative_to(temp_path)),
                                item_type="video_file",
                                data={'file_path': str(file_path), 'filename': file_path.name},
                                metadata={'extracted_from_zip': True}
                            )
                            items.append(item)
                        elif file_path.suffix.lower() in ['.json', '.csv']:
                            # Data file - recursively process
                            sub_job = ImportJob(
                                job_id=f"{job.job_id}_sub",
                                source_type=ImportSourceType.JSON_FILE if file_path.suffix.lower() == '.json' else ImportSourceType.CSV_FILE,
                                source_path=str(file_path),
                                target_dataset=job.target_dataset,
                                created_at=datetime.now()
                            )
                            
                            sub_items = await self._prepare_data_source(sub_job)
                            items.extend(sub_items)
            
            return items
            
        except Exception as e:
            raise ValueError(f"Error processing ZIP archive: {e}")
    
    async def _prepare_directory_source(self, job: ImportJob) -> List[ImportItem]:
        """Prepare directory source"""
        items = []
        
        try:
            source_path = Path(job.source_path)
            
            if not source_path.exists() or not source_path.is_dir():
                raise ValueError(f"Directory not found: {job.source_path}")
            
            # Get file patterns from options
            file_patterns = job.options.get('file_patterns', ['*'])
            recursive = job.options.get('recursive', True)
            
            for pattern in file_patterns:
                if recursive:
                    files = source_path.rglob(pattern)
                else:
                    files = source_path.glob(pattern)
                
                for file_path in files:
                    if file_path.is_file():
                        # Determine item type based on file extension
                        if file_path.suffix.lower() in ['.mp4', '.avi', '.mov', '.mkv', '.webm']:
                            item_type = "video_file"
                        elif file_path.suffix.lower() in ['.jpg', '.jpeg', '.png', '.gif']:
                            item_type = "image_file"
                        else:
                            item_type = "file"
                        
                        item = ImportItem(
                            item_id=str(uuid.uuid4()),
                            source_reference=str(file_path.relative_to(source_path)),
                            item_type=item_type,
                            data={'file_path': str(file_path), 'filename': file_path.name},
                            metadata={'file_size': file_path.stat().st_size}
                        )
                        
                        items.append(item)
            
            return items
            
        except Exception as e:
            raise ValueError(f"Error processing directory: {e}")
    
    async def _prepare_url_list_source(self, job: ImportJob) -> List[ImportItem]:
        """Prepare URL list source"""
        items = []
        
        try:
            # Read URL list from file
            if AIOFILES_AVAILABLE:
                async with aiofiles.open(job.source_path, 'r') as f:
                    lines = await f.readlines()
            else:
                with open(job.source_path, 'r') as f:
                    lines = f.readlines()
            
            for index, line in enumerate(lines):
                url = line.strip()
                if url and not url.startswith('#'):  # Skip empty lines and comments
                    # Determine platform from URL
                    platform = self._detect_platform_from_url(url)
                    
                    item = ImportItem(
                        item_id=str(uuid.uuid4()),
                        source_reference=f"url_{index}",
                        item_type="video_url",
                        data={'url': url, 'platform': platform},
                        metadata={'source_line': index}
                    )
                    
                    items.append(item)
            
            return items
            
        except Exception as e:
            raise ValueError(f"Error reading URL list: {e}")
    
    def _detect_platform_from_url(self, url: str) -> str:
        """Detect platform from video URL"""
        if 'youtube.com' in url or 'youtu.be' in url:
            return 'youtube'
        elif 'tiktok.com' in url:
            return 'tiktok'
        elif 'instagram.com' in url:
            return 'instagram'
        elif 'twitter.com' in url or 'x.com' in url:
            return 'twitter'
        else:
            return 'unknown'
    
    async def _process_with_progress_tracking(self, job: ImportJob, tasks: List) -> None:
        """Process tasks with progress tracking"""
        completed_tasks = 0
        
        # Process tasks in chunks to avoid overwhelming the system
        chunk_size = self.max_concurrent_items_per_job
        
        for i in range(0, len(tasks), chunk_size):
            chunk = tasks[i:i + chunk_size]
            
            # Wait for chunk to complete
            await asyncio.gather(*chunk, return_exceptions=True)
            
            completed_tasks += len(chunk)
            
            # Update progress
            job.progress_percentage = (completed_tasks / len(tasks)) * 100
            
            # Calculate processing rate
            if job.started_at:
                elapsed_minutes = (datetime.now() - job.started_at).total_seconds() / 60
                if elapsed_minutes > 0:
                    job.processing_rate_per_minute = completed_tasks / elapsed_minutes
                    
                    # Estimate completion time
                    remaining_items = len(tasks) - completed_tasks
                    if job.processing_rate_per_minute > 0:
                        remaining_minutes = remaining_items / job.processing_rate_per_minute
                        job.estimated_completion = datetime.now() + timedelta(minutes=remaining_minutes)
            
            # Check if job was paused or cancelled
            if job.status in [ImportStatus.PAUSED, ImportStatus.CANCELLED]:
                break
    
    async def _process_import_item(self, job: ImportJob, item: ImportItem) -> None:
        """
        Process a single import item
        
        Args:
            job: Parent import job
            item: Item to process
        """
        job.current_item = item.source_reference
        
        try:
            # Validate item data
            validation_errors = await self._validate_import_item(job, item)
            
            if validation_errors:
                item.validation_errors = validation_errors
                
                if self.error_handling['skip_on_validation_error']:
                    job.failed_items += 1
                    self.logger.warning(f"Skipping item {item.item_id} due to validation errors: {validation_errors}")
                    return
            
            # Process based on item type
            if item.item_type == "video_file":
                await self._process_video_file_item(job, item)
            elif item.item_type == "video_url":
                await self._process_video_url_item(job, item)
            elif item.item_type in ["csv_row", "json_object", "excel_row"]:
                await self._process_data_item(job, item)
            else:
                await self._process_generic_item(job, item)
            
            job.success_items += 1
            job.processed_items += 1
            self.processing_stats['total_items_processed'] += 1
            
        except Exception as e:
            job.failed_items += 1
            job.processed_items += 1
            
            error_type = type(e).__name__
            if error_type not in self.processing_stats['common_error_types']:
                self.processing_stats['common_error_types'][error_type] = 0
            self.processing_stats['common_error_types'][error_type] += 1
            
            item.processing_result = {
                'status': 'failed',
                'error': str(e),
                'error_type': error_type
            }
            
            self.logger.error(f"Error processing item {item.item_id}: {e}")
            
            if not self.error_handling['continue_on_item_failure']:
                raise
    
    async def _validate_import_item(self, job: ImportJob, item: ImportItem) -> List[str]:
        """Validate import item data"""
        errors = []
        
        # Get validation rules for target dataset
        if job.target_dataset in self.validation_rules:
            rules = self.validation_rules[job.target_dataset]
            
            # Check required fields
            for field in rules.get('required_fields', []):
                if field not in item.data or item.data[field] is None:
                    errors.append(f"Missing required field: {field}")
            
            # Check field types
            for field, expected_type in rules.get('field_types', {}).items():
                if field in item.data and item.data[field] is not None:
                    if not isinstance(item.data[field], expected_type):
                        errors.append(f"Invalid type for field {field}: expected {expected_type}, got {type(item.data[field])}")
            
            # Check URL patterns if applicable
            if 'url' in item.data and 'url_patterns' in rules:
                import re
                url = item.data['url']
                valid_url = any(re.match(pattern, url) for pattern in rules['url_patterns'])
                if not valid_url:
                    errors.append(f"URL does not match expected patterns: {url}")
        
        return errors
    
    async def _process_video_file_item(self, job: ImportJob, item: ImportItem) -> None:
        """Process video file item"""
        file_path = item.data['file_path']
        
        # Extract metadata using video metadata extractor
        if self.video_extractor:
            metadata = await self.video_extractor.extract_metadata(file_path)
            item.processing_result = {
                'status': 'success',
                'metadata_extracted': True,
                'metadata': metadata
            }
            
            # Store in database
            if self.db:
                await self.db.store_video_metadata(metadata)
        else:
            # Basic file processing without metadata extraction
            item.processing_result = {
                'status': 'success',
                'metadata_extracted': False,
                'file_processed': True
            }
    
    async def _process_video_url_item(self, job: ImportJob, item: ImportItem) -> None:
        """Process video URL item"""
        url = item.data['url']
        platform = item.data.get('platform', 'unknown')
        
        # Use platform API to fetch video data
        if self.platform_api and platform != 'unknown':
            try:
                from .platform_api_integrator import PlatformType
                platform_type = PlatformType(platform)
                
                # Extract video ID from URL (simplified)
                video_id = self._extract_video_id_from_url(url, platform)
                
                if video_id:
                    videos = await self.platform_api.fetch_videos_by_query(
                        platform_type, f"id:{video_id}", max_results=1
                    )
                    
                    if videos:
                        video_metadata = videos[0]
                        item.processing_result = {
                            'status': 'success',
                            'video_data_fetched': True,
                            'video_metadata': video_metadata.__dict__
                        }
                        
                        # Store in database
                        if self.db:
                            await self.db.store_video_metadata(video_metadata.__dict__)
                    else:
                        item.processing_result = {
                            'status': 'success',
                            'video_data_fetched': False,
                            'reason': 'Video not found'
                        }
                else:
                    item.processing_result = {
                        'status': 'failed',
                        'error': 'Could not extract video ID from URL'
                    }
            except Exception as e:
                raise ValueError(f"Error fetching video data: {e}")
        else:
            # Basic URL processing without API
            item.processing_result = {
                'status': 'success',
                'url_processed': True,
                'api_fetch_skipped': True
            }
    
    def _extract_video_id_from_url(self, url: str, platform: str) -> Optional[str]:
        """Extract video ID from platform URL"""
        import re
        
        if platform == 'youtube':
            # YouTube URL patterns
            patterns = [
                r'(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]+)',
                r'youtube\.com/embed/([a-zA-Z0-9_-]+)'
            ]
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)
        
        elif platform == 'tiktok':
            # TikTok URL pattern
            match = re.search(r'tiktok\.com/@[\w\.]+/video/(\d+)', url)
            if match:
                return match.group(1)
        
        elif platform == 'instagram':
            # Instagram URL pattern
            match = re.search(r'instagram\.com/p/([a-zA-Z0-9_-]+)', url)
            if match:
                return match.group(1)
        
        return None
    
    async def _process_data_item(self, job: ImportJob, item: ImportItem) -> None:
        """Process structured data item"""
        # Store data item in database
        if self.db:
            await self.db.store_import_data(job.target_dataset, item.data)
        
        item.processing_result = {
            'status': 'success',
            'data_stored': True
        }
    
    async def _process_generic_item(self, job: ImportJob, item: ImportItem) -> None:
        """Process generic item"""
        # Basic generic processing
        item.processing_result = {
            'status': 'success',
            'processed_generically': True
        }
    
    def get_processing_stats(self) -> Dict[str, Any]:
        """Get current processing statistics"""
        # Calculate average items per minute
        if self.processing_stats['total_processing_time_hours'] > 0:
            self.processing_stats['average_items_per_minute'] = (
                self.processing_stats['total_items_processed'] / 
                (self.processing_stats['total_processing_time_hours'] * 60)
            )
        
        return {
            **self.processing_stats,
            'active_jobs': len([job for job in self.active_jobs.values() 
                              if job.status == ImportStatus.IN_PROGRESS]),
            'pending_jobs': len([job for job in self.active_jobs.values() 
                               if job.status == ImportStatus.PENDING]),
            'total_active_jobs': len(self.active_jobs)
        }
    
    async def cleanup_completed_jobs(self, older_than_hours: int = 24) -> int:
        """Clean up completed jobs older than specified hours"""
        cutoff_time = datetime.now() - timedelta(hours=older_than_hours)
        
        jobs_to_remove = []
        for job_id, job in self.active_jobs.items():
            if (job.status in [ImportStatus.COMPLETED, ImportStatus.FAILED, ImportStatus.CANCELLED] and
                job.completed_at and job.completed_at < cutoff_time):
                jobs_to_remove.append(job_id)
        
        for job_id in jobs_to_remove:
            del self.active_jobs[job_id]
        
        self.logger.info(f"Cleaned up {len(jobs_to_remove)} old import jobs")
        return len(jobs_to_remove)