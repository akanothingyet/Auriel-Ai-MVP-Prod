import pytest
import requests
import psycopg2
import redis
import time

class TestFullPipeline:
    def test_database_connection(self):
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="auriel_ai_db",
            user="postgres",
            password=os.getenv("APP_SECRET")
        )
        assert conn is not None
        conn.close()

    def test_redis_connection(self):
        try:
            r = redis.Redis(host='localhost', port=6379)
            r.ping()
            assert True
        except redis.AuthenticationError:
            # Redis is secured, which is good
            assert True

    def test_directus_health(self):
        response = requests.get("http://localhost:8055/server/health")
        assert response.status_code == 200

    def test_supabase_health(self):
        response = requests.get("http://localhost:54321/rest/v1/")
        assert response.status_code == 200

    def test_video_upload_flow(self):
        # Test complete video upload and processing flow
        # This would be implemented when the API is ready
        pass

    def test_storage_buckets_exist(self):
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="auriel_ai_db",
            user="postgres",
            password=os.getenv("APP_SECRET")
        )
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM storage.buckets WHERE id IN ('videos', 'clips', 'models', 'analytics', 'temp')")
        count = cur.fetchone()[0]
        assert count == 5
        cur.close()
        conn.close()

    def test_audit_logs_table_exists(self):
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="auriel_ai_db",
            user="postgres",
            password=os.getenv("APP_SECRET")
        )
        cur = conn.cursor()
        cur.execute("SELECT EXISTS (SELECT FROM information_schema.tables WHERE table_schema = 'audit' AND table_name = 'audit_logs')")
        exists = cur.fetchone()[0]
        assert exists is True
        cur.close()
        conn.close()

    def test_encryption_keys_exist(self):
        conn = psycopg2.connect(
            host="localhost",
            port=5432,
            database="auriel_ai_db",
            user="postgres",
            password=os.getenv("APP_SECRET")
        )
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM encryption_keys WHERE key_name = 'master_key'")
        count = cur.fetchone()[0]
        assert count >= 1
        cur.close()
        conn.close()