#!/usr/bin/env python3
"""
Database Health Check for Auriel AI
===================================

Comprehensive database health and performance check.
"""

import os
import psycopg2
from dotenv import load_dotenv
import json
from datetime import datetime

load_dotenv()

def get_connection():
    """Get database connection"""
    return psycopg2.connect(
        host=os.getenv('POSTGRES_HOST', 'localhost'),
        port=os.getenv('POSTGRES_PORT', '5432'),
        database=os.getenv('POSTGRES_DB', 'auriel_ai_db'),
        user=os.getenv('POSTGRES_USER', 'postgres'),
        password=os.getenv('POSTGRES_PASSWORD', 'AurielDB2024!')
    )

def check_database_health():
    """Comprehensive database health check"""
    conn = get_connection()
    cursor = conn.cursor()
    
    report = {
        "timestamp": datetime.now().isoformat(),
        "database": {},
        "performance": {},
        "schema": {},
        "recommendations": []
    }
    
    # Basic info
    cursor.execute("SELECT version()")
    report["database"]["version"] = cursor.fetchone()[0]
    
    cursor.execute("SELECT pg_size_pretty(pg_database_size(current_database()))")
    report["database"]["size"] = cursor.fetchone()[0]
    
    # Performance metrics
    cursor.execute("""
        SELECT name, setting, unit, short_desc 
        FROM pg_settings 
        WHERE name IN ('shared_buffers', 'effective_cache_size', 'work_mem', 
                      'maintenance_work_mem', 'max_connections', 'max_worker_processes')
        ORDER BY name
    """)
    settings = cursor.fetchall()
    report["performance"]["settings"] = {row[0]: f"{row[1]} {row[2] or ''}" for row in settings}
    
    # Connection stats
    cursor.execute("""
        SELECT 
            COUNT(*) as total,
            COUNT(*) FILTER (WHERE state = 'active') as active,
            COUNT(*) FILTER (WHERE state = 'idle') as idle,
            COUNT(*) FILTER (WHERE state = 'idle in transaction') as idle_in_transaction
        FROM pg_stat_activity
        WHERE datname = current_database()
    """)
    conn_stats = cursor.fetchone()
    report["performance"]["connections"] = {
        "total": conn_stats[0],
        "active": conn_stats[1],
        "idle": conn_stats[2],
        "idle_in_transaction": conn_stats[3]
    }
    
    # Schema check
    cursor.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema = 'public' 
        ORDER BY table_name
    """)
    tables = [row[0] for row in cursor.fetchall()]
    report["schema"]["total_tables"] = len(tables)
    report["schema"]["tables"] = tables
    
    # Check for Auriel AI tables
    required_tables = ['videos', 'clips', 'analysis_results', 'users', 'teams']
    missing_tables = [t for t in required_tables if t not in tables]
    report["schema"]["missing_core_tables"] = missing_tables
    
    # Generate recommendations
    if missing_tables:
        report["recommendations"].append({
            "priority": "CRITICAL",
            "issue": "Missing core Auriel AI tables",
            "action": "Run database migration scripts to create required schema",
            "impact": "Application cannot function without core tables"
        })
    
    shared_buffers = report["performance"]["settings"].get("shared_buffers", "128MB")
    if "128MB" in shared_buffers:
        report["recommendations"].append({
            "priority": "HIGH",
            "issue": "Default shared_buffers configuration",
            "action": "Increase shared_buffers to 2GB for 8GB RAM server",
            "impact": "10-20x query performance improvement"
        })
    
    cursor.close()
    conn.close()
    
    return report

if __name__ == "__main__":
    report = check_database_health()
    print(json.dumps(report, indent=2))