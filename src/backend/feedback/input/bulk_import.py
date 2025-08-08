"""
Bulk performance data import functionality.
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
from uuid import uuid4
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..storage.database import get_session
from ..storage.schema import PerformanceMetric, VideoClip, ImportJob
from ..core.validation import (
    validate_video_clip_id, validate_platform, validate_metric_type,
    validate_metrics_dict
)

logger = logging.getLogger(__name__)


class BulkPerformanceImporter:
    """Handles bulk import of performance metrics."""
    
    def __init__(self, batch_size: int = 100, max_workers: int = 4):
        """Initialize bulk importer.
        
        Args:
            batch_size: Number of records to process per batch
            max_workers: Maximum number of worker threads
        """
        self.batch_size = batch_size
        self.max_workers = max_workers
        self.logger = logging.getLogger(self.__class__.__name__)
    
    def import_performance_data(
        self,
        data: List[Dict[str, Any]],
        job_type: str = 'bulk_import',
        validate_clips: bool = True
    ) -> Dict[str, Any]:
        """Import bulk performance data.
        
        Args:
            data: List of performance records with:
                - video_clip_id: str
                - platform: str
                - metrics: Dict[str, float] (metric_type -> value)
                - recorded_at: Optional[datetime]
            job_type: Type of import job
            validate_clips: Whether to validate video clips exist
            
        Returns:
            Import job results
        """
        # Create import job
        job_id = str(uuid4())
        import_job = self._create_import_job(job_id, job_type, len(data))
        
        try:
            # Process data in batches
            results = {
                'job_id': job_id,
                'total': len(data),
                'successful': 0,
                'failed': 0,
                'errors': []
            }
            
            # Split data into batches
            batches = [data[i:i + self.batch_size] for i in range(0, len(data), self.batch_size)]
            
            # Process batches in parallel
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                future_to_batch = {
                    executor.submit(
                        self._process_batch,
                        batch,
                        validate_clips
                    ): i for i, batch in enumerate(batches)
                }
                
                for future in as_completed(future_to_batch):
                    batch_idx = future_to_batch[future]
                    try:
                        batch_results = future.result()
                        results['successful'] += batch_results['successful']
                        results['failed'] += batch_results['failed']
                        results['errors'].extend(batch_results['errors'])
                        
                        # Update job progress
                        self._update_job_progress(
                            job_id,
                            results['successful'] + results['failed']
                        )
                        
                    except Exception as e:
                        self.logger.error(f"Error processing batch {batch_idx}: {e}")
                        results['failed'] += len(batches[batch_idx])
            
            # Complete job
            self._complete_import_job(
                job_id,
                results['successful'],
                results['failed'],
                results['errors']
            )
            
            self.logger.info(
                f"Bulk import completed: {results['successful']}/{results['total']} successful"
            )
            
            return results
            
        except Exception as e:
            self.logger.error(f"Bulk import failed: {e}")
            self._fail_import_job(job_id, str(e))
            raise
    
    def _process_batch(
        self,
        batch: List[Dict[str, Any]],
        validate_clips: bool
    ) -> Dict[str, Any]:
        """Process a batch of performance records."""
        results = {
            'successful': 0,
            'failed': 0,
            'errors': []
        }
        
        with get_session() as session:
            # Cache video clip validations
            valid_clips = set()
            if validate_clips:
                clip_ids = {record['video_clip_id'] for record in batch}
                existing_clips = session.query(VideoClip.id).filter(
                    VideoClip.id.in_(clip_ids)
                ).all()
                valid_clips = {clip[0] for clip in existing_clips}
            
            for record in batch:
                try:
                    # Validate record
                    self._validate_performance_record(record)
                    
                    # Check if clip exists
                    if validate_clips and record['video_clip_id'] not in valid_clips:
                        raise ValueError(f"Video clip {record['video_clip_id']} not found")
                    
                    # Process metrics
                    platform = record['platform'].lower()
                    recorded_at = record.get('recorded_at', datetime.utcnow())
                    
                    for metric_type, value in record['metrics'].items():
                        metric = PerformanceMetric(
                            video_clip_id=record['video_clip_id'],
                            platform=platform,
                            metric_type=metric_type.lower(),
                            value=float(value),
                            recorded_at=recorded_at
                        )
                        session.add(metric)
                    
                    results['successful'] += 1
                    
                except Exception as e:
                    results['failed'] += 1
                    results['errors'].append({
                        'record': record,
                        'error': str(e)
                    })
            
            session.commit()
        
        return results
    
    def _validate_performance_record(self, record: Dict[str, Any]) -> None:
        """Validate a performance record."""
        required_fields = ['video_clip_id', 'platform', 'metrics']
        
        for field in required_fields:
            if field not in record:
                raise ValueError(f"Missing required field: {field}")
        
        validate_video_clip_id(record['video_clip_id'])
        validate_platform(record['platform'])
        validate_metrics_dict(record['metrics'])
        
        # Validate metric types
        for metric_type in record['metrics'].keys():
            try:
                validate_metric_type(metric_type)
            except ValueError:
                # Allow custom metrics but log warning
                self.logger.warning(f"Using custom metric type: {metric_type}")
    
    def _create_import_job(self, job_id: str, job_type: str, total_records: int) -> ImportJob:
        """Create import job record."""
        with get_session() as session:
            job = ImportJob(
                id=job_id,
                job_type=job_type,
                status='processing',
                total_records=total_records,
                processed_records=0,
                failed_records=0
            )
            session.add(job)
            session.commit()
            return job
    
    def _update_job_progress(self, job_id: str, processed: int) -> None:
        """Update import job progress."""
        with get_session() as session:
            job = session.query(ImportJob).filter_by(id=job_id).first()
            if job:
                job.processed_records = processed
                session.commit()
    
    def _complete_import_job(
        self,
        job_id: str,
        successful: int,
        failed: int,
        errors: List[Dict[str, Any]]
    ) -> None:
        """Complete import job."""
        with get_session() as session:
            job = session.query(ImportJob).filter_by(id=job_id).first()
            if job:
                job.status = 'completed'
                job.processed_records = successful + failed
                job.failed_records = failed
                job.completed_at = datetime.utcnow()
                if errors:
                    job.error_log = {'errors': errors[:100]}  # Limit error log size
                session.commit()
    
    def _fail_import_job(self, job_id: str, error: str) -> None:
        """Mark import job as failed."""
        with get_session() as session:
            job = session.query(ImportJob).filter_by(id=job_id).first()
            if job:
                job.status = 'failed'
                job.completed_at = datetime.utcnow()
                job.error_log = {'error': error}
                session.commit()
    
    def get_import_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get status of an import job.
        
        Args:
            job_id: Import job ID
            
        Returns:
            Job status dictionary or None if not found
        """
        with get_session() as session:
            job = session.query(ImportJob).filter_by(id=job_id).first()
            if not job:
                return None
            
            return {
                'job_id': job.id,
                'status': job.status,
                'total_records': job.total_records,
                'processed_records': job.processed_records,
                'failed_records': job.failed_records,
                'created_at': job.created_at,
                'completed_at': job.completed_at,
                'error_log': job.error_log
            }