#!/usr/bin/env python3
"""Setup script for news cache table using Python."""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from data.db_connection import get_db_connection

async def setup_news_cache():
    """Create news cache table in PostgreSQL."""
    
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("🗄️  Setting up News Cache in PostgreSQL")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    # Read SQL file
    sql_file = Path(__file__).parent / "data" / "create_news_cache_table.sql"
    
    if not sql_file.exists():
        print(f"❌ SQL file not found: {sql_file}")
        return False
    
    with open(sql_file, 'r') as f:
        sql = f.read()
    
    # Connect to database
    print("📊 Creating news_cache table...")
    
    try:
        db = get_db_connection()
        
        # Ensure connection is initialized
        if not db.pool:
            print("⏳ Initializing database connection...")
            await db.create_pool()
        
        # Execute SQL (split by semicolons to handle multiple statements)
        statements = [s.strip() for s in sql.split(';') if s.strip()]
        
        for statement in statements:
            if statement:
                await db.pool.execute(statement)
        
        print("✅ News cache table created successfully!")
        print("")
        
        # Verify table exists
        result = await db.pool.fetchrow("""
            SELECT 
                table_name, 
                (SELECT COUNT(*) FROM information_schema.columns 
                 WHERE table_name = 'news_cache') as column_count
            FROM information_schema.tables 
            WHERE table_name = 'news_cache'
        """)
        
        if result:
            print(f"📋 Table 'news_cache' created with {result['column_count']} columns")
            
            # Show columns
            columns = await db.pool.fetch("""
                SELECT column_name, data_type 
                FROM information_schema.columns 
                WHERE table_name = 'news_cache'
                ORDER BY ordinal_position
            """)
            
            print("\n📝 Columns:")
            for col in columns:
                print(f"   • {col['column_name']} ({col['data_type']})")
        
        print("")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        print("✅ Setup complete! News caching is ready.")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating table: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = asyncio.run(setup_news_cache())
    sys.exit(0 if success else 1)

