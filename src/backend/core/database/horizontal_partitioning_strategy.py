"""
Auriel AI - Horizontal Partitioning Strategy
Enterprise-grade database sharding and partitioning system for high-volume tables.

Implements comprehensive partitioning strategies including:
- User-based horizontal sharding
- Time-based partitioning with automatic maintenance
- Content-based partitioning for platform-specific data
- Hybrid sharding (hash + range) for maximum scalability
"""

import asyncio
import hashlib
import json
import logging
from datetime import datetime, timedelta
from enum import Enum
from typing import Dict, List, Optional, Tuple, Any, Union
from dataclasses import dataclass, asdict
from collections import defaultdict

import asyncpg
import redis.asyncio as redis
from sqlalchemy import create_engine, text, MetaData, Table, Column, Integer, String, DateTime, Boolean
from sqlalchemy.ext.asyncio import create_async_engine


class PartitionType(Enum):
    """Partition strategy types."""
    HASH_USER = "hash_user"
    HASH_CONTENT = "hash_content"
    RANGE_TIME = "range_time"
    HYBRID_HASH_TIME = "hybrid_hash_time"
    LIST_PLATFORM = "list_platform"


class ShardStatus(Enum):
    """Shard operational status."""
    ACTIVE = "active"
    READ_ONLY = "read_only"
    MAINTENANCE = "maintenance"
    OFFLINE = "offline"
    REBALANCING = "rebalancing"


@dataclass
class PartitionConfig:
    """Configuration for a partitioned table."""
    table_name: str
    partition_type: PartitionType
    partition_key: str
    shard_count: int = 4
    time_interval: str = "monthly"  # daily, weekly, monthly, yearly
    platform_list: Optional[List[str]] = None
    retention_days: int = 365
    auto_maintenance: bool = True
    compression_after_days: int = 30
    archive_after_days: int = 90


@dataclass
class ShardInfo:
    """Information about a database shard."""
    shard_id: int
    shard_name: str
    host: str
    port: int
    database: str
    status: ShardStatus
    connection_pool_size: int = 25
    max_connections: int = 100
    current_connections: int = 0
    storage_size_mb: int = 0
    row_count: int = 0
    last_health_check: Optional[datetime] = None


@dataclass
class PartitionMetrics:
    """Metrics for partition performance."""
    partition_name: str
    table_name: str
    shard_id: int
    row_count: int
    size_mb: int
    avg_query_time_ms: float
    read_ops_per_sec: float
    write_ops_per_sec: float
    cache_hit_ratio: float
    last_maintenance: Optional[datetime]
    needs_rebalancing: bool = False


