"""
Forecast Tracker Module
CLI for adding and managing weather forecasts
"""

import click
from datetime import datetime, date
from pathlib import Path
import sys
from rich.console import Console
from rich.table import Table
from rich.prompt import Prompt, Confirm

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from database import WMWDDatabase

console = Console()


@click.group()
def cli():
    """WMWD Forecast Tracker - Manage weather forecasts"""
    pass


@cli.command()
@click.option('--forecaster', prompt='Forecaster name', help='Name of forecaster')
@click.option('--event-date', prompt='Event date (YYYY-MM-DD)', help='Date of weather event')
@click.option('--snow', type=float, default=None, help='Snow prediction (inches)')
@click.option('--rain', type=float, default=None, help='Rain prediction (inches)')
@click.option('--temp-high', type=int, default=None, help='High temperature prediction')
@click.option('--temp-low', type=int, default=None, help='Low temperature prediction')
@click.option('--notes', default=None, help='Additional notes')
@click.option('--source-url', default=None, help='Source URL')
def add(forecaster, event_date, snow, rain, temp_high, temp_low, notes, source_url):
    """Add a new forecast"""
    db = WMWDDatabase()

    # Get or create forecaster
    forecaster_record = db.get_forecaster(forecaster)
    if not forecaster_record:
        console.print(f"[yellow]Forecaster '{forecaster}' not found in database.[/yellow]")
        handle = Prompt.ask("Enter Twitter handle (with @)")
        tier = Prompt.ask(
            "Enter tier",
            choices=["trust_tree", "watch_list", "fire"],
            default="watch_list"
        )
        forecaster_id = db.add_forecaster(forecaster, handle, tier)
        console.print(f"[green]Added new forecaster: {forecaster} ({handle})[/green]")
    else:
        forecaster_id = forecaster_record['id']

    # Parse event date
    try:
        event_dt = datetime.strptime(event_date, '%Y-%m-%d').date()
    except ValueError:
        console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
        return

    # Add forecast
    forecast_date = datetime.now()
    forecast_id = db.add_forecast(
        forecaster_id=forecaster_id,
        forecast_date=forecast_date,
        event_date=event_dt,
        snow=snow,
        rain=rain,
        temp_high=temp_high,
        temp_low=temp_low,
        notes=notes,
        source_url=source_url
    )

    console.print(f"[green]✓ Forecast added (ID: {forecast_id})[/green]")
    console.print(f"  Forecaster: {forecaster}")
    console.print(f"  Event Date: {event_dt}")
    if snow is not None:
        console.print(f"  Snow: {snow}\"")
    if rain is not None:
        console.print(f"  Rain: {rain}\"")
    if temp_high is not None:
        console.print(f"  High: {temp_high}°F")
    if temp_low is not None:
        console.print(f"  Low: {temp_low}°F")

    db.close()


@cli.command()
@click.option('--event-date', required=True, help='Event date (YYYY-MM-DD)')
def list(event_date):
    """List all forecasts for an event"""
    db = WMWDDatabase()

    try:
        event_dt = datetime.strptime(event_date, '%Y-%m-%d').date()
    except ValueError:
        console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
        return

    forecasts = db.get_forecasts_for_event(event_dt)

    if not forecasts:
        console.print(f"[yellow]No forecasts found for {event_dt}[/yellow]")
        db.close()
        return

    table = Table(title=f"Forecasts for {event_dt}")
    table.add_column("Forecaster", style="cyan")
    table.add_column("Handle", style="blue")
    table.add_column("Snow", justify="right")
    table.add_column("Rain", justify="right")
    table.add_column("High", justify="right")
    table.add_column("Low", justify="right")
    table.add_column("Notes", style="dim")

    for f in forecasts:
        table.add_row(
            f['name'],
            f['handle'],
            f"{f['snow_prediction']}\"" if f['snow_prediction'] is not None else "-",
            f"{f['rain_prediction']}\"" if f['rain_prediction'] is not None else "-",
            f"{f['temp_high']}°" if f['temp_high'] is not None else "-",
            f"{f['temp_low']}°" if f['temp_low'] is not None else "-",
            f['notes'] if f['notes'] else ""
        )

    console.print(table)
    db.close()


