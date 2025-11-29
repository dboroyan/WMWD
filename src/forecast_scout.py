#!/usr/bin/env python3
"""
Forecast Scout - Fetch recent tweets from forecasters
Semi-automated forecast tracking tool
"""

import click
from datetime import datetime, timedelta
from pathlib import Path
import sys
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.table import Table
from dotenv import load_dotenv
import os

try:
    import tweepy
except ImportError:
    tweepy = None

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from database import WMWDDatabase

console = Console()
load_dotenv()


class ForecastScout:
    """Fetches and displays recent tweets from weather forecasters"""

    def __init__(self):
        self.db = WMWDDatabase()
        self.client = None
        self._init_twitter_client()

    def _init_twitter_client(self):
        """Initialize Twitter API client"""
        api_key = os.getenv('TWITTER_API_KEY')
        api_secret = os.getenv('TWITTER_API_SECRET')
        access_token = os.getenv('TWITTER_ACCESS_TOKEN')
        access_secret = os.getenv('TWITTER_ACCESS_SECRET')
        bearer_token = os.getenv('TWITTER_BEARER_TOKEN')

        if not all([api_key, api_secret, access_token, access_secret]):
            console.print("[red]Error: Twitter API credentials not found in .env[/red]")
            return

        if tweepy is None:
            console.print("[red]Error: tweepy not installed[/red]")
            return

        try:
            self.client = tweepy.Client(
                bearer_token=bearer_token,
                consumer_key=api_key,
                consumer_secret=api_secret,
                access_token=access_token,
                access_token_secret=access_secret
            )
            console.print("[dim]Twitter API connected[/dim]")
        except Exception as e:
            console.print(f"[red]Error initializing Twitter client: {e}[/red]")
            self.client = None

    def get_user_id_by_handle(self, handle):
        """Get Twitter user ID from handle"""
        if not self.client:
            return None

        # Remove @ if present
        username = handle.lstrip('@')
        if not username:
            return None

        try:
            user = self.client.get_user(username=username)
            if user.data:
                return user.data.id
        except Exception as e:
            console.print(f"[yellow]Could not find user {handle}: {e}[/yellow]")
            return None

    def fetch_recent_tweets(self, user_id, max_results=10):
        """Fetch recent tweets from a user"""
        if not self.client:
            return []

        try:
            tweets = self.client.get_users_tweets(
                id=user_id,
                max_results=max_results,
                tweet_fields=['created_at', 'text'],
                exclude=['retweets', 'replies']
            )

            if tweets.data:
                return tweets.data
            return []

        except Exception as e:
            console.print(f"[yellow]Error fetching tweets: {e}[/yellow]")
            return []

    def scout_forecasters(self, event_date, days_back=3):
        """Scout tweets from all forecasters"""
        if not self.client:
            console.print("[red]Twitter API not available[/red]")
            console.print("[yellow]Make sure your .env file has valid Twitter API credentials[/yellow]")
            return

        forecasters = self.db.get_all_forecasters()

        # Filter to active forecasters (trust tree and watch list)
        active = [f for f in forecasters if f['tier'] in ['trust_tree', 'watch_list']]

        console.print(f"\n[bold cyan]Scouting tweets for {event_date} storm[/bold cyan]")
        console.print(f"[dim]Looking back {days_back} days for predictions...[/dim]\n")

        all_forecast_tweets = []

        for forecaster in active:
            if not forecaster['handle']:
                continue

            console.print(f"[cyan]Checking {forecaster['name']} ({forecaster['handle']})...[/cyan]")

            # Get user ID
            user_id = self.get_user_id_by_handle(forecaster['handle'])
            if not user_id:
                console.print(f"  [yellow]Skipping - could not find user[/yellow]")
                continue

            # Fetch recent tweets
            tweets = self.fetch_recent_tweets(user_id, max_results=10)

            if not tweets:
                console.print(f"  [dim]No recent tweets found[/dim]")
                continue

            # Display tweets
            console.print(f"  [green]Found {len(tweets)} recent tweets[/green]\n")

            for i, tweet in enumerate(tweets, 1):
                # Check if tweet might contain forecast info
                text_lower = tweet.text.lower()
                forecast_keywords = ['snow', 'inch', 'storm', 'weather', 'forecast',
                                   'expecting', 'looking at', 'temps', 'temperature']

                has_forecast = any(keyword in text_lower for keyword in forecast_keywords)

                if has_forecast:
                    all_forecast_tweets.append({
                        'forecaster': forecaster,
                        'tweet': tweet,
                        'index': len(all_forecast_tweets)
                    })

                    # Highlight forecast tweets
                    panel = Panel(
                        tweet.text,
                        title=f"[green]✓[/green] {forecaster['name']} - {tweet.created_at.strftime('%b %d, %I:%M %p')}",
                        border_style="green" if has_forecast else "dim"
                    )
                    console.print(panel)
                    console.print()

        return all_forecast_tweets

    def interactive_extract(self, forecast_tweets, event_date):
        """Interactive forecast data extraction"""
        if not forecast_tweets:
            console.print("[yellow]No forecast tweets found[/yellow]")
            return

        console.print(f"\n[bold]Found {len(forecast_tweets)} potential forecast tweets[/bold]")
        console.print("[dim]Let's extract the forecast data...[/dim]\n")

        added_count = 0

        for item in forecast_tweets:
            forecaster = item['forecaster']
            tweet = item['tweet']

            console.print(Panel(
                tweet.text,
                title=f"{forecaster['name']} - {tweet.created_at.strftime('%b %d, %I:%M %p')}",
                border_style="cyan"
            ))

            # Ask if this contains a forecast
            has_forecast = Confirm.ask("\n[bold]Does this tweet contain a forecast?[/bold]")

            if not has_forecast:
                console.print("[dim]Skipping...[/dim]\n")
                continue

            # Extract forecast data
            console.print(f"\n[cyan]Extracting forecast from {forecaster['name']}...[/cyan]")
            console.print("[dim]Enter values (or press Enter to skip)[/dim]\n")

            snow_str = Prompt.ask("Snow prediction (inches)", default="")
            snow = float(snow_str) if snow_str else None

            rain_str = Prompt.ask("Rain prediction (inches)", default="")
            rain = float(rain_str) if rain_str else None

            temp_high_str = Prompt.ask("High temp (°F)", default="")
            temp_high = int(temp_high_str) if temp_high_str else None

            temp_low_str = Prompt.ask("Low temp (°F)", default="")
            temp_low = int(temp_low_str) if temp_low_str else None

            notes = Prompt.ask("Notes", default=tweet.text[:100])

            # Add to database
            try:
                forecast_id = self.db.add_forecast(
                    forecaster_id=forecaster['id'],
                    forecast_date=tweet.created_at,
                    event_date=event_date,
                    snow=snow,
                    rain=rain,
                    temp_high=temp_high,
                    temp_low=temp_low,
                    notes=notes,
                    source_url=f"https://twitter.com/{forecaster['handle'].lstrip('@')}/status/{tweet.id}"
                )

                console.print(f"[green]✓ Forecast added for {forecaster['name']}[/green]\n")
                added_count += 1

            except Exception as e:
                console.print(f"[red]Error adding forecast: {e}[/red]\n")

        console.print(f"\n[bold green]Added {added_count} forecasts to database[/bold green]")
        console.print(f"[dim]View with: python src/forecast_tracker.py list --event-date {event_date}[/dim]")


