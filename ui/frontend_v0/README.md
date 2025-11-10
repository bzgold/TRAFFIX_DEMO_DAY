# TRAFFIX Frontend - V0/Vercel Demo

Modern, production-ready frontend for TRAFFIX built with Next.js, React, and Tailwind CSS.

## Features

- 🎨 Modern, responsive UI design
- 🗺️ Interactive traffic map with incident layers
- 💬 AI chatbot interface ("Ask TRAFFIX")
- 📊 Real-time dashboard with charts
- 🌓 Dark/Light mode support
- 📱 Mobile-friendly responsive layout
- 📥 Export/download reports

## Tech Stack

- **Framework**: Next.js 14 (App Router)
- **UI Library**: React 18
- **Styling**: Tailwind CSS
- **Components**: Radix UI primitives
- **Charts**: Recharts
- **Maps**: Leaflet + React Leaflet
- **HTTP Client**: Axios
- **Icons**: Lucide React
- **Deployment**: Vercel

## Getting Started

### Prerequisites

- Node.js 18+ and npm

### Installation

```bash
# Install dependencies
npm install

# Set up environment variables
cp .env.example .env.local
# Edit .env.local with your backend API URL

# Run development server
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) to view the app.

### Build for Production

```bash
# Build optimized production bundle
npm run build

# Start production server
npm start
```

### Deploy to Vercel

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel
```

Or connect your GitHub repository to Vercel for automatic deployments.

## Project Structure

```
frontend_v0/
├── app/                  # Next.js app directory
│   ├── layout.tsx        # Root layout
│   ├── page.tsx          # Home page
│   └── api/              # API routes (optional proxy)
├── components/           # React components
│   ├── ui/               # Reusable UI components
│   ├── chat/             # Chat interface
│   ├── dashboard/        # Dashboard components
│   └── map/              # Map components
├── lib/                  # Utility libraries
│   ├── api.ts            # API client
│   └── utils.ts          # Helper functions
├── public/               # Static assets
├── styles/               # Global styles
└── types/                # TypeScript types
```

## Key Components

### Chat Interface
Interactive chatbot for querying TRAFFIX about traffic patterns.

### Dashboard
Real-time metrics, charts, and visualizations of traffic data.

### Map View
Interactive map showing traffic events, congestion, and weather overlays.

### Report Viewer
Display and export generated reports in multiple formats.

## API Integration

The frontend communicates with the TRAFFIX backend API:

- `POST /api/query` - Submit traffic analysis query
- `GET /api/events` - Fetch traffic events
- `GET /api/trips` - Get trip metrics
- `GET /api/weather` - Retrieve weather data

Configure the API base URL in `.env.local`:

```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Environment Variables

```
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_MAP_TILE_URL=https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png
```

## Customization

### Theme
Edit `tailwind.config.js` to customize colors, fonts, and spacing.

### Components
All UI components are in `components/ui/` and built with Radix UI for accessibility.

## License

MIT