@cli.command()
def forecasters():
    """List all forecasters"""
    db = WMWDDatabase()
    all_forecasters = db.get_all_forecasters()

    if not all_forecasters:
        console.print("[yellow]No forecasters in database[/yellow]")
        db.close()
        return

    # Group by tier
    tiers = {
        'trust_tree': [],
        'watch_list': [],
        'fire': []
    }

    for f in all_forecasters:
        tiers[f['tier']].append(f)

    console.print("\n[bold green]Trust Tree[/bold green]")
    for f in tiers['trust_tree']:
        console.print(f"  • {f['name']} ({f['handle']}) - Avg: {f['avg_score']:.1f} ({f['total_events']} events)")

    console.print("\n[bold yellow]Watch List[/bold yellow]")
    for f in tiers['watch_list']:
        console.print(f"  • {f['name']} ({f['handle']}) - Avg: {f['avg_score']:.1f} ({f['total_events']} events)")

    console.print("\n[bold red]Fire into the sun[/bold red]")
    for f in tiers['fire']:
        console.print(f"  • {f['name']} ({f['handle']}) - Avg: {f['avg_score']:.1f} ({f['total_events']} events)")

    db.close()


@cli.command()
def interactive():
    """Interactive mode for adding forecasts"""
    db = WMWDDatabase()
    console.print("[bold]WMWD Forecast Entry - Interactive Mode[/bold]")
    console.print("Enter forecasts for multiple forecasters. Type 'done' when finished.\n")

    event_date_str = Prompt.ask("Event date (YYYY-MM-DD)")
    try:
        event_dt = datetime.strptime(event_date_str, '%Y-%m-%d').date()
    except ValueError:
        console.print("[red]Invalid date format[/red]")
        return

    while True:
        forecaster_name = Prompt.ask("\nForecaster name (or 'done' to finish)")
        if forecaster_name.lower() == 'done':
            break

        # Get or create forecaster
        forecaster_record = db.get_forecaster(forecaster_name)
        if not forecaster_record:
            console.print(f"[yellow]New forecaster: {forecaster_name}[/yellow]")
            handle = Prompt.ask("Twitter handle (with @)")
            tier = Prompt.ask(
                "Tier",
                choices=["trust_tree", "watch_list", "fire"],
                default="watch_list"
            )
            forecaster_id = db.add_forecaster(forecaster_name, handle, tier)
        else:
            forecaster_id = forecaster_record['id']
            console.print(f"  [{forecaster_record['tier']}] {forecaster_record['handle']}")

        # Get forecast details
        snow_str = Prompt.ask("Snow (inches, or press Enter to skip)", default="")
        snow = float(snow_str) if snow_str else None

        rain_str = Prompt.ask("Rain (inches, or press Enter to skip)", default="")
        rain = float(rain_str) if rain_str else None

        temp_high_str = Prompt.ask("High temp (°F, or press Enter to skip)", default="")
        temp_high = int(temp_high_str) if temp_high_str else None

        temp_low_str = Prompt.ask("Low temp (°F, or press Enter to skip)", default="")
        temp_low = int(temp_low_str) if temp_low_str else None

        notes = Prompt.ask("Notes (or press Enter to skip)", default="")
        notes = notes if notes else None

        source_url = Prompt.ask("Source URL (or press Enter to skip)", default="")
        source_url = source_url if source_url else None

        # Add forecast
        forecast_id = db.add_forecast(
            forecaster_id=forecaster_id,
            forecast_date=datetime.now(),
            event_date=event_dt,
            snow=snow,
            rain=rain,
            temp_high=temp_high,
            temp_low=temp_low,
            notes=notes,
            source_url=source_url
        )

        console.print(f"[green]✓ Forecast added for {forecaster_name}[/green]")

    console.print("\n[bold green]Forecast entry complete![/bold green]")
    console.print(f"View forecasts with: [cyan]python src/forecast_tracker.py list --event-date {event_date_str}[/cyan]")

    db.close()


if __name__ == '__main__':
    cli()
