"""
Database Operations
===================

Database operations for the Auriel AI system.
"""

import json
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from .connection import get_database
from .models import JobModel, ResultModel, SystemMetric, JobStatus, Priority

logger = logging.getLogger(__name__)


class DatabaseOperations:
    """Database operations for jobs and results."""
    
    def __init__(self):
        self.db = get_database()
    
    # Job operations
    def create_job(self, job: JobModel) -> bool:
        """Create a new job."""
        try:
            with self.db.transaction() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO jobs (
                        id, status, priority, platform_target, ai_systems,
                        progress, current_stage, video_path, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    job.id,
                    job.status.value,
                    job.priority.value,
                    job.platform_target,
                    json.dumps(job.ai_systems),
                    job.progress,
                    job.current_stage,
                    job.video_path,
                    json.dumps(job.metadata)
                ))
                return True
        except Exception as e:
            logger.error(f"Error creating job: {e}")
            return False
    
    def get_job(self, job_id: str) -> Optional[JobModel]:
        """Get a job by ID."""
        try:
            row = self.db.fetch_one("SELECT * FROM jobs WHERE id = ?", (job_id,))
            if row:
                return JobModel(
                    id=row['id'],
                    status=JobStatus(row['status']),
                    priority=Priority(row['priority']),
                    platform_target=row['platform_target'],
                    ai_systems=json.loads(row['ai_systems']) if row['ai_systems'] else [],
                    progress=row['progress'],
                    current_stage=row['current_stage'],
                    video_path=row['video_path'],
                    metadata=json.loads(row['metadata']) if row['metadata'] else {},
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                )
            return None
        except Exception as e:
            logger.error(f"Error getting job: {e}")
            return None
    
    def update_job(self, job: JobModel) -> bool:
        """Update a job."""
        try:
            with self.db.transaction() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    UPDATE jobs SET
                        status = ?, priority = ?, platform_target = ?, ai_systems = ?,
                        progress = ?, current_stage = ?, video_path = ?, metadata = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (
                    job.status.value,
                    job.priority.value,
                    job.platform_target,
                    json.dumps(job.ai_systems),
                    job.progress,
                    job.current_stage,
                    job.video_path,
                    json.dumps(job.metadata),
                    job.id
                ))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error updating job: {e}")
            return False
    
    def delete_job(self, job_id: str) -> bool:
        """Delete a job."""
        try:
            with self.db.transaction() as conn:
                cursor = conn.cursor()
                # Delete associated results first
                cursor.execute("DELETE FROM results WHERE job_id = ?", (job_id,))
                # Delete job
                cursor.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Error deleting job: {e}")
            return False
    
    def get_jobs_by_status(self, status: JobStatus) -> List[JobModel]:
        """Get jobs by status."""
        try:
            rows = self.db.fetch_all("SELECT * FROM jobs WHERE status = ?", (status.value,))
            jobs = []
            for row in rows:
                jobs.append(JobModel(
                    id=row['id'],
                    status=JobStatus(row['status']),
                    priority=Priority(row['priority']),
                    platform_target=row['platform_target'],
                    ai_systems=json.loads(row['ai_systems']) if row['ai_systems'] else [],
                    progress=row['progress'],
                    current_stage=row['current_stage'],
                    video_path=row['video_path'],
                    metadata=json.loads(row['metadata']) if row['metadata'] else {},
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                ))
            return jobs
        except Exception as e:
            logger.error(f"Error getting jobs by status: {e}")
            return []
    
    def get_recent_jobs(self, limit: int = 100) -> List[JobModel]:
        """Get recent jobs."""
        try:
            rows = self.db.fetch_all(
                "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?",
                (limit,)
            )
            jobs = []
            for row in rows:
                jobs.append(JobModel(
                    id=row['id'],
                    status=JobStatus(row['status']),
                    priority=Priority(row['priority']),
                    platform_target=row['platform_target'],
                    ai_systems=json.loads(row['ai_systems']) if row['ai_systems'] else [],
                    progress=row['progress'],
                    current_stage=row['current_stage'],
                    video_path=row['video_path'],
                    metadata=json.loads(row['metadata']) if row['metadata'] else {},
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                ))
            return jobs
        except Exception as e:
            logger.error(f"Error getting recent jobs: {e}")
            return []
    
    # Result operations
    def create_result(self, result: ResultModel) -> bool:
        """Create a new result."""
        try:
            with self.db.transaction() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO results (
                        id, job_id, system_type, result_data, confidence, processing_time
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    result.id,
                    result.job_id,
                    result.system_type,
                    json.dumps(result.result_data),
                    result.confidence,
                    result.processing_time
                ))
                return True
        except Exception as e:
            logger.error(f"Error creating result: {e}")
            return False
    
    def get_results_for_job(self, job_id: str) -> List[ResultModel]:
        """Get all results for a job."""
        try:
            rows = self.db.fetch_all("SELECT * FROM results WHERE job_id = ?", (job_id,))
            results = []
            for row in rows:
                results.append(ResultModel(
                    id=row['id'],
                    job_id=row['job_id'],
                    system_type=row['system_type'],
                    result_data=json.loads(row['result_data']) if row['result_data'] else {},
                    confidence=row['confidence'],
                    processing_time=row['processing_time'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                ))
            return results
        except Exception as e:
            logger.error(f"Error getting results for job: {e}")
            return []
    
    def get_results_by_system(self, system_type: str) -> List[ResultModel]:
        """Get results by system type."""
        try:
            rows = self.db.fetch_all(
                "SELECT * FROM results WHERE system_type = ? ORDER BY created_at DESC",
                (system_type,)
            )
            results = []
            for row in rows:
                results.append(ResultModel(
                    id=row['id'],
                    job_id=row['job_id'],
                    system_type=row['system_type'],
                    result_data=json.loads(row['result_data']) if row['result_data'] else {},
                    confidence=row['confidence'],
                    processing_time=row['processing_time'],
                    created_at=datetime.fromisoformat(row['created_at']),
                    updated_at=datetime.fromisoformat(row['updated_at'])
                ))
            return results
        except Exception as e:
            logger.error(f"Error getting results by system: {e}")
            return []
    
    # Metrics operations
    def record_metric(self, metric: SystemMetric) -> bool:
        """Record a system metric."""
        try:
            with self.db.transaction() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    INSERT INTO system_metrics (
                        system_type, metric_name, metric_value, timestamp
                    ) VALUES (?, ?, ?, ?)
                """, (
                    metric.system_type,
                    metric.metric_name,
                    metric.metric_value,
                    metric.timestamp.isoformat()
                ))
                return True
        except Exception as e:
            logger.error(f"Error recording metric: {e}")
            return False
    
    def get_metrics(
        self,
        system_type: Optional[str] = None,
        metric_name: Optional[str] = None,
        hours: int = 24
    ) -> List[SystemMetric]:
        """Get system metrics."""
        try:
            since = datetime.now() - timedelta(hours=hours)
            
            query = "SELECT * FROM system_metrics WHERE timestamp >= ?"
            params = [since.isoformat()]
            
            if system_type:
                query += " AND system_type = ?"
                params.append(system_type)
            
            if metric_name:
                query += " AND metric_name = ?"
                params.append(metric_name)
            
            query += " ORDER BY timestamp DESC"
            
            rows = self.db.fetch_all(query, tuple(params))
            metrics = []
            for row in rows:
                metrics.append(SystemMetric(
                    system_type=row['system_type'],
                    metric_name=row['metric_name'],
                    metric_value=row['metric_value'],
                    timestamp=datetime.fromisoformat(row['timestamp'])
                ))
            return metrics
        except Exception as e:
            logger.error(f"Error getting metrics: {e}")
            return []
    
    def get_system_statistics(self) -> Dict[str, Any]:
        """Get system statistics."""
        try:
            stats = {}
            
            # Job statistics
            job_stats = self.db.fetch_one("""
                SELECT 
                    COUNT(*) as total_jobs,
                    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_jobs,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed_jobs,
                    SUM(CASE WHEN status = 'processing' THEN 1 ELSE 0 END) as processing_jobs
                FROM jobs
            """)
            
            if job_stats:
                stats['jobs'] = dict(job_stats)
            
            # Result statistics
            result_stats = self.db.fetch_all("""
                SELECT 
                    system_type,
                    COUNT(*) as result_count,
                    AVG(confidence) as avg_confidence,
                    AVG(processing_time) as avg_processing_time
                FROM results
                GROUP BY system_type
            """)
            
            stats['results'] = {}
            for row in result_stats:
                stats['results'][row['system_type']] = {
                    'count': row['result_count'],
                    'avg_confidence': row['avg_confidence'],
                    'avg_processing_time': row['avg_processing_time']
                }
            
            return stats
        except Exception as e:
            logger.error(f"Error getting system statistics: {e}")
            return {}
    
    def cleanup_old_data(self, days: int = 30) -> int:
        """Clean up old data."""
        try:
            cutoff = datetime.now() - timedelta(days=days)
            
            with self.db.transaction() as conn:
                cursor = conn.cursor()
                
                # Delete old completed jobs and their results
                cursor.execute("""
                    DELETE FROM results WHERE job_id IN (
                        SELECT id FROM jobs WHERE created_at < ? AND status = 'completed'
                    )
                """, (cutoff.isoformat(),))
                
                cursor.execute("""
                    DELETE FROM jobs WHERE created_at < ? AND status = 'completed'
                """, (cutoff.isoformat(),))
                
                # Delete old metrics
                cursor.execute("""
                    DELETE FROM system_metrics WHERE timestamp < ?
                """, (cutoff.isoformat(),))
                
                return cursor.rowcount
        except Exception as e:
            logger.error(f"Error cleaning up old data: {e}")
            return 0


# Global operations instance
_operations_instance = None


def get_database_operations() -> DatabaseOperations:
    """Get the global database operations instance."""
    global _operations_instance
    
    if _operations_instance is None:
        _operations_instance = DatabaseOperations()
    
    return _operations_instance