@click.group()
def cli():
    """WMWD Forecast Scout - Fetch forecaster tweets"""
    pass


@cli.command()
@click.option('--event-date', required=True, help='Storm date (YYYY-MM-DD)')
@click.option('--days-back', default=3, help='Days to look back for tweets')
def scout(event_date, days_back):
    """Scout for forecast tweets"""
    try:
        event_dt = datetime.strptime(event_date, '%Y-%m-%d').date()
    except ValueError:
        console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
        return

    scout = ForecastScout()
    forecast_tweets = scout.scout_forecasters(event_dt, days_back)

    if not forecast_tweets:
        console.print("\n[yellow]No forecast tweets found[/yellow]")
        console.print("[dim]Try increasing --days-back or check forecaster handles[/dim]")
        scout.db.close()
        return

    # Interactive extraction
    if Confirm.ask("\n[bold]Extract forecast data from these tweets?[/bold]"):
        scout.interactive_extract(forecast_tweets, event_dt)

    scout.db.close()


@cli.command()
@click.option('--handle', required=True, help='Twitter handle (with @)')
@click.option('--max-results', default=10, help='Number of tweets to fetch')
def test(handle, max_results):
    """Test fetching tweets from a specific forecaster"""
    scout = ForecastScout()

    if not scout.client:
        console.print("[red]Twitter API not available[/red]")
        return

    console.print(f"\n[cyan]Fetching recent tweets from {handle}...[/cyan]\n")

    user_id = scout.get_user_id_by_handle(handle)
    if not user_id:
        console.print(f"[red]Could not find user {handle}[/red]")
        return

    tweets = scout.fetch_recent_tweets(user_id, max_results)

    if not tweets:
        console.print("[yellow]No tweets found[/yellow]")
        return

    console.print(f"[green]Found {len(tweets)} recent tweets:[/green]\n")

    for tweet in tweets:
        panel = Panel(
            tweet.text,
            title=f"{tweet.created_at.strftime('%b %d, %I:%M %p')}",
            border_style="cyan"
        )
        console.print(panel)
        console.print()

    scout.db.close()


if __name__ == '__main__':
    cli()
