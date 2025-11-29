"""
Content Generator Module
Uses Claude API to generate tweets in WMWD style
"""

import click
import json
from datetime import datetime
from pathlib import Path
import sys
from rich.console import Console
from rich.panel import Panel
from dotenv import load_dotenv
import os

try:
    from anthropic import Anthropic
except ImportError:
    Anthropic = None

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from database import WMWDDatabase

console = Console()
load_dotenv()


class WMWDContentGenerator:
    """Generates tweets in WMWD style using Claude API"""

    def __init__(self):
        self.db = WMWDDatabase()
        self.load_training_data()

        # Initialize Claude client
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            console.print("[red]Error: ANTHROPIC_API_KEY not found in .env file[/red]")
            console.print("Get your API key from: https://console.anthropic.com/")
            sys.exit(1)

        if Anthropic is None:
            console.print("[red]Error: anthropic package not installed[/red]")
            console.print("Run: pip install anthropic")
            sys.exit(1)

        self.client = Anthropic(api_key=api_key)
        self.model = os.getenv('CLAUDE_MODEL', 'claude-3-5-sonnet-20241022')

    def load_training_data(self):
        """Load WMWD style training examples"""
        try:
            with open('data/training_examples.json', 'r') as f:
                self.training_data = json.load(f)
        except FileNotFoundError:
            console.print("[yellow]Warning: training_examples.json not found[/yellow]")
            self.training_data = {}

    def generate_grade_tweet(self, forecaster_id, event_date):
        """Generate a tweet grading a forecaster's prediction"""
        # Get grade data
        grade = self.db.get_grade(forecaster_id, event_date)
        if not grade:
            console.print(f"[red]No grade found for forecaster {forecaster_id} on {event_date}[/red]")
            return None

        # Get forecast and actual data
        forecasts = self.db.get_forecasts_for_event(event_date)
        forecast = next((f for f in forecasts if f['forecaster_id'] == forecaster_id), None)
        actual = self.db.get_actual(event_date)

        if not forecast or not actual:
            console.print("[red]Missing forecast or actual data[/red]")
            return None

        # Build prompt
        prompt = self._build_grading_prompt(grade, forecast, actual, event_date)

        # Call Claude API
        try:
            message = self.client.messages.create(
                model=self.model,
                max_tokens=500,
                temperature=0.7,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )

            tweet = message.content[0].text.strip()
            return tweet

        except Exception as e:
            console.print(f"[red]Error calling Claude API: {e}[/red]")
            return None

    def _build_grading_prompt(self, grade, forecast, actual, event_date):
        """Build prompt for Claude to generate grading tweet"""
        # Extract examples from training data
        examples = self.training_data.get('tweet_examples', [])
        example_text = "\n\n".join([
            f"Example: \"{ex['content']}\" (Grade: {ex.get('grade', 'N/A')})"
            for ex in examples[:3]
        ])

        prompt = f"""You are the Boston Weatherman Watch Dog (@wmwatchdog) Twitter account. Generate a tweet grading this Boston weather forecaster's prediction.

**Your Tone & Style:**
- Direct and blunt
- Critical but fair accountability
- Casual but knowledgeable about weather
- Brief, punchy commentary
- Tag the forecaster with @ mention
- Use casual grammar for authenticity (like "they is using")

**Vocabulary:**
Positive: nailed it, nailed this one, spot on, closer than most, good call
Negative: mailed it in, missed, under predicted, over predicted, busted
Neutral: slightly, mostly, pretty close, decent

**Examples from actual WMWD tweets:**
{example_text}

**Forecaster:** {forecast['name']} ({forecast['handle']})
**Event Date:** {event_date.strftime('%b %-d')}
**Letter Grade:** {grade['grade']}
**Score:** {grade['score']}/100

**Their Forecast:**
- Snow: {forecast.get('snow_prediction', 'N/A')}\"
- High: {forecast.get('temp_high', 'N/A')}°F
- Low: {forecast.get('temp_low', 'N/A')}°F

**What Actually Happened:**
- Snow: {actual.get('snow_actual', 'N/A')}\"
- High: {actual.get('temp_high_actual', 'N/A')}°F
- Low: {actual.get('temp_low_actual', 'N/A')}°F

**Your Auto-Generated Commentary:** {grade.get('commentary', '')}

Generate a tweet that:
1. Starts with the date and tags the forecaster
2. Gives your blunt assessment (what they got right/wrong)
3. Ends with the letter grade on its own line
4. Stays under 280 characters
5. Matches the WMWD voice perfectly

Tweet:"""

        return prompt

    def generate_all_unposted(self):
        """Generate tweets for all unposted grades"""
        grades = self.db.get_unposted_grades()

        if not grades:
            console.print("[yellow]No unposted grades found[/yellow]")
            return []

        console.print(f"[cyan]Generating tweets for {len(grades)} unposted grades...[/cyan]\n")

        generated = []
        for grade in grades:
            console.print(f"Generating tweet for {grade['name']} ({grade['event_date']})...")

            tweet = self.generate_grade_tweet(grade['forecaster_id'], grade['event_date'])

            if tweet:
                # Add to queue
                tweet_id = self.db.add_to_queue(
                    tweet_text=tweet,
                    grade_id=grade['id'],
                    status='draft'
                )

                generated.append({
                    'forecaster': grade['name'],
                    'event_date': grade['event_date'],
                    'grade': grade['grade'],
                    'tweet': tweet,
                    'tweet_id': tweet_id
                })

                # Display tweet
                console.print(Panel(
                    tweet,
                    title=f"{grade['name']} - {grade['grade']}",
                    border_style="green"
                ))
                console.print()

        console.print(f"[green]✓ Generated {len(generated)} tweets[/green]")
        console.print("\n[dim]Review tweets with: python src/review_cli.py[/dim]")

        return generated


