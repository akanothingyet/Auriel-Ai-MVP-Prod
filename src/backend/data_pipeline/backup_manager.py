"""
Auriel AI - Comprehensive Backup and Recovery System
Multi-tier backup strategies with automated recovery capabilities
"""

import os
import json
import asyncio
import subprocess
import shutil
import tarfile
import gzip
import schedule
import time
from typing import Dict, List, Optional, Union, Any, Tuple
from datetime import datetime, timedelta
from pathlib import Path
import logging
from dataclasses import dataclass, asdict
from enum import Enum
import hashlib
import boto3
import psycopg2
import redis
from concurrent.futures import ThreadPoolExecutor
import docker
import paramiko
import yaml

from ..core.database.postgres_config import PostgresConfig
from ..core.cache.redis_cache import RedisCache

logger = logging.getLogger(__name__)

class BackupType(Enum):
    """Types of backups supported"""
    FULL = "full"
    INCREMENTAL = "incremental"
    DIFFERENTIAL = "differential"
    SNAPSHOT = "snapshot"
    LOGICAL = "logical"
    PHYSICAL = "physical"

class BackupTier(Enum):
    """Backup storage tiers"""
    HOT = "hot"        # Immediate access, local/high-speed storage
    WARM = "warm"      # Fast access, cloud storage
    COLD = "cold"      # Archive, long-term storage
    GLACIER = "glacier" # Deep archive, cost-optimized

