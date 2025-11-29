# WMWD Workflow Guide

Complete workflow for running the Boston Weatherman Watch Dog automation system.

## Daily Operations

### Morning Routine (5-10 minutes)

**Check for upcoming weather events:**

1. Browse Twitter/local news for storm predictions
2. Look for tweets from forecasters in your Trust Tree and Watch List
3. Note any significant weather events coming in the next 3-7 days

**Log forecasts:**

```bash
# Interactive mode (recommended)
python src/forecast_tracker.py interactive

# Or manual mode
python src/forecast_tracker.py add \
  --forecaster "Scary Terry" \
  --event-date 2025-02-16 \
  --snow 6.5 \
  --notes "Plowable snow then transition to rain"
```

**View what's tracked:**

```bash
python src/forecast_tracker.py list --event-date 2025-02-16
```

## Post-Storm Workflow

After a weather event has passed, run the complete grading workflow:

### Quick Method (Automated Script)

```bash
./scripts/post_storm.sh 2025-02-16
```

This runs all steps automatically. Follow the prompts.

### Manual Method (Step-by-Step)

#### 1. Collect Actual Weather Data

**Try NWS API first:**
```bash
python src/weather_collector.py fetch --date 2025-02-16
```

**If NWS data unavailable, manual entry:**
```bash
python src/weather_collector.py add \
  --date 2025-02-16 \
  --snow 5.5 \
  --temp-high 35 \
  --temp-low 28
```

**Verify data:**
```bash
python src/weather_collector.py show --date 2025-02-16
```

#### 2. Grade Forecasters

```bash
python src/grading_engine.py grade --event-date 2025-02-16
```

This will:
- Compare all forecasts against actuals
- Calculate scores (0-100)
- Assign letter grades
- Generate basic commentary

**View grades:**
```bash
python src/grading_engine.py list --event-date 2025-02-16
```

#### 3. Generate Draft Tweets

```bash
python src/content_generator.py generate
```

This will:
- Use Claude API to generate tweets for each grade
- Match WMWD's tone and style
- Add tweets to the review queue

#### 4. Review and Approve Tweets

```bash
python src/review_cli.py review
```

For each tweet, you can:
- **[a]** Approve - queue for posting
- **[e]** Edit - modify in your text editor
- **[r]** Reject - delete
- **[s]** Skip - review later
- **[q]** Quit

**Check queue:**
```bash
python src/review_cli.py queue
```

#### 5. Post Approved Tweets

**Dry run (see what would be posted):**
```bash
python src/twitter_poster.py post --dry-run
```

**Actually post:**
```bash
python src/twitter_poster.py post
```

## Monthly Maintenance

### Update Trust Tree Rankings

After several events (5+ per forecaster):

```bash
python src/grading_engine.py update-tiers
```

This automatically promotes/demotes forecasters based on performance.

**View current rankings:**
```bash
python src/forecast_tracker.py forecasters
```

### Generate Trust Tree Update Tweet

After updating tiers, post an updated Trust Tree:

1. Note the changes from `update-tiers`
2. Manually create a tweet (or ask Claude Code skill):
   ```
   Updated trust tree: March 2025

   Trust Tree:
   Willy C
   Tucker Antico
   Eric Fisher
   TerryWBZ
   1DegreeOutside

   Watch List:
   NWSBoston
   Pete
   WillyWeather

   Fire into the sun:
   SNEX Guy
   Everyone who tweets weather models
   Apple Weather App
   ```

3. Post via `twitter_poster.py` or manually

## Using the Claude Code Skill

From Claude Code, you can use the `/wmwd` skill to generate tweets:

```bash
# In Claude Code chat
/wmwd Scary Terry 2025-02-16

# Or for general assistance
/wmwd help with trust tree update
```

The skill knows WMWD's style and can help draft content.

## Automation with Cron

### Setup Daily Reminders

Edit your crontab:
```bash
crontab -e
```

Add this line:
```cron
0 9 * * * cd /Users/davidboroyan/Documents/WMWD && ./scripts/daily_check.sh
```

This runs every day at 9 AM and:
- Reminds you to check for new forecasts
- Shows any unposted grades
- Provides quick commands

## Tips and Best Practices

### Forecast Collection

- **Be timely**: Track forecasts 24-48 hours before the event
- **Save sources**: Include tweet URLs when possible
- **Note specifics**: Capture timing predictions ("transition to rain by evening")
- **Track multiple forecasters**: More data = better accountability

### Grading

- **Be fair**: Letter grades should reflect actual accuracy
- **Consider context**: A forecast 3 days out gets more leeway than 6 hours out
- **Note the "vibe"**: Did they nail the severity even if totals were slightly off?

### Content Generation

- **Review everything**: Never post AI-generated content without review
- **Edit for voice**: Tweak tweets to match your exact style
- **Be timely**: Post grades within 24-48 hours of event ending
- **Batch similar grades**: Can post multiple forecasters for same event

### Community Engagement

- **Tag forecasters**: Always @ mention them
- **Be constructive**: Critical but fair
- **Acknowledge excellence**: Give credit where due
- **Build relationships**: You're holding them accountable, not tearing them down

## Troubleshooting

### "No forecasts found"
- Did you log forecasts for this date?
- Check: `python src/forecast_tracker.py list --event-date YYYY-MM-DD`

### "No actual weather data"
- Run: `python src/weather_collector.py fetch --date YYYY-MM-DD`
- If NWS fails, use manual entry

### "Claude API error"
- Check your `ANTHROPIC_API_KEY` in `.env`
- Verify API credits at console.anthropic.com

### "Twitter API error"
- Check credentials in `.env`
- Verify app permissions (Read and Write)
- See docs/TWITTER_API_SETUP.md

### Database issues
- Backup: `cp data/wmwd.db data/wmwd.db.backup`
- Rebuild: `rm data/wmwd.db && python src/database.py`

## Example Timeline

**Monday 9 AM**: Storm predicted for Wednesday
- Log forecasts from Scary Terry, Willy C, NWS, etc.

**Wednesday Evening**: Storm ends
- Wait for final snow totals to be measured

**Thursday Morning**: Post-storm grading
1. Collect actual data (manual entry: 5.5" snow)
2. Run grading: `python src/grading_engine.py grade --event-date 2025-02-19`
3. Generate tweets: `python src/content_generator.py generate`
4. Review tweets: `python src/review_cli.py review`
5. Post approved: `python src/twitter_poster.py post`

**Thursday Afternoon**: Tweets are live
- Monitor engagement
- Respond to any forecaster replies

## Data Backup

Periodically backup your database:

```bash
cp data/wmwd.db ~/Dropbox/wmwd-backup-$(date +%Y%m%d).db
```

Or add to cron for weekly backups:
```cron
0 0 * * 0 cp /Users/davidboroyan/Documents/WMWD/data/wmwd.db ~/Backups/wmwd-$(date +\%Y\%m\%d).db
```

## Questions?

- Check the main README.md
- Review command help: `python src/forecast_tracker.py --help`
- See Twitter API docs: docs/TWITTER_API_SETUP.md

---

**Remember**: This is an assisted workflow. You're the editor, the system is your assistant.
