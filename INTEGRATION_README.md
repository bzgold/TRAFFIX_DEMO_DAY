# TRAFFIX Integration Guide

## 🎯 Overview

Your Vercel frontend is now fully integrated with the TRAFFIX Python backend!

## 📁 Architecture

```
TRAFFIX_demo_final/
├── code/                          # Next.js Frontend (Vercel)
│   ├── app/                       # Next.js pages
│   ├── components/                # React components (now using real data)
│   └── lib/                       # API client & context
│       ├── api-client.ts         # Backend API wrapper
│       └── traffix-context.tsx   # Global state management
│
├── api/                           # FastAPI Backend
│   └── main.py                   # API server with all endpoints
│
├── agents/                        # LangGraph Agents
│   ├── supervisor.py             # Query routing
│   ├── research.py               # Data gathering
│   └── writer.py                 # Report generation
│
├── data/                          # Database Layer
│   ├── queries.py                # PostgreSQL queries
│   └── db_connection.py          # Database connection
│
└── utils/                         # Utilities
    ├── tavily_client.py          # News API client
    ├── date_ranges.py            # Date utilities
    └── cache.py                  # Caching layer
```

## 🚀 Running the System

### Step 1: Start the Python Backend

```bash
# From project root
cd /Users/betsyberenback-gold/AIE8/AIE8/AIE8/TRAFFIX_demo_final

# Activate virtual environment
source .venv/bin/activate

# Start FastAPI server
cd api
python main.py
```

The API will start on `http://localhost:8000`

**Test the API:**
```bash
# Health check
curl http://localhost:8000/api/health

# Test metrics
curl -X POST http://localhost:8000/api/metrics \
  -H "Content-Type: application/json" \
  -d '{"region": "Virginia", "time_period": "MTD"}'
```

### Step 2: Configure Next.js Frontend

```bash
cd code

# Create environment file
cat > .env.local << EOF
NEXT_PUBLIC_API_URL=http://localhost:8000
EOF
```

### Step 3: Install Frontend Dependencies

```bash
# In the code/ directory
npm install

# Or if using yarn
yarn install
```

### Step 4: Start Next.js Development Server

```bash
npm run dev
# or
yarn dev
```

The frontend will start on `http://localhost:3000`

## 🔌 API Endpoints

### Dashboard Metrics
```
POST /api/metrics
Body: { "region": "Virginia", "time_period": "MTD" }
Returns: Total trips, reliability, efficiency, active events
```

### Road Events
```
POST /api/events
Body: { "region": "Virginia", "time_period": "MTD", "limit": 20 }
Returns: Recent traffic events from PostgreSQL
```

### News Feed
```
POST /api/news
Body: { "region": "Virginia", "days": 7 }
Returns: Latest traffic news from Tavily API
```

### Map Data
```
POST /api/map-data
Body: { "region": "Virginia", "time_period": "MTD" }
Returns: Events with coordinates for map visualization
```

### Chat
```
POST /api/chat
Body: {
  "message": "Why was traffic bad yesterday?",
  "persona": "manager",
  "mode": "quick",
  "region": "Virginia",
  "time_period": "MTD"
}
Returns: AI-generated response from LangGraph agents
```

## 🎨 Frontend Components

All components now fetch real data:

### ✅ BanNumbers
- Displays dashboard metrics from `/api/metrics`
- Shows: Total Trips, Forecast, Reliability, Active Events
- Updates when region or time period changes

### ✅ RoadEvents
- Shows recent events from `/api/events`
- Real-time PostgreSQL data
- Event types, severity, locations

### ✅ NewsFeed
- Fetches news from `/api/news` (Tavily API)
- Traffic and transportation news
- Region-aware searches

### ✅ ChatInterface
- Connected to LangGraph agents via `/api/chat`
- Supports 3 personas: Executive, Manager, Analyst
- Two modes: Quick, Deep
- Context-aware (region + time period)

### ✅ TimePeriodSelector
- MTD, QTD, YTD, Custom Range
- Triggers refresh across all components
- POC date constraints (Oct 19 - Nov 2, 2025)

### ✅ PlatformHeader
- Region selector: DC, VA, All
- Integrated with time period selector
- Global state management

## 🔄 State Management

