# WMWD Manual Workflow Guide
## Writing Your Own Tweets (No Claude API Required)

This guide shows you how to use the WMWD system for forecast tracking, grading, and queue management while writing your own tweets manually.

## Quick Overview

```
1. Track forecasts → 2. Record actuals → 3. Auto-grade → 4. Write tweet → 5. Queue & post
```

## Prerequisites

✅ Database initialized (`python src/database.py`)
✅ Forecasters loaded (`python scripts/load_forecasters.py`)
✅ Twitter API configured (`.env` file)

---

## Step-by-Step Workflow

### 1. Track Forecasts (Before Storm)

When you see forecasters making predictions on Twitter, log them:

```bash
python src/forecast_tracker.py add \
  --forecaster "Scary Terry" \
  --event-date 2025-12-01 \
  --snow 6.5 \
  --temp-high 35 \
  --temp-low 28 \
  --notes "Plowable snow followed by transition to rain"
```

**Repeat for each forecaster you're tracking.**

#### Quick Reference
- `--forecaster`: Name exactly as in `config/forecasters.yaml`
- `--event-date`: Storm date (YYYY-MM-DD)
- `--snow`: Predicted snow in inches
- `--rain`: Predicted rain in inches (optional)
- `--temp-high`: Predicted high temperature
- `--temp-low`: Predicted low temperature
- `--notes`: Any additional forecast details
- `--source-url`: Link to their tweet (optional)

#### List All Forecasts

```bash
# See all forecasts for a storm
python src/forecast_tracker.py list --event-date 2025-12-01
```

---

### 2. Record Actual Weather (After Storm)

Once the storm passes, record what actually happened:

```bash
python src/weather_collector.py add \
  --date 2025-12-01 \
  --snow 5.8 \
  --temp-high 36 \
  --temp-low 29
```

**Or fetch automatically from NWS** (if available):

```bash
python src/weather_collector.py fetch --date 2025-12-01
```

---

### 3. Auto-Grade All Forecasts

The system automatically calculates grades based on your grading rules:

```bash
python src/grading_engine.py grade --event-date 2025-12-01
```

**Output:** Beautiful table showing grades, scores, and commentary

#### Grading Rules (from config)
- **Snow**: ±1" = A, ±2" = B, ±3" = C, ±4" = D, >4" = F
- **Temperature**: ±3° = A, ±5° = B, ±8° = C, ±10° = D

#### View Grades Later

```bash
python src/grading_engine.py list --event-date 2025-12-01
```

---

### 4. Write Your Tweet (Manually)

Now write your tweet using the WMWD voice. Use the grading data for reference:

**Example Tweet:**
```
Feb 16 storm grades: @TerryWBZ

Scary Terry nailed this one. Slightly over on totals but closer than most and called the timing right.

A-
```

**Your Style Guide:**
- Direct and blunt
- Tag forecaster with @handle
- Short commentary on what they got right/wrong
- End with letter grade on its own line
- Keep under 280 characters

---

### 5. Add Tweet to Queue

Add your manually written tweet to the queue:

```bash
python src/review_cli.py
```

This opens the **interactive review interface**:
- Shows all unposted grades
- Lets you write/paste your tweet
- Approve to queue for posting
- Edit if you want to revise
- Reject if you decide not to post

**Alternative: Add directly**

```python
from database import WMWDDatabase

db = WMWDDatabase()
db.add_to_queue(
    tweet_text="Your tweet here...",
    grade_id=1,  # Optional: link to specific grade
    status='approved'
)
db.close()
```

---

### 6. Post Tweets

When you're ready to post:

```bash
python src/twitter_poster.py post
```

This will:
1. Show each approved tweet
2. Ask for confirmation
3. Post to Twitter
4. Mark as posted in database
5. Update grade status

**Dry run** (preview without posting):

```bash
python src/twitter_poster.py post --dry-run
```

---

## Common Workflows

### Daily Storm Tracking

1. **Morning**: Check Twitter for forecasts
   ```bash
   python src/forecast_tracker.py add --forecaster "..." --event-date ...
   ```

2. **Pre-storm**: Review what's locked in
   ```bash
   python src/forecast_tracker.py list --event-date 2025-12-01
   ```

3. **Post-storm**: Grade and tweet
   ```bash
   python src/weather_collector.py add --date 2025-12-01 --snow ...
   python src/grading_engine.py grade --event-date 2025-12-01
   python src/review_cli.py
   python src/twitter_poster.py post
   ```

### Monthly Trust Tree Update

```bash
# Update tier rankings based on performance
python src/grading_engine.py update-tiers

# Then manually write a trust tree tweet like:
# "Updated trust tree: Dec 2025
#
# Trust Tree:
# Scary Terry
# Eric Fisher
# ...
#
# Watch List:
# ...
#
# Fire into the sun:
# Apple Weather App
# ..."
```

---

## Database Queries (Advanced)

Direct SQLite queries for custom analysis:

```bash
sqlite3 data/wmwd.db

# See all forecasters and their stats
SELECT name, tier, total_events, ROUND(avg_score, 1) as avg
FROM forecasters
ORDER BY avg_score DESC;

# See recent grades
SELECT f.name, g.event_date, g.grade, g.score
FROM grades g
JOIN forecasters f ON g.forecaster_id = f.id
ORDER BY g.event_date DESC
LIMIT 10;

# Forecaster performance over time
SELECT f.name, COUNT(*) as events, ROUND(AVG(g.score), 1) as avg_score
FROM grades g
JOIN forecasters f ON g.forecaster_id = f.id
GROUP BY f.name
ORDER BY avg_score DESC;
```

---

## Tips for Manual Tweet Writing

### Good WMWD Tweets
✅ "Scary Terry nailed this one. Close on totals, perfect on timing. A-"
✅ "Willy Boy mailed it in. Way over on snow, missed the transition. D+"
✅ "Apple Weather App strikes again. Not even close. F"

### Avoid
❌ Too nice: "Great job Terry! You did amazing!"
❌ Too technical: "The 850mb temps verified within model error margins"
❌ Too long: Multi-paragraph explanations
❌ Missing @mention: Always tag the forecaster
❌ Missing grade: Always end with the letter grade

### Vocabulary Reference
- ✅ Positive: nailed it, spot on, closer than most, good call
- ❌ Negative: mailed it in, busted, way off, missed
- 🤷 Neutral: pretty close, decent, not bad, slightly

---

## Troubleshooting

### "No forecaster found"
- Check exact spelling in `config/forecasters.yaml`
- Names are case-sensitive
- Run `python scripts/load_forecasters.py` if missing

### "No actual weather data"
- Must add actuals before grading
- Use `python src/weather_collector.py add --date ...`

### "Tweet not posting"
- Verify Twitter API credentials in `.env`
- Check tweet is in 'approved' status
- Make sure tweet is under 280 characters

---

## Next Steps

Want to add Claude AI tweet generation later?
1. Get Anthropic API key from https://console.anthropic.com/
2. Add to `.env`: `ANTHROPIC_API_KEY=sk-ant-...`
3. Run: `python src/content_generator.py generate`
4. System will auto-generate tweets in WMWD style

But for now, you have full control! 🎯
