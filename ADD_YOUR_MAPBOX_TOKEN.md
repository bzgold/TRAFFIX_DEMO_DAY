# 🗺️ Add Your Mapbox Token

## Quick Steps:

### 1. Open this file in your editor:
```
code/.env.local
```

### 2. Find this line:
```bash
NEXT_PUBLIC_MAPBOX_TOKEN=YOUR_MAPBOX_TOKEN_HERE
```

### 3. Replace `YOUR_MAPBOX_TOKEN_HERE` with your actual Mapbox token

Your token should look like: `pk.eyJ1Ijo...` (starts with `pk.`)

Example:
```bash
NEXT_PUBLIC_MAPBOX_TOKEN=pk.eyJ1IjoibXl1c2VybmFtZSIsImEiOiJjbGFiYzEyM2QwMWVmM2RtZzEyMzQ1Njc4OXd4In0.AbCdEf1234567890
```

### 4. Save the file

### 5. Restart the frontend:
```bash
# In terminal:
cd code
npm run dev
```

---

## Where to Get Your Token

If you don't have a token yet:

1. Go to: **https://account.mapbox.com/access-tokens/**
2. Sign up (free, no credit card)
3. Copy your **Default public token**
4. Paste it into `.env.local` as shown above

---

## Current File Location

The `.env.local` file is at:
```
/Users/betsyberenback-gold/AIE8/AIE8/AIE8/TRAFFIX_demo_final/code/.env.local
```

You can open it with:
```bash
open -a "TextEdit" code/.env.local
```

or

```bash
nano code/.env.local
```

---

## What It Should Look Like

Your complete `.env.local` file:

```bash
# Backend API URL
NEXT_PUBLIC_API_URL=http://localhost:8000

# Mapbox Configuration (REQUIRED for map to work)
# Get your free token at: https://account.mapbox.com/access-tokens/
# Replace the value below with your actual token (starts with pk.)
NEXT_PUBLIC_MAPBOX_TOKEN=pk.YOUR_ACTUAL_TOKEN_HERE_STARTING_WITH_PK
```

Save it and restart! 🚀

