#!/usr/bin/env python3
"""
Comprehensive Phase 3 Test Suite
Tests all real-time features, edge functions, and storage components
"""

import asyncio
import json
import time
import uuid
import psycopg2
import requests
from datetime import datetime
from typing import Dict, List, Any

class Phase3TestSuite:
    def __init__(self):
        self.db_config = {
            'host': 'localhost',
            'port': 5432,
            'database': 'auriel_ai_db',
            'user': 'os.getenv('MINIO_ROOT_USER')',
            'password': 'os.getenv('MINIO_ROOT_PASSWORD')'
        }
        self.base_url = 'http://localhost:5003'
        self.test_results = []
        
    def connect_db(self):
        """Connect to the database"""
        return psycopg2.connect(**self.db_config)
    
    def log_test(self, test_name: str, success: bool, details: str = ""):
        """Log test result"""
        result = {
            'test': test_name,
            'success': success,
            'details': details,
            'timestamp': datetime.now().isoformat()
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} {test_name}: {details}")
    
    def test_database_connection(self):
        """Test database connectivity"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            cursor.execute("SELECT version();")
            version = cursor.fetchone()[0]
            cursor.close()
            conn.close()
            self.log_test("Database Connection", True, f"Connected to {version[:50]}")
            return True
        except Exception as e:
            self.log_test("Database Connection", False, str(e))
            return False
    
    def test_realtime_tables(self):
        """Test real-time enabled tables"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Check if real-time publication exists
            cursor.execute("""
                SELECT pubname, schemaname, tablename 
                FROM pg_publication_tables 
                WHERE pubname = 'supabase_realtime'
                ORDER BY tablename;
            """)
            
            tables = cursor.fetchall()
            expected_tables = ['ai_analysis', 'generated_clips', 'processing_jobs', 'video_projects']
            found_tables = [table[2] for table in tables]
            
            missing_tables = set(expected_tables) - set(found_tables)
            
            if missing_tables:
                self.log_test("Real-time Tables", False, f"Missing tables: {missing_tables}")
                return False
            else:
                self.log_test("Real-time Tables", True, f"All {len(found_tables)} tables configured")
                return True
                
        except Exception as e:
            self.log_test("Real-time Tables", False, str(e))
            return False
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()
    
    def test_presence_system(self):
        """Test user presence tracking"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Test user presence functions
            test_user_id = str(uuid.uuid4())
            test_presence_key = "video_project:test_123"
            
            # Test update_user_presence function
            cursor.execute("""
                SELECT update_user_presence(%s, %s, 'online', '{"test": true}')
            """, (test_user_id, test_presence_key))
            
            presence_result = cursor.fetchone()[0]
            
            # Test get_active_users function
            cursor.execute("SELECT get_active_users(%s)", (test_presence_key,))
            active_users = cursor.fetchall()
            
            # Cleanup
            cursor.execute("DELETE FROM user_presence WHERE user_id = %s", (test_user_id,))
            conn.commit()
            
            if len(active_users) > 0:
                self.log_test("Presence System", True, "Presence tracking functional")
                return True
            else:
                self.log_test("Presence System", False, "No active users found after update")
                return False
                
        except Exception as e:
            self.log_test("Presence System", False, str(e))
            return False
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()
    
    def test_broadcast_system(self):
        """Test broadcast messaging system"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Test broadcast_message function
            test_payload = {"test": "message", "timestamp": time.time()}
            
            cursor.execute("""
                SELECT broadcast_message('test_channel', 'info', %s)
            """, (json.dumps(test_payload),))
            
            message_result = cursor.fetchone()[0]
            
            # Verify message was stored
            cursor.execute("""
                SELECT * FROM broadcast_messages 
                WHERE channel = 'test_channel' 
                ORDER BY created_at DESC 
                LIMIT 1
            """)
            
            stored_message = cursor.fetchone()
            
            # Cleanup
            if stored_message:
                cursor.execute("DELETE FROM broadcast_messages WHERE id = %s", (stored_message[0],))
                conn.commit()
            
            if stored_message and stored_message[3] == test_payload:
                self.log_test("Broadcast System", True, "Broadcast messaging functional")
                return True
            else:
                self.log_test("Broadcast System", False, "Message not stored correctly")
                return False
                
        except Exception as e:
            self.log_test("Broadcast System", False, str(e))
            return False
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()
    
    def test_storage_buckets(self):
        """Test storage bucket configuration"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Check all required buckets exist
            cursor.execute("SELECT id, name, public FROM storage_buckets ORDER BY name")
            buckets = cursor.fetchall()
            
            required_buckets = ['analytics', 'clips', 'models', 'temp', 'thumbnails', 'videos']
            found_buckets = [bucket[1] for bucket in buckets]
            
            missing_buckets = set(required_buckets) - set(found_buckets)
            
            if missing_buckets:
                self.log_test("Storage Buckets", False, f"Missing buckets: {missing_buckets}")
                return False
            
            # Test storage policies
            cursor.execute("SELECT COUNT(*) FROM storage_policies WHERE is_active = true")
            policy_count = cursor.fetchone()[0]
            
            if policy_count >= 15:  # Should have at least 15 policies
                self.log_test("Storage Buckets", True, f"{len(found_buckets)} buckets, {policy_count} policies")
                return True
            else:
                self.log_test("Storage Buckets", False, f"Insufficient policies: {policy_count}")
                return False
                
        except Exception as e:
            self.log_test("Storage Buckets", False, str(e))
            return False
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()
    
    def test_storage_functions(self):
        """Test storage helper functions"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Test storage access check
            cursor.execute("""
                SELECT check_storage_access('videos', 'test/user123/video.mp4', 'SELECT', %s, 'authenticated')
            """, (str(uuid.uuid4()),))
            
            access_result = cursor.fetchone()[0]
            
            # Test file metadata storage
            test_user_id = str(uuid.uuid4())
            test_path = f"test/{test_user_id}/test_video.mp4"
            
            cursor.execute("""
                SELECT store_file_metadata('videos', %s, %s, 1000000, 'video/mp4', '/local/path/test.mp4')
            """, (test_path, test_user_id))
            
            stored_file = cursor.fetchone()[0]
            
            # Test URL generation
            cursor.execute("SELECT get_storage_url('videos', %s)", (test_path,))
            storage_url = cursor.fetchone()[0]
            
            # Cleanup
            cursor.execute("DELETE FROM storage_objects WHERE owner = %s", (test_user_id,))
            conn.commit()
            
            if storage_url:
                self.log_test("Storage Functions", True, "All storage functions working")
                return True
            else:
                self.log_test("Storage Functions", False, "URL generation failed")
                return False
                
        except Exception as e:
            self.log_test("Storage Functions", False, str(e))
            return False
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()
    
    def test_edge_function_structure(self):
        """Test edge function file structure"""
        import os
        
        edge_functions_dir = "supabase/functions"
        required_functions = [
            'process-video',
            'recognize-patterns', 
            'moderate-content',
            'predict-viral-score',
            'webhook-handler',
            'scheduled-jobs'
        ]
        
        missing_functions = []
        
        for func in required_functions:
            func_path = os.path.join(edge_functions_dir, func, "index.ts")
            if not os.path.exists(func_path):
                missing_functions.append(func)
        
        if missing_functions:
            self.log_test("Edge Function Structure", False, f"Missing: {missing_functions}")
            return False
        else:
            self.log_test("Edge Function Structure", True, f"All {len(required_functions)} functions present")
            return True
    
    def test_notification_triggers(self):
        """Test database notification triggers"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Check if triggers exist
            cursor.execute("""
                SELECT tgname, tgrelid::regclass 
                FROM pg_trigger 
                WHERE tgname LIKE 'notify_%' 
                ORDER BY tgname
            """)
            
            triggers = cursor.fetchall()
            
            expected_triggers = [
                'notify_ai_analysis_change',
                'notify_generated_clips_change', 
                'notify_processing_jobs_change',
                'notify_video_projects_change'
            ]
            
            found_triggers = [trigger[0] for trigger in triggers]
            missing_triggers = set(expected_triggers) - set(found_triggers)
            
            if missing_triggers:
                self.log_test("Notification Triggers", False, f"Missing: {missing_triggers}")
                return False
            else:
                self.log_test("Notification Triggers", True, f"{len(found_triggers)} triggers active")
                return True
                
        except Exception as e:
            self.log_test("Notification Triggers", False, str(e))
            return False
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()
    
    def test_processing_workflow(self):
        """Test end-to-end processing workflow"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Create test video project
            test_video_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO video_projects (id, title, status, duration_ms)
                VALUES (%s, 'Test Video', 'processing', 30000)
            """, (test_video_id,))
            
            # Create test processing job
            test_job_id = str(uuid.uuid4())
            cursor.execute("""
                INSERT INTO processing_jobs (id, video_project_id, job_type, status, priority)
                VALUES (%s, %s, 'ai_processing', 'queued', 'normal')
            """, (test_job_id, test_video_id))
            
            # Create test AI analysis
            cursor.execute("""
                INSERT INTO ai_analysis (video_id, analysis_type, status, confidence_score)
                VALUES (%s, 'test_analysis', 'completed', 0.95)
            """, (test_video_id,))
            
            # Verify all records were created
            cursor.execute("SELECT COUNT(*) FROM video_projects WHERE id = %s", (test_video_id,))
            video_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM processing_jobs WHERE id = %s", (test_job_id,))
            job_count = cursor.fetchone()[0]
            
            cursor.execute("SELECT COUNT(*) FROM ai_analysis WHERE video_id = %s", (test_video_id,))
            analysis_count = cursor.fetchone()[0]
            
            # Cleanup
            cursor.execute("DELETE FROM ai_analysis WHERE video_id = %s", (test_video_id,))
            cursor.execute("DELETE FROM processing_jobs WHERE id = %s", (test_job_id,))
            cursor.execute("DELETE FROM video_projects WHERE id = %s", (test_video_id,))
            conn.commit()
            
            if video_count == 1 and job_count == 1 and analysis_count == 1:
                self.log_test("Processing Workflow", True, "End-to-end workflow functional")
                return True
            else:
                self.log_test("Processing Workflow", False, f"Records created: v{video_count}, j{job_count}, a{analysis_count}")
                return False
                
        except Exception as e:
            self.log_test("Processing Workflow", False, str(e))
            return False
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()
    
    def test_cleanup_functions(self):
        """Test cleanup functions"""
        try:
            conn = self.connect_db()
            cursor = conn.cursor()
            
            # Test cleanup_old_presence function
            cursor.execute("SELECT cleanup_old_presence()")
            
            # Test cleanup_temp_storage function  
            cursor.execute("SELECT cleanup_temp_storage()")
            cleanup_count = cursor.fetchone()[0]
            
            self.log_test("Cleanup Functions", True, f"Cleanup functions operational")
            return True
            
        except Exception as e:
            self.log_test("Cleanup Functions", False, str(e))
            return False
        finally:
            if 'cursor' in locals():
                cursor.close()
            if 'conn' in locals():
                conn.close()
    
    def run_all_tests(self):
        """Run all Phase 3 tests"""
        print("🚀 Starting Phase 3 Comprehensive Test Suite")
        print("=" * 60)
        
        tests = [
            self.test_database_connection,
            self.test_realtime_tables,
            self.test_notification_triggers,
            self.test_presence_system,
            self.test_broadcast_system,
            self.test_storage_buckets,
            self.test_storage_functions,
            self.test_edge_function_structure,
            self.test_processing_workflow,
            self.test_cleanup_functions
        ]
        
        passed = 0
        failed = 0
        
        for test in tests:
            try:
                if test():
                    passed += 1
                else:
                    failed += 1
            except Exception as e:
                failed += 1
                print(f"❌ FAIL {test.__name__}: Unexpected error - {e}")
        
        print("\n" + "=" * 60)
        print(f"📊 Test Results: {passed} passed, {failed} failed")
        
        if failed == 0:
            print("🎉 All Phase 3 tests PASSED! System is ready for production.")
        else:
            print(f"⚠️  {failed} tests failed. Review and fix issues before proceeding.")
        
        # Generate detailed report
        self.generate_test_report()
        
        return failed == 0
    
    def generate_test_report(self):
        """Generate detailed test report"""
        report = {
            'test_suite': 'Phase 3 Comprehensive Tests',
            'timestamp': datetime.now().isoformat(),
            'summary': {
                'total_tests': len(self.test_results),
                'passed': len([r for r in self.test_results if r['success']]),
                'failed': len([r for r in self.test_results if not r['success']]),
                'success_rate': round(len([r for r in self.test_results if r['success']]) / len(self.test_results) * 100, 2)
            },
            'results': self.test_results
        }
        
        with open('tests/phase3_test_report.json', 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"\n📋 Detailed report saved to: tests/phase3_test_report.json")
        print(f"🎯 Success Rate: {report['summary']['success_rate']}%")

if __name__ == "__main__":
    test_suite = Phase3TestSuite()
    success = test_suite.run_all_tests()
    exit(0 if success else 1)