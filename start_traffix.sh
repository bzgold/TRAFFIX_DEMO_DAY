#!/bin/bash

# TRAFFIX Startup Script
# Starts both the FastAPI backend and Next.js frontend

echo "🚦 Starting TRAFFIX System..."
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if virtual environment exists
if [ ! -d ".venv" ]; then
    echo "❌ Virtual environment not found. Please run:"
    echo "   python -m venv .venv"
    echo "   source .venv/bin/activate"
    echo "   pip install -r requirements.txt"
    exit 1
fi

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ .env file not found. Please create it with your API keys."
    echo "   See .env.example for template"
    exit 1
fi

# Check if frontend .env.local exists
if [ ! -f "code/.env.local" ]; then
    echo "⚠️  Frontend .env.local not found. Creating default..."
    echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > code/.env.local
    echo "✅ Created code/.env.local"
fi

# Check if node_modules exists in frontend
if [ ! -d "code/node_modules" ]; then
    echo "📦 Installing frontend dependencies..."
    cd code
    npm install --legacy-peer-deps
    cd ..
    echo ""
fi

echo "🐍 Starting FastAPI Backend on port 8000..."
echo ""

# Start backend in background
source .venv/bin/activate
cd api
python main.py > ../backend.log 2>&1 &
BACKEND_PID=$!
cd ..

echo "Backend PID: $BACKEND_PID"
echo "Backend logs: backend.log"
echo ""

# Wait a bit for backend to start
echo "⏳ Waiting for backend to start..."
sleep 3

# Check if backend is running
if ! kill -0 $BACKEND_PID 2>/dev/null; then
    echo "❌ Backend failed to start. Check backend.log for errors."
    exit 1
fi

echo "✅ Backend started successfully"
echo ""

echo "⚛️  Starting Next.js Frontend on port 3000..."
echo ""

# Start frontend in background
cd code
npm run dev > ../frontend.log 2>&1 &
FRONTEND_PID=$!
cd ..

echo "Frontend PID: $FRONTEND_PID"
echo "Frontend logs: frontend.log"
echo ""

# Save PIDs for stopping later
echo $BACKEND_PID > .backend.pid
echo $FRONTEND_PID > .frontend.pid

echo "✅ TRAFFIX is now running!"
echo ""
echo "🌐 Frontend: http://localhost:3000"
echo "🔌 Backend API: http://localhost:8000"
echo "📊 API Docs: http://localhost:8000/docs"
echo ""
echo "To stop TRAFFIX, run: ./stop_traffix.sh"
echo "To view logs:"
echo "  Backend: tail -f backend.log"
echo "  Frontend: tail -f frontend.log"
echo ""
echo "Press Ctrl+C to view this message again, or run './stop_traffix.sh' to stop all services."

