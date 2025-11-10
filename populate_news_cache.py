#!/usr/bin/env python3
"""
Populate news cache with diverse articles for AI chatbot context.
Fetches multiple batches of traffic and political/economic news.
"""

import asyncio
import sys
from pathlib import Path
from datetime import datetime
from typing import List, Dict

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from data.db_connection import get_db_connection
from data.queries import TrafficQueries
from utils.tavily_client import TavilyClient

# Diverse search queries for traffic articles
TRAFFIC_QUERIES = [
    "Washington DC Virginia traffic congestion accidents",
    "VDOT highway construction road closure delays",
    "I-95 I-495 traffic jam Washington beltway",
    "DC Virginia traffic incidents highway accidents",
    "traffic delays Northern Virginia commute",
    "road construction VDOT highway maintenance",
    "Washington DC traffic accidents emergency response",
    "Virginia highway traffic congestion rush hour",
]

# Diverse search queries for political/economic articles
POLITICAL_QUERIES = [
    "Washington DC government shutdown federal employees",
    "metro WMATA delays shutdown funding",
    "Virginia governor transportation infrastructure",
    "federal government return to work commute",
    "DC economy consumer spending retail",
    "airplane travel airport delays Washington Dulles Reagan",
    "metro rail delays WMATA shutdown",
    "infrastructure bill transportation funding Virginia DC",
    "federal workers commute government shutdown impact",
    "economic downturn consumer spending DC Virginia",
]

REGIONS = ["Virginia", "District of Columbia", "All"]

async def fetch_and_cache_articles(
    queries_obj: TrafficQueries,
    tavily: TavilyClient,
    search_query: str,
    category: str,
    region: str,
    max_results: int = 5
) -> int:
    """
    Fetch articles from Tavily and cache them.
    Returns number of articles cached.
    """
    try:
        # Search Tavily
        results = await tavily.search(
            query=search_query,
            max_results=max_results,
            search_depth="basic"
        )
        
        cached_count = 0
        
        for result in results.get("results", []):
            title = result.get("title", "")
            url = result.get("url", "")
            content = result.get("content", "")
            
            if not title or not url:
                continue
            
            summary = content[:300] if content else title
            published_str = result.get("published_date", "")
            
            # Parse published date
            published_date = None
            if published_str:
                try:
                    published_date = datetime.fromisoformat(published_str.replace("Z", "+00:00"))
                except:
                    published_date = datetime.now()
            else:
                published_date = datetime.now()
            
            # Extract keywords from search query
            keywords = [w for w in search_query.split() if len(w) > 4][:5]
            
            # Cache to PostgreSQL
            success = await queries_obj.cache_news_article(
                title=title,
                url=url,
                summary=summary,
                published_date=published_date,
                source=result.get("source", "News"),
                category=category,
                keywords=keywords,
                content=content,
                region=region
            )
            
            if success:
                cached_count += 1
        
        return cached_count
        
    except Exception as e:
        print(f"   ⚠️  Error fetching articles: {e}")
        return 0


async def populate_cache():
    """Main function to populate news cache."""
    
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("📰 POPULATING NEWS CACHE")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print()
    print("This will fetch and cache articles for:")
    print(f"  • {len(TRAFFIC_QUERIES)} traffic search queries")
    print(f"  • {len(POLITICAL_QUERIES)} political/economic search queries")
    print(f"  • {len(REGIONS)} regions")
    print(f"  • Estimated: {(len(TRAFFIC_QUERIES) + len(POLITICAL_QUERIES)) * len(REGIONS) * 5} articles")
    print()
    print("⏳ This will take 5-10 minutes...")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print()
    
    # Initialize connections
    db = get_db_connection()
    if not db.pool:
        await db.create_pool()
    
    queries_obj = TrafficQueries(db)
    tavily = TavilyClient()
    
    total_cached = 0
    total_attempted = 0
    
    # Process each region
    for region_idx, region in enumerate(REGIONS, 1):
        print(f"\n🌍 REGION {region_idx}/{len(REGIONS)}: {region}")
        print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
        
        # Traffic articles
        print(f"\n🚗 Fetching TRAFFIC articles for {region}...")
        for i, query in enumerate(TRAFFIC_QUERIES, 1):
            print(f"   [{i}/{len(TRAFFIC_QUERIES)}] {query[:60]}...")
            cached = await fetch_and_cache_articles(
                queries_obj,
                tavily,
                query,
                "traffic",
                region,
                max_results=5
            )
            total_cached += cached
            total_attempted += 5
            print(f"      ✅ Cached {cached}/5 articles")
            
            # Small delay to avoid rate limiting
            await asyncio.sleep(1)
        
        # Political/economic articles
        print(f"\n🏛️  Fetching POLITICAL/ECONOMIC articles for {region}...")
        for i, query in enumerate(POLITICAL_QUERIES, 1):
            print(f"   [{i}/{len(POLITICAL_QUERIES)}] {query[:60]}...")
            cached = await fetch_and_cache_articles(
                queries_obj,
                tavily,
                query,
                "political_economy",
                region,
                max_results=5
            )
            total_cached += cached
            total_attempted += 5
            print(f"      ✅ Cached {cached}/5 articles")
            
            # Small delay to avoid rate limiting
            await asyncio.sleep(1)
    
    # Final statistics
    print("\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print("✅ CACHE POPULATION COMPLETE!")
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    print()
    
    # Get final statistics from database
    stats = await db.pool.fetchrow("""
        SELECT 
            COUNT(*) as total,
            COUNT(*) FILTER (WHERE category = 'traffic') as traffic,
            COUNT(*) FILTER (WHERE category = 'political_economy') as political,
            COUNT(DISTINCT region) as regions,
            COUNT(DISTINCT source) as sources,
            pg_size_pretty(pg_total_relation_size('news_cache')) as size
        FROM news_cache
    """)
    
    print(f"📊 DATABASE STATISTICS:")
    print(f"   Total Articles in DB: {stats['total']}")
    print(f"   • Traffic: {stats['traffic']}")
    print(f"   • Political/Economy: {stats['political']}")
    print(f"   Regions: {stats['regions']}")
    print(f"   Unique Sources: {stats['sources']}")
    print(f"   Database Size: {stats['size']}")
    print()
    print(f"📈 THIS SESSION:")
    print(f"   Attempted: {total_attempted} articles")
    print(f"   Successfully Cached: {total_cached} articles")
    print(f"   Success Rate: {(total_cached/total_attempted*100):.1f}%")
    print()
    print("🤖 AI CHATBOT NOW HAS RICH CONTEXT!")
    print("   The chatbot can reference all these articles when answering")
    print("   questions about traffic and transportation issues.")
    print()
    print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
    
    return total_cached


if __name__ == "__main__":
    print()
    try:
        cached = asyncio.run(populate_cache())
        print()
        sys.exit(0)
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user. Partial cache saved.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

