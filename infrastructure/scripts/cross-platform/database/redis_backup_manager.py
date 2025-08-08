#!/usr/bin/env python3
"""
Redis Backup and Persistence Manager for Auriel AI
Handles automated backups, point-in-time recovery, and data persistence
"""

import os
import json
import logging
import shutil
import subprocess
import time
import gzip
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path
import redis
import argparse

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class RedisBackupManager:
    """Manage Redis backups and persistence for Auriel AI cluster"""
    
    REDIS_INSTANCES = {
        "master": {"host": "localhost", "port": 6379, "priority": "critical"},
        "video": {"host": "localhost", "port": 6380, "priority": "high"},
        "ai": {"host": "localhost", "port": 6381, "priority": "high"},
        "session": {"host": "localhost", "port": 6382, "priority": "medium"}
    }
    
    def __init__(self, 
                 password: str = "AurielRedis2024",
                 backup_dir: str = "/var/backups/redis",
                 retention_days: int = 30):
        self.password = password
        self.backup_dir = Path(backup_dir)
        self.retention_days = retention_days
        self.connections = {}
        
        # Create backup directory
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize connections
        self._initialize_connections()
    
    def _initialize_connections(self):
        """Initialize Redis connections for all instances"""
        for instance_name, config in self.REDIS_INSTANCES.items():
            try:
                connection = redis.Redis(
                    host=config["host"],
                    port=config["port"],
                    password=self.password,
                    decode_responses=False,  # Keep binary for backups
                    socket_connect_timeout=10,
                    socket_timeout=10,
                    retry_on_timeout=True
                )
                # Test connection
                connection.ping()
                self.connections[instance_name] = connection
                logger.info(f"Connected to Redis {instance_name} for backup")
            except Exception as e:
                logger.error(f"Failed to connect to Redis {instance_name}: {e}")
                self.connections[instance_name] = None
    
    def create_rdb_backup(self, instance_name: str) -> Optional[str]:
        """Create RDB backup for a Redis instance"""
        connection = self.connections.get(instance_name)
        if not connection:
            logger.error(f"No connection available for {instance_name}")
            return None
        
        try:
            # Trigger BGSAVE
            logger.info(f"Starting background save for {instance_name}")
            connection.bgsave()
            
            # Wait for BGSAVE to complete
            while connection.lastsave() == connection.lastsave():
                time.sleep(1)
                # Check if BGSAVE is still running
                info = connection.info()
                if info.get('rdb_bgsave_in_progress', 0) == 0:
                    break
            
            # Get last save time to verify
            last_save = connection.lastsave()
            logger.info(f"Background save completed for {instance_name} at {last_save}")
            
            # Copy RDB file from container
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"{instance_name}_dump_{timestamp}.rdb"
            backup_path = self.backup_dir / backup_filename
            
            # Use docker cp to get RDB file
            config = self.REDIS_INSTANCES[instance_name]
            container_name = f"auriel-redis-{instance_name}" if instance_name != "master" else "auriel-redis"
            
            try:
                subprocess.run([
                    "docker", "cp", 
                    f"{container_name}:/data/dump.rdb" if instance_name == "master" else f"{container_name}:/data/{instance_name}-cache.rdb",
                    str(backup_path)
                ], check=True, capture_output=True, text=True)
                
                # Compress backup
                compressed_path = f"{backup_path}.gz"
                with open(backup_path, 'rb') as f_in:
                    with gzip.open(compressed_path, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                
                # Remove uncompressed file
                backup_path.unlink()
                
                logger.info(f"RDB backup created: {compressed_path}")
                return compressed_path
                
            except subprocess.CalledProcessError as e:
                logger.error(f"Failed to copy RDB file for {instance_name}: {e}")
                return None
            
        except Exception as e:
            logger.error(f"Failed to create RDB backup for {instance_name}: {e}")
            return None
    
    def create_aof_backup(self, instance_name: str) -> Optional[str]:
        """Create AOF backup for a Redis instance"""
        connection = self.connections.get(instance_name)
        if not connection:
            logger.error(f"No connection available for {instance_name}")
            return None
        
        try:
            # Check if AOF is enabled
            info = connection.info()
            if not info.get('aof_enabled', False):
                logger.warning(f"AOF not enabled for {instance_name}")
                return None
            
            # Trigger AOF rewrite
            logger.info(f"Starting AOF rewrite for {instance_name}")
            connection.bgrewriteaof()
            
            # Wait for rewrite to complete
            while True:
                info = connection.info()
                if info.get('aof_rewrite_in_progress', 0) == 0:
                    break
                time.sleep(1)
            
            # Copy AOF file from container
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"{instance_name}_appendonly_{timestamp}.aof"
            backup_path = self.backup_dir / backup_filename
            
            # Use docker cp to get AOF file
            container_name = f"auriel-redis-{instance_name}" if instance_name != "master" else "auriel-redis"
            aof_filename = f"{instance_name}-cache.aof" if instance_name != "master" else "appendonly.aof"
            
            try:
                subprocess.run([
                    "docker", "cp", 
                    f"{container_name}:/data/{aof_filename}",
                    str(backup_path)
                ], check=True, capture_output=True, text=True)
                
                # Compress backup
                compressed_path = f"{backup_path}.gz"
                with open(backup_path, 'rb') as f_in:
                    with gzip.open(compressed_path, 'wb') as f_out:
                        shutil.copyfileobj(f_in, f_out)
                
                # Remove uncompressed file
                backup_path.unlink()
                
                logger.info(f"AOF backup created: {compressed_path}")
                return compressed_path
                
            except subprocess.CalledProcessError as e:
                logger.error(f"Failed to copy AOF file for {instance_name}: {e}")
                return None
            
        except Exception as e:
            logger.error(f"Failed to create AOF backup for {instance_name}: {e}")
            return None
    
    def create_logical_backup(self, instance_name: str) -> Optional[str]:
        """Create logical backup using Redis DUMP commands"""
        connection = self.connections.get(instance_name)
        if not connection:
            logger.error(f"No connection available for {instance_name}")
            return None
        
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_filename = f"{instance_name}_logical_{timestamp}.json"
            backup_path = self.backup_dir / backup_filename
            
            # Get all keys
            keys = connection.keys("*")
            backup_data = {
                "instance": instance_name,
                "timestamp": timestamp,
                "total_keys": len(keys),
                "data": {}
            }
            
            logger.info(f"Creating logical backup for {instance_name} ({len(keys)} keys)")
            
            # Backup each key with its data and TTL
            for key in keys:
                try:
                    # Get key type
                    key_type = connection.type(key).decode('utf-8')
                    ttl = connection.ttl(key)
                    
                    # Get value based on type
                    if key_type == 'string':
                        value = connection.get(key)
                        if isinstance(value, bytes):
                            try:
                                value = value.decode('utf-8')
                            except UnicodeDecodeError:
                                value = value.hex()  # Store as hex if not UTF-8
                    elif key_type == 'hash':
                        value = connection.hgetall(key)
                        value = {k.decode('utf-8') if isinstance(k, bytes) else k: 
                                v.decode('utf-8') if isinstance(v, bytes) else v 
                                for k, v in value.items()}
                    elif key_type == 'list':
                        value = [item.decode('utf-8') if isinstance(item, bytes) else item 
                                for item in connection.lrange(key, 0, -1)]
                    elif key_type == 'set':
                        value = [item.decode('utf-8') if isinstance(item, bytes) else item 
                                for item in connection.smembers(key)]
                    elif key_type == 'zset':
                        value = [(member.decode('utf-8') if isinstance(member, bytes) else member, score) 
                                for member, score in connection.zrange(key, 0, -1, withscores=True)]
                    else:
                        value = f"<unsupported_type:{key_type}>"
                    
                    backup_data["data"][key.decode('utf-8') if isinstance(key, bytes) else key] = {
                        "type": key_type,
                        "value": value,
                        "ttl": ttl
                    }
                    
                except Exception as e:
                    logger.warning(f"Failed to backup key {key}: {e}")
                    continue
            
            # Save backup
            with open(backup_path, 'w') as f:
                json.dump(backup_data, f, indent=2, default=str)
            
            # Compress backup
            compressed_path = f"{backup_path}.gz"
            with open(backup_path, 'rb') as f_in:
                with gzip.open(compressed_path, 'wb') as f_out:
                    shutil.copyfileobj(f_in, f_out)
            
            # Remove uncompressed file
            backup_path.unlink()
            
            logger.info(f"Logical backup created: {compressed_path}")
            return compressed_path
            
        except Exception as e:
            logger.error(f"Failed to create logical backup for {instance_name}: {e}")
            return None
    
    def backup_all_instances(self, backup_type: str = "all") -> Dict[str, List[str]]:
        """Backup all Redis instances"""
        results = {}
        
        for instance_name in self.REDIS_INSTANCES.keys():
            results[instance_name] = []
            
            if backup_type in ["all", "rdb"]:
                rdb_backup = self.create_rdb_backup(instance_name)
                if rdb_backup:
                    results[instance_name].append(rdb_backup)
            
            if backup_type in ["all", "aof"]:
                aof_backup = self.create_aof_backup(instance_name)
                if aof_backup:
                    results[instance_name].append(aof_backup)
            
            if backup_type in ["all", "logical"]:
                logical_backup = self.create_logical_backup(instance_name)
                if logical_backup:
                    results[instance_name].append(logical_backup)
        
        return results
    
    def cleanup_old_backups(self):
        """Remove backups older than retention period"""
        cutoff_date = datetime.now() - timedelta(days=self.retention_days)
        removed_count = 0
        
        for backup_file in self.backup_dir.glob("*.gz"):
            if backup_file.stat().st_mtime < cutoff_date.timestamp():
                try:
                    backup_file.unlink()
                    removed_count += 1
                    logger.info(f"Removed old backup: {backup_file}")
                except Exception as e:
                    logger.error(f"Failed to remove {backup_file}: {e}")
        
        logger.info(f"Cleanup completed: {removed_count} old backups removed")
    
    def restore_from_logical_backup(self, instance_name: str, backup_file: str) -> bool:
        """Restore Redis instance from logical backup"""
        connection = self.connections.get(instance_name)
        if not connection:
            logger.error(f"No connection available for {instance_name}")
            return False
        
        try:
            # Load backup data
            if backup_file.endswith('.gz'):
                with gzip.open(backup_file, 'rt') as f:
                    backup_data = json.load(f)
            else:
                with open(backup_file, 'r') as f:
                    backup_data = json.load(f)
            
            logger.info(f"Restoring {backup_data['total_keys']} keys to {instance_name}")
            
            # Restore each key
            restored_count = 0
            for key, key_data in backup_data["data"].items():
                try:
                    key_type = key_data["type"]
                    value = key_data["value"]
                    ttl = key_data["ttl"]
                    
                    # Set value based on type
                    if key_type == 'string':
                        connection.set(key, value)
                    elif key_type == 'hash':
                        connection.hset(key, mapping=value)
                    elif key_type == 'list':
                        connection.delete(key)  # Clear existing
                        if value:
                            connection.lpush(key, *reversed(value))
                    elif key_type == 'set':
                        connection.delete(key)  # Clear existing
                        if value:
                            connection.sadd(key, *value)
                    elif key_type == 'zset':
                        connection.delete(key)  # Clear existing
                        if value:
                            for member, score in value:
                                connection.zadd(key, {member: score})
                    
                    # Set TTL if it was set
                    if ttl > 0:
                        connection.expire(key, ttl)
                    
                    restored_count += 1
                    
                except Exception as e:
                    logger.warning(f"Failed to restore key {key}: {e}")
                    continue
            
            logger.info(f"Restore completed: {restored_count} keys restored to {instance_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to restore from backup {backup_file}: {e}")
            return False
    
    def list_backups(self) -> Dict[str, List[Dict[str, Any]]]:
        """List all available backups"""
        backups = {}
        
        for backup_file in sorted(self.backup_dir.glob("*.gz")):
            # Parse filename to get instance and type
            parts = backup_file.stem.split('_')
            if len(parts) >= 3:
                instance_name = parts[0]
                backup_type = parts[1]
                timestamp = '_'.join(parts[2:])
                
                if instance_name not in backups:
                    backups[instance_name] = []
                
                backups[instance_name].append({
                    "file": str(backup_file),
                    "type": backup_type,
                    "timestamp": timestamp,
                    "size": backup_file.stat().st_size,
                    "created": datetime.fromtimestamp(backup_file.stat().st_mtime).isoformat()
                })
        
        return backups
    
    def schedule_backups(self, interval_hours: int = 6):
        """Schedule periodic backups"""
        logger.info(f"Starting scheduled backups every {interval_hours} hours")
        
        while True:
            try:
                logger.info("Starting scheduled backup cycle")
                results = self.backup_all_instances("all")
                
                total_backups = sum(len(backups) for backups in results.values())
                logger.info(f"Backup cycle completed: {total_backups} backups created")
                
                # Cleanup old backups
                self.cleanup_old_backups()
                
                # Wait for next cycle
                time.sleep(interval_hours * 3600)
                
            except KeyboardInterrupt:
                logger.info("Scheduled backups stopped by user")
                break
            except Exception as e:
                logger.error(f"Error in backup cycle: {e}")
                time.sleep(300)  # Wait 5 minutes before retry

def main():
    parser = argparse.ArgumentParser(description="Redis Backup Manager for Auriel AI")
    parser.add_argument("--password", default="AurielRedis2024", help="Redis password")
    parser.add_argument("--backup-dir", default="/var/backups/redis", help="Backup directory")
    parser.add_argument("--retention-days", type=int, default=30, help="Backup retention period")
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Backup command
    backup_parser = subparsers.add_parser("backup", help="Create backups")
    backup_parser.add_argument("--type", choices=["all", "rdb", "aof", "logical"], default="all", help="Backup type")
    backup_parser.add_argument("--instance", help="Specific instance to backup")
    
    # Restore command
    restore_parser = subparsers.add_parser("restore", help="Restore from backup")
    restore_parser.add_argument("instance", help="Instance to restore")
    restore_parser.add_argument("backup_file", help="Backup file to restore from")
    
    # List command
    subparsers.add_parser("list", help="List available backups")
    
    # Cleanup command
    subparsers.add_parser("cleanup", help="Remove old backups")
    
    # Schedule command
    schedule_parser = subparsers.add_parser("schedule", help="Start scheduled backups")
    schedule_parser.add_argument("--interval", type=int, default=6, help="Backup interval in hours")
    
    args = parser.parse_args()
    
    manager = RedisBackupManager(
        password=args.password,
        backup_dir=args.backup_dir,
        retention_days=args.retention_days
    )
    
    if args.command == "backup":
        if args.instance:
            if args.type == "rdb":
                result = manager.create_rdb_backup(args.instance)
            elif args.type == "aof":
                result = manager.create_aof_backup(args.instance)
            elif args.type == "logical":
                result = manager.create_logical_backup(args.instance)
            else:
                results = {}
                results[args.instance] = []
                if args.type in ["all", "rdb"]:
                    rdb = manager.create_rdb_backup(args.instance)
                    if rdb: results[args.instance].append(rdb)
                if args.type in ["all", "aof"]:
                    aof = manager.create_aof_backup(args.instance)
                    if aof: results[args.instance].append(aof)
                if args.type in ["all", "logical"]:
                    logical = manager.create_logical_backup(args.instance)
                    if logical: results[args.instance].append(logical)
                print(json.dumps(results, indent=2))
        else:
            results = manager.backup_all_instances(args.type)
            print(json.dumps(results, indent=2))
    
    elif args.command == "restore":
        result = manager.restore_from_logical_backup(args.instance, args.backup_file)
        print(f"Restore {'successful' if result else 'failed'}")
    
    elif args.command == "list":
        backups = manager.list_backups()
        print(json.dumps(backups, indent=2))
    
    elif args.command == "cleanup":
        manager.cleanup_old_backups()
    
    elif args.command == "schedule":
        manager.schedule_backups(args.interval)
    
    else:
        parser.print_help()

if __name__ == "__main__":
    main()