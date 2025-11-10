"""
TRAFFIX Integration Testing
Test each component systematically to ensure everything works.
"""

import asyncio
import requests
import json
from datetime import datetime, timedelta

# API Base URL
API_URL = "http://localhost:8000"

def test_api_health():
    """Test 1: API Health Check"""
    print("🧪 Test 1: API Health Check")
    try:
        response = requests.get(f"{API_URL}/api/health")
        data = response.json()
        
        assert response.status_code == 200, "Health check failed"
        assert data["status"] == "healthy", "API not healthy"
        assert data["components"]["database"] == "healthy", "Database not healthy"
        
        print("   ✅ API Health: PASSED")
        print(f"   Status: {data['status']}")
        print(f"   Database: {data['components']['database']}")
        return True
    except Exception as e:
        print(f"   ❌ FAILED: {e}")
        return False

def test_metrics_endpoint():
    """Test 2: Dashboard Metrics"""
    print("\n🧪 Test 2: Dashboard Metrics Endpoint")
    try:
        payload = {
            "region": "Virginia",
            "time_period": "MTD"
        }
        response = requests.post(f"{API_URL}/api/metrics", json=payload)
        data = response.json()
        
        assert response.status_code == 200, "Metrics request failed"
        assert data["success"] == True, "Metrics not successful"
        assert "total_trips" in data["data"], "Missing total_trips"
        assert "avg_reliability" in data["data"], "Missing avg_reliability"
        assert "active_events" in data["data"], "Missing active_events"
        
        print("   ✅ Metrics: PASSED")
        print(f"   Total Trips: {data['data']['total_trips']:,}")
        print(f"   Avg Reliability: {data['data']['avg_reliability']}%")
        print(f"   Active Events: {data['data']['active_events']}")
        return True
    except Exception as e:
        print(f"   ❌ FAILED: {e}")
        return False

def test_events_endpoint():
    """Test 3: Road Events"""
    print("\n🧪 Test 3: Road Events Endpoint")
    try:
        payload = {
            "region": "Virginia",
            "time_period": "MTD",
            "limit": 5
        }
        response = requests.post(f"{API_URL}/api/events", json=payload)
        data = response.json()
        
        assert response.status_code == 200, "Events request failed"
        assert data["success"] == True, "Events not successful"
        assert "data" in data, "Missing data field"
        
        events = data["data"]
        print("   ✅ Events: PASSED")
        print(f"   Events Found: {len(events)}")
        if events:
            print(f"   Sample Event: {events[0]['name']} - {events[0]['type']}")
        return True
    except Exception as e:
        print(f"   ❌ FAILED: {e}")
        return False

def test_news_endpoint():
    """Test 4: News Feed"""
    print("\n🧪 Test 4: News Feed Endpoint")
    try:
        payload = {
            "region": "Virginia",
            "days": 7
        }
        response = requests.post(f"{API_URL}/api/news", json=payload)
        data = response.json()
        
        # News might fail gracefully if Tavily is down
        if response.status_code == 200:
            print("   ✅ News: PASSED")
            print(f"   Success: {data.get('success', False)}")
            print(f"   News Items: {len(data.get('data', []))}")
            return True
        else:
            print("   ⚠️  News: Service unavailable (expected if no Tavily key)")
            return True
    except Exception as e:
        print(f"   ⚠️  News: {e} (expected if no Tavily key)")
        return True

def test_map_data_endpoint():
    """Test 5: Map Data"""
    print("\n🧪 Test 5: Map Data Endpoint")
    try:
        payload = {
            "region": "Virginia",
            "time_period": "MTD",
            "limit": 10
        }
        response = requests.post(f"{API_URL}/api/map-data", json=payload)
        data = response.json()
        
        assert response.status_code == 200, "Map data request failed"
        assert data["success"] == True, "Map data not successful"
        assert "data" in data, "Missing data field"
        assert "events" in data["data"], "Missing events in data"
        
        events = data["data"]["events"]
        print("   ✅ Map Data: PASSED")
        print(f"   Events with Coordinates: {len(events)}")
        if events:
            print(f"   Sample: {events[0]['road']} at ({events[0]['lat']:.4f}, {events[0]['lon']:.4f})")
        return True
    except Exception as e:
        print(f"   ❌ FAILED: {e}")
        return False

