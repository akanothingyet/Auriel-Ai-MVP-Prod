"""
Database Connection Management
=============================

Provides async database connection pooling for API endpoints
"""

import os
import logging
from typing import Optional
from contextlib import asynccontextmanager
import asyncpg
from asyncpg.pool import Pool

logger = logging.getLogger(__name__)

# Global connection pool
_connection_pool: Optional[Pool] = None

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL") or os.getenv("SUPABASE_DB_URL")
if not DATABASE_URL:
    # Construct from individual components
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = os.getenv("DB_PORT", "54322")
    DB_NAME = os.getenv("DB_NAME", "postgres")
    DB_USER = os.getenv("DB_USER", "postgres")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "postgres")
    DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"


async def initialize_database_pool(
    min_size: int = 10,
    max_size: int = 20,
    command_timeout: float = 60.0
) -> Pool:
    """
    Initialize the global database connection pool
    """
    global _connection_pool
    
    if _connection_pool is not None:
        return _connection_pool
    
    try:
        logger.info("Initializing database connection pool...")
        
        _connection_pool = await asyncpg.create_pool(
            DATABASE_URL,
            min_size=min_size,
            max_size=max_size,
            command_timeout=command_timeout,
            server_settings={
                'jit': 'off'  # Disable JIT for better performance with small queries
            }
        )
        
        # Test the connection
        async with _connection_pool.acquire() as conn:
            version = await conn.fetchval("SELECT version()")
            logger.info(f"Connected to database: {version}")
        
        return _connection_pool
        
    except Exception as e:
        logger.error(f"Failed to initialize database pool: {e}")
        raise


async def close_database_pool():
    """
    Close the global database connection pool
    """
    global _connection_pool
    
    if _connection_pool is not None:
        await _connection_pool.close()
        _connection_pool = None
        logger.info("Database connection pool closed")


def get_pool() -> Optional[Pool]:
    """
    Get the global connection pool
    """
    return _connection_pool


@asynccontextmanager
async def get_db_connection():
    """
    Async context manager for database connections
    
    Usage:
        async with get_db_connection() as conn:
            result = await conn.fetch("SELECT * FROM users")
    """
    pool = get_pool()
    
    if pool is None:
        raise RuntimeError("Database pool not initialized. Call initialize_database_pool() first.")
    
    async with pool.acquire() as connection:
        try:
            yield connection
        except Exception as e:
            logger.error(f"Database operation error: {e}")
            raise


@asynccontextmanager
async def get_db_transaction():
    """
    Async context manager for database transactions
    
    Usage:
        async with get_db_transaction() as conn:
            await conn.execute("INSERT INTO ...")
            await conn.execute("UPDATE ...")
            # Automatically commits on success, rolls back on error
    """
    pool = get_pool()
    
    if pool is None:
        raise RuntimeError("Database pool not initialized. Call initialize_database_pool() first.")
    
    async with pool.acquire() as connection:
        async with connection.transaction():
            try:
                yield connection
            except Exception as e:
                logger.error(f"Transaction error: {e}")
                raise


# FastAPI dependency for database connections
async def get_db():
    """
    FastAPI dependency for database connections
    
    Usage:
        @router.get("/users")
        async def get_users(db=Depends(get_db)):
            return await db.fetch("SELECT * FROM users")
    """
    pool = get_pool()
    
    if pool is None:
        raise RuntimeError("Database pool not initialized")
    
    async with pool.acquire() as connection:
        try:
            yield connection
        finally:
            # Connection is automatically released back to pool
            pass


# Utility functions for common queries
async def execute_query(query: str, *args, **kwargs):
    """Execute a query and return results"""
    async with get_db_connection() as conn:
        return await conn.fetch(query, *args, **kwargs)


async def execute_one(query: str, *args, **kwargs):
    """Execute a query and return single result"""
    async with get_db_connection() as conn:
        return await conn.fetchrow(query, *args, **kwargs)


async def execute_scalar(query: str, *args, **kwargs):
    """Execute a query and return scalar value"""
    async with get_db_connection() as conn:
        return await conn.fetchval(query, *args, **kwargs)


async def execute_many(query: str, *args, **kwargs):
    """Execute a query that doesn't return results"""
    async with get_db_connection() as conn:
        return await conn.execute(query, *args, **kwargs)