class HorizontalPartitioningStrategy:
    """
    Comprehensive horizontal partitioning strategy manager.
    
    Handles all aspects of database sharding and partitioning including:
    - Partition strategy design and implementation
    - Shard routing and load balancing
    - Automatic maintenance and optimization
    - Performance monitoring and alerting
    """
    
    def __init__(self, redis_client: redis.Redis = None):
        self.logger = logging.getLogger(__name__)
        self.redis_client = redis_client
        
        # Configuration
        self.partition_configs: Dict[str, PartitionConfig] = {}
        self.shard_info: Dict[int, ShardInfo] = {}
        self.partition_metrics: Dict[str, PartitionMetrics] = {}
        
        # Connection pools for each shard
        self.shard_connections: Dict[int, asyncpg.Pool] = {}
        
        # Caching
        self.shard_routing_cache: Dict[str, int] = {}
        self.partition_stats_cache: Dict[str, Dict] = {}
        self.cache_ttl = 300  # 5 minutes
        
        # Initialize high-volume table configurations
        self._initialize_default_configs()
    
    def _initialize_default_configs(self):
        """Initialize default partitioning configurations for high-volume tables."""
        
        # Time-series tables with hybrid partitioning (hash + time)
        high_volume_time_series = [
            "system_metrics", "clip_performance", "video_analytics_events",
            "api_request_logs", "user_activity_logs", "aggregated_metrics"
        ]
        
        for table in high_volume_time_series:
            self.partition_configs[table] = PartitionConfig(
                table_name=table,
                partition_type=PartitionType.HYBRID_HASH_TIME,
                partition_key="user_id,timestamp",
                shard_count=4,
                time_interval="daily" if "events" in table else "weekly",
                retention_days=90 if "events" in table else 365,
                compression_after_days=7 if "events" in table else 30,
                archive_after_days=30 if "events" in table else 90
            )
        
        # Core processing tables with user-based sharding
        user_based_tables = [
            "jobs", "processing_jobs", "analysis_results", "ai_analysis",
            "generated_clips", "video_segments", "scene_analysis",
            "audio_analysis", "motion_analysis"
        ]
        
        for table in user_based_tables:
            self.partition_configs[table] = PartitionConfig(
                table_name=table,
                partition_type=PartitionType.HASH_USER,
                partition_key="user_id",
                shard_count=4,
                retention_days=365,
                compression_after_days=30,
                archive_after_days=180
            )
        
        # User data tables with user-based sharding
        user_data_tables = [
            "videos", "video_projects", "user_feedback", 
            "training_videos", "external_metrics"
        ]
        
        for table in user_data_tables:
            self.partition_configs[table] = PartitionConfig(
                table_name=table,
                partition_type=PartitionType.HASH_USER,
                partition_key="user_id",
                shard_count=4,
                retention_days=730,  # 2 years for user data
                compression_after_days=90,
                archive_after_days=365
            )
        
        # Platform-specific tables with list partitioning
        platform_tables = ["pattern_library", "pattern_instances"]
        
        for table in platform_tables:
            self.partition_configs[table] = PartitionConfig(
                table_name=table,
                partition_type=PartitionType.LIST_PLATFORM,
                partition_key="platform",
                platform_list=["youtube", "tiktok", "instagram", "general"],
                retention_days=365,
                compression_after_days=60
            )
    
    async def initialize_shards(self, shard_configs: List[Dict]):
        """Initialize shard connections and metadata."""
        try:
            for config in shard_configs:
                shard_id = config["shard_id"]
                shard_info = ShardInfo(
                    shard_id=shard_id,
                    shard_name=config["shard_name"],
                    host=config["host"],
                    port=config["port"],
                    database=config["database"],
                    status=ShardStatus.ACTIVE,
                    connection_pool_size=config.get("pool_size", 25),
                    max_connections=config.get("max_connections", 100)
                )
                
                # Create connection pool
                pool = await asyncpg.create_pool(
                    host=shard_info.host,
                    port=shard_info.port,
                    database=shard_info.database,
                    user=config.get("user", "postgres"),
                    password=config.get("password", ""),
                    min_size=5,
                    max_size=shard_info.connection_pool_size,
                    command_timeout=60
                )
                
                self.shard_connections[shard_id] = pool
                self.shard_info[shard_id] = shard_info
                
                self.logger.info(f"Initialized shard {shard_id}: {shard_info.shard_name}")
            
            # Perform initial health checks
            await self._perform_health_checks()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to initialize shards: {e}")
            return False
    
    def calculate_shard_key(self, partition_key_value: Union[str, int, Dict], 
                           partition_type: PartitionType, 
                           shard_count: int = 4) -> int:
        """Calculate shard key based on partition strategy."""
        
        if partition_type == PartitionType.HASH_USER:
            # Hash-based sharding by user_id
            if isinstance(partition_key_value, dict):
                user_id = str(partition_key_value.get("user_id", ""))
            else:
                user_id = str(partition_key_value)
            
            # Use consistent hashing
            hash_value = hashlib.md5(user_id.encode()).hexdigest()
            return int(hash_value, 16) % shard_count
        
        elif partition_type == PartitionType.HASH_CONTENT:
            # Hash-based sharding by content identifier
            if isinstance(partition_key_value, dict):
                content_id = str(partition_key_value.get("content_id", ""))
            else:
                content_id = str(partition_key_value)
            
            hash_value = hashlib.md5(content_id.encode()).hexdigest()
            return int(hash_value, 16) % shard_count
        
        elif partition_type == PartitionType.HYBRID_HASH_TIME:
            # Hybrid: hash by user, then partition by time
            if isinstance(partition_key_value, dict):
                user_id = str(partition_key_value.get("user_id", ""))
            else:
                user_id = str(partition_key_value)
            
            hash_value = hashlib.md5(user_id.encode()).hexdigest()
            return int(hash_value, 16) % shard_count
        
        elif partition_type == PartitionType.LIST_PLATFORM:
            # Platform-based partitioning
            if isinstance(partition_key_value, dict):
                platform = partition_key_value.get("platform", "general")
            else:
                platform = str(partition_key_value)
            
            platform_map = {
                "youtube": 0,
                "tiktok": 1, 
                "instagram": 2,
                "general": 3
            }
            return platform_map.get(platform.lower(), 3)
        
        # Default fallback
        return 0
    
    def get_partition_name(self, table_name: str, 
                          partition_key_value: Union[str, int, Dict], 
                          timestamp: Optional[datetime] = None) -> str:
        """Generate partition name based on partitioning strategy."""
        
        config = self.partition_configs.get(table_name)
        if not config:
            return table_name
        
        shard_key = self.calculate_shard_key(
            partition_key_value,
            config.partition_type,
            config.shard_count
        )
        
        if config.partition_type == PartitionType.RANGE_TIME or \
           config.partition_type == PartitionType.HYBRID_HASH_TIME:
            
            if not timestamp:
                timestamp = datetime.utcnow()
            
            if config.time_interval == "daily":
                time_suffix = timestamp.strftime("%Y_%m_%d")
            elif config.time_interval == "weekly":
                # Week of year
                time_suffix = f"{timestamp.year}_w{timestamp.isocalendar()[1]:02d}"
            elif config.time_interval == "monthly":
                time_suffix = timestamp.strftime("%Y_%m")
            else:  # yearly
                time_suffix = timestamp.strftime("%Y")
            
            if config.partition_type == PartitionType.HYBRID_HASH_TIME:
                return f"{table_name}_h{shard_key}_{time_suffix}"
            else:
                return f"{table_name}_{time_suffix}"
        
        elif config.partition_type == PartitionType.LIST_PLATFORM:
            if isinstance(partition_key_value, dict):
                platform = partition_key_value.get("platform", "general")
            else:
                platform = str(partition_key_value)
            return f"{table_name}_{platform.lower()}"
        
        else:
            # Hash-based partitioning
            return f"{table_name}_shard_{shard_key}"
    
    async def create_partition_ddl(self, table_name: str) -> List[str]:
        """Generate DDL statements for creating partitions."""
        
        config = self.partition_configs.get(table_name)
        if not config:
            return []
        
        ddl_statements = []
        
        # Main partitioned table DDL
        if config.partition_type == PartitionType.HASH_USER:
            ddl_statements.append(f"""
                -- Convert {table_name} to hash partitioned table
                CREATE TABLE {table_name}_new (LIKE {table_name} INCLUDING ALL)
                    PARTITION BY HASH ({config.partition_key});
            """)
            
            # Create hash partitions
            for i in range(config.shard_count):
                ddl_statements.append(f"""
                    CREATE TABLE {table_name}_shard_{i} PARTITION OF {table_name}_new
                        FOR VALUES WITH (modulus {config.shard_count}, remainder {i});
                """)
        
        elif config.partition_type == PartitionType.RANGE_TIME:
            ddl_statements.append(f"""
                -- Convert {table_name} to range partitioned table
                CREATE TABLE {table_name}_new (LIKE {table_name} INCLUDING ALL)
                    PARTITION BY RANGE (created_at);
            """)
            
            # Create time-based partitions for next 12 periods
            current_date = datetime.utcnow()
            for i in range(12):
                if config.time_interval == "monthly":
                    start_date = current_date.replace(day=1) + timedelta(days=32*i)
                    start_date = start_date.replace(day=1)
                    end_date = (start_date + timedelta(days=32)).replace(day=1)
                    partition_name = f"{table_name}_{start_date.strftime('%Y_%m')}"
                elif config.time_interval == "weekly":
                    start_date = current_date - timedelta(days=current_date.weekday()) + timedelta(weeks=i)
                    end_date = start_date + timedelta(weeks=1)
                    week_num = start_date.isocalendar()[1]
                    partition_name = f"{table_name}_{start_date.year}_w{week_num:02d}"
                else:  # daily
                    start_date = current_date.date() + timedelta(days=i)
                    end_date = start_date + timedelta(days=1)
                    partition_name = f"{table_name}_{start_date.strftime('%Y_%m_%d')}"
                
                ddl_statements.append(f"""
                    CREATE TABLE {partition_name} PARTITION OF {table_name}_new
                        FOR VALUES FROM ('{start_date}') TO ('{end_date}');
                """)
        
        elif config.partition_type == PartitionType.HYBRID_HASH_TIME:
            ddl_statements.append(f"""
                -- Convert {table_name} to hybrid partitioned table
                CREATE TABLE {table_name}_new (LIKE {table_name} INCLUDING ALL)
                    PARTITION BY HASH (user_id);
            """)
            
            # Create hash partitions first
            for i in range(config.shard_count):
                ddl_statements.append(f"""
                    CREATE TABLE {table_name}_h{i} PARTITION OF {table_name}_new
                        FOR VALUES WITH (modulus {config.shard_count}, remainder {i})
                        PARTITION BY RANGE (created_at);
                """)
                
                # Create time partitions within each hash partition
                current_date = datetime.utcnow()
                for j in range(6):  # 6 periods per hash partition
                    if config.time_interval == "monthly":
                        start_date = current_date.replace(day=1) + timedelta(days=32*j)
                        start_date = start_date.replace(day=1)
                        end_date = (start_date + timedelta(days=32)).replace(day=1)
                        time_suffix = start_date.strftime('%Y_%m')
                    elif config.time_interval == "weekly":
                        start_date = current_date - timedelta(days=current_date.weekday()) + timedelta(weeks=j)
                        end_date = start_date + timedelta(weeks=1)
                        week_num = start_date.isocalendar()[1]
                        time_suffix = f"{start_date.year}_w{week_num:02d}"
                    else:  # daily
                        start_date = current_date.date() + timedelta(days=j)
                        end_date = start_date + timedelta(days=1)
                        time_suffix = start_date.strftime('%Y_%m_%d')
                    
                    partition_name = f"{table_name}_h{i}_{time_suffix}"
                    ddl_statements.append(f"""
                        CREATE TABLE {partition_name} PARTITION OF {table_name}_h{i}
                            FOR VALUES FROM ('{start_date}') TO ('{end_date}');
                    """)
        
        elif config.partition_type == PartitionType.LIST_PLATFORM:
            ddl_statements.append(f"""
                -- Convert {table_name} to list partitioned table
                CREATE TABLE {table_name}_new (LIKE {table_name} INCLUDING ALL)
                    PARTITION BY LIST (platform);
            """)
            
            # Create platform partitions
            for platform in config.platform_list or ["youtube", "tiktok", "instagram", "general"]:
                ddl_statements.append(f"""
                    CREATE TABLE {table_name}_{platform} PARTITION OF {table_name}_new
                        FOR VALUES IN ('{platform}');
                """)
        
        # Add indexes to partitions
        ddl_statements.append(f"""
            -- Create indexes on partitioned table
            CREATE INDEX IF NOT EXISTS idx_{table_name}_partition_key 
                ON {table_name}_new ({config.partition_key});
            CREATE INDEX IF NOT EXISTS idx_{table_name}_created_at 
                ON {table_name}_new (created_at);
        """)
        
        # Data migration statement
        ddl_statements.append(f"""
            -- Migrate data from original table
            INSERT INTO {table_name}_new SELECT * FROM {table_name};
            
            -- Rename tables
            ALTER TABLE {table_name} RENAME TO {table_name}_old;
            ALTER TABLE {table_name}_new RENAME TO {table_name};
        """)
        
        return ddl_statements
    
    async def analyze_partition_balance(self) -> Dict[str, Any]:
        """Analyze partition balance and identify rebalancing needs."""
        
        balance_report = {
            "timestamp": datetime.utcnow().isoformat(),
            "tables": {},
            "recommendations": [],
            "overall_health": "good"
        }
        
        try:
            for table_name, config in self.partition_configs.items():
                table_stats = {
                    "partition_type": config.partition_type.value,
                    "shard_count": config.shard_count,
                    "partitions": [],
                    "balance_score": 1.0,
                    "needs_rebalancing": False
                }
                
                # Check each shard's statistics
                shard_sizes = []
                total_rows = 0
                
                for shard_id in range(config.shard_count):
                    if shard_id not in self.shard_connections:
                        continue
                    
                    try:
                        pool = self.shard_connections[shard_id]
                        async with pool.acquire() as conn:
                            # Get partition statistics
                            partition_pattern = f"{table_name}_shard_{shard_id}" if config.partition_type == PartitionType.HASH_USER else f"{table_name}_h{shard_id}%"
                            
                            result = await conn.fetch("""
                                SELECT 
                                    schemaname||'.'||tablename as partition_name,
                                    n_tup_ins + n_tup_upd + n_tup_del as row_count,
                                    pg_total_relation_size(schemaname||'.'||tablename) as size_bytes
                                FROM pg_stat_user_tables 
                                WHERE tablename LIKE $1
                                ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC
                            """, partition_pattern)
                            
                            shard_row_count = sum(row["row_count"] for row in result)
                            shard_size_bytes = sum(row["size_bytes"] for row in result)
                            
                            shard_sizes.append({
                                "shard_id": shard_id,
                                "row_count": shard_row_count,
                                "size_mb": shard_size_bytes / 1024 / 1024,
                                "partitions": len(result)
                            })
                            
                            total_rows += shard_row_count
                    
                    except Exception as e:
                        self.logger.warning(f"Failed to get stats for shard {shard_id}: {e}")
                
                # Calculate balance score
                if shard_sizes and total_rows > 0:
                    avg_rows = total_rows / len(shard_sizes)
                    max_deviation = max(abs(shard["row_count"] - avg_rows) for shard in shard_sizes)
                    balance_score = max(0, 1 - (max_deviation / avg_rows)) if avg_rows > 0 else 1.0
                    
                    table_stats["balance_score"] = round(balance_score, 3)
                    table_stats["partitions"] = shard_sizes
                    table_stats["total_rows"] = total_rows
                    table_stats["avg_rows_per_shard"] = int(avg_rows)
                    
                    # Check if rebalancing is needed
                    if balance_score < 0.7:  # 70% balance threshold
                        table_stats["needs_rebalancing"] = True
                        balance_report["recommendations"].append({
                            "table": table_name,
                            "issue": "uneven_distribution",
                            "balance_score": balance_score,
                            "action": "rebalance_shards",
                            "priority": "high" if balance_score < 0.5 else "medium"
                        })
                
                balance_report["tables"][table_name] = table_stats
            
            # Overall health assessment
            avg_balance = sum(
                stats.get("balance_score", 1.0) 
                for stats in balance_report["tables"].values()
            ) / len(balance_report["tables"]) if balance_report["tables"] else 1.0
            
            if avg_balance >= 0.8:
                balance_report["overall_health"] = "excellent"
            elif avg_balance >= 0.6:
                balance_report["overall_health"] = "good"
            elif avg_balance >= 0.4:
                balance_report["overall_health"] = "fair"
            else:
                balance_report["overall_health"] = "poor"
            
            # Cache the report
            if self.redis_client:
                await self.redis_client.setex(
                    "partition_balance_report",
                    self.cache_ttl,
                    json.dumps(balance_report, default=str)
                )
            
            return balance_report
            
        except Exception as e:
            self.logger.error(f"Failed to analyze partition balance: {e}")
            balance_report["error"] = str(e)
            return balance_report
    
    async def _perform_health_checks(self):
        """Perform health checks on all shards."""
        
        for shard_id, shard_info in self.shard_info.items():
            try:
                if shard_id not in self.shard_connections:
                    continue
                
                pool = self.shard_connections[shard_id]
                async with pool.acquire() as conn:
                    # Basic connectivity check
                    await conn.fetchval("SELECT 1")
                    
                    # Get connection count
                    current_connections = await conn.fetchval("""
                        SELECT count(*) FROM pg_stat_activity 
                        WHERE state = 'active'
                    """)
                    
                    # Get database size
                    db_size = await conn.fetchval("""
                        SELECT pg_database_size(current_database())
                    """)
                    
                    # Update shard info
                    shard_info.current_connections = current_connections
                    shard_info.storage_size_mb = int(db_size / 1024 / 1024)
                    shard_info.last_health_check = datetime.utcnow()
                    shard_info.status = ShardStatus.ACTIVE
                
                self.logger.debug(f"Health check passed for shard {shard_id}")
                
            except Exception as e:
                self.logger.error(f"Health check failed for shard {shard_id}: {e}")
                shard_info.status = ShardStatus.OFFLINE
    
    async def get_partitioning_statistics(self) -> Dict[str, Any]:
        """Get comprehensive partitioning statistics."""
        
        stats = {
            "timestamp": datetime.utcnow().isoformat(),
            "total_tables": len(self.partition_configs),
            "total_shards": len(self.shard_info),
            "active_shards": len([s for s in self.shard_info.values() if s.status == ShardStatus.ACTIVE]),
            "partition_strategies": {},
            "performance_metrics": {},
            "health_status": "healthy"
        }
        
        # Count partition strategies
        strategy_counts = defaultdict(int)
        for config in self.partition_configs.values():
            strategy_counts[config.partition_type.value] += 1
        stats["partition_strategies"] = dict(strategy_counts)
        
        # Get performance metrics
        try:
            balance_report = await self.analyze_partition_balance()
            stats["performance_metrics"] = {
                "avg_balance_score": sum(
                    table.get("balance_score", 1.0) 
                    for table in balance_report["tables"].values()
                ) / len(balance_report["tables"]) if balance_report["tables"] else 1.0,
                "tables_needing_rebalancing": len([
                    table for table in balance_report["tables"].values()
                    if table.get("needs_rebalancing", False)
                ]),
                "total_recommendations": len(balance_report.get("recommendations", []))
            }
            
            stats["health_status"] = balance_report.get("overall_health", "unknown")
            
        except Exception as e:
            self.logger.error(f"Failed to get performance metrics: {e}")
            stats["performance_metrics"]["error"] = str(e)
        
        return stats
    
    async def cleanup_resources(self):
        """Clean up database connections and resources."""
        try:
            # Close all connection pools
            for shard_id, pool in self.shard_connections.items():
                await pool.close()
                self.logger.info(f"Closed connection pool for shard {shard_id}")
            
            self.shard_connections.clear()
            
            # Clear caches
            self.shard_routing_cache.clear()
            self.partition_stats_cache.clear()
            
            self.logger.info("Successfully cleaned up partitioning strategy resources")
            
        except Exception as e:
            self.logger.error(f"Error during cleanup: {e}")


