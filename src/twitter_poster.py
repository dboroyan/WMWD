"""
Twitter Poster Module
Posts approved tweets to Twitter/X
"""

import click
from pathlib import Path
import sys
from rich.console import Console
from rich.prompt import Confirm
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


class TwitterPoster:
    """Handles posting tweets to Twitter/X"""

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
            console.print("[yellow]Warning: Twitter API credentials not found in .env[/yellow]")
            console.print("[dim]Tweets will be queued but not posted[/dim]")
            console.print("[dim]See docs/TWITTER_API_SETUP.md for setup instructions[/dim]")
            return

        if tweepy is None:
            console.print("[red]Error: tweepy not installed[/red]")
            console.print("Run: pip install tweepy")
            return

        try:
            # Initialize Twitter API v2 client
            self.client = tweepy.Client(
                bearer_token=bearer_token,
                consumer_key=api_key,
                consumer_secret=api_secret,
                access_token=access_token,
                access_token_secret=access_secret
            )
            console.print("[green]✓ Twitter API client initialized[/green]")

        except Exception as e:
            console.print(f"[red]Error initializing Twitter client: {e}[/red]")
            self.client = None

    def post_approved_tweets(self, dry_run=False):
        """Post all approved tweets"""
        cursor = self.db.get_connection().cursor()
        cursor.execute("""
            SELECT tq.*, g.event_date, fc.name as forecaster_name, g.id as grade_id
            FROM tweet_queue tq
            LEFT JOIN grades g ON tq.grade_id = g.id
            LEFT JOIN forecasters fc ON g.forecaster_id = fc.id
            WHERE tq.status = 'approved'
            ORDER BY tq.created_at ASC
        """)
        approved = [dict(row) for row in cursor.fetchall()]

        if not approved:
            console.print("[yellow]No approved tweets to post[/yellow]")
            return

        console.print(f"\n[bold]Found {len(approved)} approved tweets[/bold]\n")

        posted_count = 0

        for tweet in approved:
            console.print(f"[cyan]Forecaster:[/cyan] {tweet.get('forecaster_name', 'Unknown')}")
            console.print(f"[cyan]Date:[/cyan] {tweet.get('event_date', 'N/A')}\n")
            console.print(tweet['tweet_text'])
            console.print()

            if dry_run:
                console.print("[yellow]DRY RUN - Tweet not posted[/yellow]\n")
                continue

            # Confirm posting
            if not Confirm.ask("Post this tweet?"):
                console.print("[dim]Skipped[/dim]\n")
                continue

            # Post tweet
            if self._post_tweet(tweet['tweet_text']):
                # Mark as posted
                self.db.update_tweet_status(tweet['id'], 'posted')

                # Mark grade as posted
                if tweet.get('grade_id'):
                    self.db.mark_grade_posted(tweet['grade_id'])

                posted_count += 1
                console.print("[green]✓ Tweet posted successfully[/green]\n")
            else:
                console.print("[red]✗ Failed to post tweet[/red]\n")

        console.print(f"\n[bold green]Posted {posted_count} tweets[/bold green]")

    def _post_tweet(self, text):
        """Post a single tweet"""
        if not self.client:
            console.print("[red]Twitter client not initialized[/red]")
            console.print("[yellow]Copy tweet manually and paste into Twitter:[/yellow]")
            console.print(f"\n{text}\n")
            return False

        try:
            response = self.client.create_tweet(text=text)
            tweet_id = response.data['id']
            console.print(f"[dim]Tweet ID: {tweet_id}[/dim]")
            return True

        except Exception as e:
            console.print(f"[red]Error posting tweet: {e}[/red]")
            return False

    def test_connection(self):
        """Test Twitter API connection"""
        if not self.client:
            console.print("[red]✗ Twitter client not initialized[/red]")
            return False

        try:
            me = self.client.get_me()
            if me.data:
                console.print(f"[green]✓ Connected as: @{me.data.username}[/green]")
                return True
            else:
                console.print("[red]✗ Could not retrieve user info[/red]")
                return False

        except Exception as e:
            console.print(f"[red]✗ Connection test failed: {e}[/red]")
            return False


@click.group()
def cli():
    """WMWD Twitter Poster - Post approved tweets"""
    pass


@cli.command()
@click.option('--dry-run', is_flag=True, help='Show what would be posted without posting')
def post(dry_run):
    """Post all approved tweets"""
    poster = TwitterPoster()
    poster.post_approved_tweets(dry_run=dry_run)
    poster.db.close()


@cli.command()
def test():
    """Test Twitter API connection"""
    console.print("[cyan]Testing Twitter API connection...[/cyan]\n")

    # Check for credentials
    required = ['TWITTER_API_KEY', 'TWITTER_API_SECRET', 'TWITTER_ACCESS_TOKEN', 'TWITTER_ACCESS_SECRET']
    missing = [key for key in required if not os.getenv(key)]

    if missing:
        console.print("[red]✗ Missing credentials:[/red]")
        for key in missing:
            console.print(f"  - {key}")
        console.print("\n[dim]Add these to your .env file[/dim]")
        console.print("[dim]See docs/TWITTER_API_SETUP.md for instructions[/dim]")
        return

    poster = TwitterPoster()
    if poster.test_connection():
        console.print("\n[green]Twitter API is ready to use![/green]")
    else:
        console.print("\n[red]Twitter API connection failed[/red]")

    poster.db.close()


@cli.command()
@click.argument('text')
def test_post(text):
    """Post a test tweet"""
    console.print(f"[yellow]Test posting:[/yellow] {text}\n")

    if not Confirm.ask("Post this test tweet?"):
        console.print("[dim]Cancelled[/dim]")
        return

    poster = TwitterPoster()
    if poster._post_tweet(text):
        console.print("[green]✓ Test tweet posted[/green]")
    else:
        console.print("[red]✗ Failed to post test tweet[/red]")

    poster.db.close()


if __name__ == '__main__':
    cli()
