#!/usr/bin/env python3
"""
Concurrent Operations Test for Batch Processing Database
========================================================

Tests database performance and integrity under concurrent load
to validate the batch processing system can handle multiple
simultaneous operations without conflicts or data corruption.
"""

import asyncio
import asyncpg
import time
import uuid
import json
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import List, Dict, Any
import os

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ConcurrentDatabaseTester:
    """Tests database operations under concurrent load."""
    
    def __init__(self, database_url: str = None):
        # Use environment variable or default for testing
        self.database_url = database_url or os.environ.get(
            'DATABASE_URL', 
            'postgresql://postgres:password@localhost:5432/auriel_ai'
        )
        self.pool = None
        self.test_results = []
    
    async def initialize(self):
        """Initialize database connection pool."""
        try:
            self.pool = await asyncpg.create_pool(
                self.database_url,
                min_size=5,
                max_size=20,
                command_timeout=60
            )
            logger.info("Database connection pool initialized")
        except Exception as e:
            logger.error(f"Failed to initialize database pool: {e}")
            raise
    
    async def cleanup(self):
        """Cleanup database connections."""
        if self.pool:
            await self.pool.close()
            logger.info("Database connections closed")
    
    async def test_concurrent_batch_creation(self, num_batches: int = 5) -> Dict[str, Any]:
        """Test concurrent batch job creation."""
        logger.info(f"Testing concurrent creation of {num_batches} batches")
        
        async def create_single_batch(batch_num: int):
            try:
                async with self.pool.acquire() as conn:
                    # Create test video IDs
                    video_ids = [str(uuid.uuid4()) for _ in range(3)]
                    
                    # Create AI configuration
                    ai_config = {
                        "systems_enabled": ["intake", "clip_selection", "face_emotion"],
                        "concurrent_limit": 2,
                        "priority": "normal"
                    }
                    
                    # Call create_batch_job function
                    batch_id = await conn.fetchval(
                        "SELECT create_batch_job($1, $2, $3, $4)",
                        f"Concurrent Test Batch {batch_num}",
                        video_ids,
                        json.dumps(ai_config),
                        1  # user_id
                    )
                    
                    return {
                        'batch_num': batch_num,
                        'batch_id': str(batch_id),
                        'success': True,
                        'video_count': len(video_ids)
                    }
                    
            except Exception as e:
                logger.error(f"Batch creation {batch_num} failed: {e}")
                return {
                    'batch_num': batch_num,
                    'batch_id': None,
                    'success': False,
                    'error': str(e)
                }
        
        # Create batches concurrently
        start_time = time.time()
        tasks = [create_single_batch(i) for i in range(num_batches)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        # Analyze results
        successful = [r for r in results if isinstance(r, dict) and r.get('success')]
        failed = [r for r in results if isinstance(r, dict) and not r.get('success')]
        
        # Cleanup created batches
        cleanup_tasks = []
        for result in successful:
            if result.get('batch_id'):
                cleanup_tasks.append(self._cleanup_batch(result['batch_id']))
        
        if cleanup_tasks:
            await asyncio.gather(*cleanup_tasks, return_exceptions=True)
        
        test_result = {
            'test_name': 'concurrent_batch_creation',
            'total_batches': num_batches,
            'successful_batches': len(successful),
            'failed_batches': len(failed),
            'total_time': total_time,
            'avg_time_per_batch': total_time / num_batches,
            'success_rate': len(successful) / num_batches * 100,
            'passed': len(failed) == 0
        }
        
        self.test_results.append(test_result)
        logger.info(f"Batch creation test: {len(successful)}/{num_batches} succeeded in {total_time:.2f}s")
        return test_result
    
    async def test_concurrent_progress_updates(self, num_updates: int = 20) -> Dict[str, Any]:
        """Test concurrent progress updates on the same batch."""
        logger.info(f"Testing {num_updates} concurrent progress updates")
        
        # Create a test batch first
        async with self.pool.acquire() as conn:
            video_ids = [str(uuid.uuid4()) for _ in range(5)]
            ai_config = {"systems_enabled": ["intake"], "concurrent_limit": 5}
            
            batch_id = await conn.fetchval(
                "SELECT create_batch_job($1, $2, $3, $4)",
                "Progress Update Test Batch",
                video_ids,
                json.dumps(ai_config),
                1
            )
            
            # Get video job IDs
            video_job_ids = await conn.fetch(
                "SELECT id FROM video_processing_jobs WHERE batch_job_id = $1",
                batch_id
            )
        
        async def update_progress(update_num: int):
            try:
                async with self.pool.acquire() as conn:
                    job_id = video_job_ids[update_num % len(video_job_ids)]['id']
                    
                    await conn.execute(
                        "SELECT update_batch_progress($1, $2, $3, $4)",
                        batch_id,
                        job_id,
                        'progress_update',
                        min(100.0, update_num * 5.0)
                    )
                    
                    return {'update_num': update_num, 'success': True}
                    
            except Exception as e:
                logger.error(f"Progress update {update_num} failed: {e}")
                return {'update_num': update_num, 'success': False, 'error': str(e)}
        
        # Execute concurrent updates
        start_time = time.time()
        tasks = [update_progress(i) for i in range(num_updates)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        # Check progress tracking records
        async with self.pool.acquire() as conn:
            progress_count = await conn.fetchval(
                "SELECT COUNT(*) FROM batch_progress_tracking WHERE batch_job_id = $1",
                batch_id
            )
        
        # Cleanup
        await self._cleanup_batch(str(batch_id))
        
        successful = [r for r in results if isinstance(r, dict) and r.get('success')]
        
        test_result = {
            'test_name': 'concurrent_progress_updates',
            'total_updates': num_updates,
            'successful_updates': len(successful),
            'failed_updates': num_updates - len(successful),
            'progress_records_created': progress_count,
            'total_time': total_time,
            'updates_per_second': num_updates / total_time,
            'passed': len(successful) == num_updates and progress_count >= num_updates
        }
        
        self.test_results.append(test_result)
        logger.info(f"Progress updates test: {len(successful)}/{num_updates} succeeded, {progress_count} records created")
        return test_result
    
    async def test_concurrent_status_changes(self, num_jobs: int = 10) -> Dict[str, Any]:
        """Test concurrent status changes on video processing jobs."""
        logger.info(f"Testing concurrent status changes on {num_jobs} jobs")
        
        # Create test batch with jobs
        async with self.pool.acquire() as conn:
            video_ids = [str(uuid.uuid4()) for _ in range(num_jobs)]
            ai_config = {"systems_enabled": ["intake"], "concurrent_limit": num_jobs}
            
            batch_id = await conn.fetchval(
                "SELECT create_batch_job($1, $2, $3, $4)",
                "Status Change Test Batch",
                video_ids,
                json.dumps(ai_config),
                1
            )
            
            # Get video job IDs
            video_jobs = await conn.fetch(
                "SELECT id, video_id FROM video_processing_jobs WHERE batch_job_id = $1",
                batch_id
            )
        
        async def change_job_status(job_info, status: str):
            try:
                async with self.pool.acquire() as conn:
                    await conn.execute(
                        "UPDATE video_processing_jobs SET job_status = $1, updated_at = NOW() WHERE id = $2",
                        status,
                        job_info['id']
                    )
                    
                    return {'job_id': str(job_info['id']), 'status': status, 'success': True}
                    
            except Exception as e:
                logger.error(f"Status change failed for job {job_info['id']}: {e}")
                return {'job_id': str(job_info['id']), 'status': status, 'success': False, 'error': str(e)}
        
        # Test concurrent status changes through different states
        status_sequences = [
            ['processing', 'completed'],
            ['processing', 'failed'],
            ['processing', 'completed']
        ]
        
        all_tasks = []
        for i, job_info in enumerate(video_jobs):
            sequence = status_sequences[i % len(status_sequences)]
            for status in sequence:
                all_tasks.append(change_job_status(job_info, status))
        
        start_time = time.time()
        results = await asyncio.gather(*all_tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        # Check final batch status
        async with self.pool.acquire() as conn:
            batch_status = await conn.fetchrow(
                "SELECT batch_status, processed_videos, failed_videos FROM batch_processing_jobs WHERE id = $1",
                batch_id
            )
            
            trigger_count = await conn.fetchval(
                "SELECT COUNT(*) FROM batch_progress_tracking WHERE batch_job_id = $1",
                batch_id
            )
        
        # Cleanup
        await self._cleanup_batch(str(batch_id))
        
        successful = [r for r in results if isinstance(r, dict) and r.get('success')]
        
        test_result = {
            'test_name': 'concurrent_status_changes',
            'total_status_changes': len(all_tasks),
            'successful_changes': len(successful),
            'failed_changes': len(all_tasks) - len(successful),
            'final_batch_status': batch_status['batch_status'] if batch_status else None,
            'processed_videos': batch_status['processed_videos'] if batch_status else 0,
            'failed_videos': batch_status['failed_videos'] if batch_status else 0,
            'trigger_activations': trigger_count,
            'total_time': total_time,
            'changes_per_second': len(all_tasks) / total_time,
            'passed': len(successful) == len(all_tasks) and trigger_count > 0
        }
        
        self.test_results.append(test_result)
        logger.info(f"Status changes test: {len(successful)}/{len(all_tasks)} succeeded")
        return test_result
    
    async def test_database_contention(self, num_concurrent_operations: int = 15) -> Dict[str, Any]:
        """Test database under high contention scenarios."""
        logger.info(f"Testing database contention with {num_concurrent_operations} concurrent operations")
        
        async def mixed_operations(op_num: int):
            try:
                async with self.pool.acquire() as conn:
                    if op_num % 3 == 0:
                        # Create batch operation
                        video_ids = [str(uuid.uuid4()) for _ in range(2)]
                        ai_config = {"systems_enabled": ["intake"], "concurrent_limit": 1}
                        
                        batch_id = await conn.fetchval(
                            "SELECT create_batch_job($1, $2, $3, $4)",
                            f"Contention Test Batch {op_num}",
                            video_ids,
                            json.dumps(ai_config),
                            1
                        )
                        
                        # Immediately update progress
                        job_id = await conn.fetchval(
                            "SELECT id FROM video_processing_jobs WHERE batch_job_id = $1 LIMIT 1",
                            batch_id
                        )
                        
                        await conn.execute(
                            "SELECT update_batch_progress($1, $2, $3, $4)",
                            batch_id, job_id, 'progress_update', 50.0
                        )
                        
                        return {'op_num': op_num, 'type': 'create_and_update', 'batch_id': str(batch_id), 'success': True}
                        
                    elif op_num % 3 == 1:
                        # Query operations
                        summary = await conn.fetch("SELECT * FROM batch_processing_summary LIMIT 5")
                        active_jobs = await conn.fetch("SELECT * FROM active_video_jobs LIMIT 5")
                        
                        return {'op_num': op_num, 'type': 'query', 'records': len(summary) + len(active_jobs), 'success': True}
                        
                    else:
                        # Progress tracking query
                        recent_progress = await conn.fetch(
                            "SELECT * FROM batch_progress_tracking WHERE created_at > NOW() - INTERVAL '1 hour' LIMIT 10"
                        )
                        
                        return {'op_num': op_num, 'type': 'progress_query', 'records': len(recent_progress), 'success': True}
                        
            except Exception as e:
                logger.error(f"Contention test operation {op_num} failed: {e}")
                return {'op_num': op_num, 'type': 'unknown', 'success': False, 'error': str(e)}
        
        start_time = time.time()
        tasks = [mixed_operations(i) for i in range(num_concurrent_operations)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time
        
        # Cleanup any created batches
        cleanup_tasks = []
        for result in results:
            if isinstance(result, dict) and result.get('batch_id'):
                cleanup_tasks.append(self._cleanup_batch(result['batch_id']))
        
        if cleanup_tasks:
            await asyncio.gather(*cleanup_tasks, return_exceptions=True)
        
        successful = [r for r in results if isinstance(r, dict) and r.get('success')]
        operation_types = {}
        for result in successful:
            op_type = result.get('type', 'unknown')
            operation_types[op_type] = operation_types.get(op_type, 0) + 1
        
        test_result = {
            'test_name': 'database_contention',
            'total_operations': num_concurrent_operations,
            'successful_operations': len(successful),
            'failed_operations': num_concurrent_operations - len(successful),
            'operation_types': operation_types,
            'total_time': total_time,
            'operations_per_second': num_concurrent_operations / total_time,
            'passed': len(successful) / num_concurrent_operations >= 0.95  # 95% success rate required
        }
        
        self.test_results.append(test_result)
        logger.info(f"Contention test: {len(successful)}/{num_concurrent_operations} operations succeeded")
        return test_result
    
    async def _cleanup_batch(self, batch_id: str):
        """Cleanup a test batch and associated records."""
        try:
            async with self.pool.acquire() as conn:
                await conn.execute("DELETE FROM batch_progress_tracking WHERE batch_job_id = $1", batch_id)
                await conn.execute("DELETE FROM video_processing_jobs WHERE batch_job_id = $1", batch_id)
                await conn.execute("DELETE FROM batch_processing_jobs WHERE id = $1", batch_id)
        except Exception as e:
            logger.warning(f"Cleanup failed for batch {batch_id}: {e}")
    
    async def run_all_tests(self) -> Dict[str, Any]:
        """Run all concurrent operation tests."""
        logger.info("Starting comprehensive concurrent operations testing")
        
        await self.initialize()
        
        try:
            # Run all tests
            await self.test_concurrent_batch_creation(5)
            await self.test_concurrent_progress_updates(20)
            await self.test_concurrent_status_changes(10)
            await self.test_database_contention(15)
            
            # Generate summary
            total_tests = len(self.test_results)
            passed_tests = sum(1 for test in self.test_results if test.get('passed', False))
            
            summary = {
                'test_suite': 'concurrent_operations',
                'total_tests': total_tests,
                'passed_tests': passed_tests,
                'failed_tests': total_tests - passed_tests,
                'success_rate': passed_tests / total_tests * 100 if total_tests > 0 else 0,
                'overall_passed': passed_tests == total_tests,
                'individual_results': self.test_results
            }
            
            logger.info(f"Concurrent operations testing completed: {passed_tests}/{total_tests} tests passed")
            return summary
            
        finally:
            await self.cleanup()
    
    def generate_report(self, results: Dict[str, Any]) -> str:
        """Generate a detailed test report."""
        report_lines = [
            "=" * 80,
            "CONCURRENT OPERATIONS TEST REPORT",
            "=" * 80,
            "",
            f"Test Suite: {results['test_suite']}",
            f"Total Tests: {results['total_tests']}",
            f"Passed Tests: {results['passed_tests']}",
            f"Failed Tests: {results['failed_tests']}",
            f"Success Rate: {results['success_rate']:.1f}%",
            f"Overall Result: {'PASSED' if results['overall_passed'] else 'FAILED'}",
            "",
            "Individual Test Results:",
            "-" * 40
        ]
        
        for test in results['individual_results']:
            report_lines.extend([
                f"Test: {test['test_name']}",
                f"  Result: {'PASSED' if test.get('passed', False) else 'FAILED'}",
                f"  Details: {test}",
                ""
            ])
        
        report_lines.extend([
            "=" * 80,
            "Database is ready for concurrent batch processing operations" if results['overall_passed'] else "Database needs optimization for concurrent operations",
            "=" * 80
        ])
        
        return "\n".join(report_lines)


async def main():
    """Main test execution."""
    tester = ConcurrentDatabaseTester()
    
    try:
        results = await tester.run_all_tests()
        report = tester.generate_report(results)
        
        print(report)
        
        # Save report to file
        with open('concurrent_operations_test_report.txt', 'w') as f:
            f.write(report)
        
        return results['overall_passed']
        
    except Exception as e:
        logger.error(f"Test execution failed: {e}")
        return False


if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)