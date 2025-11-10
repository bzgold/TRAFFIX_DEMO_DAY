"""Test PostgreSQL database connection."""

import asyncio
import sys
from dotenv import load_dotenv

load_dotenv()

print("🔍 Testing PostgreSQL Connection\n" + "="*60)

async def test_connection():
    try:
        from data.db_connection import get_db_connection, initialize_database
        
        print("1. Initializing database connection...")
        await initialize_database()
        print("   ✅ Connection pool created\n")
        
        print("2. Getting database instance...")
        db = get_db_connection()
        print(f"   ✅ Database: {db.database}")
        print(f"   ✅ Host: {db.host}:{db.port}")
        print(f"   ✅ User: {db.user}\n")
        
        print("3. Testing query execution...")
        
        # Test query - check if tables exist
        test_query = """
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_name IN ('events', 'weather', 'trips')
            ORDER BY table_name;
        """
        
        results = await db.execute_query(test_query)
        
        if results:
            print("   ✅ Query executed successfully")
            print(f"   📊 Found {len(results)} tables:")
            for row in results:
                print(f"      • {row['table_name']}")
        else:
            print("   ⚠️  No tables found - database may be empty")
            
        print("\n4. Testing table row counts...")
        for table in ['events', 'weather', 'trips']:
            try:
                count_query = f"SELECT COUNT(*) as count FROM public.{table} LIMIT 1"
                result = await db.execute_query_one(count_query)
                if result:
                    print(f"   ✅ {table}: {result['count']:,} rows")
                else:
                    print(f"   ⚠️  {table}: No data")
            except Exception as e:
                print(f"   ❌ {table}: Error - {str(e)}")
        
        print("\n" + "="*60)
        print("✅ Database connection test PASSED!")
        print("="*60)
        return True
        
    except Exception as e:
        print(f"\n❌ Database connection FAILED!")
        print(f"Error: {e}")
        print("\n" + "="*60)
        print("Troubleshooting:")
        print("1. Check your .env file has correct DB credentials")
        print("2. Ensure PostgreSQL is running")
        print("3. Verify database name and tables exist")
        print("4. Check network connectivity to database")
        print("="*60)
        return False

if __name__ == "__main__":
    success = asyncio.run(test_connection())
    sys.exit(0 if success else 1)