The frontend uses React Context (`TraffixProvider`) for global state:

```typescript
const { 
  region,           // 'Virginia' | 'District of Columbia' | 'All'
  setRegion,
  timePeriod,       // 'MTD' | 'QTD' | 'YTD' | 'CUSTOM'
  setTimePeriod,
  customDateRange,  // { start: string, end: string }
  refreshTrigger    // Number that changes to trigger refreshes
} = useTraffixContext()
```

All components automatically re-fetch data when these values change.

## 📊 Data Flow

```
User Action (Region/Time Change)
    ↓
TraffixContext State Update
    ↓
Component useEffect Triggers
    ↓
API Client (api-client.ts)
    ↓
FastAPI Backend (main.py)
    ↓
┌──────────────────┬──────────────────┐
│                  │                  │
PostgreSQL      Tavily API      LangGraph Agents
(Events,        (News)          (Chat)
Metrics,
Trips)
```

## 🧪 Testing the Integration

### Test 1: Dashboard Metrics
1. Open http://localhost:3000
2. Change region from VA to DC
3. Watch BAN numbers update
4. Change time period from MTD to QTD
5. Verify numbers change

### Test 2: Chat Interface
1. Click "Ask the Analyst" panel
2. Select "Manager" persona
3. Select "Quick" mode
4. Type: "Why was traffic congested this week?"
5. Verify AI response appears

### Test 3: Real-time Events
1. Check "Recent Road Events" panel
2. Change region to "All"
3. Verify events from both DC and VA appear
4. Check event locations and descriptions

### Test 4: News Feed
1. Check "Latest News & Updates"
2. Change region
3. Verify news updates (may take a few seconds)
4. Click news items to open in new tab

## 🚨 Troubleshooting

### Backend not connecting?
```bash
# Check if API is running
curl http://localhost:8000/api/health

# Check logs in terminal where you ran `python main.py`
```

### Frontend can't reach API?
```bash
# Verify .env.local exists in code/
cat code/.env.local

# Should show:
# NEXT_PUBLIC_API_URL=http://localhost:8000

# Restart Next.js dev server
cd code
npm run dev
```

### Database errors?
```bash
# Test database connection
cd /Users/betsyberenback-gold/AIE8/AIE8/AIE8/TRAFFIX_demo_final
source .venv/bin/activate
python test_enhancements.py
```

### Empty data in components?
- Check browser console for errors (F12)
- Verify region is set correctly
- Try changing time period to "YTD" for more data
- Check API logs for errors

## 🎯 Next Steps

### For Development
1. Add more visualizations to DigitalTwinMap
2. Enhance AnalyticsGraphs with real data
3. Add export functionality for reports
4. Implement data caching on frontend

### For Production (Vercel)
1. Deploy FastAPI backend to cloud (AWS/GCP/Azure)
2. Update `NEXT_PUBLIC_API_URL` in Vercel environment variables
3. Add authentication if needed
4. Set up CORS properly for production domain
5. Enable rate limiting on API

## 📝 Environment Variables

### Backend (.env in project root)
```bash
OPENAI_API_KEY=your_key
TAVILY_API_KEY=your_key
DB_HOST=localhost
DB_PORT=5432
DB_NAME=traffix
DB_USER=your_user
DB_PASSWORD=your_password
```

### Frontend (.env.local in code/)
```bash
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 🎉 Success Checklist

- [ ] FastAPI backend running on port 8000
- [ ] Next.js frontend running on port 3000
- [ ] BAN numbers showing real PostgreSQL data
- [ ] Road events displaying from database
- [ ] News feed loading (or gracefully failing)
- [ ] Chat interface responding with AI answers
- [ ] Region selector working (DC, VA, All)
- [ ] Time period selector triggering data refresh
- [ ] No console errors in browser

## 🆘 Support

If you encounter issues:

1. **Check the terminal logs** - Both FastAPI and Next.js servers log detailed errors
2. **Check browser console** - Press F12 and look for red errors
3. **Verify database connection** - Run `test_enhancements.py`
4. **Test API directly** - Use curl or Postman to test endpoints
5. **Check environment variables** - Ensure all required vars are set

---

**You're all set! Your TRAFFIX frontend is now powered by real data!** 🚀

