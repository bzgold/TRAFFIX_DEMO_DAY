"""Test script for TRAFFIX enhancements."""

import asyncio
from datetime import datetime

print("🧪 Testing TRAFFIX Enhancements\n" + "="*60)

async def test_enhancements():
    """Test all new features."""
    
    # Test 1: Date Range Utilities
    print("\n1️⃣  Testing Date Range Utilities...")
    from utils.date_ranges import get_date_range_by_type, get_poc_constraints
    
    poc_start, poc_end = get_poc_constraints()
    print(f"   ✅ POC Period: {poc_start.date()} to {poc_end.date()}")
    
    mtd = get_date_range_by_type("MTD")
    print(f"   ✅ MTD Range: {mtd['description']}")
    
    qtd = get_date_range_by_type("QTD")
    print(f"   ✅ QTD Range: {qtd['description']}")
    
    # Test 2: Region Support
    print("\n2️⃣  Testing 'All' Region Support...")
    from utils.config_loader import get_config
    
    config = get_config()
    regions = config.get("regions", [])
    print(f"   ✅ Available Regions: {', '.join(regions)}")
    assert "All" in regions, "'All' region not in config!"
    
    # Test 3: Detail Levels
    print("\n3️⃣  Testing Detail Levels...")
    detail_levels = config.get("detail_levels", {})
    print(f"   ✅ Detail Levels: {', '.join(detail_levels.keys())}")
    assert "executive" in detail_levels
    assert "manager" in detail_levels
    assert "analyst" in detail_levels
    
    # Test 4: Database Queries
    print("\n4️⃣  Testing Enhanced Database Queries...")
    from data.db_connection import initialize_database
    from data.queries import TrafficQueries
    
    await initialize_database()
    queries = TrafficQueries()
    
    # Test dashboard metrics with "All" region
    print("   Testing dashboard metrics with 'All' region...")
    metrics = await queries.get_dashboard_metrics(
        region="All",
        start_time=poc_start,
        end_time=poc_end
    )
    print(f"   ✅ Total Trips: {metrics['total_trips']:,.0f}")
    print(f"   ✅ Avg Reliability: {metrics['avg_reliability']:.1f}%")
    print(f"   ✅ Avg Efficiency: {metrics['avg_efficiency']:.1f}%")
    print(f"   ✅ Active Events: {metrics['active_events']:,}")
    
    # Test location-based search
    print("\n   Testing location-based event search...")
    events = await queries.find_event_by_location(
        road="I-395",
        start_time=poc_start,
        end_time=poc_end
    )
    print(f"   ✅ Found {len(events)} events on I-395")
    if events:
        print(f"   ✅ States: {set(e['state'] for e in events)}")
    
    # Test 5: Caching
    print("\n5️⃣  Testing Caching Layer...")
    from utils.cache import get_cache
    
    cache = get_cache()
    await cache.set("test_key", "test_value", ttl=60)
    value = await cache.get("test_key")
    assert value == "test_value"
    print("   ✅ Cache write/read working")
    await cache.clear()
    print("   ✅ Cache clear working")
    
    print("\n" + "="*60)
    print("✅ All Enhancement Tests PASSED!")
    print("="*60)
    
    print("\n🚀 Ready to run enhanced UI:")
    print("   streamlit run ui/streamlit_app_enhanced.py")
    
    return True


if __name__ == "__main__":
    try:
        asyncio.run(test_enhancements())
    except Exception as e:
        print(f"\n❌ Test failed: {e}")
        import traceback
        traceback.print_exc()

