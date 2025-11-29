# WMWD - Boston Weatherman Watch Dog Automation

An assisted workflow system for automating the [@wmwatchdog](https://twitter.com/wmwatchdog) Twitter account that grades Boston weather forecasters on prediction accuracy.

## Overview

This system helps you:
- Track weather forecasts from multiple Boston meteorologists
- Collect actual weather data from the National Weather Service
- Grade forecasters based on accuracy
- Generate tweets in the WMWD style using Claude AI
- Maintain forecaster rankings (Trust Tree, Watch List, Fire into the sun)
- Review and approve content before posting

## Features

- **Forecast Tracking**: Manual entry interface for logging forecaster predictions
- **Automated Weather Data**: Fetches actual weather outcomes from NWS API
- **Grading Engine**: Compares forecasts vs actuals and assigns letter grades
- **AI Content Generation**: Uses Claude API to draft tweets matching WMWD's tone
- **Review Workflow**: Approve, edit, or reject drafts before posting
- **Forecaster Rankings**: Automatically updates tier lists based on performance
- **Claude Code Skill**: Custom `/wmwd` command for quick tweet generation

## Setup

### 1. Install Dependencies

```bash
# Create a virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Mac/Linux

# Install required packages
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
# Copy the example env file
cp .env.example .env

# Edit .env and add your API keys
# - Anthropic API key (required for content generation)
# - Twitter API credentials (required for posting)
```

### 3. Initialize Database

```bash
# Run database initialization
python src/database.py

# Load forecasters from config
python scripts/load_forecasters.py
```

### 4. Get API Keys

#### Anthropic Claude API
1. Sign up at [console.anthropic.com](https://console.anthropic.com/)
2. Create an API key
3. Add to `.env` as `ANTHROPIC_API_KEY`

#### Twitter API (See `docs/TWITTER_API_SETUP.md` for details)
1. Apply for Twitter Developer account at [developer.twitter.com](https://developer.twitter.com/)
2. Create a new Project and App
3. Enable OAuth 2.0 with Read and Write permissions
4. Generate API keys and tokens
5. Add all credentials to `.env`

## Usage

### Tracking Forecasts

```bash
# Add a new forecast
python src/forecast_tracker.py add \
  --forecaster "Scary Terry" \
  --event-date 2025-02-16 \
  --snow 6.5 \
  --notes "Plowable snow followed by ice and rain"

# List forecasts for an event
python src/forecast_tracker.py list --event-date 2025-02-16
```

### Collecting Actual Weather Data

```bash
# Fetch actual weather for a date
python src/weather_collector.py fetch --date 2025-02-16

# Manual entry if NWS data unavailable
python src/weather_collector.py add \
  --date 2025-02-16 \
  --snow 5.5 \
  --temp-high 35 \
  --temp-low 28
```

### Grading Forecasters

```bash
# Grade all forecasts for an event
python src/grading_engine.py grade --event-date 2025-02-16

# View grades
python src/grading_engine.py list --event-date 2025-02-16

# Update tier rankings
python src/grading_engine.py update-tiers
```

### Generating Tweets

```bash
# Generate draft tweets for unposted grades
python src/content_generator.py generate

# Generate tweet for specific forecaster/event
python src/content_generator.py generate \
  --forecaster "Scary Terry" \
  --event-date 2025-02-16
```

### Reviewing and Posting

```bash
# Review draft tweets
python src/review_cli.py

# This will:
# 1. Show draft tweet with grading context
# 2. Allow you to approve/edit/reject
# 3. Queue approved tweets for posting

# Post approved tweets
python src/twitter_poster.py post
```

## Claude Code Skill

The `/wmwd` skill allows you to quickly generate tweets from within Claude Code.

```bash
# Use in Claude Code
/wmwd Scary Terry 2025-02-16

# Or for general tweet generation
/wmwd draft
```

See `.claude/skills/wmwd-tweet-generator.md` for details.

## Project Structure

```
WMWD/
├── src/                    # Python source code
│   ├── database.py         # SQLite database management
│   ├── forecast_tracker.py # Forecast collection CLI
│   ├── weather_collector.py# NWS API integration
│   ├── grading_engine.py   # Grading algorithm
│   ├── content_generator.py# Claude API integration
│   ├── review_cli.py       # Tweet review interface
│   └── twitter_poster.py   # Twitter posting
├── config/                 # Configuration files
│   ├── forecasters.yaml    # Forecaster list with handles
│   └── grading_rules.yaml  # Grading criteria
├── data/                   # Data storage
│   ├── wmwd.db            # SQLite database
│   └── training_examples.json# WMWD style examples
├── scripts/                # Automation scripts
│   ├── daily_check.sh     # Daily forecast reminders
│   └── post_storm.sh      # Post-storm grading workflow
├── docs/                   # Documentation
│   ├── TWITTER_API_SETUP.md
│   └── WORKFLOW_GUIDE.md
└── .claude/                # Claude Code integration
    └── skills/
        └── wmwd-tweet-generator.md
```

## Workflow

### Daily Operations

1. **Morning**: Check Twitter for new forecasts
   - Run: `python src/forecast_tracker.py add`
   - Enter forecasts for upcoming storms

2. **Pre-Storm**: Review locked-in forecasts
   - Run: `python src/forecast_tracker.py list --event-date YYYY-MM-DD`

3. **Post-Storm**: Grade and tweet
   ```bash
   # Fetch actuals
   python src/weather_collector.py fetch --date YYYY-MM-DD

   # Grade forecasters
   python src/grading_engine.py grade --event-date YYYY-MM-DD

   # Generate tweets
   python src/content_generator.py generate

   # Review and approve
   python src/review_cli.py

   # Post approved tweets
   python src/twitter_poster.py post
   ```

4. **Monthly**: Update Trust Tree
   ```bash
   # Update tier rankings based on recent performance
   python src/grading_engine.py update-tiers

   # Generate trust tree update tweet
   python src/content_generator.py generate --type trust-tree
   ```

## Automation with Cron

```bash
# Edit crontab
crontab -e

# Add daily reminder (9 AM)
0 9 * * * cd /Users/davidboroyan/Documents/WMWD && ./scripts/daily_check.sh
```

## Configuration

### Grading Criteria

Edit `config/grading_rules.yaml` to adjust grading thresholds:
- Snow totals (±1" = A, ±2" = B, etc.)
- Temperature accuracy
- Timing/transition assessment

### Forecasters

Edit `config/forecasters.yaml` to:
- Add new forecasters
- Update Twitter handles
- Adjust initial tier assignments

## Development

### Running Tests

```bash
pytest
```

### Code Formatting

```bash
black src/
```

### Type Checking

```bash
mypy src/
```

## Troubleshooting

### Database Issues
```bash
# Rebuild database
rm data/wmwd.db
python src/database.py
```

### API Rate Limits
- Twitter: 50 tweets per day (free tier)
- Claude: Monitor usage at console.anthropic.com
- NWS: No rate limits, but use reasonable intervals

### Tweet Not Posting
1. Check Twitter API credentials in `.env`
2. Verify tweet is in approved status
3. Check character count (280 limit)

## License

Private project - All rights reserved

## Support

For issues or questions, contact the repository owner.

---

**Note**: This is an assisted workflow system. You maintain editorial control over all content before it's posted. The AI helps draft tweets, but final approval is always yours.
