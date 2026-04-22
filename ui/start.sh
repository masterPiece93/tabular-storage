#!/bin/bash

echo "🚀 Starting GCP Data Storage React UI"
echo ""
echo "📋 Prerequisites:"
echo "  ✓ Node.js 16+ installed"
echo "  ✓ Django backend running on http://localhost:8000"
echo ""

# Check if node_modules exists
if [ ! -d "node_modules" ]; then
    echo "📦 Installing dependencies..."
    npm install
    echo "✓ Dependencies installed"
    echo ""
fi

# Create .env.local if it doesn't exist
if [ ! -f ".env.local" ]; then
    echo "⚙️  Creating .env.local from .env.example..."
    cp .env.example .env.local
    echo "✓ Created .env.local"
    echo ""
fi

echo "🎨 Starting development server..."
echo "   URL: http://localhost:3000"
echo "   API Proxy: /api → http://localhost:8000/api"
echo ""
echo "📖 Documentation: See README.md"
echo ""

npm run dev
