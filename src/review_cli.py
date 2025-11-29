"""
Review CLI Module
Interactive interface for reviewing and approving draft tweets
"""

import click
from pathlib import Path
import sys
import subprocess
import tempfile
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from database import WMWDDatabase

console = Console()


class TweetReviewer:
    """Interactive tweet review interface"""

    def __init__(self):
        self.db = WMWDDatabase()

    def review_all_drafts(self):
        """Review all draft tweets"""
        drafts = self.db.get_draft_tweets()

        if not drafts:
            console.print("[yellow]No draft tweets to review[/yellow]")
            console.print("\n[dim]Generate tweets with: python src/content_generator.py generate[/dim]")
            return

        console.print(f"\n[bold cyan]Reviewing {len(drafts)} draft tweets[/bold cyan]\n")

        for i, draft in enumerate(drafts, 1):
            console.print(f"[dim]Tweet {i} of {len(drafts)}[/dim]")
            self._review_single_tweet(draft)

        console.print("\n[green]✓ Review complete[/green]")

    def _review_single_tweet(self, draft):
        """Review a single tweet"""
        # Display tweet
        title = f"{draft.get('forecaster_name', 'Unknown')} - {draft.get('event_date', 'N/A')}"
        console.print(Panel(
            draft['tweet_text'],
            title=title,
            border_style="cyan"
        ))

        # Character count
        char_count = len(draft['tweet_text'])
        char_style = "green" if char_count <= 280 else "red"
        console.print(f"\n[{char_style}]Characters: {char_count}/280[/{char_style}]")

        # Review options
        console.print("\n[bold]Options:[/bold]")
        console.print("  [a] Approve and queue for posting")
        console.print("  [e] Edit tweet")
        console.print("  [r] Reject and delete")
        console.print("  [s] Skip for now")
        console.print("  [q] Quit review")

        choice = Prompt.ask("\nChoice", choices=['a', 'e', 'r', 's', 'q'], default='s')

        if choice == 'a':
            self._approve_tweet(draft)
        elif choice == 'e':
            self._edit_tweet(draft)
        elif choice == 'r':
            self._reject_tweet(draft)
        elif choice == 's':
            console.print("[dim]Skipped[/dim]\n")
        elif choice == 'q':
            console.print("[yellow]Exiting review...[/yellow]")
            sys.exit(0)

    def _approve_tweet(self, draft):
        """Approve a tweet for posting"""
        self.db.update_tweet_status(draft['id'], 'approved')
        console.print("[green]✓ Tweet approved[/green]\n")

    def _edit_tweet(self, draft):
        """Edit a tweet"""
        # Get editor from environment or use default
        editor = os.getenv('EDITOR', 'nano')

        # Create temp file with tweet text
        with tempfile.NamedTemporaryFile(mode='w+', suffix='.txt', delete=False) as tf:
            tf.write(draft['tweet_text'])
            tf.flush()
            temp_path = tf.name

        # Open editor
        try:
            subprocess.run([editor, temp_path], check=True)

            # Read edited content
            with open(temp_path, 'r') as f:
                edited_text = f.read().strip()

            # Update tweet
            if edited_text and edited_text != draft['tweet_text']:
                cursor = self.db.get_connection().cursor()
                cursor.execute(
                    "UPDATE tweet_queue SET tweet_text = ? WHERE id = ?",
                    (edited_text, draft['id'])
                )
                self.db.get_connection().commit()

                console.print("[green]✓ Tweet updated[/green]")

                # Show updated tweet
                console.print(Panel(edited_text, title="Updated Tweet", border_style="green"))

                # Ask if they want to approve now
                if Confirm.ask("Approve this tweet?"):
                    self._approve_tweet(draft)
            else:
                console.print("[dim]No changes made[/dim]\n")

        except Exception as e:
            console.print(f"[red]Error editing tweet: {e}[/red]\n")
        finally:
            # Clean up temp file
            Path(temp_path).unlink(missing_ok=True)

    def _reject_tweet(self, draft):
        """Reject and delete a tweet"""
        if Confirm.ask("[yellow]Are you sure you want to delete this tweet?[/yellow]"):
            self.db.update_tweet_status(draft['id'], 'rejected')
            console.print("[red]✗ Tweet rejected[/red]\n")
        else:
            console.print("[dim]Cancelled[/dim]\n")

    def show_queue(self):
        """Show all queued tweets"""
        cursor = self.db.get_connection().cursor()
        cursor.execute("""
            SELECT tq.*, g.event_date, fc.name as forecaster_name
            FROM tweet_queue tq
            LEFT JOIN grades g ON tq.grade_id = g.id
            LEFT JOIN forecasters fc ON g.forecaster_id = fc.id
            WHERE tq.status IN ('draft', 'approved')
            ORDER BY tq.created_at DESC
        """)
        tweets = [dict(row) for row in cursor.fetchall()]

        if not tweets:
            console.print("[yellow]No tweets in queue[/yellow]")
            return

        console.print(f"\n[bold]Tweet Queue ({len(tweets)} tweets)[/bold]\n")

        for tweet in tweets:
            status_color = "green" if tweet['status'] == 'approved' else "yellow"
            status_icon = "✓" if tweet['status'] == 'approved' else "○"

            console.print(f"[{status_color}]{status_icon}[/{status_color}] {tweet.get('forecaster_name', 'Unknown')} - {tweet.get('event_date', 'N/A')}")
            console.print(f"   [dim]{tweet['tweet_text'][:100]}{'...' if len(tweet['tweet_text']) > 100 else ''}[/dim]")
            console.print()


import os  # Add this import at the top


@click.group()
def cli():
    """WMWD Review CLI - Review and approve draft tweets"""
    pass


@cli.command()
def review():
    """Review all draft tweets"""
    reviewer = TweetReviewer()
    reviewer.review_all_drafts()
    reviewer.db.close()


@cli.command()
def queue():
    """Show tweet queue"""
    reviewer = TweetReviewer()
    reviewer.show_queue()
    reviewer.db.close()


if __name__ == '__main__':
    cli()
