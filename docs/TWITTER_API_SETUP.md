# Twitter API Setup Guide

This guide walks you through setting up Twitter API access for the WMWD automation system.

## Prerequisites

- Twitter/X account (@wmwatchdog)
- Ability to apply for Twitter Developer access

## Step 1: Apply for Twitter Developer Account

1. Go to [developer.twitter.com](https://developer.twitter.com/)
2. Sign in with your @wmwatchdog Twitter account
3. Click "Sign up for Free Account" or "Apply"
4. Fill out the application form:
   - **Use case**: Hobbyist / Personal
   - **Description**: "Automated Twitter account that grades Boston weather forecasters on prediction accuracy. Posts grading tweets after storm events."
   - **Will you make Twitter content available to government entities?**: No

5. Accept the terms and submit

## Step 2: Create a Project and App

Once approved (usually takes 1-2 days):

1. Go to the [Twitter Developer Portal](https://developer.twitter.com/en/portal/dashboard)
2. Click "Create Project"
   - **Project name**: WMWD Automation
   - **Use case**: Making a bot
   - **Description**: Automated grading system for weather forecasters

3. Create an App within the project
   - **App name**: wmwd-bot (must be unique)
   - **Environment**: Production

## Step 3: Configure App Permissions

1. In your App settings, go to "Settings" tab
2. Click "Edit" under "User authentication settings"
3. Configure OAuth 2.0:
   - **Type of App**: Web App, Automated App or Bot
   - **App permissions**: Read and Write
   - **Callback URI**: http://localhost (not used but required)
   - **Website URL**: https://github.com/dboroyan/WMWD

4. Save changes

## Step 4: Generate API Keys

1. Go to "Keys and tokens" tab
2. Generate/Regenerate the following:

### API Key and Secret
- Click "Regenerate" under "Consumer Keys"
- **Save these immediately** - you won't see the Secret again!
- Copy to your .env file as:
  ```
  TWITTER_API_KEY=your_api_key_here
  TWITTER_API_SECRET=your_api_secret_here
  ```

### Access Token and Secret
- Scroll down to "Authentication Tokens"
- Click "Generate" under "Access Token and Secret"
- **Important**: Make sure it says "Created with Read and Write permissions"
- Copy to your .env file as:
  ```
  TWITTER_ACCESS_TOKEN=your_access_token_here
  TWITTER_ACCESS_SECRET=your_access_token_secret_here
  ```

### Bearer Token (Optional but Recommended)
- Copy the Bearer Token shown on the page
- Add to .env:
  ```
  TWITTER_BEARER_TOKEN=your_bearer_token_here
  ```

## Step 5: Update .env File

Your `.env` file should now look like this:

```bash
# Anthropic Claude API
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxx

# Twitter API Credentials
TWITTER_API_KEY=xxxxxxxxxxxxxxxxxxxxx
TWITTER_API_SECRET=xxxxxxxxxxxxxxxxxxxxx
TWITTER_ACCESS_TOKEN=xxxxxxxxxxxxxxxxxxxxx
TWITTER_ACCESS_SECRET=xxxxxxxxxxxxxxxxxxxxx
TWITTER_BEARER_TOKEN=xxxxxxxxxxxxxxxxxxxxx

# Database Path
DATABASE_PATH=data/wmwd.db

# NWS API
NWS_USER_AGENT=WMWD/1.0 (your-email@example.com)

# Boston coordinates
BOSTON_LAT=42.3601
BOSTON_LON=-71.0589

# Content Generation
CLAUDE_MODEL=claude-3-5-sonnet-20241022
CLAUDE_MAX_TOKENS=500
CLAUDE_TEMPERATURE=0.7

# Timezone
TZ=America/New_York
```

## Step 6: Test the Connection

Run the test command to verify everything works:

```bash
python src/twitter_poster.py test
```

You should see:
```
✓ Connected as: @wmwatchdog
Twitter API is ready to use!
```

## Common Issues

### "Could not authenticate you"
- Check that your Access Token was created with Read and Write permissions
- Regenerate the Access Token if needed

### "Read-only application cannot POST"
- Your app permissions are set to Read-only
- Go back to Step 3 and change to "Read and Write"
- Regenerate your Access Token after changing permissions

### "403 Forbidden"
- Your developer account may need additional verification
- Check your email for verification requests from Twitter

### Rate Limits
- Free tier: 50 tweets per 24 hours
- More than enough for WMWD's use case (typically 5-10 tweets per storm event)

## Twitter API v2 vs v1.1

This project uses Twitter API v2, which is the current standard. Key features:
- Better authentication
- More straightforward tweet posting
- Access to modern Twitter features

## Alternative: Manual Posting

If Twitter API access is not available:
1. The system will still generate tweets
2. Copy the tweet text manually
3. Post via Twitter's web interface or mobile app
4. Still valuable for content generation even without API access

## Resources

- [Twitter API Documentation](https://developer.twitter.com/en/docs/twitter-api)
- [Tweepy Documentation](https://docs.tweepy.org/)
- [Twitter Developer Portal](https://developer.twitter.com/en/portal/dashboard)

## Security Notes

- Never commit your `.env` file to git
- `.gitignore` is already configured to exclude it
- Keep your API keys secure
- Regenerate keys if they're ever exposed

---

**Need help?** Check the Twitter Developer Forums or open an issue in this repository.