@click.group()
def cli():
    """WMWD Content Generator - Generate tweets with Claude AI"""
    pass


@cli.command()
@click.option('--forecaster', default=None, help='Forecaster name')
@click.option('--event-date', default=None, help='Event date (YYYY-MM-DD)')
def generate(forecaster, event_date):
    """Generate draft tweets"""
    generator = WMWDContentGenerator()

    if forecaster and event_date:
        # Generate for specific forecaster/event
        try:
            event_dt = datetime.strptime(event_date, '%Y-%m-%d').date()
        except ValueError:
            console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
            return

        forecaster_record = generator.db.get_forecaster(forecaster)
        if not forecaster_record:
            console.print(f"[red]Forecaster '{forecaster}' not found[/red]")
            return

        tweet = generator.generate_grade_tweet(forecaster_record['id'], event_dt)
        if tweet:
            console.print(Panel(tweet, title=f"{forecaster} - {event_date}", border_style="green"))

            # Add to queue
            grade = generator.db.get_grade(forecaster_record['id'], event_dt)
            if grade:
                generator.db.add_to_queue(tweet_text=tweet, grade_id=grade['id'], status='draft')
                console.print("[green]✓ Added to tweet queue[/green]")

    else:
        # Generate for all unposted grades
        generator.generate_all_unposted()

    generator.db.close()


@cli.command()
def test():
    """Test Claude API connection"""
    console.print("[cyan]Testing Claude API connection...[/cyan]")

    api_key = os.getenv('ANTHROPIC_API_KEY')
    if not api_key:
        console.print("[red]✗ ANTHROPIC_API_KEY not found in .env[/red]")
        return

    if Anthropic is None:
        console.print("[red]✗ anthropic package not installed[/red]")
        return

    try:
        client = Anthropic(api_key=api_key)
        message = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=100,
            messages=[{
                "role": "user",
                "content": "Say 'API test successful' in the style of the Boston Weatherman Watch Dog Twitter account."
            }]
        )

        response = message.content[0].text
        console.print(f"[green]✓ API connection successful[/green]")
        console.print(f"\nClaude's response: {response}")

    except Exception as e:
        console.print(f"[red]✗ Error: {e}[/red]")


if __name__ == '__main__':
    cli()
