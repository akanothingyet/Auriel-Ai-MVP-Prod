#!/usr/bin/env python3
"""
Test Script for Batch Processing Schema Integration
Tests the new batch processing database schema with existing Docker stack
"""

import os
import sys
import json
import time
import psycopg2
from psycopg2.extras import RealDictCursor
import requests
from datetime import datetime
import uuid

# Configuration
POSTGRES_CONFIG = {
    'host': 'localhost',
    'port': 5432,
    'database': 'auriel_ai_db',
    'user': 'os.getenv('MINIO_ROOT_USER')',
    'password': 'os.getenv('MINIO_ROOT_PASSWORD')'
}

DIRECTUS_CONFIG = {
    'base_url': 'http://localhost:8055',
    'admin_email': 'admin@aurielai.com',
    'admin_password': 'AurielAdmin2025!'
}

class BatchProcessingSchemaTest:
    def __init__(self):
        self.db_conn = None
        self.directus_token = None
        self.test_results = []
        
    def log_test(self, test_name, success, details=""):
        """Log test results"""
        status = "PASS" if success else "FAIL"
        self.test_results.append({
            'test': test_name,
            'status': status,
            'details': details,
            'timestamp': datetime.now().isoformat()
        })
        print(f"[{status}] {test_name}: {details}")
        
    def connect_to_database(self):
        """Test database connection"""
        try:
            self.db_conn = psycopg2.connect(**POSTGRES_CONFIG)
            self.log_test("Database Connection", True, "Successfully connected to PostgreSQL")
            return True
        except Exception as e:
            self.log_test("Database Connection", False, f"Failed to connect: {str(e)}")
            return False
            
    def test_schema_migration(self):
        """Test if batch processing schema was applied correctly"""
        if not self.db_conn:
            return False
            
        try:
            with self.db_conn.cursor(cursor_factory=RealDictCursor) as cursor:
                # Test if migration verification function exists and works
                cursor.execute("SELECT * FROM verify_batch_processing_migration();")
                results = cursor.fetchall()
                
                all_passed = True
                for result in results:
                    test_passed = result['status'] == 'PASS'
                    self.log_test(f"Schema Check: {result['check_name']}", 
                                test_passed, result['details'])
                    if not test_passed:
                        all_passed = False
                        
                return all_passed
                
        except Exception as e:
            self.log_test("Schema Migration Verification", False, f"Error: {str(e)}")
            return False
            
    def test_table_creation(self):
        """Test if all batch processing tables were created"""
        if not self.db_conn:
            return False
            
        required_tables = [
            'batch_processing_jobs',
            'video_processing_jobs', 
            'batch_progress_tracking',
            'batch_export_results'
        ]
        
        try:
            with self.db_conn.cursor() as cursor:
                for table in required_tables:
                    cursor.execute("""
                        SELECT COUNT(*) FROM information_schema.tables 
                        WHERE table_name = %s
                    """, (table,))
                    
                    count = cursor.fetchone()[0]
                    self.log_test(f"Table Creation: {table}", 
                                count > 0, f"Table {'exists' if count > 0 else 'missing'}")
                                
            return True
            
        except Exception as e:
            self.log_test("Table Creation Test", False, f"Error: {str(e)}")
            return False
            
    def test_helper_functions(self):
        """Test batch processing helper functions"""
        if not self.db_conn:
            return False
            
        try:
            with self.db_conn.cursor(cursor_factory=RealDictCursor) as cursor:
                # Test create_batch_job function
                cursor.execute("""
                    SELECT create_batch_job(
                        'Test Batch',
                        ARRAY[]::INTEGER[],
                        '{"face_detection": true}'::JSONB
                    ) as batch_id;
                """)
                
                result = cursor.fetchone()
                if result and result['batch_id']:
                    self.log_test("Helper Function: create_batch_job", True, 
                                f"Created batch: {result['batch_id']}")
                    
                    # Test get_next_batch_video_job function
                    cursor.execute("SELECT * FROM get_next_batch_video_job(3);")
                    self.log_test("Helper Function: get_next_batch_video_job", True, 
                                "Function executed successfully")
                    
                    self.db_conn.commit()
                    return True
                else:
                    self.log_test("Helper Function: create_batch_job", False, 
                                "Failed to create batch job")
                    return False
                    
        except Exception as e:
            self.log_test("Helper Functions Test", False, f"Error: {str(e)}")
            self.db_conn.rollback()
            return False
            
    def test_views_creation(self):
        """Test if views were created correctly"""
        if not self.db_conn:
            return False
            
        required_views = ['batch_processing_summary', 'active_video_jobs']
        
        try:
            with self.db_conn.cursor() as cursor:
                for view in required_views:
                    cursor.execute("""
                        SELECT COUNT(*) FROM information_schema.views 
                        WHERE table_name = %s
                    """, (view,))
                    
                    count = cursor.fetchone()[0]
                    self.log_test(f"View Creation: {view}", 
                                count > 0, f"View {'exists' if count > 0 else 'missing'}")
                                
                    if count > 0:
                        # Test if view is queryable
                        cursor.execute(f"SELECT COUNT(*) FROM {view};")
                        self.log_test(f"View Query: {view}", True, "View is queryable")
                        
            return True
            
        except Exception as e:
            self.log_test("Views Test", False, f"Error: {str(e)}")
            return False
            
    def test_directus_connection(self):
        """Test Directus API connection"""
        try:
            # Test Directus health
            response = requests.get(f"{DIRECTUS_CONFIG['base_url']}/server/ping", 
                                  timeout=10)
            
            if response.status_code == 200:
                self.log_test("Directus Connection", True, "Directus server is responding")
                
                # Try to authenticate
                auth_response = requests.post(
                    f"{DIRECTUS_CONFIG['base_url']}/auth/login",
                    json={
                        'email': DIRECTUS_CONFIG['admin_email'],
                        'password': DIRECTUS_CONFIG['admin_password']
                    },
                    timeout=10
                )
                
                if auth_response.status_code == 200:
                    auth_data = auth_response.json()
                    self.directus_token = auth_data.get('data', {}).get('access_token')
                    self.log_test("Directus Authentication", True, "Successfully authenticated")
                    return True
                else:
                    self.log_test("Directus Authentication", False, 
                                f"Auth failed: {auth_response.status_code}")
                    
            else:
                self.log_test("Directus Connection", False, 
                            f"Server not responding: {response.status_code}")
                            
        except Exception as e:
            self.log_test("Directus Connection", False, f"Connection error: {str(e)}")
            
        return False
        
    def test_directus_collections(self):
        """Test if Directus can see the new collections"""
        if not self.directus_token:
            self.log_test("Directus Collections", False, "No authentication token")
            return False
            
        headers = {'Authorization': f'Bearer {self.directus_token}'}
        
        try:
            # Get all collections
            response = requests.get(
                f"{DIRECTUS_CONFIG['base_url']}/collections",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                collections = response.json().get('data', [])
                collection_names = [c.get('collection') for c in collections]
                
                required_collections = [
                    'batch_processing_jobs',
                    'video_processing_jobs',
                    'batch_progress_tracking',
                    'batch_export_results'
                ]
                
                found_collections = []
                missing_collections = []
                
                for collection in required_collections:
                    if collection in collection_names:
                        found_collections.append(collection)
                    else:
                        missing_collections.append(collection)
                        
                if missing_collections:
                    self.log_test("Directus Collections", False, 
                                f"Missing: {', '.join(missing_collections)}")
                else:
                    self.log_test("Directus Collections", True, 
                                f"All collections found: {', '.join(found_collections)}")
                    return True
                    
            else:
                self.log_test("Directus Collections", False, 
                            f"API error: {response.status_code}")
                            
        except Exception as e:
            self.log_test("Directus Collections", False, f"Error: {str(e)}")
            
        return False
        
    def test_docker_services(self):
        """Test if Docker services are running"""
        try:
            import subprocess
            
            # Check if docker-compose services are running
            result = subprocess.run(['docker', 'ps', '--format', 'table {{.Names}}\t{{.Status}}'], 
                                  capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                running_services = result.stdout
                
                required_services = ['auriel-postgres', 'auriel-directus', 'auriel-redis']
                services_found = []
                services_missing = []
                
                for service in required_services:
                    if service in running_services and 'Up' in running_services:
                        services_found.append(service)
                    else:
                        services_missing.append(service)
                        
                if services_missing:
                    self.log_test("Docker Services", False, 
                                f"Missing/Down: {', '.join(services_missing)}")
                else:
                    self.log_test("Docker Services", True, 
                                f"All services running: {', '.join(services_found)}")
                    return True
                    
            else:
                self.log_test("Docker Services", False, "Docker command failed")
                
        except Exception as e:
            self.log_test("Docker Services", False, f"Error checking Docker: {str(e)}")
            
        return False
        
    def create_test_data(self):
        """Create test data for batch processing"""
        if not self.db_conn:
            return False
            
        try:
            with self.db_conn.cursor(cursor_factory=RealDictCursor) as cursor:
                # Create test videos if they don't exist
                cursor.execute("""
                    INSERT INTO videos (title, description, file_path, duration, status)
                    VALUES 
                        ('Test Video 1', 'First test video', '/test/video1.mp4', 30000, 'uploaded'),
                        ('Test Video 2', 'Second test video', '/test/video2.mp4', 45000, 'uploaded'),
                        ('Test Video 3', 'Third test video', '/test/video3.mp4', 60000, 'uploaded')
                    ON CONFLICT DO NOTHING
                    RETURNING id;
                """)
                
                video_results = cursor.fetchall()
                
                if video_results:
                    video_ids = [row['id'] for row in video_results]
                    
                    # Create a test batch job
                    cursor.execute("""
                        SELECT create_batch_job(
                            'Integration Test Batch',
                            %s,
                            '{"face_detection": true, "viral_analysis": true, "audio_intelligence": true}'::JSONB
                        ) as batch_id;
                    """, (video_ids,))
                    
                    batch_result = cursor.fetchone()
                    
                    if batch_result and batch_result['batch_id']:
                        self.log_test("Test Data Creation", True, 
                                    f"Created batch with {len(video_ids)} videos")
                        self.db_conn.commit()
                        return True
                        
                self.log_test("Test Data Creation", False, "Failed to create test data")
                
        except Exception as e:
            self.log_test("Test Data Creation", False, f"Error: {str(e)}")
            self.db_conn.rollback()
            
        return False
        
    def run_all_tests(self):
        """Run all integration tests"""
        print("=== Batch Processing Schema Integration Test ===")
        print(f"Started at: {datetime.now().isoformat()}")
        print()
        
        # Database tests
        if self.connect_to_database():
            self.test_schema_migration()
            self.test_table_creation()
            self.test_helper_functions()
            self.test_views_creation()
            self.create_test_data()
            
        # External service tests
        self.test_docker_services()
        self.test_directus_connection()
        
        if self.directus_token:
            self.test_directus_collections()
            
        # Summary
        print("\n=== Test Summary ===")
        passed = sum(1 for test in self.test_results if test['status'] == 'PASS')
        total = len(self.test_results)
        
        print(f"Passed: {passed}/{total} tests")
        
        if passed == total:
            print("✓ All tests passed! Batch processing schema integration is working correctly.")
        else:
            print(f"✗ {total - passed} tests failed. Check the details above.")
            
        # Save detailed results
        with open('batch_processing_test_results.json', 'w') as f:
            json.dump({
                'summary': {
                    'total_tests': total,
                    'passed': passed,
                    'failed': total - passed,
                    'timestamp': datetime.now().isoformat()
                },
                'details': self.test_results
            }, f, indent=2)
            
        print(f"\nDetailed results saved to: batch_processing_test_results.json")
        
        # Cleanup
        if self.db_conn:
            self.db_conn.close()
            
        return passed == total

if __name__ == "__main__":
    tester = BatchProcessingSchemaTest()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)