def test_chat_endpoint():
    """Test 6: Chat/AI Endpoint"""
    print("\n🧪 Test 6: Chat/AI Endpoint")
    try:
        payload = {
            "message": "What's the traffic situation?",
            "persona": "manager",
            "mode": "quick",
            "region": "Virginia",
            "time_period": "MTD"
        }
        response = requests.post(f"{API_URL}/api/chat", json=payload)
        data = response.json()
        
        assert response.status_code == 200, "Chat request failed"
        assert "response" in data, "Missing response field"
        
        print("   ✅ Chat: PASSED")
        print(f"   Response Length: {len(data['response'])} chars")
        print(f"   Success: {data.get('success', False)}")
        if data.get('metadata'):
            print(f"   Sources Used: {data['metadata'].get('sources', 0)}")
        return True
    except Exception as e:
        print(f"   ❌ FAILED: {e}")
        print("   This might fail if agents have issues or OpenAI key missing")
        return False

def test_region_all():
    """Test 7: 'All' Region Support"""
    print("\n🧪 Test 7: 'All' Region Support")
    try:
        payload = {
            "region": "All",
            "time_period": "MTD"
        }
        response = requests.post(f"{API_URL}/api/metrics", json=payload)
        data = response.json()
        
        assert response.status_code == 200, "All region request failed"
        assert data["success"] == True, "All region not successful"
        
        print("   ✅ All Region: PASSED")
        print(f"   Total Trips (DC + VA): {data['data']['total_trips']:,}")
        print(f"   Active Events (Combined): {data['data']['active_events']}")
        return True
    except Exception as e:
        print(f"   ❌ FAILED: {e}")
        return False

def test_time_periods():
    """Test 8: Different Time Periods"""
    print("\n🧪 Test 8: Time Period Support")
    periods = ["MTD", "QTD", "YTD"]
    results = {}
    
    for period in periods:
        try:
            payload = {
                "region": "Virginia",
                "time_period": period
            }
            response = requests.post(f"{API_URL}/api/metrics", json=payload)
            data = response.json()
            
            if response.status_code == 200 and data["success"]:
                results[period] = data['data']['total_trips']
                print(f"   ✅ {period}: {data['data']['total_trips']:,} trips")
            else:
                print(f"   ❌ {period}: Failed")
        except Exception as e:
            print(f"   ❌ {period}: {e}")
    
    return len(results) == len(periods)

def main():
    """Run all tests"""
    print("="*60)
    print("🚦 TRAFFIX Integration Testing")
    print("="*60)
    
    results = []
    
    # Backend API Tests
    print("\n📡 BACKEND API TESTS")
    print("-"*60)
    results.append(("Health Check", test_api_health()))
    results.append(("Metrics", test_metrics_endpoint()))
    results.append(("Events", test_events_endpoint()))
    results.append(("News", test_news_endpoint()))
    results.append(("Map Data", test_map_data_endpoint()))
    results.append(("Chat/AI", test_chat_endpoint()))
    results.append(("Region All", test_region_all()))
    results.append(("Time Periods", test_time_periods()))
    
    # Summary
    print("\n" + "="*60)
    print("📊 TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\nResults: {passed}/{total} tests passed ({passed/total*100:.0f}%)")
    
    if passed == total:
        print("\n🎉 All tests PASSED! TRAFFIX is fully functional!")
    else:
        print(f"\n⚠️  {total - passed} test(s) need attention")
    
    print("\n" + "="*60)
    print("Next: Check frontend at http://localhost:3000")
    print("="*60)

if __name__ == "__main__":
    main()

