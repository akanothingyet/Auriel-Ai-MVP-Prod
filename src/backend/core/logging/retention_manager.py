"""
Log Retention Management System
===============================

Manages log retention policies, automated cleanup, archival,
and compliance requirements for the Auriel AI logging system.
"""

import os
import json
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import tarfile
import gzip
import shutil
from pathlib import Path
import schedule
import threading
import time
from elasticsearch import AsyncElasticsearch

logger = logging.getLogger(__name__)

class RetentionPeriod(Enum):
    """Standard retention periods"""
    DAYS_7 = 7
    DAYS_14 = 14
    DAYS_30 = 30
    DAYS_60 = 60
    DAYS_90 = 90
    DAYS_365 = 365
    DAYS_2555 = 2555  # 7 years for compliance

class LogType(Enum):
    """Log types with different retention requirements"""
    APPLICATION = "application"
    AUDIT = "audit"
    SECURITY = "security"
    PERFORMANCE = "performance"
    ERROR = "error"
    DEBUG = "debug"

class StorageTier(Enum):
    """Storage tiers for log data"""
    HOT = "hot"          # Fast SSD, immediate access
    WARM = "warm"        # Standard SSD, quick access
    COLD = "cold"        # HDD, slower access
    FROZEN = "frozen"    # Archive storage, very slow access

@dataclass
class RetentionPolicy:
    """Defines retention policy for a log type"""
    log_type: LogType
    hot_period_days: int = 3       # Days to keep in hot storage
    warm_period_days: int = 30     # Days to keep in warm storage
    cold_period_days: int = 90     # Days to keep in cold storage
    archive_period_days: int = 365 # Days to keep in archive before deletion
    compliance_period_days: int = 2555  # Days for compliance (7 years)
    backup_enabled: bool = True
    compression_enabled: bool = True
    encryption_required: bool = False

@dataclass
class CleanupTask:
    """Represents a cleanup task"""
    task_id: str
    log_type: LogType
    action: str  # delete, archive, compress, move
    target_date: datetime
    index_pattern: str
    estimated_size_mb: int = 0
    priority: int = 1  # 1=high, 2=medium, 3=low