class BackupStatus(Enum):
    """Backup operation status"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    EXPIRED = "expired"
    RESTORED = "restored"

class RecoveryLevel(Enum):
    """Recovery granularity levels"""
    FULL_SYSTEM = "full_system"
    DATABASE = "database"
    TABLE = "table"
    RECORD = "record"
    FILE = "file"
    DIRECTORY = "directory"

@dataclass
class BackupPolicy:
    """Backup policy configuration"""
    name: str
    backup_type: BackupType
    frequency: str  # cron expression or interval
    retention_days: int
    compression: bool = True
    encryption: bool = True
    tiers: List[BackupTier] = None
    include_patterns: List[str] = None
    exclude_patterns: List[str] = None
    max_parallel_jobs: int = 3
    bandwidth_limit: Optional[str] = None  # e.g., "100MB/s"
    pre_backup_scripts: List[str] = None
    post_backup_scripts: List[str] = None
    notification_settings: Dict[str, Any] = None

@dataclass
class BackupJob:
    """Individual backup job instance"""
    job_id: str
    policy_name: str
    backup_type: BackupType
    status: BackupStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    size_bytes: Optional[int] = None
    checksum: Optional[str] = None
    storage_path: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = None

class BackupManager:
    """
    Comprehensive backup and recovery manager for Auriel AI
    Handles multi-tier storage, automated scheduling, and recovery operations
    """
    
    def __init__(self, postgres_config: PostgresConfig, redis_cache: RedisCache):
        self.postgres_config = postgres_config
        self.redis_cache = redis_cache
        self.backup_root = Path("/var/backups/auriel-ai")
        self.backup_root.mkdir(parents=True, exist_ok=True)
        
        # Storage configurations
        self.storage_configs = self._load_storage_configs()
        self.policies = self._load_backup_policies()
        self.active_jobs = {}
        self.executor = ThreadPoolExecutor(max_workers=5)
        
        # Initialize backup scheduler
        self._initialize_scheduler()
    
    def _load_storage_configs(self) -> Dict[str, Any]:
        """Load storage configurations for different tiers"""
        return {
            BackupTier.HOT.value: {
                "type": "local",
                "path": str(self.backup_root / "hot"),
                "max_size_gb": 500,
                "encryption_key": os.getenv("BACKUP_ENCRYPTION_KEY", "CHANGE_ME")
            },
            BackupTier.WARM.value: {
                "type": "s3",
                "bucket": os.getenv("AWS_S3_BACKUP_BUCKET_WARM", "auriel-ai-backups-warm"),
                "region": os.getenv("AWS_REGION", "us-east-1"),
                "storage_class": "STANDARD_IA"
            },
            BackupTier.COLD.value: {
                "type": "s3",
                "bucket": os.getenv("AWS_S3_BACKUP_BUCKET_COLD", "auriel-ai-backups-cold"),
                "region": os.getenv("AWS_REGION", "us-east-1"), 
                "storage_class": "GLACIER"
            },
            BackupTier.GLACIER.value: {
                "type": "s3",
                "bucket": os.getenv("AWS_S3_BACKUP_BUCKET_ARCHIVE", "auriel-ai-backups-archive"),
                "region": os.getenv("AWS_REGION", "us-east-1"),
                "storage_class": "DEEP_ARCHIVE"
            }
        }
    
    def _load_backup_policies(self) -> Dict[str, BackupPolicy]:
        """Load backup policies from configuration"""
        return {
            "database_full_daily": BackupPolicy(
                name="database_full_daily",
                backup_type=BackupType.FULL,
                frequency="0 2 * * *",  # Daily at 2 AM
                retention_days=30,
                tiers=[BackupTier.HOT, BackupTier.WARM, BackupTier.COLD],
                include_patterns=["postgres_data/*"],
                pre_backup_scripts=["scripts/pre_db_backup.sh"],
                post_backup_scripts=["scripts/post_db_backup.sh"]
            ),
            "database_incremental_hourly": BackupPolicy(
                name="database_incremental_hourly",
                backup_type=BackupType.INCREMENTAL,
                frequency="0 * * * *",  # Hourly
                retention_days=7,
                tiers=[BackupTier.HOT, BackupTier.WARM],
                include_patterns=["postgres_wal/*", "postgres_data/*"]
            ),
            "media_files_daily": BackupPolicy(
                name="media_files_daily",
                backup_type=BackupType.DIFFERENTIAL,
                frequency="0 3 * * *",  # Daily at 3 AM
                retention_days=90,
                tiers=[BackupTier.WARM, BackupTier.COLD],
                include_patterns=["media/*", "uploads/*"],
                exclude_patterns=["*.tmp", "*.cache"]
            ),
            "ml_models_weekly": BackupPolicy(
                name="ml_models_weekly",
                backup_type=BackupType.FULL,
                frequency="0 4 * * 0",  # Weekly on Sunday at 4 AM
                retention_days=365,
                tiers=[BackupTier.HOT, BackupTier.COLD, BackupTier.GLACIER],
                include_patterns=["models/*", "checkpoints/*"]
            ),
            "system_config_daily": BackupPolicy(
                name="system_config_daily",
                backup_type=BackupType.SNAPSHOT,
                frequency="0 1 * * *",  # Daily at 1 AM
                retention_days=60,
                tiers=[BackupTier.HOT, BackupTier.WARM],
                include_patterns=["config/*", "secrets/*", "docker-compose.yml"]
            )
        }
    
    def _initialize_scheduler(self):
        """Initialize backup scheduler"""
        for policy_name, policy in self.policies.items():
            if policy.frequency.count(' ') == 4:  # Cron format
                # Convert cron to schedule format (simplified)
                self._schedule_backup_job(policy)
    
    def _schedule_backup_job(self, policy: BackupPolicy):
        """Schedule backup job based on policy"""
        # Simplified scheduler - in production, use proper cron job or task scheduler
        if "* * *" in policy.frequency:  # Daily
            schedule.every().day.at("02:00").do(self._execute_backup_policy, policy.name)
        elif "* * * *" in policy.frequency:  # Hourly
            schedule.every().hour.do(self._execute_backup_policy, policy.name)
    
    async def create_backup(
        self, 
        policy_name: str, 
        override_settings: Optional[Dict[str, Any]] = None
    ) -> BackupJob:
        """Create a backup job based on policy"""
        
        if policy_name not in self.policies:
            raise ValueError(f"Unknown backup policy: {policy_name}")
        
        policy = self.policies[policy_name]
        job_id = self._generate_job_id(policy_name)
        
        # Create backup job
        job = BackupJob(
            job_id=job_id,
            policy_name=policy_name,
            backup_type=policy.backup_type,
            status=BackupStatus.PENDING,
            start_time=datetime.utcnow(),
            metadata=override_settings or {}
        )
        
        self.active_jobs[job_id] = job
        
        try:
            logger.info(f"Starting backup job {job_id} with policy {policy_name}")
            
            # Execute pre-backup scripts
            if policy.pre_backup_scripts:
                await self._execute_scripts(policy.pre_backup_scripts, "pre-backup")
            
            # Update job status
            job.status = BackupStatus.RUNNING
            
            # Perform backup based on type
            if policy.backup_type == BackupType.FULL:
                await self._create_full_backup(job, policy)
            elif policy.backup_type == BackupType.INCREMENTAL:
                await self._create_incremental_backup(job, policy)
            elif policy.backup_type == BackupType.DIFFERENTIAL:
                await self._create_differential_backup(job, policy)
            elif policy.backup_type == BackupType.SNAPSHOT:
                await self._create_snapshot_backup(job, policy)
            elif policy.backup_type == BackupType.LOGICAL:
                await self._create_logical_backup(job, policy)
            elif policy.backup_type == BackupType.PHYSICAL:
                await self._create_physical_backup(job, policy)
            
            # Store to tiers
            if policy.tiers:
                await self._store_to_tiers(job, policy)
            
            # Execute post-backup scripts
            if policy.post_backup_scripts:
                await self._execute_scripts(policy.post_backup_scripts, "post-backup")
            
            # Finalize job
            job.status = BackupStatus.COMPLETED
            job.end_time = datetime.utcnow()
            
            # Clean up old backups
            await self._cleanup_old_backups(policy)
            
            logger.info(f"Backup job {job_id} completed successfully")
            
        except Exception as e:
            job.status = BackupStatus.FAILED
            job.error_message = str(e)
            job.end_time = datetime.utcnow()
            logger.error(f"Backup job {job_id} failed: {str(e)}")
            raise
        
        finally:
            # Store job metadata
            await self._store_job_metadata(job)
        
        return job
    
    async def _create_full_backup(self, job: BackupJob, policy: BackupPolicy):
        """Create full backup"""
        backup_dir = self.backup_root / "hot" / job.job_id
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Database backup
        await self._backup_database(backup_dir, job, full=True)
        
        # File system backup
        await self._backup_filesystem(backup_dir, job, policy)
        
        # Redis backup
        await self._backup_redis(backup_dir, job)
        
        # Docker volumes backup
        await self._backup_docker_volumes(backup_dir, job)
        
        # Calculate size and checksum
        job.size_bytes = self._calculate_directory_size(backup_dir)
        job.checksum = await self._calculate_directory_checksum(backup_dir)
        job.storage_path = str(backup_dir)
    
    async def _create_incremental_backup(self, job: BackupJob, policy: BackupPolicy):
        """Create incremental backup"""
        backup_dir = self.backup_root / "hot" / job.job_id
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Find last full backup
        last_backup = await self._find_last_backup(policy.name, BackupType.FULL)
        if not last_backup:
            # No full backup found, create one instead
            await self._create_full_backup(job, policy)
            return
        
        # Database incremental (WAL files)
        await self._backup_database_incremental(backup_dir, job, last_backup.start_time)
        
        # File system incremental
        await self._backup_filesystem_incremental(backup_dir, job, policy, last_backup.start_time)
        
        job.size_bytes = self._calculate_directory_size(backup_dir)
        job.checksum = await self._calculate_directory_checksum(backup_dir)
        job.storage_path = str(backup_dir)
    
    async def _create_differential_backup(self, job: BackupJob, policy: BackupPolicy):
        """Create differential backup"""
        backup_dir = self.backup_root / "hot" / job.job_id
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Find last full backup
        last_full_backup = await self._find_last_backup(policy.name, BackupType.FULL)
        if not last_full_backup:
            await self._create_full_backup(job, policy)
            return
        
        # Backup all changes since last full backup
        await self._backup_filesystem_differential(backup_dir, job, policy, last_full_backup.start_time)
        
        job.size_bytes = self._calculate_directory_size(backup_dir)
        job.checksum = await self._calculate_directory_checksum(backup_dir)
        job.storage_path = str(backup_dir)
    
    async def _create_snapshot_backup(self, job: BackupJob, policy: BackupPolicy):
        """Create snapshot backup using LVM or similar"""
        backup_dir = self.backup_root / "hot" / job.job_id
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Create LVM snapshot if available
        try:
            await self._create_lvm_snapshot(backup_dir, job)
        except Exception as e:
            logger.warning(f"LVM snapshot failed, falling back to file copy: {e}")
            # Fallback to regular file copy
            await self._backup_filesystem(backup_dir, job, policy)
        
        job.size_bytes = self._calculate_directory_size(backup_dir)
        job.checksum = await self._calculate_directory_checksum(backup_dir)
        job.storage_path = str(backup_dir)
    
    async def _create_logical_backup(self, job: BackupJob, policy: BackupPolicy):
        """Create logical backup (database dumps)"""
        backup_dir = self.backup_root / "hot" / job.job_id
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # PostgreSQL logical backup
        await self._create_pg_dump(backup_dir, job)
        
        # Redis logical backup
        await self._create_redis_dump(backup_dir, job)
        
        job.size_bytes = self._calculate_directory_size(backup_dir)
        job.checksum = await self._calculate_directory_checksum(backup_dir)
        job.storage_path = str(backup_dir)
    
    async def _create_physical_backup(self, job: BackupJob, policy: BackupPolicy):
        """Create physical backup (file-level copy)"""
        backup_dir = self.backup_root / "hot" / job.job_id
        backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Physical copy of database files
        await self._backup_database_physical(backup_dir, job)
        
        # Physical copy of other critical files
        await self._backup_filesystem(backup_dir, job, policy)
        
        job.size_bytes = self._calculate_directory_size(backup_dir)
        job.checksum = await self._calculate_directory_checksum(backup_dir)
        job.storage_path = str(backup_dir)
    
    async def _backup_database(self, backup_dir: Path, job: BackupJob, full: bool = True):
        """Backup PostgreSQL database"""
        db_backup_dir = backup_dir / "database"
        db_backup_dir.mkdir(exist_ok=True)
        
        # Get database configuration
        db_config = self.postgres_config.get_config()
        
        if full:
            # Full database backup using pg_basebackup
            cmd = [
                "pg_basebackup",
                "-h", db_config.get("host", "localhost"),
                "-p", str(db_config.get("port", 5432)),
                "-U", db_config.get("username", "postgres"),
                "-D", str(db_backup_dir),
                "-Ft",  # tar format
                "-z",   # compress
                "-P",   # progress
                "-v"    # verbose
            ]
        else:
            # Logical backup using pg_dump
            dump_file = db_backup_dir / "database.sql.gz"
            cmd = [
                "pg_dump",
                "-h", db_config.get("host", "localhost"), 
                "-p", str(db_config.get("port", 5432)),
                "-U", db_config.get("username", "postgres"),
                "-d", db_config.get("database", "auriel_ai"),
                "--verbose",
                "--compress=9"
            ]
        
        # Execute backup command
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                env={"PGPASSWORD": os.getenv("POSTGRES_PASSWORD", db_config.get("password", ""))}
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"Database backup failed: {stderr.decode()}")
            
            logger.info(f"Database backup completed for job {job.job_id}")
            
        except Exception as e:
            logger.error(f"Database backup failed for job {job.job_id}: {str(e)}")
            raise
    
    async def _backup_database_incremental(self, backup_dir: Path, job: BackupJob, since: datetime):
        """Backup PostgreSQL WAL files since last backup"""
        wal_backup_dir = backup_dir / "wal"
        wal_backup_dir.mkdir(exist_ok=True)
        
        # Archive WAL files using pg_receivewal
        db_config = self.postgres_config.get_config()
        
        cmd = [
            "pg_receivewal",
            "-h", db_config.get("host", "localhost"),
            "-p", str(db_config.get("port", 5432)),
            "-U", db_config.get("username", "postgres"),
            "-D", str(wal_backup_dir),
            "--compress=9",
            "--verbose"
        ]
        
        try:
            # Start WAL streaming (run for limited time)
            process = await asyncio.create_subprocess_exec(
                *cmd,
                env={"PGPASSWORD": os.getenv("POSTGRES_PASSWORD", db_config.get("password", ""))}
            )
            
            # Let it run for a short time to collect recent WAL files
            await asyncio.sleep(10)
            process.terminate()
            await process.wait()
            
            logger.info(f"Incremental database backup completed for job {job.job_id}")
            
        except Exception as e:
            logger.error(f"Incremental database backup failed for job {job.job_id}: {str(e)}")
            raise
    
    async def _backup_filesystem(self, backup_dir: Path, job: BackupJob, policy: BackupPolicy):
        """Backup filesystem according to policy patterns"""
        fs_backup_dir = backup_dir / "filesystem"
        fs_backup_dir.mkdir(exist_ok=True)
        
        # Build rsync command with include/exclude patterns
        cmd = ["rsync", "-avz", "--progress"]
        
        # Add include patterns
        if policy.include_patterns:
            for pattern in policy.include_patterns:
                cmd.extend(["--include", pattern])
        
        # Add exclude patterns  
        if policy.exclude_patterns:
            for pattern in policy.exclude_patterns:
                cmd.extend(["--exclude", pattern])
        
        # Add source and destination
        cmd.extend(["/", str(fs_backup_dir)])
        
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0:
                raise Exception(f"Filesystem backup failed: {stderr.decode()}")
            
            logger.info(f"Filesystem backup completed for job {job.job_id}")
            
        except Exception as e:
            logger.error(f"Filesystem backup failed for job {job.job_id}: {str(e)}")
            raise
    
    async def _backup_filesystem_incremental(self, backup_dir: Path, job: BackupJob, policy: BackupPolicy, since: datetime):
        """Incremental filesystem backup"""
        fs_backup_dir = backup_dir / "filesystem"
        fs_backup_dir.mkdir(exist_ok=True)
        
        # Use find to locate files modified since last backup
        find_cmd = [
            "find", "/",
            "-type", "f",
            "-newermt", since.strftime("%Y-%m-%d %H:%M:%S"),
            "-print0"
        ]
        
        # Apply include/exclude patterns with find
        if policy.include_patterns:
            for pattern in policy.include_patterns:
                find_cmd.extend(["-path", pattern, "-o"])
            find_cmd = find_cmd[:-1]  # Remove last -o
        
        try:
            # Find modified files
            find_process = await asyncio.create_subprocess_exec(
                *find_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await find_process.communicate()
            
            if find_process.returncode != 0:
                raise Exception(f"Find command failed: {stderr.decode()}")
            
            # Copy found files using tar
            modified_files = stdout.decode().strip().split('\0')
            
            if modified_files and modified_files[0]:
                tar_cmd = [
                    "tar", "-czf", str(fs_backup_dir / "incremental.tar.gz"),
                    "--null", "-T", "-"
                ]
                
                tar_process = await asyncio.create_subprocess_exec(
                    *tar_cmd,
                    stdin=asyncio.subprocess.PIPE,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                stdout, stderr = await tar_process.communicate(input=stdout)
                
                if tar_process.returncode != 0:
                    raise Exception(f"Tar command failed: {stderr.decode()}")
            
            logger.info(f"Incremental filesystem backup completed for job {job.job_id}")
            
        except Exception as e:
            logger.error(f"Incremental filesystem backup failed for job {job.job_id}: {str(e)}")
            raise
    
    async def _backup_filesystem_differential(self, backup_dir: Path, job: BackupJob, policy: BackupPolicy, since: datetime):
        """Differential filesystem backup (similar to incremental but against last full backup)"""
        # For simplicity, using same logic as incremental
        await self._backup_filesystem_incremental(backup_dir, job, policy, since)
    
    async def _backup_redis(self, backup_dir: Path, job: BackupJob):
        """Backup Redis data"""
        redis_backup_dir = backup_dir / "redis"
        redis_backup_dir.mkdir(exist_ok=True)
        
        try:
            # Create Redis backup using BGSAVE
            redis_client = await self.redis_cache.get_redis_client()
            
            # Trigger background save
            await redis_client.bgsave()
            
            # Wait for save to complete
            while True:
                info = await redis_client.info('persistence')
                if info.get('rdb_bgsave_in_progress', 0) == 0:
                    break
                await asyncio.sleep(1)
            
            # Copy RDB file
            redis_config = self.redis_cache.get_config()
            rdb_path = Path(redis_config.get("dir", "/var/lib/redis")) / "dump.rdb"
            
            if rdb_path.exists():
                shutil.copy2(rdb_path, redis_backup_dir / "dump.rdb")
                
                # Compress the backup
                with open(redis_backup_dir / "dump.rdb", 'rb') as f_in:
                    with gzip.open(redis_backup_dir / "dump.rdb.gz", 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                
                # Remove uncompressed file
                (redis_backup_dir / "dump.rdb").unlink()
            
            logger.info(f"Redis backup completed for job {job.job_id}")
            
        except Exception as e:
            logger.error(f"Redis backup failed for job {job.job_id}: {str(e)}")
            raise
    
    async def _backup_docker_volumes(self, backup_dir: Path, job: BackupJob):
        """Backup Docker volumes"""
        docker_backup_dir = backup_dir / "docker"
        docker_backup_dir.mkdir(exist_ok=True)
        
        try:
            client = docker.from_env()
            volumes = client.volumes.list()
            
            for volume in volumes:
                volume_backup_dir = docker_backup_dir / volume.name
                volume_backup_dir.mkdir(exist_ok=True)
                
                # Create temporary container to access volume data
                container = client.containers.run(
                    "alpine:latest",
                    f"tar -czf /backup/{volume.name}.tar.gz -C /volume .",
                    volumes={
                        volume.name: {"bind": "/volume", "mode": "ro"},
                        str(docker_backup_dir): {"bind": "/backup", "mode": "rw"}
                    },
                    detach=True,
                    remove=True
                )
                
                # Wait for container to complete
                container.wait()
            
            logger.info(f"Docker volumes backup completed for job {job.job_id}")
            
        except Exception as e:
            logger.error(f"Docker volumes backup failed for job {job.job_id}: {str(e)}")
            # Don't raise - Docker backup is optional
    
    async def _store_to_tiers(self, job: BackupJob, policy: BackupPolicy):
        """Store backup to different storage tiers"""
        
        for tier in policy.tiers:
            try:
                if tier == BackupTier.HOT:
                    # Already stored locally
                    continue
                elif tier in [BackupTier.WARM, BackupTier.COLD, BackupTier.GLACIER]:
                    await self._store_to_s3(job, tier)
                else:
                    logger.warning(f"Unknown storage tier: {tier}")
                    
            except Exception as e:
                logger.error(f"Failed to store backup {job.job_id} to tier {tier}: {str(e)}")
                # Continue with other tiers
    
    async def _store_to_s3(self, job: BackupJob, tier: BackupTier):
        """Store backup to S3"""
        
        config = self.storage_configs[tier.value]
        s3_client = boto3.client('s3')
        
        # Create archive
        archive_path = Path(job.storage_path).parent / f"{job.job_id}.tar.gz"
        
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(job.storage_path, arcname=job.job_id)
        
        # Upload to S3
        s3_key = f"backups/{job.policy_name}/{job.job_id}.tar.gz"
        
        extra_args = {
            'StorageClass': config['storage_class']
        }
        
        # Add encryption if configured
        if os.getenv("BACKUP_ENCRYPTION_ENABLED", "true").lower() == "true":
            extra_args['ServerSideEncryption'] = 'AES256'
        
        try:
            s3_client.upload_file(
                str(archive_path),
                config['bucket'],
                s3_key,
                ExtraArgs=extra_args
            )
            
            logger.info(f"Backup {job.job_id} uploaded to S3 tier {tier.value}")
            
            # Clean up local archive
            archive_path.unlink()
            
        except Exception as e:
            logger.error(f"Failed to upload backup {job.job_id} to S3: {str(e)}")
            raise
    
    async def restore_backup(
        self,
        job_id: str,
        recovery_level: RecoveryLevel,
        target_path: Optional[str] = None,
        point_in_time: Optional[datetime] = None
    ) -> Dict[str, Any]:
        """Restore from backup"""
        
        try:
            logger.info(f"Starting restore operation for backup {job_id}")
            
            # Find backup job
            job_metadata = await self._get_job_metadata(job_id)
            if not job_metadata:
                raise ValueError(f"Backup job {job_id} not found")
            
            # Determine restore strategy
            if recovery_level == RecoveryLevel.FULL_SYSTEM:
                result = await self._restore_full_system(job_metadata, target_path)
            elif recovery_level == RecoveryLevel.DATABASE:
                result = await self._restore_database(job_metadata, point_in_time)
            elif recovery_level == RecoveryLevel.FILE:
                result = await self._restore_files(job_metadata, target_path)
            else:
                raise ValueError(f"Unsupported recovery level: {recovery_level}")
            
            # Update job status
            job_metadata['status'] = BackupStatus.RESTORED.value
            job_metadata['restored_at'] = datetime.utcnow().isoformat()
            await self._store_job_metadata(job_metadata)
            
            logger.info(f"Restore operation completed for backup {job_id}")
            return result
            
        except Exception as e:
            logger.error(f"Restore operation failed for backup {job_id}: {str(e)}")
            raise
    
    async def _restore_full_system(self, job_metadata: Dict[str, Any], target_path: Optional[str]) -> Dict[str, Any]:
        """Restore full system from backup"""
        
        restore_path = Path(target_path) if target_path else Path("/restore")
        restore_path.mkdir(parents=True, exist_ok=True)
        
        backup_path = Path(job_metadata['storage_path'])
        
        # Restore filesystem
        if (backup_path / "filesystem").exists():
            shutil.copytree(backup_path / "filesystem", restore_path / "filesystem")
        
        # Restore database
        if (backup_path / "database").exists():
            await self._restore_database_files(backup_path / "database", restore_path / "database")
        
        # Restore Redis
        if (backup_path / "redis").exists():
            shutil.copytree(backup_path / "redis", restore_path / "redis")
        
        # Restore Docker volumes
        if (backup_path / "docker").exists():
            await self._restore_docker_volumes(backup_path / "docker")
        
        return {
            "restore_path": str(restore_path),
            "components_restored": ["filesystem", "database", "redis", "docker"],
            "restore_timestamp": datetime.utcnow().isoformat()
        }
    
    async def _restore_database(self, job_metadata: Dict[str, Any], point_in_time: Optional[datetime]) -> Dict[str, Any]:
        """Restore database from backup"""
        
        backup_path = Path(job_metadata['storage_path']) / "database"
        
        if not backup_path.exists():
            raise ValueError("Database backup not found in backup set")
        
        # Stop database service
        await self._stop_database_service()
        
        try:
            # Clear existing data directory
            db_config = self.postgres_config.get_config()
            data_dir = Path(db_config.get('data_directory', '/var/lib/postgresql/data'))
            
            if data_dir.exists():
                shutil.rmtree(data_dir)
            
            # Restore from backup
            if (backup_path / "base.tar").exists():
                # Physical backup restore
                with tarfile.open(backup_path / "base.tar", "r") as tar:
                    tar.extractall(data_dir.parent)
            else:
                # Logical backup restore  
                dump_file = backup_path / "database.sql.gz"
                if dump_file.exists():
                    # Initialize new database
                    await self._initialize_database()
                    
                    # Start database
                    await self._start_database_service()
                    
                    # Restore from dump
                    cmd = [
                        "gunzip", "-c", str(dump_file), "|",
                        "psql",
                        "-h", db_config.get("host", "localhost"),
                        "-p", str(db_config.get("port", 5432)),
                        "-U", db_config.get("username", "postgres"),
                        "-d", db_config.get("database", "auriel_ai")
                    ]
                    
                    process = await asyncio.create_subprocess_shell(
                        " ".join(cmd),
                        env={"PGPASSWORD": os.getenv("POSTGRES_PASSWORD", db_config.get("password", ""))}
                    )
                    
                    await process.wait()
                    
                    if process.returncode != 0:
                        raise Exception("Database restore from dump failed")
            
            # Apply point-in-time recovery if requested
            if point_in_time:
                await self._apply_point_in_time_recovery(point_in_time)
            
            # Start database service
            await self._start_database_service()
            
            return {
                "database_restored": True,
                "point_in_time": point_in_time.isoformat() if point_in_time else None,
                "restore_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            # Try to start database service even if restore failed
            await self._start_database_service()
            raise
    
    def _calculate_directory_size(self, directory: Path) -> int:
        """Calculate total size of directory"""
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(directory):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                if os.path.isfile(filepath):
                    total_size += os.path.getsize(filepath)
        return total_size
    
    async def _calculate_directory_checksum(self, directory: Path) -> str:
        """Calculate checksum of directory contents"""
        sha256_hash = hashlib.sha256()
        
        for root, dirs, files in os.walk(directory):
            # Sort to ensure consistent ordering
            dirs.sort()
            files.sort()
            
            for filename in files:
                filepath = Path(root) / filename
                with open(filepath, 'rb') as f:
                    for chunk in iter(lambda: f.read(4096), b""):
                        sha256_hash.update(chunk)
        
        return sha256_hash.hexdigest()
    
    def _generate_job_id(self, policy_name: str) -> str:
        """Generate unique job ID"""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        return f"{policy_name}_{timestamp}_{uuid.uuid4().hex[:8]}"
    
    async def _execute_scripts(self, scripts: List[str], phase: str):
        """Execute pre/post backup scripts"""
        for script in scripts:
            try:
                logger.info(f"Executing {phase} script: {script}")
                
                process = await asyncio.create_subprocess_exec(
                    "bash", script,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                
                stdout, stderr = await process.communicate()
                
                if process.returncode != 0:
                    logger.error(f"{phase} script {script} failed: {stderr.decode()}")
                    raise Exception(f"Script execution failed: {script}")
                
                logger.info(f"{phase} script {script} completed successfully")
                
            except Exception as e:
                logger.error(f"Failed to execute {phase} script {script}: {str(e)}")
                raise
    
    async def _cleanup_old_backups(self, policy: BackupPolicy):
        """Clean up old backups based on retention policy"""
        
        cutoff_date = datetime.utcnow() - timedelta(days=policy.retention_days)
        
        # Clean up local backups
        hot_storage_path = Path(self.storage_configs[BackupTier.HOT.value]['path'])
        
        for backup_dir in hot_storage_path.iterdir():
            if backup_dir.is_dir():
                # Extract timestamp from directory name
                try:
                    job_metadata = await self._get_job_metadata(backup_dir.name)
                    if job_metadata:
                        job_date = datetime.fromisoformat(job_metadata['start_time'])
                        if job_date < cutoff_date:
                            logger.info(f"Cleaning up old backup: {backup_dir.name}")
                            shutil.rmtree(backup_dir)
                except Exception as e:
                    logger.warning(f"Could not process backup directory {backup_dir.name}: {str(e)}")
    
    async def _store_job_metadata(self, job: Union[BackupJob, Dict[str, Any]]):
        """Store job metadata in Redis"""
        if isinstance(job, BackupJob):
            metadata = asdict(job)
        else:
            metadata = job
        
        await self.redis_cache.set(
            f"backup_job:{metadata['job_id']}",
            json.dumps(metadata, default=str),
            expire=86400 * 365  # Keep for 1 year
        )
    
    async def _get_job_metadata(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get job metadata from Redis"""
        metadata_str = await self.redis_cache.get(f"backup_job:{job_id}")
        if metadata_str:
            return json.loads(metadata_str)
        return None
    
    async def _find_last_backup(self, policy_name: str, backup_type: BackupType) -> Optional[BackupJob]:
        """Find the last backup of specified type for policy"""
        
        # In a real implementation, this would query a proper backup database
        # For now, we'll scan Redis keys
        pattern = "backup_job:*"
        keys = await self.redis_cache.redis_client.keys(pattern)
        
        matching_jobs = []
        for key in keys:
            metadata_str = await self.redis_cache.get(key.decode())
            if metadata_str:
                metadata = json.loads(metadata_str)
                if (metadata.get('policy_name') == policy_name and 
                    metadata.get('backup_type') == backup_type.value and
                    metadata.get('status') == BackupStatus.COMPLETED.value):
                    matching_jobs.append(BackupJob(**metadata))
        
        if matching_jobs:
            # Return the most recent
            return max(matching_jobs, key=lambda job: job.start_time)
        
        return None
    
    async def list_backups(
        self, 
        policy_name: Optional[str] = None,
        status: Optional[BackupStatus] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """List backup jobs with optional filtering"""
        
        pattern = "backup_job:*"
        keys = await self.redis_cache.redis_client.keys(pattern)
        
        backups = []
        for key in keys[:limit * 2]:  # Get more keys to account for filtering
            metadata_str = await self.redis_cache.get(key.decode())
            if metadata_str:
                metadata = json.loads(metadata_str)
                
                # Apply filters
                if policy_name and metadata.get('policy_name') != policy_name:
                    continue
                if status and metadata.get('status') != status.value:
                    continue
                
                backups.append(metadata)
        
        # Sort by start time (most recent first) and limit
        backups.sort(key=lambda b: b.get('start_time', ''), reverse=True)
        return backups[:limit]
    
    async def get_backup_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get backup job status and details"""
        return await self._get_job_metadata(job_id)
    
    def _execute_backup_policy(self, policy_name: str):
        """Execute backup policy (called by scheduler)"""
        # Run backup in background
        asyncio.create_task(self.create_backup(policy_name))
    
    async def start_scheduler(self):
        """Start the backup scheduler"""
        while True:
            schedule.run_pending()
            await asyncio.sleep(60)  # Check every minute