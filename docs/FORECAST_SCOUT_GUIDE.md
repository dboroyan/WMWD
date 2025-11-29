# Forecast Scout - Semi-Automated Tweet Fetcher

Quick guide for using the Forecast Scout to track Tuesday's storm (and future storms).

## What It Does

1. ✅ Fetches recent tweets from all your forecasters
2. ✅ Highlights tweets that mention snow/weather/forecast
3. ✅ Shows you each tweet for review
4. ✅ You extract the forecast data (with pre-filled suggestions)
5. ✅ Auto-saves to database with tweet links as receipts

**Result:** Much faster than manually browsing Twitter!

## Quick Start for Tuesday's Storm

### Step 1: Scout for Forecasts

```bash
python src/forecast_scout.py scout --event-date 2025-12-03
```

This will:
- Check recent tweets from all Trust Tree & Watch List forecasters
- Show you tweets that mention weather keywords
- Ask which ones contain actual forecasts

### Step 2: Extract Data

For each forecast tweet, you'll be prompted:
- Snow prediction (inches)
- Rain prediction (inches)
- High temp (°F)
- Low temp (°F)
- Notes (auto-filled with tweet text)

**Just type the numbers - press Enter to skip any field**

### Step 3: View What You Collected

```bash
python src/forecast_tracker.py list --event-date 2025-12-03
```

See a nice table of all forecasts you've tracked!

## Example Session

```
$ python src/forecast_scout.py scout --event-date 2025-12-03

Scouting tweets for 2025-12-03 storm
Looking back 3 days for predictions...

Checking Scary Terry (@TerryWBZ)...
  Found 10 recent tweets

┌─ ✓ Scary Terry - Dec 01, 02:30 PM ─────────────────┐
│ Looking at 4-6" for Tuesday. Timing looks like     │
│ overnight Monday into Tuesday morning. Temps in    │
│ the low 30s.                                       │
└────────────────────────────────────────────────────┘

Does this tweet contain a forecast? (y/n): y

Extracting forecast from Scary Terry...
Snow prediction (inches): 5
High temp (°F): 32
Low temp (°F): 28
Notes: Looking at 4-6" for Tuesday. Overnight timing.

✓ Forecast added for Scary Terry

[Continues for other forecasters...]

Added 5 forecasts to database
```

## Advanced Options

### Look Further Back

```bash
python src/forecast_scout.py scout --event-date 2025-12-03 --days-back 7
```

Searches tweets from the past 7 days instead of 3.

### Test a Specific Forecaster

```bash
python src/forecast_scout.py test --handle "@TerryWBZ"
```

Shows recent tweets from just one forecaster (good for testing).

## Tips

### Best Time to Scout
- **Monday evening** - Forecasters usually firm up predictions 24-48hrs before
- **Tuesday morning** - Catch any last-minute updates

### What to Look For
- Specific snow amounts ("4-6 inches")
- Temperature predictions
- Timing details (save in notes)
- Transitions (snow to rain, ice, etc.)

### Handling Ranges
If they say "4-6 inches", enter the middle: `5`

If they say "3-5 inches", enter: `4`

### Missing Data
- If they only predict snow but not temps, that's fine - just skip temps
- System will grade based on what they actually predicted

## Troubleshooting

### "Could not find user @handle"
- Check the handle is spelled correctly in `config/forecasters.yaml`
- Some forecasters might not have Twitter handles (Apple Weather App, etc.)

### "No tweets found"
- Forecaster might not have tweeted recently
- Try increasing `--days-back`
- Fall back to manual entry if needed

### "No forecast tweets found"
- They might not have posted about this storm yet
- Try again closer to the event
- Or use manual tracking: `python src/forecast_tracker.py add`

## After Scouting

Once you've collected forecasts, wait for the storm to pass, then:

```bash
# Record what actually happened
python src/weather_collector.py add --date 2025-12-03 --snow 5.2 --temp-high 34 --temp-low 29

# Grade everyone
python src/grading_engine.py grade --event-date 2025-12-03

# Write and post tweets
python src/review_cli.py
python src/twitter_poster.py post
```

## Comparison: Scout vs Manual

### With Forecast Scout
- ⏱️ Time: ~5 minutes for 8 forecasters
- ✅ Tweet links saved automatically
- ✅ All forecasts in one screen
- ✅ Less context switching

### Manual Entry
- ⏱️ Time: ~15 minutes (browsing Twitter, copying data)
- ⚠️ Need to save links separately
- ⚠️ Switching between Twitter and terminal
- ✅ Still works if API is down

**Best approach:** Use Scout as primary method, manual as backup.

---

Ready to track Tuesday's storm? Run:

```bash
python src/forecast_scout.py scout --event-date 2025-12-03
```

Good luck! 🌨️