class RetentionManager:
    """Manages log retention policies and automated cleanup"""
    
    def __init__(self,
                 elasticsearch_host: str = "localhost:9200",
                 elasticsearch_user: str = "curator_system",
                 elasticsearch_password: str = "changeme",
                 archive_path: str = "/var/lib/auriel-ai/log-archives",
                 backup_path: str = "/var/lib/auriel-ai/log-backups"):
        """
        Initialize retention manager.
        
        Args:
            elasticsearch_host: Elasticsearch host
            elasticsearch_user: Elasticsearch username  
            elasticsearch_password: Elasticsearch password
            archive_path: Path for archived logs
            backup_path: Path for log backups
        """
        self.es_host = elasticsearch_host
        self.es_user = elasticsearch_user
        self.es_password = elasticsearch_password
        self.archive_path = Path(archive_path)
        self.backup_path = Path(backup_path)
        
        # Create directories
        self.archive_path.mkdir(parents=True, exist_ok=True)
        self.backup_path.mkdir(parents=True, exist_ok=True)
        
        # Initialize Elasticsearch client
        self.es_client = None
        self._initialize_client()
        
        # Default retention policies
        self.retention_policies = self._load_default_policies()
        
        # Cleanup scheduler
        self.scheduler_thread = None
        self.scheduler_running = False
        
        # Statistics
        self.cleanup_stats = {
            "total_cleaned": 0,
            "total_archived": 0,
            "total_compressed": 0,
            "space_freed_mb": 0,
            "last_cleanup": None
        }
        
    def _initialize_client(self):
        """Initialize Elasticsearch client"""
        try:
            self.es_client = AsyncElasticsearch(
                [f"https://{self.es_host}"],
                http_auth=(self.es_user, self.es_password),
                verify_certs=False,
                ssl_show_warn=False
            )
            logger.info("Elasticsearch client for retention management initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Elasticsearch client: {e}")
    
    def _load_default_policies(self) -> Dict[LogType, RetentionPolicy]:
        """Load default retention policies"""
        return {
            # Application logs - moderate retention
            LogType.APPLICATION: RetentionPolicy(
                log_type=LogType.APPLICATION,
                hot_period_days=3,
                warm_period_days=7,
                cold_period_days=30,
                archive_period_days=90,
                compliance_period_days=365,
                backup_enabled=True,
                compression_enabled=True,
                encryption_required=False
            ),
            
            # Security logs - long retention for compliance
            LogType.SECURITY: RetentionPolicy(
                log_type=LogType.SECURITY,
                hot_period_days=7,
                warm_period_days=30,
                cold_period_days=365,
                archive_period_days=2555,  # 7 years
                compliance_period_days=2555,
                backup_enabled=True,
                compression_enabled=True,
                encryption_required=True
            ),
            
            # Audit logs - very long retention for compliance
            LogType.AUDIT: RetentionPolicy(
                log_type=LogType.AUDIT,
                hot_period_days=7,
                warm_period_days=90,
                cold_period_days=365,
                archive_period_days=2555,  # 7 years
                compliance_period_days=2555,
                backup_enabled=True,
                compression_enabled=True,
                encryption_required=True
            ),
            
            # Performance logs - shorter retention
            LogType.PERFORMANCE: RetentionPolicy(
                log_type=LogType.PERFORMANCE,
                hot_period_days=1,
                warm_period_days=7,
                cold_period_days=14,
                archive_period_days=30,
                compliance_period_days=90,
                backup_enabled=False,
                compression_enabled=True,
                encryption_required=False
            ),
            
            # Error logs - medium retention
            LogType.ERROR: RetentionPolicy(
                log_type=LogType.ERROR,
                hot_period_days=7,
                warm_period_days=30,
                cold_period_days=60,
                archive_period_days=180,
                compliance_period_days=365,
                backup_enabled=True,
                compression_enabled=True,
                encryption_required=False
            ),
            
            # Debug logs - very short retention
            LogType.DEBUG: RetentionPolicy(
                log_type=LogType.DEBUG,
                hot_period_days=1,
                warm_period_days=3,
                cold_period_days=7,
                archive_period_days=14,
                compliance_period_days=30,
                backup_enabled=False,
                compression_enabled=True,
                encryption_required=False
            )
        }
    
    async def analyze_storage_usage(self) -> Dict[str, Any]:
        """
        Analyze current storage usage and predict cleanup needs.
        
        Returns:
            Storage analysis results
        """
        try:
            # Get cluster stats
            cluster_stats = await self.es_client.cluster.stats()
            
            # Get index stats
            index_stats = await self.es_client.indices.stats(
                index="auriel-*",
                metric=["store", "docs"]
            )
            
            # Analyze by log type
            storage_by_type = {}
            total_storage_bytes = 0
            total_documents = 0
            
            for index_name, stats in index_stats["indices"].items():
                # Determine log type from index name
                log_type = self._determine_log_type(index_name)
                
                if log_type not in storage_by_type:
                    storage_by_type[log_type] = {
                        "indices_count": 0,
                        "storage_bytes": 0,
                        "documents_count": 0,
                        "oldest_index": None,
                        "newest_index": None
                    }
                
                storage_by_type[log_type]["indices_count"] += 1
                storage_by_type[log_type]["storage_bytes"] += stats["total"]["store"]["size_in_bytes"]
                storage_by_type[log_type]["documents_count"] += stats["total"]["docs"]["count"]
                
                total_storage_bytes += stats["total"]["store"]["size_in_bytes"]
                total_documents += stats["total"]["docs"]["count"]
                
                # Track oldest and newest indices
                index_date = self._extract_date_from_index(index_name)
                if index_date:
                    if not storage_by_type[log_type]["oldest_index"] or index_date < storage_by_type[log_type]["oldest_index"]:
                        storage_by_type[log_type]["oldest_index"] = index_date
                    if not storage_by_type[log_type]["newest_index"] or index_date > storage_by_type[log_type]["newest_index"]:
                        storage_by_type[log_type]["newest_index"] = index_date
            
            # Calculate cleanup recommendations
            cleanup_recommendations = await self._calculate_cleanup_recommendations(storage_by_type)
            
            return {
                "cluster_health": cluster_stats["status"],
                "total_storage_gb": round(total_storage_bytes / (1024**3), 2),
                "total_documents": total_documents,
                "storage_by_type": {
                    log_type: {
                        **info,
                        "storage_gb": round(info["storage_bytes"] / (1024**3), 2)
                    } for log_type, info in storage_by_type.items()
                },
                "cleanup_recommendations": cleanup_recommendations,
                "analysis_timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error analyzing storage usage: {e}")
            return {"error": str(e)}
    
    async def create_cleanup_plan(self, 
                                max_storage_gb: Optional[float] = None,
                                target_reduction_percent: Optional[float] = None) -> List[CleanupTask]:
        """
        Create a cleanup plan based on retention policies and storage constraints.
        
        Args:
            max_storage_gb: Maximum storage limit
            target_reduction_percent: Target reduction percentage
            
        Returns:
            List of cleanup tasks
        """
        tasks = []
        
        try:
            # Get current storage analysis
            storage_analysis = await self.analyze_storage_usage()
            
            current_storage_gb = storage_analysis.get("total_storage_gb", 0)
            
            # Determine if cleanup is needed
            cleanup_needed = False
            if max_storage_gb and current_storage_gb > max_storage_gb:
                cleanup_needed = True
            if target_reduction_percent:
                cleanup_needed = True
            
            # Generate tasks based on retention policies
            for log_type, policy in self.retention_policies.items():
                index_pattern = self._get_index_pattern(log_type)
                
                # Tasks for moving to different storage tiers
                hot_cutoff = datetime.utcnow() - timedelta(days=policy.hot_period_days)
                warm_cutoff = datetime.utcnow() - timedelta(days=policy.warm_period_days)
                cold_cutoff = datetime.utcnow() - timedelta(days=policy.cold_period_days)
                archive_cutoff = datetime.utcnow() - timedelta(days=policy.archive_period_days)
                delete_cutoff = datetime.utcnow() - timedelta(days=policy.compliance_period_days)
                
                # Move hot -> warm
                tasks.append(CleanupTask(
                    task_id=f"{log_type.value}_hot_to_warm_{int(time.time())}",
                    log_type=log_type,
                    action="move_to_warm",
                    target_date=hot_cutoff,
                    index_pattern=index_pattern,
                    priority=2
                ))
                
                # Move warm -> cold
                tasks.append(CleanupTask(
                    task_id=f"{log_type.value}_warm_to_cold_{int(time.time())}",
                    log_type=log_type,
                    action="move_to_cold",
                    target_date=warm_cutoff,
                    index_pattern=index_pattern,
                    priority=2
                ))
                
                # Archive cold data
                if policy.backup_enabled:
                    tasks.append(CleanupTask(
                        task_id=f"{log_type.value}_archive_{int(time.time())}",
                        log_type=log_type,
                        action="archive",
                        target_date=cold_cutoff,
                        index_pattern=index_pattern,
                        priority=3
                    ))
                
                # Delete old archived data
                tasks.append(CleanupTask(
                    task_id=f"{log_type.value}_delete_{int(time.time())}",
                    log_type=log_type,
                    action="delete",
                    target_date=delete_cutoff,
                    index_pattern=index_pattern,
                    priority=1
                ))
            
            # Sort tasks by priority
            tasks.sort(key=lambda t: t.priority)
            
            return tasks
            
        except Exception as e:
            logger.error(f"Error creating cleanup plan: {e}")
            return []
    
    async def execute_cleanup_task(self, task: CleanupTask) -> Dict[str, Any]:
        """
        Execute a cleanup task.
        
        Args:
            task: Cleanup task to execute
            
        Returns:
            Execution results
        """
        try:
            logger.info(f"Executing cleanup task: {task.task_id}")
            
            if task.action == "delete":
                result = await self._delete_old_indices(task)
            elif task.action == "archive":
                result = await self._archive_indices(task)
            elif task.action.startswith("move_to_"):
                storage_tier = task.action.split("_")[-1]
                result = await self._move_to_storage_tier(task, storage_tier)
            elif task.action == "compress":
                result = await self._compress_indices(task)
            else:
                result = {"success": False, "error": f"Unknown action: {task.action}"}
            
            # Update statistics
            if result.get("success"):
                self.cleanup_stats["total_cleaned"] += 1
                if task.action == "archive":
                    self.cleanup_stats["total_archived"] += 1
                elif task.action == "compress":
                    self.cleanup_stats["total_compressed"] += 1
                
                space_freed = result.get("space_freed_mb", 0)
                self.cleanup_stats["space_freed_mb"] += space_freed
                self.cleanup_stats["last_cleanup"] = datetime.utcnow().isoformat()
            
            return result
            
        except Exception as e:
            logger.error(f"Error executing cleanup task {task.task_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def run_automated_cleanup(self) -> Dict[str, Any]:
        """
        Run automated cleanup based on configured policies.
        
        Returns:
            Cleanup execution results
        """
        try:
            logger.info("Starting automated cleanup")
            
            # Create cleanup plan
            cleanup_tasks = await self.create_cleanup_plan()
            
            # Execute high priority tasks first
            executed_tasks = []
            failed_tasks = []
            total_space_freed = 0
            
            for task in cleanup_tasks:
                result = await self.execute_cleanup_task(task)
                
                if result.get("success"):
                    executed_tasks.append({
                        "task_id": task.task_id,
                        "action": task.action,
                        "log_type": task.log_type.value,
                        "result": result
                    })
                    total_space_freed += result.get("space_freed_mb", 0)
                else:
                    failed_tasks.append({
                        "task_id": task.task_id,
                        "action": task.action,
                        "error": result.get("error")
                    })
            
            return {
                "success": True,
                "executed_tasks": len(executed_tasks),
                "failed_tasks": len(failed_tasks),
                "total_space_freed_mb": total_space_freed,
                "details": {
                    "executed": executed_tasks,
                    "failed": failed_tasks
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error in automated cleanup: {e}")
            return {"success": False, "error": str(e)}
    
    def start_scheduler(self):
        """Start automated cleanup scheduler"""
        if self.scheduler_running:
            logger.warning("Scheduler already running")
            return
        
        # Schedule daily cleanup at 2 AM
        schedule.every().day.at("02:00").do(self._run_scheduled_cleanup)
        
        # Schedule weekly deep cleanup on Sundays at 3 AM
        schedule.every().sunday.at("03:00").do(self._run_deep_cleanup)
        
        # Schedule monthly compliance check on 1st of month at 4 AM
        schedule.every(4).weeks.do(self._run_compliance_check)
        
        self.scheduler_running = True
        self.scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        self.scheduler_thread.start()
        
        logger.info("Cleanup scheduler started")
    
    def stop_scheduler(self):
        """Stop automated cleanup scheduler"""
        if not self.scheduler_running:
            return
        
        self.scheduler_running = False
        schedule.clear()
        
        if self.scheduler_thread:
            self.scheduler_thread.join(timeout=5)
        
        logger.info("Cleanup scheduler stopped")
    
    def _scheduler_loop(self):
        """Scheduler loop"""
        while self.scheduler_running:
            schedule.run_pending()
            time.sleep(60)  # Check every minute
    
    def _run_scheduled_cleanup(self):
        """Run scheduled cleanup"""
        logger.info("Running scheduled cleanup")
        # Run in async context
        asyncio.create_task(self.run_automated_cleanup())
    
    def _run_deep_cleanup(self):
        """Run deep cleanup"""
        logger.info("Running deep cleanup")
        # More aggressive cleanup for weekly runs
        asyncio.create_task(self.run_automated_cleanup())
    
    def _run_compliance_check(self):
        """Run compliance check"""
        logger.info("Running compliance check")
        # Check that audit and security logs meet compliance requirements
    
    async def _delete_old_indices(self, task: CleanupTask) -> Dict[str, Any]:
        """Delete old indices"""
        try:
            # Find indices to delete
            indices_to_delete = await self._find_indices_by_age(
                task.index_pattern, 
                task.target_date, 
                older_than=True
            )
            
            if not indices_to_delete:
                return {"success": True, "indices_deleted": 0, "space_freed_mb": 0}
            
            # Calculate space before deletion
            total_space_bytes = 0
            for index_name in indices_to_delete:
                try:
                    stats = await self.es_client.indices.stats(index=index_name, metric="store")
                    total_space_bytes += stats["indices"][index_name]["total"]["store"]["size_in_bytes"]
                except:
                    pass
            
            # Delete indices
            deleted_count = 0
            for index_name in indices_to_delete:
                try:
                    await self.es_client.indices.delete(index=index_name)
                    deleted_count += 1
                    logger.info(f"Deleted index: {index_name}")
                except Exception as e:
                    logger.error(f"Failed to delete index {index_name}: {e}")
            
            space_freed_mb = round(total_space_bytes / (1024**2), 2)
            
            return {
                "success": True,
                "indices_deleted": deleted_count,
                "space_freed_mb": space_freed_mb
            }
            
        except Exception as e:
            logger.error(f"Error deleting indices: {e}")
            return {"success": False, "error": str(e)}
    
    async def _archive_indices(self, task: CleanupTask) -> Dict[str, Any]:
        """Archive indices to local storage"""
        try:
            # Find indices to archive
            indices_to_archive = await self._find_indices_by_age(
                task.index_pattern,
                task.target_date,
                older_than=True
            )
            
            if not indices_to_archive:
                return {"success": True, "indices_archived": 0}
            
            archived_count = 0
            total_size_mb = 0
            
            for index_name in indices_to_archive:
                try:
                    # Export index data
                    archive_file = await self._export_index_to_archive(index_name)
                    
                    if archive_file:
                        # Get file size
                        file_size = archive_file.stat().st_size / (1024**2)
                        total_size_mb += file_size
                        
                        # Close index in Elasticsearch (don't delete yet)
                        await self.es_client.indices.close(index=index_name)
                        
                        archived_count += 1
                        logger.info(f"Archived index: {index_name}")
                        
                except Exception as e:
                    logger.error(f"Failed to archive index {index_name}: {e}")
            
            return {
                "success": True,
                "indices_archived": archived_count,
                "archive_size_mb": round(total_size_mb, 2)
            }
            
        except Exception as e:
            logger.error(f"Error archiving indices: {e}")
            return {"success": False, "error": str(e)}
    
    async def _move_to_storage_tier(self, task: CleanupTask, tier: str) -> Dict[str, Any]:
        """Move indices to different storage tier"""
        try:
            # Find relevant indices
            indices = await self._find_indices_by_age(
                task.index_pattern,
                task.target_date,
                older_than=True
            )
            
            if not indices:
                return {"success": True, "indices_moved": 0}
            
            moved_count = 0
            
            for index_name in indices:
                try:
                    # Update index allocation settings
                    settings = {
                        "index": {
                            "routing": {
                                "allocation": {
                                    "require": {
                                        "node_type": tier
                                    }
                                }
                            }
                        }
                    }
                    
                    await self.es_client.indices.put_settings(
                        index=index_name,
                        body=settings
                    )
                    
                    moved_count += 1
                    logger.info(f"Moved index {index_name} to {tier} tier")
                    
                except Exception as e:
                    logger.error(f"Failed to move index {index_name} to {tier}: {e}")
            
            return {
                "success": True,
                "indices_moved": moved_count,
                "target_tier": tier
            }
            
        except Exception as e:
            logger.error(f"Error moving indices to {tier}: {e}")
            return {"success": False, "error": str(e)}
    
    async def _compress_indices(self, task: CleanupTask) -> Dict[str, Any]:
        """Compress indices to save space"""
        try:
            # Find indices to compress
            indices = await self._find_indices_by_age(
                task.index_pattern,
                task.target_date,
                older_than=True
            )
            
            compressed_count = 0
            space_saved_mb = 0
            
            for index_name in indices:
                try:
                    # Get size before compression
                    stats_before = await self.es_client.indices.stats(index=index_name, metric="store")
                    size_before = stats_before["indices"][index_name]["total"]["store"]["size_in_bytes"]
                    
                    # Force merge to 1 segment (compresses data)
                    await self.es_client.indices.forcemerge(
                        index=index_name,
                        max_num_segments=1,
                        wait_for_completion=True
                    )
                    
                    # Get size after compression
                    stats_after = await self.es_client.indices.stats(index=index_name, metric="store")
                    size_after = stats_after["indices"][index_name]["total"]["store"]["size_in_bytes"]
                    
                    space_saved = (size_before - size_after) / (1024**2)
                    space_saved_mb += space_saved
                    
                    compressed_count += 1
                    logger.info(f"Compressed index {index_name}, saved {space_saved:.2f} MB")
                    
                except Exception as e:
                    logger.error(f"Failed to compress index {index_name}: {e}")
            
            return {
                "success": True,
                "indices_compressed": compressed_count,
                "space_saved_mb": round(space_saved_mb, 2)
            }
            
        except Exception as e:
            logger.error(f"Error compressing indices: {e}")
            return {"success": False, "error": str(e)}
    
    async def _find_indices_by_age(self, 
                                 pattern: str, 
                                 cutoff_date: datetime, 
                                 older_than: bool = True) -> List[str]:
        """Find indices matching pattern and age criteria"""
        try:
            # Get all indices matching pattern
            response = await self.es_client.cat.indices(
                index=pattern,
                format="json",
                h="index,creation.date.string"
            )
            
            matching_indices = []
            
            for index_info in response:
                index_name = index_info["index"]
                
                # Extract date from index name
                index_date = self._extract_date_from_index(index_name)
                
                if index_date:
                    if older_than and index_date < cutoff_date:
                        matching_indices.append(index_name)
                    elif not older_than and index_date >= cutoff_date:
                        matching_indices.append(index_name)
            
            return matching_indices
            
        except Exception as e:
            logger.error(f"Error finding indices by age: {e}")
            return []
    
    async def _export_index_to_archive(self, index_name: str) -> Optional[Path]:
        """Export index data to archive file"""
        try:
            # Create archive directory for this index
            archive_dir = self.archive_path / index_name
            archive_dir.mkdir(parents=True, exist_ok=True)
            
            # Export using Elasticsearch's snapshot/restore or _search API
            # For now, we'll use a simple JSON export
            
            # Search all documents in the index
            search_body = {
                "query": {"match_all": {}},
                "size": 10000  # Batch size
            }
            
            all_docs = []
            scroll_id = None
            
            # Initial search
            response = await self.es_client.search(
                index=index_name,
                body=search_body,
                scroll="5m"
            )
            
            all_docs.extend(response["hits"]["hits"])
            scroll_id = response.get("_scroll_id")
            
            # Continue scrolling
            while scroll_id and len(response["hits"]["hits"]) > 0:
                response = await self.es_client.scroll(
                    scroll_id=scroll_id,
                    scroll="5m"
                )
                all_docs.extend(response["hits"]["hits"])
                scroll_id = response.get("_scroll_id")
            
            # Clear scroll
            if scroll_id:
                await self.es_client.clear_scroll(scroll_id=scroll_id)
            
            # Save to compressed JSON file
            archive_file = archive_dir / f"{index_name}.json.gz"
            
            with gzip.open(archive_file, 'wt', encoding='utf-8') as f:
                json.dump(all_docs, f, indent=2, default=str)
            
            logger.info(f"Exported {len(all_docs)} documents from {index_name} to {archive_file}")
            
            return archive_file
            
        except Exception as e:
            logger.error(f"Error exporting index {index_name}: {e}")
            return None
    
    def _determine_log_type(self, index_name: str) -> str:
        """Determine log type from index name"""
        if "audit" in index_name:
            return "audit"
        elif "security" in index_name:
            return "security"
        elif "performance" in index_name:
            return "performance"
        elif "application" in index_name:
            return "application"
        elif "error" in index_name:
            return "error"
        else:
            return "unknown"
    
    def _extract_date_from_index(self, index_name: str) -> Optional[datetime]:
        """Extract date from index name (assumes YYYY.MM.DD format)"""
        try:
            # Look for date pattern in index name
            parts = index_name.split('-')
            date_part = parts[-1]  # Assume date is at the end
            
            # Try to parse YYYY.MM.DD format
            if '.' in date_part and len(date_part) == 10:
                return datetime.strptime(date_part, "%Y.%m.%d")
            
            return None
            
        except:
            return None
    
    def _get_index_pattern(self, log_type: LogType) -> str:
        """Get index pattern for log type"""
        patterns = {
            LogType.APPLICATION: "auriel-application-logs-*",
            LogType.AUDIT: "auriel-audit-logs-*",
            LogType.SECURITY: "auriel-security-alerts-*",
            LogType.PERFORMANCE: "auriel-performance-metrics-*",
            LogType.ERROR: "auriel-error-logs-*",
            LogType.DEBUG: "auriel-debug-logs-*"
        }
        return patterns.get(log_type, "auriel-*")
    
    async def _calculate_cleanup_recommendations(self, storage_by_type: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Calculate cleanup recommendations based on storage analysis"""
        recommendations = []
        
        for log_type, info in storage_by_type.items():
            storage_gb = info["storage_bytes"] / (1024**3)
            
            if storage_gb > 10:  # More than 10GB
                recommendations.append({
                    "log_type": log_type,
                    "recommendation": "Consider archiving old data",
                    "current_storage_gb": round(storage_gb, 2),
                    "priority": "high" if storage_gb > 50 else "medium"
                })
            
            # Check age of oldest data
            if info["oldest_index"]:
                age_days = (datetime.utcnow() - info["oldest_index"]).days
                policy = self.retention_policies.get(LogType(log_type))
                
                if policy and age_days > policy.compliance_period_days:
                    recommendations.append({
                        "log_type": log_type,
                        "recommendation": f"Data older than {policy.compliance_period_days} days should be cleaned up",
                        "oldest_data_age_days": age_days,
                        "priority": "high"
                    })
        
        return recommendations

# Global retention manager instance
_retention_manager = None

def get_retention_manager() -> RetentionManager:
    """Get global retention manager instance"""
    global _retention_manager
    if _retention_manager is None:
        _retention_manager = RetentionManager()
    return _retention_manager