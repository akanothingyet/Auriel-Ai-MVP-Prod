"""
Redis Persistence Manager for Auriel AI Production Cluster
Manages RDB snapshots, AOF persistence, and backup strategies
for the 3-tier Redis architecture with production data safety.
"""

import os
import time
import shutil
import gzip
import logging
import threading
import json
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import redis
from pathlib import Path

from ..cache.redis_connection_pool import CacheTier, get_video_cache_connection, get_ai_cache_connection, get_session_cache_connection

logger = logging.getLogger(__name__)


class BackupType(Enum):
    """Types of Redis backups"""
    RDB_SNAPSHOT = "rdb"
    AOF_REWRITE = "aof"
    FULL_BACKUP = "full"
    INCREMENTAL = "incremental"


class BackupStatus(Enum):
    """Backup operation status"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class BackupJob:
    """Redis backup job configuration"""
    job_id: str
    tier: CacheTier
    backup_type: BackupType
    scheduled_time: datetime
    started_time: Optional[datetime] = None
    completed_time: Optional[datetime] = None
    status: BackupStatus = BackupStatus.PENDING
    file_path: Optional[str] = None
    file_size: int = 0
    compression: bool = True
    retention_days: int = 7
    error_message: Optional[str] = None


@dataclass
class PersistenceConfig:
    """Persistence configuration for each tier"""
    tier: CacheTier
    
    # RDB Configuration
    rdb_enabled: bool = True
    rdb_save_points: List[Tuple[int, int]] = None  # (seconds, changes)
    rdb_compression: bool = True
    rdb_checksum: bool = True
    
    # AOF Configuration
    aof_enabled: bool = True
    aof_fsync: str = "everysec"  # everysec, always, no
    aof_rewrite_percentage: int = 100
    aof_rewrite_min_size: str = "64mb"
    
    # Backup Configuration
    backup_enabled: bool = True
    backup_schedule: Dict[str, str] = None  # cron-like schedule
    backup_retention_days: int = 7
    backup_compression: bool = True
    backup_location: str = "/data/backups"
    
    # Replication Configuration
    replica_priority: int = 100
    replica_read_only: bool = True
    repl_diskless_sync: bool = True


class RedisPersistenceManager:
    """
    Production Redis persistence management system
    """
    
    # Default persistence configurations for each tier
    TIER_CONFIGS = {
        CacheTier.VIDEO: PersistenceConfig(
            tier=CacheTier.VIDEO,
            rdb_save_points=[(3600, 1), (1800, 10), (300, 10000)],  # Conservative for large video data
            aof_rewrite_min_size="256mb",  # Larger for video data
            backup_schedule={
                "rdb_snapshot": "0 2 * * *",      # Daily at 2 AM
                "aof_rewrite": "0 6,18 * * *",    # Twice daily
                "full_backup": "0 3 * * 0"        # Weekly on Sunday
            },
            backup_retention_days=14,  # Longer retention for video data
            backup_location="/data/backups/video"
        ),
        
        CacheTier.AI: PersistenceConfig(
            tier=CacheTier.AI,
            rdb_save_points=[(1800, 1), (600, 100), (120, 10000)],  # Balanced for AI data
            aof_rewrite_min_size="128mb",
            backup_schedule={
                "rdb_snapshot": "0 1,13 * * *",    # Twice daily
                "aof_rewrite": "0 */6 * * *",      # Every 6 hours
                "full_backup": "0 4 * * 0"         # Weekly on Sunday
            },
            backup_retention_days=10,
            backup_location="/data/backups/ai"
        ),
        
        CacheTier.SESSION: PersistenceConfig(
            tier=CacheTier.SESSION,
            rdb_save_points=[(600, 1), (300, 10), (60, 1000)],  # Frequent for session safety
            aof_rewrite_min_size="32mb",  # Smaller for session data
            backup_schedule={
                "rdb_snapshot": "0 */4 * * *",     # Every 4 hours
                "aof_rewrite": "0 */2 * * *",      # Every 2 hours
                "full_backup": "0 5 * * 0"         # Weekly on Sunday
            },
            backup_retention_days=5,  # Shorter retention for sessions
            backup_location="/data/backups/session"
        )
    }
    
    def __init__(self, base_backup_path: str = "/data/backups"):
        """Initialize Redis persistence manager"""
        
        self.base_backup_path = Path(base_backup_path)
        self.base_backup_path.mkdir(parents=True, exist_ok=True)
        
        # Job tracking
        self.active_jobs: Dict[str, BackupJob] = {}
        self.job_history: List[BackupJob] = []
        self.max_history_length = 1000
        
        # Scheduler
        self.scheduler_running = False
        self.scheduler_thread = None
        
        # Statistics
        self.stats = {
            "total_backups": 0,
            "successful_backups": 0,
            "failed_backups": 0,
            "total_backup_size": 0,
            "last_backup_time": None
        }
        
        # Initialize backup directories
        self._initialize_backup_directories()
    
    def _initialize_backup_directories(self):
        """Create backup directories for each tier"""
        
        for tier, config in self.TIER_CONFIGS.items():
            backup_dir = Path(config.backup_location)
            backup_dir.mkdir(parents=True, exist_ok=True)
            
            # Create subdirectories for different backup types
            (backup_dir / "rdb").mkdir(exist_ok=True)
            (backup_dir / "aof").mkdir(exist_ok=True)
            (backup_dir / "full").mkdir(exist_ok=True)
            
            logger.info(f"Initialized backup directory for {tier.value}: {backup_dir}")
    
    def start_scheduler(self):
        """Start backup scheduler"""
        
        if self.scheduler_running:
            logger.warning("Backup scheduler already running")
            return
        
        self.scheduler_running = True
        self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.scheduler_thread.start()
        
        logger.info("Started Redis backup scheduler")
    
    def stop_scheduler(self):
        """Stop backup scheduler"""
        
        self.scheduler_running = False
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=10)
        
        logger.info("Stopped Redis backup scheduler")
    
    def _scheduler_loop(self):
        """Main scheduler loop"""
        
        while self.scheduler_running:
            try:
                current_time = datetime.now()
                
                # Check each tier for scheduled backups
                for tier, config in self.TIER_CONFIGS.items():
                    if config.backup_enabled:
                        self._check_scheduled_backups(tier, config, current_time)
                
                # Clean up old backup jobs
                self._cleanup_job_history()
                
                # Clean up old backup files
                self._cleanup_old_backups()
                
                # Sleep for 1 minute
                time.sleep(60)
                
            except Exception as e:
                logger.error(f"Error in backup scheduler: {e}")
                time.sleep(300)  # 5 minute delay on error
    
    def _check_scheduled_backups(self, tier: CacheTier, config: PersistenceConfig, 
                                current_time: datetime):
        """Check if any backups are scheduled for this tier"""
        
        for backup_type_str, cron_schedule in config.backup_schedule.items():
            # Simple cron parsing (for demonstration - use croniter in production)
            if self._should_run_backup(cron_schedule, current_time):
                backup_type = BackupType(backup_type_str.split('_')[0])
                self.schedule_backup(tier, backup_type)
    
    def _should_run_backup(self, cron_schedule: str, current_time: datetime) -> bool:
        """Simple cron schedule checker (implement proper cron parsing in production)"""
        
        # For demonstration, implement basic schedule checking
        # In production, use croniter library for proper cron parsing
        
        parts = cron_schedule.split()
        if len(parts) != 5:
            return False
        
        minute, hour, day, month, weekday = parts
        
        # Check hour match (simplified)
        if hour != "*" and str(current_time.hour) != hour:
            return False
        
        # Check if we haven't run this backup in the last hour
        last_backup_key = f"{cron_schedule}_{current_time.strftime('%Y-%m-%d-%H')}"
        # This would need persistent storage in production
        
        return True  # Simplified for demonstration
    
    def schedule_backup(self, tier: CacheTier, backup_type: BackupType, 
                       priority: bool = False) -> str:
        """Schedule a backup job"""
        
        job_id = f"{tier.value}_{backup_type.value}_{int(time.time())}"
        
        config = self.TIER_CONFIGS[tier]
        
        backup_job = BackupJob(
            job_id=job_id,
            tier=tier,
            backup_type=backup_type,
            scheduled_time=datetime.now(),
            compression=config.backup_compression,
            retention_days=config.backup_retention_days
        )
        
        self.active_jobs[job_id] = backup_job
        
        # Start backup in background thread
        backup_thread = threading.Thread(
            target=self._execute_backup,
            args=(backup_job,),
            daemon=True
        )
        backup_thread.start()
        
        logger.info(f"Scheduled {backup_type.value} backup for {tier.value}: {job_id}")
        return job_id
    
    def _execute_backup(self, backup_job: BackupJob):
        """Execute a backup job"""
        
        backup_job.status = BackupStatus.IN_PROGRESS
        backup_job.started_time = datetime.now()
        
        try:
            if backup_job.backup_type == BackupType.RDB_SNAPSHOT:
                file_path = self._create_rdb_backup(backup_job)
            elif backup_job.backup_type == BackupType.AOF_REWRITE:
                file_path = self._create_aof_backup(backup_job)
            elif backup_job.backup_type == BackupType.FULL_BACKUP:
                file_path = self._create_full_backup(backup_job)
            else:
                raise ValueError(f"Unknown backup type: {backup_job.backup_type}")
            
            backup_job.file_path = file_path
            backup_job.file_size = os.path.getsize(file_path) if file_path else 0
            backup_job.status = BackupStatus.COMPLETED
            backup_job.completed_time = datetime.now()
            
            # Update statistics
            self.stats["total_backups"] += 1
            self.stats["successful_backups"] += 1
            self.stats["total_backup_size"] += backup_job.file_size
            self.stats["last_backup_time"] = backup_job.completed_time
            
            logger.info(f"Backup completed: {backup_job.job_id} ({backup_job.file_size} bytes)")
            
        except Exception as e:
            backup_job.status = BackupStatus.FAILED
            backup_job.error_message = str(e)
            backup_job.completed_time = datetime.now()
            
            self.stats["total_backups"] += 1
            self.stats["failed_backups"] += 1
            
            logger.error(f"Backup failed: {backup_job.job_id} - {e}")
        
        finally:
            # Move job to history
            if backup_job.job_id in self.active_jobs:
                del self.active_jobs[backup_job.job_id]
            
            self.job_history.append(backup_job)
    
    def _create_rdb_backup(self, backup_job: BackupJob) -> str:
        """Create RDB snapshot backup"""
        
        # Get connection to appropriate tier
        if backup_job.tier == CacheTier.VIDEO:
            connection = get_video_cache_connection(operation="write")
        elif backup_job.tier == CacheTier.AI:
            connection = get_ai_cache_connection(operation="write")
        elif backup_job.tier == CacheTier.SESSION:
            connection = get_session_cache_connection(operation="write")
        else:
            raise ValueError(f"Unknown tier: {backup_job.tier}")
        
        # Trigger RDB save
        connection.bgsave()
        
        # Wait for background save to complete
        while connection.lastsave() == connection.lastsave():
            time.sleep(1)
        
        # Get RDB file info
        info = connection.info('persistence')
        rdb_filename = info.get('rdb_filename', 'dump.rdb')
        
        # Copy RDB file to backup location
        config = self.TIER_CONFIGS[backup_job.tier]
        timestamp = backup_job.started_time.strftime('%Y%m%d_%H%M%S')
        backup_filename = f"{backup_job.tier.value}_rdb_{timestamp}.rdb"
        
        if backup_job.compression:
            backup_filename += ".gz"
        
        backup_path = Path(config.backup_location) / "rdb" / backup_filename
        
        # Copy and optionally compress
        source_path = f"/data/{rdb_filename}"  # Adjust based on Redis data directory
        
        if backup_job.compression:
            with open(source_path, 'rb') as f_in:
                with gzip.open(backup_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
        else:
            shutil.copy2(source_path, backup_path)
        
        return str(backup_path)
    
    def _create_aof_backup(self, backup_job: BackupJob) -> str:
        """Create AOF backup"""
        
        # Get connection
        if backup_job.tier == CacheTier.VIDEO:
            connection = get_video_cache_connection(operation="write")
        elif backup_job.tier == CacheTier.AI:
            connection = get_ai_cache_connection(operation="write")
        elif backup_job.tier == CacheTier.SESSION:
            connection = get_session_cache_connection(operation="write")
        else:
            raise ValueError(f"Unknown tier: {backup_job.tier}")
        
        # Trigger AOF rewrite
        connection.bgrewriteaof()
        
        # Wait for rewrite to complete
        info = connection.info('persistence')
        while info.get('aof_rewrite_in_progress', 0) == 1:
            time.sleep(1)
            info = connection.info('persistence')
        
        # Copy AOF file
        config = self.TIER_CONFIGS[backup_job.tier]
        timestamp = backup_job.started_time.strftime('%Y%m%d_%H%M%S')
        backup_filename = f"{backup_job.tier.value}_aof_{timestamp}.aof"
        
        if backup_job.compression:
            backup_filename += ".gz"
        
        backup_path = Path(config.backup_location) / "aof" / backup_filename
        
        # Get AOF filename from config
        aof_filename = f"{backup_job.tier.value}-cache.aof"
        source_path = f"/data/{aof_filename}"
        
        if backup_job.compression:
            with open(source_path, 'rb') as f_in:
                with gzip.open(backup_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
        else:
            shutil.copy2(source_path, backup_path)
        
        return str(backup_path)
    
    def _create_full_backup(self, backup_job: BackupJob) -> str:
        """Create full backup (RDB + AOF + metadata)"""
        
        config = self.TIER_CONFIGS[backup_job.tier]
        timestamp = backup_job.started_time.strftime('%Y%m%d_%H%M%S')
        
        # Create backup directory
        backup_dir = Path(config.backup_location) / "full" / f"{backup_job.tier.value}_full_{timestamp}"
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Create RDB backup
        rdb_job = BackupJob(
            job_id=f"{backup_job.job_id}_rdb",
            tier=backup_job.tier,
            backup_type=BackupType.RDB_SNAPSHOT,
            scheduled_time=backup_job.scheduled_time,
            started_time=backup_job.started_time,
            compression=False  # Don't compress individual files in full backup
        )
        rdb_path = self._create_rdb_backup(rdb_job)
        
        # Create AOF backup
        aof_job = BackupJob(
            job_id=f"{backup_job.job_id}_aof",
            tier=backup_job.tier,
            backup_type=BackupType.AOF_REWRITE,
            scheduled_time=backup_job.scheduled_time,
            started_time=backup_job.started_time,
            compression=False
        )
        aof_path = self._create_aof_backup(aof_job)
        
        # Copy files to full backup directory
        shutil.copy2(rdb_path, backup_dir / "dump.rdb")
        shutil.copy2(aof_path, backup_dir / "appendonly.aof")
        
        # Create metadata file
        metadata = {
            "backup_id": backup_job.job_id,
            "tier": backup_job.tier.value,
            "backup_type": "full",
            "timestamp": backup_job.started_time.isoformat(),
            "redis_version": "7.0",  # Get from Redis INFO
            "config": asdict(config)
        }
        
        with open(backup_dir / "metadata.json", 'w') as f:
            json.dump(metadata, f, indent=2)
        
        # Create compressed archive if requested
        if backup_job.compression:
            archive_path = f"{backup_dir}.tar.gz"
            shutil.make_archive(str(backup_dir), 'gztar', str(backup_dir))
            shutil.rmtree(backup_dir)  # Remove uncompressed directory
            return archive_path
        
        return str(backup_dir)
    
    def _cleanup_job_history(self):
        """Clean up old job history entries"""
        
        if len(self.job_history) > self.max_history_length:
            # Keep only the most recent entries
            self.job_history = self.job_history[-self.max_history_length:]
    
    def _cleanup_old_backups(self):
        """Clean up old backup files based on retention policy"""
        
        for tier, config in self.TIER_CONFIGS.items():
            backup_base = Path(config.backup_location)
            cutoff_date = datetime.now() - timedelta(days=config.backup_retention_days)
            
            # Clean up each backup type directory
            for backup_type_dir in ["rdb", "aof", "full"]:
                backup_dir = backup_base / backup_type_dir
                if not backup_dir.exists():
                    continue
                
                for backup_file in backup_dir.iterdir():
                    if backup_file.is_file():
                        # Check file modification time
                        file_mtime = datetime.fromtimestamp(backup_file.stat().st_mtime)
                        if file_mtime < cutoff_date:
                            try:
                                backup_file.unlink()
                                logger.info(f"Cleaned up old backup: {backup_file}")
                            except Exception as e:
                                logger.error(f"Failed to cleanup backup {backup_file}: {e}")
    
    def restore_from_backup(self, backup_path: str, tier: CacheTier, 
                           stop_redis: bool = True) -> bool:
        """Restore Redis data from backup"""
        
        try:
            backup_path = Path(backup_path)
            
            if not backup_path.exists():
                raise FileNotFoundError(f"Backup file not found: {backup_path}")
            
            # Stop Redis instance if requested
            if stop_redis:
                logger.warning("Redis restore requires manual Redis service restart")
            
            # Determine backup type and restore accordingly
            if backup_path.suffix == '.rdb':
                return self._restore_rdb_backup(backup_path, tier)
            elif backup_path.suffix == '.aof':
                return self._restore_aof_backup(backup_path, tier)
            elif backup_path.suffix == '.gz' and 'full' in backup_path.name:
                return self._restore_full_backup(backup_path, tier)
            else:
                raise ValueError(f"Unknown backup format: {backup_path}")
            
        except Exception as e:
            logger.error(f"Restore failed: {e}")
            return False
    
    def _restore_rdb_backup(self, backup_path: Path, tier: CacheTier) -> bool:
        """Restore from RDB backup"""
        
        # Copy RDB file to Redis data directory
        data_dir = Path("/data")  # Adjust based on Redis configuration
        target_path = data_dir / f"{tier.value}-cache.rdb"
        
        if backup_path.suffix == '.gz':
            # Decompress first
            with gzip.open(backup_path, 'rb') as f_in:
                with open(target_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
        else:
            shutil.copy2(backup_path, target_path)
        
        logger.info(f"RDB backup restored for {tier.value}: {target_path}")
        return True
    
    def _restore_aof_backup(self, backup_path: Path, tier: CacheTier) -> bool:
        """Restore from AOF backup"""
        
        data_dir = Path("/data")
        target_path = data_dir / f"{tier.value}-cache.aof"
        
        if backup_path.suffix == '.gz':
            with gzip.open(backup_path, 'rb') as f_in:
                with open(target_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
        else:
            shutil.copy2(backup_path, target_path)
        
        logger.info(f"AOF backup restored for {tier.value}: {target_path}")
        return True
    
    def _restore_full_backup(self, backup_path: Path, tier: CacheTier) -> bool:
        """Restore from full backup"""
        
        # Extract archive
        extract_dir = backup_path.parent / f"restore_{int(time.time())}"
        shutil.unpack_archive(str(backup_path), str(extract_dir))
        
        # Restore individual files
        data_dir = Path("/data")
        
        # Restore RDB
        rdb_source = extract_dir / "dump.rdb"
        if rdb_source.exists():
            shutil.copy2(rdb_source, data_dir / f"{tier.value}-cache.rdb")
        
        # Restore AOF
        aof_source = extract_dir / "appendonly.aof"
        if aof_source.exists():
            shutil.copy2(aof_source, data_dir / f"{tier.value}-cache.aof")
        
        # Clean up extraction directory
        shutil.rmtree(extract_dir)
        
        logger.info(f"Full backup restored for {tier.value}")
        return True
    
    def get_backup_status(self, job_id: str) -> Optional[BackupJob]:
        """Get status of backup job"""
        
        # Check active jobs
        if job_id in self.active_jobs:
            return self.active_jobs[job_id]
        
        # Check history
        for job in self.job_history:
            if job.job_id == job_id:
                return job
        
        return None
    
    def list_backups(self, tier: Optional[CacheTier] = None) -> List[Dict[str, Any]]:
        """List available backups"""
        
        backups = []
        
        tiers_to_check = [tier] if tier else list(CacheTier)
        
        for check_tier in tiers_to_check:
            config = self.TIER_CONFIGS[check_tier]
            backup_base = Path(config.backup_location)
            
            for backup_type_dir in ["rdb", "aof", "full"]:
                backup_dir = backup_base / backup_type_dir
                if not backup_dir.exists():
                    continue
                
                for backup_file in backup_dir.iterdir():
                    if backup_file.is_file():
                        stat = backup_file.stat()
                        backups.append({
                            "tier": check_tier.value,
                            "type": backup_type_dir,
                            "filename": backup_file.name,
                            "path": str(backup_file),
                            "size": stat.st_size,
                            "created": datetime.fromtimestamp(stat.st_ctime).isoformat(),
                            "modified": datetime.fromtimestamp(stat.st_mtime).isoformat()
                        })
        
        return sorted(backups, key=lambda x: x['created'], reverse=True)
    
    def get_persistence_stats(self) -> Dict[str, Any]:
        """Get persistence and backup statistics"""
        
        return {
            "backup_stats": self.stats,
            "active_jobs": len(self.active_jobs),
            "job_history_size": len(self.job_history),
            "scheduler_running": self.scheduler_running,
            "tier_configs": {
                tier.value: {
                    "backup_enabled": config.backup_enabled,
                    "backup_location": config.backup_location,
                    "retention_days": config.backup_retention_days
                }
                for tier, config in self.TIER_CONFIGS.items()
            }
        }


# Global persistence manager instance
redis_persistence_manager = RedisPersistenceManager()


# Convenience functions
def start_backup_scheduler():
    """Start the backup scheduler"""
    redis_persistence_manager.start_scheduler()


def schedule_tier_backup(tier_name: str, backup_type: str) -> str:
    """Schedule backup for specific tier"""
    tier = CacheTier(tier_name.lower())
    backup_type_enum = BackupType(backup_type.lower())
    return redis_persistence_manager.schedule_backup(tier, backup_type_enum)


def get_backup_status_by_id(job_id: str) -> Optional[Dict[str, Any]]:
    """Get backup job status"""
    job = redis_persistence_manager.get_backup_status(job_id)
    return asdict(job) if job else None


def list_available_backups(tier_name: Optional[str] = None) -> List[Dict[str, Any]]:
    """List available backups"""
    tier = CacheTier(tier_name.lower()) if tier_name else None
    return redis_persistence_manager.list_backups(tier)


def restore_backup(backup_path: str, tier_name: str) -> bool:
    """Restore from backup"""
    tier = CacheTier(tier_name.lower())
    return redis_persistence_manager.restore_from_backup(backup_path, tier)