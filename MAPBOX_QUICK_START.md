# 🗺️ Quick Start: Get Your Map Working in 2 Minutes

## ⚡ Fast Setup

### Step 1: Get Free Mapbox Token (1 minute)

1. **Open this link**: https://account.mapbox.com/auth/signup/
2. **Sign up** (free, no credit card)
3. **Copy your token** from https://account.mapbox.com/access-tokens/
   - It starts with `pk.`
   - Example: `pk.eyJ1IjoiZXhhbXBsZSIsImEiOiJja...`

### Step 2: Add Token to Project (30 seconds)

1. **Open**: `code/.env.local`
2. **Replace this line**:
   ```bash
   NEXT_PUBLIC_MAPBOX_TOKEN=pk.eyJ1IjoidHJhZmZpeCIsImEiOiJjbTJsYzJkNW4wMDJ6MmpzZWJscWN0YmpxIn0.demo
   ```
   
   **With your token**:
   ```bash
   NEXT_PUBLIC_MAPBOX_TOKEN=pk.YOUR_ACTUAL_TOKEN_HERE
   ```

### Step 3: Restart Frontend (30 seconds)

```bash
# Stop the frontend (Ctrl+C if running)
cd code
npm run dev
```

### ✅ Done!

Visit http://localhost:3000 - your map should now show with colored event markers!

---

## 🎨 What You'll See

The map will show:

- **🔴 Red dots** = Incidents & Traffic Jams
- **🟡 Orange dots** = Disabled Vehicles  
- **🔵 Blue dots** = Construction Work
- **🟣 Purple dots** = Obstructions
- **🔵 Cyan dots** = Weather events

**Click any dot** to see event details (road name, type, severity)

---

## 🐛 Troubleshooting

### Map is blank or shows error

**Problem**: Token not set or invalid

**Fix**:
1. Check `code/.env.local` has your token (starts with `pk.`)
2. Restart frontend: `npm run dev`
3. Verify token is active at https://account.mapbox.com/access-tokens/

### Map loads but no markers

**Problem**: Backend not returning data

**Fix**:
```bash
# Test API
curl -X POST http://localhost:8000/api/map-data \
  -H "Content-Type: application/json" \
  -d '{"region": "Virginia", "time_period": "CUSTOM", "limit": 10}'
```

Should return JSON with `events` array.

---

## 📊 Map Features

✅ **Region filtering**: Switch between DC, Virginia, All  
✅ **Time filtering**: Changes map based on selected period  
✅ **Auto-centering**: Map centers on selected region  
✅ **Interactive**: Pan, zoom, click markers  
✅ **Real data**: Shows actual events from PostgreSQL  
✅ **Color-coded**: Easy to spot event types  
✅ **Responsive**: Works on all screen sizes  

---

## 💰 Cost

**Mapbox free tier** = 50,000 map loads/month  
**Your demo** = ~100 loads/day max  
**Verdict**: Totally free for this demo! 🎉

---

**Questions?** See full guide in `code/MAPBOX_SETUP.md`

