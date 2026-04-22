#!/bin/bash
# Start both Django and React servers for testing the DataSource Upload fix

echo "🚀 Starting Data Storage App (Django + React)"
echo "=============================================="
echo ""

# Create two functions to start the servers
start_django() {
    echo "▶️  Starting Django backend..."
    cd /home/ubuntu/Documents/personal/tabular-storage/backend
    /home/ubuntu/Documents/personal/tabular-storage/backend/venv3-11/bin/python manage.py runserver 0.0.0.0:8000
}

start_react() {
    echo "▶️  Starting React frontend..."
    cd /home/ubuntu/Documents/personal/tabular-storage/ui
    npm run dev
}

# Start Django in background
start_django &
DJANGO_PID=$!

# Wait a bit for Django to start
sleep 3

# Start React in background
start_react &
REACT_PID=$!

# Wait for both to be ready
sleep 5

echo ""
echo "✅ Servers Started!"
echo "=============================================="
echo ""
echo "📱 Frontend: http://localhost:3001"
echo "🔌 Backend:  http://localhost:8000/api/"
echo ""
echo "🧪 Test Steps:"
echo "  1. Open http://localhost:3001 in browser"
echo "  2. Click a project → Manage Accounts"
echo "  3. Click account → View Details (on any data source)"
echo "  4. You should see the data source details page"
echo "  5. Upload a CSV file and watch it process"
echo ""
echo "📊 API Test:"
echo "  curl http://localhost:8000/api/file-uploads/?datasource=1"
echo ""
echo "⏹️  Press Ctrl+C to stop both servers"
echo ""

# Wait for both processes
wait $DJANGO_PID $REACT_PID
