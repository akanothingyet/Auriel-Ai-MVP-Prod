import asyncio
import asyncpg

async def check_tables():
    conn = await asyncpg.connect(
        host='localhost',
        port=5432,
        database='auriel_ai_db',
        user='postgres',
        password='AurielDB2024!'
    )
    
    # Get all tables
    tables = await conn.fetch("""
        SELECT tablename FROM pg_tables 
        WHERE schemaname = 'public'
        ORDER BY tablename;
    """)
    
    print("Tables in database:")
    for table in tables:
        print(f"  - {table['tablename']}")
    
    # Check for video_clips table specifically
    video_clips_exists = await conn.fetchval("""
        SELECT EXISTS (
            SELECT 1 FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name = 'video_clips'
        );
    """)
    
    print(f"\nvideo_clips table exists: {video_clips_exists}")
    
    await conn.close()

if __name__ == "__main__":
    asyncio.run(check_tables())