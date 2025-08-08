import asyncio
import asyncpg

async def check_schema():
    conn = await asyncpg.connect(
        host='localhost',
        port=5432,
        database='auriel_ai_db',
        user='postgres',
        password='AurielDB2024!'
    )
    
    # Get video_clips columns
    columns = await conn.fetch("""
        SELECT column_name, data_type, is_nullable
        FROM information_schema.columns
        WHERE table_name = 'video_clips'
        ORDER BY ordinal_position;
    """)
    
    print("video_clips table schema:")
    for col in columns:
        print(f"  - {col['column_name']} ({col['data_type']}) {'NULL' if col['is_nullable'] == 'YES' else 'NOT NULL'}")
    
    await conn.close()

if __name__ == "__main__":
    asyncio.run(check_schema())