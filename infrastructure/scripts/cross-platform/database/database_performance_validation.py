#!/usr/bin/env python3
"""
Auriel AI Database Performance Validation Script
Comprehensive validation of PostgreSQL 8GB + Redis 3-tier cluster
"""

import os
import sys
import json
import time
import redis
import psycopg2
import asyncio
import subprocess
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple, Optional
import statistics

class DatabasePerformanceValidator:
    def __init__(self):
        self.postgres_config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'auriel_ai_db',
            'user': 'postgres',
            'password': os.getenv('DB_PASSWORD', 'AurielPostgres2024!')
        }
        
        self.redis_configs = {
            'video': {'host': 'localhost', 'port': 6380, 'password': 'AurielRedis2024'},
            'ai': {'host': 'localhost', 'port': 6381, 'password': 'AurielRedis2024'},
            'session': {'host': 'localhost', 'port': 6382, 'password': 'AurielRedis2024'}
        }
        
        self.pgbouncer_config = {
            'host': 'localhost',
            'port': 6432,
            'database': 'auriel_ai_db',
            'user': 'postgres',
            'password': os.getenv('DB_PASSWORD', 'AurielPostgres2024!')
        }
        
        self.results = {
            'timestamp': datetime.now().isoformat(),
            'postgres': {},
            'redis': {},
            'pgbouncer': {},
            'performance_tests': {},
            'recommendations': []
        }

    def test_postgres_connection(self) -> Dict:
        """Test PostgreSQL connection and basic configuration"""
        print("🐘 Testing PostgreSQL connection and configuration...")
        try:
            conn = psycopg2.connect(**self.postgres_config)
            cursor = conn.cursor()
            
            # Test basic connection
            cursor.execute("SELECT version(), current_database();")
            version, database = cursor.fetchone()
            
            # Check memory configuration
            cursor.execute("""
                SELECT name, setting, unit 
                FROM pg_settings 
                WHERE name IN ('shared_buffers', 'effective_cache_size', 'work_mem', 'maintenance_work_mem', 'max_connections')
                ORDER BY name;
            """)
            config = dict([(row[0], {'setting': row[1], 'unit': row[2]}) for row in cursor.fetchall()])
            
            # Check if pg_stat_statements is loaded
            cursor.execute("SELECT EXISTS(SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements');")
            pg_stat_statements = cursor.fetchone()[0]
            
            # Test performance
            start_time = time.time()
            cursor.execute("SELECT count(*) FROM information_schema.tables;")
            query_time = (time.time() - start_time) * 1000
            
            conn.close()
            
            return {
                'status': 'connected',
                'version': version,
                'database': database,
                'config': config,
                'pg_stat_statements': pg_stat_statements,
                'basic_query_time_ms': round(query_time, 2)
            }
            
        except Exception as e:
            return {'status': 'failed', 'error': str(e)}

    def test_pgbouncer_connection(self) -> Dict:
        """Test pgBouncer connection pooling"""
        print("🎱 Testing pgBouncer connection pooling...")
        try:
            conn = psycopg2.connect(**self.pgbouncer_config)
            cursor = conn.cursor()
            
            # Test connection through pgBouncer
            start_time = time.time()
            cursor.execute("SELECT 1;")
            connection_time = (time.time() - start_time) * 1000
            
            # Get pgBouncer stats if available
            try:
                cursor.execute("SHOW STATS;")
                stats = cursor.fetchall()
            except:
                stats = []
            
            conn.close()
            
            return {
                'status': 'connected',
                'connection_time_ms': round(connection_time, 2),
                'stats': stats
            }
            
        except Exception as e:
            return {'status': 'failed', 'error': str(e)}

    def test_redis_cluster(self) -> Dict:
        """Test Redis 3-tier cluster performance"""
        print("🔴 Testing Redis 3-tier cluster...")
        results = {}
        
        for tier_name, config in self.redis_configs.items():
            try:
                r = redis.Redis(
                    host=config['host'],
                    port=config['port'],
                    password=config['password'],
                    decode_responses=True
                )
                
                # Test connection
                start_time = time.time()
                ping_result = r.ping()
                ping_time = (time.time() - start_time) * 1000
                
                # Test basic operations
                start_time = time.time()
                r.set(f'test_{tier_name}', 'test_value')
                set_time = (time.time() - start_time) * 1000
                
                start_time = time.time()
                value = r.get(f'test_{tier_name}')
                get_time = (time.time() - start_time) * 1000
                
                # Get memory info
                memory_info = r.info('memory')
                
                # Get performance stats
                stats = r.info('stats')
                
                results[tier_name] = {
                    'status': 'connected',
                    'ping_time_ms': round(ping_time, 2),
                    'set_time_ms': round(set_time, 2),
                    'get_time_ms': round(get_time, 2),
                    'memory_used_mb': round(memory_info['used_memory'] / (1024 * 1024), 2),
                    'memory_peak_mb': round(memory_info['used_memory_peak'] / (1024 * 1024), 2),
                    'hit_rate': stats.get('keyspace_hits', 0) / max(stats.get('keyspace_hits', 0) + stats.get('keyspace_misses', 0), 1) * 100,
                    'connected_clients': stats.get('connected_clients', 0)
                }
                
                # Cleanup test key
                r.delete(f'test_{tier_name}')
                
            except Exception as e:
                results[tier_name] = {'status': 'failed', 'error': str(e)}
        
        return results

    def run_performance_benchmark(self) -> Dict:
        """Run comprehensive performance benchmark"""
        print("⚡ Running performance benchmark...")
        
        try:
            # Test PostgreSQL query performance
            conn = psycopg2.connect(**self.postgres_config)
            cursor = conn.cursor()
            
            # Create test tables and data if they don't exist
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS benchmark_test (
                    id SERIAL PRIMARY KEY,
                    data TEXT,
                    created_at TIMESTAMP DEFAULT NOW()
                );
            """)
            
            cursor.execute("SELECT count(*) FROM benchmark_test;")
            existing_rows = cursor.fetchone()[0]
            
            if existing_rows < 1000:
                print("📊 Inserting test data...")
                cursor.execute("""
                    INSERT INTO benchmark_test (data)
                    SELECT 'test_data_' || generate_series(1, 1000);
                """)
                conn.commit()
            
            # Run various query performance tests
            benchmarks = {}
            
            # Simple SELECT test
            start_time = time.time()
            cursor.execute("SELECT count(*) FROM benchmark_test;")
            benchmarks['simple_count'] = (time.time() - start_time) * 1000
            
            # ORDER BY test
            start_time = time.time()
            cursor.execute("SELECT * FROM benchmark_test ORDER BY id DESC LIMIT 100;")
            results = cursor.fetchall()
            benchmarks['ordered_select'] = (time.time() - start_time) * 1000
            
            # JOIN simulation (self join)
            start_time = time.time()
            cursor.execute("""
                SELECT a.id, b.data 
                FROM benchmark_test a 
                JOIN benchmark_test b ON a.id = b.id 
                LIMIT 100;
            """)
            results = cursor.fetchall()
            benchmarks['join_query'] = (time.time() - start_time) * 1000
            
            # Aggregate query
            start_time = time.time()
            cursor.execute("""
                SELECT date_trunc('hour', created_at) as hour, count(*) 
                FROM benchmark_test 
                GROUP BY hour 
                ORDER BY hour;
            """)
            results = cursor.fetchall()
            benchmarks['aggregate_query'] = (time.time() - start_time) * 1000
            
            conn.close()
            
            # Test Redis performance
            redis_benchmarks = {}
            for tier_name, config in self.redis_configs.items():
                r = redis.Redis(
                    host=config['host'],
                    port=config['port'],
                    password=config['password'],
                    decode_responses=True
                )
                
                # Bulk operations test
                start_time = time.time()
                pipe = r.pipeline()
                for i in range(100):
                    pipe.set(f'benchmark_{tier_name}_{i}', f'value_{i}')
                pipe.execute()
                redis_benchmarks[f'{tier_name}_bulk_set'] = (time.time() - start_time) * 1000
                
                # Bulk read test
                start_time = time.time()
                pipe = r.pipeline()
                for i in range(100):
                    pipe.get(f'benchmark_{tier_name}_{i}')
                results = pipe.execute()
                redis_benchmarks[f'{tier_name}_bulk_get'] = (time.time() - start_time) * 1000
                
                # Cleanup
                for i in range(100):
                    r.delete(f'benchmark_{tier_name}_{i}')
            
            return {
                'postgres_queries_ms': benchmarks,
                'redis_operations_ms': redis_benchmarks
            }
            
        except Exception as e:
            return {'error': str(e)}

    def test_concurrent_load(self, num_threads: int = 10, duration: int = 30) -> Dict:
        """Test concurrent load handling"""
        print(f"🚀 Testing concurrent load ({num_threads} threads for {duration}s)...")
        
        def worker_postgres():
            try:
                conn = psycopg2.connect(**self.postgres_config)
                cursor = conn.cursor()
                
                query_times = []
                start_time = time.time()
                
                while time.time() - start_time < duration:
                    query_start = time.time()
                    cursor.execute("SELECT count(*) FROM information_schema.tables;")
                    cursor.fetchone()
                    query_times.append((time.time() - query_start) * 1000)
                    time.sleep(0.1)
                
                conn.close()
                return query_times
                
            except Exception as e:
                return [f"error: {e}"]
        
        def worker_redis():
            try:
                r = redis.Redis(
                    host=self.redis_configs['session']['host'],
                    port=self.redis_configs['session']['port'],
                    password=self.redis_configs['session']['password'],
                    decode_responses=True
                )
                
                operation_times = []
                start_time = time.time()
                
                while time.time() - start_time < duration:
                    op_start = time.time()
                    r.set('concurrent_test', 'test_value')
                    r.get('concurrent_test')
                    operation_times.append((time.time() - op_start) * 1000)
                    time.sleep(0.1)
                
                return operation_times
                
            except Exception as e:
                return [f"error: {e}"]
        
        # Run concurrent tests
        all_postgres_times = []
        all_redis_times = []
        
        with ThreadPoolExecutor(max_workers=num_threads) as executor:
            # Submit PostgreSQL workers
            postgres_futures = [executor.submit(worker_postgres) for _ in range(num_threads // 2)]
            redis_futures = [executor.submit(worker_redis) for _ in range(num_threads // 2)]
            
            # Collect results
            for future in as_completed(postgres_futures):
                result = future.result()
                if isinstance(result, list) and result and not str(result[0]).startswith('error'):
                    all_postgres_times.extend(result)
            
            for future in as_completed(redis_futures):
                result = future.result()
                if isinstance(result, list) and result and not str(result[0]).startswith('error'):
                    all_redis_times.extend(result)
        
        return {
            'postgres_concurrent': {
                'total_queries': len(all_postgres_times),
                'avg_response_ms': statistics.mean(all_postgres_times) if all_postgres_times else 0,
                'p95_response_ms': statistics.quantiles(all_postgres_times, n=20)[18] if len(all_postgres_times) > 20 else 0,
                'queries_per_second': len(all_postgres_times) / duration if all_postgres_times else 0
            },
            'redis_concurrent': {
                'total_operations': len(all_redis_times),
                'avg_response_ms': statistics.mean(all_redis_times) if all_redis_times else 0,
                'p95_response_ms': statistics.quantiles(all_redis_times, n=20)[18] if len(all_redis_times) > 20 else 0,
                'operations_per_second': len(all_redis_times) / duration if all_redis_times else 0
            }
        }

    def validate_ai_readiness(self) -> Dict:
        """Validate readiness for 52 AI systems"""
        print("🤖 Validating AI system readiness...")
        
        try:
            conn = psycopg2.connect(**self.postgres_config)
            cursor = conn.cursor()
            
            # Check if AI-related tables exist
            cursor.execute("""
                SELECT table_name 
                FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name LIKE '%ai%' OR table_name LIKE '%video%';
            """)
            ai_tables = [row[0] for row in cursor.fetchall()]
            
            # Check database capacity
            cursor.execute("""
                SELECT 
                    pg_size_pretty(pg_database_size(current_database())) as db_size,
                    (SELECT setting FROM pg_settings WHERE name = 'max_connections') as max_conn
            """)
            db_size, max_conn = cursor.fetchone()
            
            conn.close()
            
            # Redis capacity check
            redis_capacity = {}
            for tier_name, config in self.redis_configs.items():
                r = redis.Redis(
                    host=config['host'],
                    port=config['port'],
                    password=config['password'],
                    decode_responses=True
                )
                info = r.info('memory')
                redis_capacity[tier_name] = {
                    'max_memory_gb': info.get('maxmemory', 0) / (1024**3),
                    'used_memory_percent': (info['used_memory'] / max(info.get('maxmemory', info['used_memory']), 1)) * 100
                }
            
            return {
                'ai_tables_found': ai_tables,
                'database_size': db_size,
                'max_connections': int(max_conn),
                'redis_capacity': redis_capacity,
                'ai_ready_score': self.calculate_ai_readiness_score(ai_tables, int(max_conn), redis_capacity)
            }
            
        except Exception as e:
            return {'error': str(e)}

    def calculate_ai_readiness_score(self, ai_tables: List, max_conn: int, redis_capacity: Dict) -> Dict:
        """Calculate AI readiness score"""
        score = 0
        max_score = 10
        
        # Database tables (2 points)
        if len(ai_tables) >= 5:
            score += 2
        elif len(ai_tables) >= 2:
            score += 1
        
        # Connection capacity (3 points)
        if max_conn >= 400:
            score += 3
        elif max_conn >= 300:
            score += 2
        elif max_conn >= 200:
            score += 1
        
        # Redis capacity (5 points)
        redis_score = 0
        for tier, capacity in redis_capacity.items():
            if capacity['max_memory_gb'] >= 2:  # Minimum 2GB per tier
                redis_score += 1
            if capacity['used_memory_percent'] < 50:  # Less than 50% usage
                redis_score += 0.5
        
        score += min(5, redis_score)
        
        grade = "A" if score >= 8 else "B" if score >= 6 else "C" if score >= 4 else "D"
        
        return {
            'score': score,
            'max_score': max_score,
            'percentage': (score / max_score) * 100,
            'grade': grade
        }

    def generate_recommendations(self) -> List[str]:
        """Generate optimization recommendations"""
        recommendations = []
        
        # PostgreSQL recommendations
        if 'postgres' in self.results and self.results['postgres'].get('status') == 'connected':
            config = self.results['postgres'].get('config', {})
            
            # Check shared_buffers
            shared_buffers = config.get('shared_buffers', {}).get('setting', '0')
            if 'MB' in shared_buffers and int(shared_buffers.replace('MB', '')) < 2048:
                recommendations.append("❗ Increase shared_buffers to 2GB for 8GB system optimization")
            
            # Check max_connections
            max_conn = int(config.get('max_connections', {}).get('setting', '0'))
            if max_conn < 400:
                recommendations.append("❗ Increase max_connections to 400 for 52 AI systems")
        
        # Redis recommendations
        if 'redis' in self.results:
            for tier, data in self.results['redis'].items():
                if data.get('status') == 'connected':
                    if data.get('memory_used_mb', 0) > data.get('memory_peak_mb', 1) * 0.8:
                        recommendations.append(f"⚠️ Redis {tier} tier using >80% memory, consider increasing allocation")
                    
                    if data.get('hit_rate', 0) < 90:
                        recommendations.append(f"⚠️ Redis {tier} tier has low hit rate ({data.get('hit_rate', 0):.1f}%), optimize caching strategy")
        
        # Performance recommendations
        if 'performance_tests' in self.results:
            postgres_queries = self.results['performance_tests'].get('postgres_queries_ms', {})
            for query_type, time_ms in postgres_queries.items():
                if time_ms > 100:
                    recommendations.append(f"⚠️ {query_type} query taking {time_ms:.2f}ms, consider optimization")
        
        return recommendations

    def run_validation(self) -> Dict:
        """Run complete validation suite"""
        print("🎯 Starting Auriel AI Database Performance Validation...")
        print("=" * 60)
        
        # Test PostgreSQL
        self.results['postgres'] = self.test_postgres_connection()
        
        # Test pgBouncer
        self.results['pgbouncer'] = self.test_pgbouncer_connection()
        
        # Test Redis cluster
        self.results['redis'] = self.test_redis_cluster()
        
        # Run performance benchmarks
        self.results['performance_tests'] = self.run_performance_benchmark()
        
        # Test concurrent load
        self.results['concurrent_load'] = self.test_concurrent_load()
        
        # Validate AI readiness
        self.results['ai_readiness'] = self.validate_ai_readiness()
        
        # Generate recommendations
        self.results['recommendations'] = self.generate_recommendations()
        
        return self.results

    def print_summary(self):
        """Print validation summary"""
        print("\n" + "=" * 60)
        print("🎯 AURIEL AI DATABASE PERFORMANCE VALIDATION SUMMARY")
        print("=" * 60)
        
        # PostgreSQL Status
        pg_status = self.results['postgres'].get('status', 'unknown')
        print(f"🐘 PostgreSQL: {'✅' if pg_status == 'connected' else '❌'} {pg_status}")
        
        if pg_status == 'connected':
            config = self.results['postgres'].get('config', {})
            print(f"   • Memory: {config.get('shared_buffers', {}).get('setting', 'unknown')} shared_buffers")
            print(f"   • Connections: {config.get('max_connections', {}).get('setting', 'unknown')} max")
            print(f"   • Query time: {self.results['postgres'].get('basic_query_time_ms', 0):.2f}ms")
        
        # pgBouncer Status
        pb_status = self.results['pgbouncer'].get('status', 'unknown')
        print(f"🎱 pgBouncer: {'✅' if pb_status == 'connected' else '❌'} {pb_status}")
        if pb_status == 'connected':
            print(f"   • Connection time: {self.results['pgbouncer'].get('connection_time_ms', 0):.2f}ms")
        
        # Redis Cluster Status
        print("🔴 Redis Cluster:")
        for tier, data in self.results.get('redis', {}).items():
            status = data.get('status', 'unknown')
            print(f"   • {tier.title()}: {'✅' if status == 'connected' else '❌'} {status}")
            if status == 'connected':
                print(f"     - Memory: {data.get('memory_used_mb', 0):.1f}MB used")
                print(f"     - Hit rate: {data.get('hit_rate', 0):.1f}%")
                print(f"     - Response: {data.get('get_time_ms', 0):.2f}ms")
        
        # Performance Summary
        if 'concurrent_load' in self.results:
            concurrent = self.results['concurrent_load']
            pg_concurrent = concurrent.get('postgres_concurrent', {})
            redis_concurrent = concurrent.get('redis_concurrent', {})
            
            print(f"\n⚡ Performance (30s concurrent test):")
            print(f"   • PostgreSQL: {pg_concurrent.get('queries_per_second', 0):.1f} qps, {pg_concurrent.get('avg_response_ms', 0):.2f}ms avg")
            print(f"   • Redis: {redis_concurrent.get('operations_per_second', 0):.1f} ops, {redis_concurrent.get('avg_response_ms', 0):.2f}ms avg")
        
        # AI Readiness
        if 'ai_readiness' in self.results:
            ai_readiness = self.results['ai_readiness']
            score = ai_readiness.get('ai_ready_score', {})
            print(f"\n🤖 AI System Readiness: {score.get('grade', 'Unknown')} ({score.get('percentage', 0):.1f}%)")
            print(f"   • Score: {score.get('score', 0)}/{score.get('max_score', 10)}")
        
        # Recommendations
        if self.results.get('recommendations'):
            print(f"\n💡 Recommendations:")
            for rec in self.results['recommendations'][:5]:  # Show top 5
                print(f"   {rec}")
        
        print("\n" + "=" * 60)

def main():
    """Main validation function"""
    validator = DatabasePerformanceValidator()
    
    try:
        results = validator.run_validation()
        validator.print_summary()
        
        # Save detailed results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'database_performance_validation_{timestamp}.json'
        
        with open(filename, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        print(f"\n📄 Detailed validation results saved: {filename}")
        
        # Return exit code based on validation success
        postgres_ok = results.get('postgres', {}).get('status') == 'connected'
        redis_ok = all(data.get('status') == 'connected' for data in results.get('redis', {}).values())
        
        if postgres_ok and redis_ok:
            print("✅ Database validation PASSED")
            return 0
        else:
            print("❌ Database validation FAILED")
            return 1
            
    except Exception as e:
        print(f"❌ Validation failed with error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())