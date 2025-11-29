#!/bin/bash
# Post-storm grading workflow
# Usage: ./scripts/post_storm.sh 2025-02-16

if [ -z "$1" ]; then
    echo "Usage: $0 YYYY-MM-DD"
    echo "Example: $0 2025-02-16"
    exit 1
fi

EVENT_DATE=$1

cd "$(dirname "$0")/.."

echo "======================================"
echo "WMWD Post-Storm Grading Workflow"
echo "Event Date: $EVENT_DATE"
echo "======================================"
echo

# Activate virtual environment
source venv/bin/activate 2>/dev/null || true

# Step 1: Fetch actual weather data
echo "Step 1: Fetching actual weather data..."
python src/weather_collector.py fetch --date "$EVENT_DATE"
echo

# Step 2: Grade forecasters
echo "Step 2: Grading forecasters..."
python src/grading_engine.py grade --event-date "$EVENT_DATE"
echo

# Step 3: Generate tweets
echo "Step 3: Generating draft tweets..."
python src/content_generator.py generate
echo

# Step 4: Review tweets
echo "Step 4: Ready to review tweets"
echo "Run: python src/review_cli.py review"
echo

# Step 5: Post tweets
echo "Step 5: After review, post approved tweets"
echo "Run: python src/twitter_poster.py post"
echo

echo "======================================"
echo "Workflow Complete!"
echo "======================================"
