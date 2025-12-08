#!/bin/bash
# Docker entrypoint script for OpenWebAnswer backend

set -e

echo "🚀 Starting OpenWebAnswer Backend..."

# Create necessary directories
mkdir -p /app/database
mkdir -p /app/storage/vector_store
mkdir -p /app/storage/metadata
mkdir -p /app/storage/archive
mkdir -p /app/logs

# Check if database exists, if not initialize it
if [ ! -f /app/database/openwebanswer.db ]; then
    echo "📊 Database not found, initializing..."
    # Uncomment the line below if you want automatic migrations on startup
    # cd /app && alembic upgrade head
    touch /app/database/openwebanswer.db
    echo "✅ Database initialized"
else
    echo "✅ Database already exists"
fi

# Start the application
echo "🎯 Starting Uvicorn server on http://0.0.0.0:8000..."
exec uvicorn backend.main:app --host 0.0.0.0 --port 8000 --access-log
