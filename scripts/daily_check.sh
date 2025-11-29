#!/bin/bash
# Daily check script - reminds you to track forecasts
# Run via cron: 0 9 * * * cd /path/to/WMWD && ./scripts/daily_check.sh

cd "$(dirname "$0")/.."

echo "======================================"
echo "WMWD Daily Forecast Check"
echo "$(date)"
echo "======================================"
echo

# Check for upcoming events in the next 7 days
# This is a simple reminder - you can enhance it to check specific dates

echo "Reminder: Check Twitter for new weather forecasts"
echo
echo "Quick commands:"
echo "  Add forecast:  python src/forecast_tracker.py interactive"
echo "  View queue:    python src/forecast_tracker.py list --event-date YYYY-MM-DD"
echo

# Check for unposted grades
echo "Checking for unposted grades..."
source venv/bin/activate 2>/dev/null || true

python -c "
import sys
sys.path.insert(0, 'src')
from database import WMWDDatabase
db = WMWDDatabase()
unposted = db.get_unposted_grades()
if unposted:
    print(f'\n⚠️  You have {len(unposted)} unposted grades!')
    print('Run: python src/content_generator.py generate')
else:
    print('✓ No unposted grades')
db.close()
"

echo
