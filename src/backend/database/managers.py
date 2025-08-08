"""
Database Managers Module
========================

Provides database managers for AI systems integration
"""

import logging
import asyncio
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass
from .connection import get_db_connection, execute_query, execute_one, execute_scalar

logger = logging.getLogger(__name__)


@dataclass
class VideoProcessingJob:
    """Video processing job data structure"""
    job_id: str
    video_id: str
    user_id: str
    filename: str
    status: str
    progress: float = 0.0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    results: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None


class VideoProcessingManager:
    """Manager for video processing jobs and AI analysis results"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    async def create_job(self, video_id: str, user_id: str, filename: str) -> str:
        """Create a new video processing job"""
        job_id = f"job_{video_id}_{int(datetime.now().timestamp())}"
        
        try:
            # For now, store in memory. In production, this would go to database
            job = VideoProcessingJob(
                job_id=job_id,
                video_id=video_id,
                user_id=user_id,
                filename=filename,
                status="created",
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            # Store job (in memory for simplicity)
            if not hasattr(self, '_jobs'):
                self._jobs = {}
            self._jobs[job_id] = job
            
            self.logger.info(f"Created processing job {job_id} for video {video_id}")
            return job_id
            
        except Exception as e:
            self.logger.error(f"Failed to create processing job: {e}")
            raise
    
    async def update_job_status(self, job_id: str, status: str, progress: float = None, results: Dict = None, error: str = None):
        """Update job status and progress"""
        try:
            if not hasattr(self, '_jobs') or job_id not in self._jobs:
                raise ValueError(f"Job {job_id} not found")
            
            job = self._jobs[job_id]
            job.status = status
            job.updated_at = datetime.now()
            
            if progress is not None:
                job.progress = progress
            if results is not None:
                job.results = results
            if error is not None:
                job.error_message = error
            
            self.logger.info(f"Updated job {job_id}: status={status}, progress={progress}")
            
        except Exception as e:
            self.logger.error(f"Failed to update job status: {e}")
            raise
    
    async def get_job(self, job_id: str) -> Optional[VideoProcessingJob]:
        """Get job by ID"""
        if not hasattr(self, '_jobs'):
            return None
        return self._jobs.get(job_id)
    
    async def get_user_jobs(self, user_id: str) -> List[VideoProcessingJob]:
        """Get all jobs for a user"""
        if not hasattr(self, '_jobs'):
            return []
        return [job for job in self._jobs.values() if job.user_id == user_id]


class AISystemManager:
    """Manager for AI system status and health monitoring"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._system_status = {}
        self._performance_metrics = {}
    
    async def register_system(self, system_name: str, system_type: str, config: Dict = None):
        """Register an AI system"""
        try:
            self._system_status[system_name] = {
                'name': system_name,
                'type': system_type,
                'status': 'initializing',
                'last_health_check': datetime.now(),
                'config': config or {},
                'available': False
            }
            
            self.logger.info(f"Registered AI system: {system_name} ({system_type})")
            
        except Exception as e:
            self.logger.error(f"Failed to register system {system_name}: {e}")
            raise
    
    async def update_system_status(self, system_name: str, status: str, available: bool = None):
        """Update system status"""
        try:
            if system_name not in self._system_status:
                await self.register_system(system_name, "unknown")
            
            self._system_status[system_name]['status'] = status
            self._system_status[system_name]['last_health_check'] = datetime.now()
            
            if available is not None:
                self._system_status[system_name]['available'] = available
            
            self.logger.debug(f"Updated system {system_name}: status={status}, available={available}")
            
        except Exception as e:
            self.logger.error(f"Failed to update system status: {e}")
            raise
    
    async def get_system_status(self) -> Dict[str, Any]:
        """Get status of all systems"""
        return dict(self._system_status)
    
    async def get_available_systems(self) -> List[str]:
        """Get list of available systems"""
        return [name for name, status in self._system_status.items() if status.get('available', False)]
    
    async def health_check_all(self) -> Dict[str, Any]:
        """Perform health check on all systems"""
        try:
            healthy_systems = 0
            total_systems = len(self._system_status)
            system_health = {}
            
            for system_name, status in self._system_status.items():
                is_healthy = status.get('available', False) and status.get('status') != 'error'
                system_health[system_name] = {
                    'healthy': is_healthy,
                    'status': status.get('status', 'unknown'),
                    'last_check': status.get('last_health_check'),
                    'available': status.get('available', False)
                }
                
                if is_healthy:
                    healthy_systems += 1
            
            return {
                'total_systems': total_systems,
                'healthy_systems': healthy_systems,
                'health_score': (healthy_systems / total_systems * 100) if total_systems > 0 else 0,
                'systems': system_health,
                'summary': {
                    'healthy_systems': healthy_systems,
                    'total_systems': total_systems,
                    'unhealthy_systems': total_systems - healthy_systems
                }
            }
            
        except Exception as e:
            self.logger.error(f"Health check failed: {e}")
            return {
                'error': str(e),
                'total_systems': 0,
                'healthy_systems': 0
            }


class PatternManager:
    """Manager for pattern recognition and learning data"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self._patterns = {}
        self._pattern_stats = {}
    
    async def store_pattern(self, pattern_id: str, pattern_data: Dict, pattern_type: str = "general"):
        """Store a recognized pattern"""
        try:
            self._patterns[pattern_id] = {
                'id': pattern_id,
                'data': pattern_data,
                'type': pattern_type,
                'created_at': datetime.now(),
                'usage_count': 0
            }
            
            self.logger.debug(f"Stored pattern {pattern_id} of type {pattern_type}")
            
        except Exception as e:
            self.logger.error(f"Failed to store pattern: {e}")
            raise
    
    async def get_pattern(self, pattern_id: str) -> Optional[Dict]:
        """Retrieve a pattern by ID"""
        pattern = self._patterns.get(pattern_id)
        if pattern:
            pattern['usage_count'] += 1
        return pattern
    
    async def get_patterns_by_type(self, pattern_type: str) -> List[Dict]:
        """Get all patterns of a specific type"""
        return [p for p in self._patterns.values() if p['type'] == pattern_type]
    
    async def update_pattern_stats(self, pattern_id: str, stats: Dict):
        """Update pattern statistics"""
        if pattern_id in self._patterns:
            self._pattern_stats[pattern_id] = {
                **self._pattern_stats.get(pattern_id, {}),
                **stats,
                'updated_at': datetime.now()
            }


# Global manager instances
video_processing_manager = VideoProcessingManager()
ai_system_manager = AISystemManager()
pattern_manager = PatternManager()


# Backwards compatibility exports
VideoManager = VideoProcessingManager
SystemManager = AISystemManager