# Example usage and testing
async def main():
    """Example usage of the horizontal partitioning strategy."""
    
    # Initialize logging
    logging.basicConfig(level=logging.INFO)
    
    # Initialize Redis client
    redis_client = redis.from_url("redis://localhost:6379")
    
    # Create partitioning strategy
    partitioning = HorizontalPartitioningStrategy(redis_client)
    
    # Example shard configuration
    shard_configs = [
        {
            "shard_id": 0,
            "shard_name": "auriel_shard_0",
            "host": "localhost",
            "port": 5432,
            "database": "auriel_ai_shard_0",
            "user": "postgres",
            "password": "password"
        },
        {
            "shard_id": 1,
            "shard_name": "auriel_shard_1", 
            "host": "localhost",
            "port": 5433,
            "database": "auriel_ai_shard_1",
            "user": "postgres",
            "password": "password"
        }
    ]
    
    # Initialize shards
    await partitioning.initialize_shards(shard_configs)
    
    # Test shard key calculation
    test_user_id = "user_123"
    shard_key = partitioning.calculate_shard_key(
        test_user_id, 
        PartitionType.HASH_USER, 
        4
    )
    print(f"User {test_user_id} routes to shard {shard_key}")
    
    # Generate DDL for a table
    ddl_statements = await partitioning.create_partition_ddl("videos")
    print(f"Generated {len(ddl_statements)} DDL statements for videos table")
    
    # Analyze partition balance
    balance_report = await partitioning.analyze_partition_balance()
    print(f"Partition balance: {balance_report['overall_health']}")
    
    # Get statistics
    stats = await partitioning.get_partitioning_statistics()
    print(f"Managing {stats['total_tables']} partitioned tables across {stats['active_shards']} shards")
    
    # Cleanup
    await partitioning.cleanup_resources()


if __name__ == "__main__":
    asyncio.run(main())