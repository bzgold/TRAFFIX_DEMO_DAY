#!/bin/bash

# Setup script for news cache table
# Creates PostgreSQL table for caching news articles

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "🗄️  Setting up News Cache in PostgreSQL"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Load environment variables
source .env 2>/dev/null || {
    echo "⚠️  Warning: .env file not found"
    echo "Please ensure DB_* variables are set in your environment"
}

# Create the table
echo "📊 Creating news_cache table..."

PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -f data/create_news_cache_table.sql

if [ $? -eq 0 ]; then
    echo "✅ News cache table created successfully!"
    echo ""
    echo "📋 Table structure:"
    PGPASSWORD=$DB_PASSWORD psql -h $DB_HOST -p $DB_PORT -U $DB_USER -d $DB_NAME -c "\d news_cache"
else
    echo "❌ Error creating table. Please check your database connection."
    exit 1
fi

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✅ Setup complete! News caching is ready."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

