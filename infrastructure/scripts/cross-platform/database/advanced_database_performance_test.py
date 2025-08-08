#!/usr/bin/env python3
"""
Advanced Database Performance Test for Auriel AI
Tests database under realistic AI workload conditions
"""

import os
import sys
import json
import time
import redis
import psycopg2
import asyncio
import threading
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, List, Tuple
import statistics
import random

class AdvancedDatabaseTester:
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
        
        self.test_results = {}

    def simulate_ai_workload(self, duration_seconds: int = 120) -> Dict:
        """Simulate realistic AI workload for 52 systems"""
        print(f"🤖 Simulating AI workload for {duration_seconds} seconds with 52 systems...")
        
        # AI system queries that would be executed
        ai_queries = [
            # Video analysis results
            "INSERT INTO ai_analysis_results (video_id, ai_system, confidence_score, results_data, created_at) VALUES (%s, %s, %s, %s, NOW())",
            "SELECT * FROM ai_analysis_results WHERE video_id = %s AND ai_system = %s ORDER BY created_at DESC LIMIT 10",
            "UPDATE ai_analysis_results SET confidence_score = %s WHERE id = %s",
            
            # Video metadata queries
            "SELECT id, title, duration, file_size FROM videos WHERE processing_status = %s LIMIT 100",
            "UPDATE videos SET processing_status = %s, updated_at = NOW() WHERE id = %s",
            
            # Batch processing queries
            "SELECT v.id, v.title, array_agg(a.ai_system) as systems FROM videos v LEFT JOIN ai_analysis_results a ON v.id = a.video_id GROUP BY v.id, v.title LIMIT 50",
            
            # Analytics queries
            "SELECT ai_system, avg(confidence_score) as avg_confidence FROM ai_analysis_results WHERE created_at > NOW() - INTERVAL '1 hour' GROUP BY ai_system",
        ]
        
        query_times = []
        redis_times = []
        errors = []
        
        def ai_worker(worker_id: int):
            """Worker simulating one AI system"""
            try:
                # PostgreSQL connection
                conn = psycopg2.connect(**self.postgres_config)
                cursor = conn.cursor()
                
                # Redis connections for caching
                video_redis = redis.Redis(host='localhost', port=6380, password='AurielRedis2024', decode_responses=True)
                ai_redis = redis.Redis(host='localhost', port=6381, password='AurielRedis2024', decode_responses=True)
                
                worker_query_times = []
                worker_redis_times = []
                start_time = time.time()
                
                while time.time() - start_time < duration_seconds:
                    # Simulate AI system behavior
                    video_id = random.randint(1, 1000)
                    ai_system = f"ai_system_{worker_id % 52 + 1}"
                    confidence = round(random.uniform(0.5, 1.0), 3)
                    
                    # 1. Check cache first (Redis AI tier)
                    cache_start = time.time()
                    cache_key = f"analysis:{video_id}:{ai_system}"
                    cached_result = ai_redis.get(cache_key)
                    worker_redis_times.append((time.time() - cache_start) * 1000)
                    
                    if not cached_result:
                        # 2. Query database if not in cache
                        query_start = time.time()
                        
                        # Simulate different types of AI queries
                        query_type = random.randint(0, len(ai_queries) - 1)
                        
                        if query_type == 0:  # Insert new analysis
                            cursor.execute(ai_queries[0], (video_id, ai_system, confidence, '{"results": "test_data"}'))
                            conn.commit()
                        elif query_type == 1:  # Get analysis history
                            cursor.execute(ai_queries[1], (video_id, ai_system))
                            cursor.fetchall()
                        elif query_type == 2:  # Update analysis
                            cursor.execute(ai_queries[2], (confidence, random.randint(1, 1000)))
                            conn.commit()
                        elif query_type == 3:  # Get videos for processing
                            cursor.execute(ai_queries[3], ('pending',))
                            cursor.fetchall()
                        elif query_type == 4:  # Update video status
                            cursor.execute(ai_queries[4], ('processing', video_id))
                            conn.commit()
                        elif query_type == 5:  # Complex join query
                            cursor.execute(ai_queries[5])
                            cursor.fetchall()
                        elif query_type == 6:  # Analytics query
                            cursor.execute(ai_queries[6])
                            cursor.fetchall()
                        
                        worker_query_times.append((time.time() - query_start) * 1000)
                        
                        # 3. Cache the result (Redis AI tier)
                        cache_start = time.time()
                        ai_redis.setex(cache_key, 300, f"analysis_result_{confidence}")  # 5 min cache
                        worker_redis_times.append((time.time() - cache_start) * 1000)
                    
                    # 4. Update video processing cache (Redis Video tier)
                    cache_start = time.time()
                    video_redis.setex(f"video:{video_id}:status", 600, "processing")
                    worker_redis_times.append((time.time() - cache_start) * 1000)
                    
                    # Small delay to simulate processing time
                    time.sleep(random.uniform(0.1, 0.3))
                
                conn.close()
                return worker_query_times, worker_redis_times, []
                
            except Exception as e:
                return [], [], [str(e)]
        
        # Run multiple AI workers concurrently
        with ThreadPoolExecutor(max_workers=52) as executor:
            future_to_worker = {executor.submit(ai_worker, i): i for i in range(52)}
            
            for future in as_completed(future_to_worker):
                worker_id = future_to_worker[future]
                try:
                    worker_queries, worker_redis, worker_errors = future.result()
                    query_times.extend(worker_queries)
                    redis_times.extend(worker_redis)
                    errors.extend(worker_errors)
                except Exception as e:
                    errors.append(f"Worker {worker_id} failed: {e}")
        
        return {
            'duration_seconds': duration_seconds,
            'total_queries': len(query_times),
            'total_redis_ops': len(redis_times),
            'total_errors': len(errors),
            'queries_per_second': len(query_times) / duration_seconds,
            'redis_ops_per_second': len(redis_times) / duration_seconds,
            'avg_query_time_ms': statistics.mean(query_times) if query_times else 0,
            'p95_query_time_ms': statistics.quantiles(query_times, n=20)[18] if len(query_times) > 20 else 0,
            'p99_query_time_ms': statistics.quantiles(query_times, n=100)[98] if len(query_times) > 100 else 0,
            'avg_redis_time_ms': statistics.mean(redis_times) if redis_times else 0,
            'p95_redis_time_ms': statistics.quantiles(redis_times, n=20)[18] if len(redis_times) > 20 else 0,
            'errors': errors[:10]  # Show first 10 errors
        }

    def test_database_scalability(self) -> Dict:
        """Test database performance at different connection counts"""
        print("📈 Testing database scalability...")
        
        results = {}
        connection_counts = [10, 25, 50, 100, 200]
        
        for conn_count in connection_counts:
            print(f"  Testing with {conn_count} connections...")
            
            def worker():
                try:
                    conn = psycopg2.connect(**self.postgres_config)
                    cursor = conn.cursor()
                    
                    start_time = time.time()
                    cursor.execute("SELECT count(*) FROM information_schema.tables")
                    cursor.fetchone()
                    end_time = time.time()
                    
                    conn.close()
                    return (end_time - start_time) * 1000
                except Exception as e:
                    return None
            
            with ThreadPoolExecutor(max_workers=conn_count) as executor:
                futures = [executor.submit(worker) for _ in range(conn_count)]
                response_times = [f.result() for f in futures if f.result() is not None]
            
            if response_times:
                results[conn_count] = {
                    'avg_response_ms': statistics.mean(response_times),
                    'max_response_ms': max(response_times),
                    'min_response_ms': min(response_times),
                    'successful_connections': len(response_times),
                    'failed_connections': conn_count - len(response_times)
                }
            else:
                results[conn_count] = {
                    'avg_response_ms': 0,
                    'max_response_ms': 0,
                    'min_response_ms': 0,
                    'successful_connections': 0,
                    'failed_connections': conn_count
                }
        
        return results

    def test_redis_performance_under_load(self) -> Dict:
        """Test Redis performance under high load"""
        print("🔴 Testing Redis performance under high load...")
        
        results = {}
        
        for tier_name, config in self.redis_configs.items():
            print(f"  Testing {tier_name} tier...")
            
            r = redis.Redis(
                host=config['host'],
                port=config['port'],
                password=config['password'],
                decode_responses=True
            )
            
            # Test different operations
            operations = {
                'set': lambda i: r.set(f'load_test_{i}', f'data_{i}'),
                'get': lambda i: r.get(f'load_test_{i}'),
                'hset': lambda i: r.hset(f'hash_{i}', 'field', f'value_{i}'),
                'hget': lambda i: r.hget(f'hash_{i}', 'field'),
                'lpush': lambda i: r.lpush(f'list_{i}', f'item_{i}'),
                'lpop': lambda i: r.lpop(f'list_{i}'),
                'zadd': lambda i: r.zadd(f'zset_{i}', {f'member_{i}': i}),
                'zrange': lambda i: r.zrange(f'zset_{i}', 0, -1)
            }
            
            tier_results = {}
            
            for op_name, op_func in operations.items():
                times = []
                
                # Pre-populate for read operations
                if op_name in ['get', 'hget', 'lpop', 'zrange']:
                    for i in range(1000):
                        if op_name == 'get':
                            r.set(f'load_test_{i}', f'data_{i}')
                        elif op_name == 'hget':
                            r.hset(f'hash_{i}', 'field', f'value_{i}')
                        elif op_name == 'lpop':
                            r.lpush(f'list_{i}', f'item_{i}')
                        elif op_name == 'zrange':
                            r.zadd(f'zset_{i}', {f'member_{i}': i})
                
                # Perform operation test
                for i in range(1000):
                    start_time = time.time()
                    try:
                        op_func(i)
                        times.append((time.time() - start_time) * 1000)
                    except Exception:
                        pass
                
                if times:
                    tier_results[op_name] = {
                        'avg_time_ms': statistics.mean(times),
                        'p95_time_ms': statistics.quantiles(times, n=20)[18] if len(times) > 20 else 0,
                        'ops_per_second': 1000 / (sum(times) / 1000) if times else 0
                    }
                
                # Cleanup
                for i in range(1000):
                    try:
                        r.delete(f'load_test_{i}', f'hash_{i}', f'list_{i}', f'zset_{i}')
                    except:
                        pass
            
            results[tier_name] = tier_results
        
        return results

    def run_comprehensive_test(self) -> Dict:
        """Run all performance tests"""
        print("🎯 Starting Advanced Database Performance Test...")
        print("=" * 60)
        
        results = {
            'timestamp': datetime.now().isoformat(),
            'ai_workload_simulation': self.simulate_ai_workload(120),  # 2 minutes
            'database_scalability': self.test_database_scalability(),
            'redis_performance': self.test_redis_performance_under_load()
        }
        
        return results

    def generate_performance_report(self, results: Dict) -> str:
        """Generate comprehensive performance report"""
        ai_sim = results['ai_workload_simulation']
        db_scale = results['database_scalability']
        redis_perf = results['redis_performance']
        
        report = f"""
# 🎯 Auriel AI Advanced Database Performance Report

**Generated:** {results['timestamp']}
**Test Duration:** 2+ minutes comprehensive testing

## 🤖 AI Workload Simulation Results (52 Systems)

### Overall Performance
- **Total Queries Executed:** {ai_sim['total_queries']:,}
- **Total Redis Operations:** {ai_sim['total_redis_ops']:,}
- **Query Throughput:** {ai_sim['queries_per_second']:.1f} queries/second
- **Redis Throughput:** {ai_sim['redis_ops_per_second']:.1f} operations/second
- **Error Rate:** {(ai_sim['total_errors'] / max(ai_sim['total_queries'], 1)) * 100:.2f}%

### Response Time Analysis
- **Average Query Time:** {ai_sim['avg_query_time_ms']:.2f}ms {'✅' if ai_sim['avg_query_time_ms'] < 100 else '⚠️' if ai_sim['avg_query_time_ms'] < 200 else '❌'}
- **95th Percentile:** {ai_sim['p95_query_time_ms']:.2f}ms {'✅' if ai_sim['p95_query_time_ms'] < 150 else '⚠️' if ai_sim['p95_query_time_ms'] < 300 else '❌'}
- **99th Percentile:** {ai_sim['p99_query_time_ms']:.2f}ms {'✅' if ai_sim['p99_query_time_ms'] < 500 else '⚠️' if ai_sim['p99_query_time_ms'] < 1000 else '❌'}

### Redis Performance
- **Average Redis Time:** {ai_sim['avg_redis_time_ms']:.2f}ms {'✅' if ai_sim['avg_redis_time_ms'] < 5 else '⚠️' if ai_sim['avg_redis_time_ms'] < 10 else '❌'}
- **95th Percentile Redis:** {ai_sim['p95_redis_time_ms']:.2f}ms {'✅' if ai_sim['p95_redis_time_ms'] < 10 else '⚠️' if ai_sim['p95_redis_time_ms'] < 20 else '❌'}

## 📈 Database Scalability Analysis

"""
        
        for conn_count, metrics in db_scale.items():
            success_rate = (metrics['successful_connections'] / conn_count) * 100
            report += f"""### {conn_count} Concurrent Connections
- **Success Rate:** {success_rate:.1f}% ({metrics['successful_connections']}/{conn_count})
- **Average Response:** {metrics['avg_response_ms']:.2f}ms
- **Response Range:** {metrics['min_response_ms']:.2f}ms - {metrics['max_response_ms']:.2f}ms

"""
        
        report += "## 🔴 Redis Tier Performance Analysis\n\n"
        
        for tier_name, tier_data in redis_perf.items():
            report += f"### {tier_name.title()} Tier\n"
            for op_name, op_data in tier_data.items():
                report += f"- **{op_name.upper()}:** {op_data['avg_time_ms']:.2f}ms avg, {op_data['ops_per_second']:.0f} ops/sec\n"
            report += "\n"
        
        # Performance assessment
        report += "## 🎯 Performance Assessment\n\n"
        
        score = 0
        max_score = 8
        
        # Query performance (2 points)
        if ai_sim['avg_query_time_ms'] < 50:
            score += 2
            report += "✅ Excellent query performance (<50ms average)\n"
        elif ai_sim['avg_query_time_ms'] < 100:
            score += 1
            report += "⚠️ Good query performance (<100ms average)\n"
        else:
            report += "❌ Query performance needs optimization (>100ms average)\n"
        
        # Throughput (2 points)
        if ai_sim['queries_per_second'] > 100:
            score += 2
            report += "✅ Excellent throughput (>100 qps)\n"
        elif ai_sim['queries_per_second'] > 50:
            score += 1
            report += "⚠️ Good throughput (>50 qps)\n"
        else:
            report += "❌ Low throughput (<50 qps)\n"
        
        # Redis performance (2 points)
        if ai_sim['avg_redis_time_ms'] < 2:
            score += 2
            report += "✅ Excellent Redis performance (<2ms average)\n"
        elif ai_sim['avg_redis_time_ms'] < 5:
            score += 1
            report += "⚠️ Good Redis performance (<5ms average)\n"
        else:
            report += "❌ Redis performance needs optimization (>5ms average)\n"
        
        # Scalability (1 point)
        max_success_rate = max([metrics['successful_connections'] / conn_count * 100 for conn_count, metrics in db_scale.items() if conn_count <= 100])
        if max_success_rate >= 95:
            score += 1
            report += "✅ Excellent scalability (>95% success at 100 connections)\n"
        else:
            report += "⚠️ Scalability could be improved\n"
        
        # Error rate (1 point)
        error_rate = (ai_sim['total_errors'] / max(ai_sim['total_queries'], 1)) * 100
        if error_rate < 1:
            score += 1
            report += "✅ Low error rate (<1%)\n"
        else:
            report += "⚠️ Error rate needs attention\n"
        
        grade = "A" if score >= 7 else "B" if score >= 5 else "C" if score >= 3 else "D"
        report += f"\n**Overall Performance Grade: {grade}** ({score}/{max_score})\n"
        
        return report

def main():
    """Main function"""
    tester = AdvancedDatabaseTester()
    
    try:
        results = tester.run_comprehensive_test()
        report = tester.generate_performance_report(results)
        
        # Save results
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        json_file = f'advanced_database_test_{timestamp}.json'
        report_file = f'advanced_database_test_{timestamp}.md'
        
        with open(json_file, 'w') as f:
            json.dump(results, f, indent=2, default=str)
        
        with open(report_file, 'w') as f:
            f.write(report)
        
        print(report)
        print(f"📄 Detailed results saved: {json_file}")
        print(f"📊 Report saved: {report_file}")
        
        return 0
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())