"""
Weather Data Collector Module
Fetches actual weather data from National Weather Service API
"""

import click
import requests
from datetime import datetime, date, timedelta
from pathlib import Path
import sys
from rich.console import Console
from rich.table import Table
from dotenv import load_dotenv
import os

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from database import WMWDDatabase

console = Console()
load_dotenv()

# NWS API Configuration
NWS_BASE_URL = "https://api.weather.gov"
BOSTON_LAT = os.getenv("BOSTON_LAT", "42.3601")
BOSTON_LON = os.getenv("BOSTON_LON", "-71.0589")
USER_AGENT = os.getenv("NWS_USER_AGENT", "WMWD/1.0 (contact@example.com)")


class NWSClient:
    """Client for National Weather Service API"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': USER_AGENT,
            'Accept': 'application/json'
        })

    def get_gridpoint(self, lat, lon):
        """Get NWS gridpoint for coordinates"""
        url = f"{NWS_BASE_URL}/points/{lat},{lon}"
        try:
            response = self.session.get(url)
            response.raise_for_status()
            data = response.json()
            return data['properties']['gridId'], data['properties']['gridX'], data['properties']['gridY']
        except Exception as e:
            console.print(f"[red]Error getting gridpoint: {e}[/red]")
            return None, None, None

    def get_observations(self, station_id, start_date=None, end_date=None):
        """Get observations from a weather station"""
        url = f"{NWS_BASE_URL}/stations/{station_id}/observations"

        params = {}
        if start_date:
            params['start'] = start_date.isoformat()
        if end_date:
            params['end'] = end_date.isoformat()

        try:
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            console.print(f"[red]Error getting observations: {e}[/red]")
            return None

    def get_daily_summary(self, target_date):
        """
        Get daily weather summary for Boston
        Note: NWS doesn't provide direct daily summaries, so this is a simplified approach
        """
        # Boston Logan Airport station (common reference point)
        station_id = "KBOS"

        # Get observations for the day
        start = datetime.combine(target_date, datetime.min.time())
        end = start + timedelta(days=1)

        data = self.get_observations(station_id, start, end)
        if not data or 'features' not in data:
            return None

        observations = data['features']
        if not observations:
            return None

        # Extract temperature data
        temps = []
        for obs in observations:
            props = obs['properties']
            if props.get('temperature', {}).get('value'):
                # Convert Celsius to Fahrenheit
                temp_c = props['temperature']['value']
                temp_f = (temp_c * 9/5) + 32
                temps.append(temp_f)

        # Calculate high/low
        temp_high = int(max(temps)) if temps else None
        temp_low = int(min(temps)) if temps else None

        # Note: Snow and rain data is harder to get from NWS API
        # May need manual entry or alternative source
        return {
            'temp_high': temp_high,
            'temp_low': temp_low,
            'snow': None,  # Manual entry recommended
            'rain': None   # Manual entry recommended
        }


@click.group()
def cli():
    """WMWD Weather Collector - Fetch actual weather data"""
    pass


@cli.command()
@click.option('--date', required=True, help='Date (YYYY-MM-DD)')
def fetch(date):
    """Fetch weather data from NWS API"""
    try:
        target_date = datetime.strptime(date, '%Y-%m-%d').date()
    except ValueError:
        console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
        return

    console.print(f"[cyan]Fetching weather data for {target_date}...[/cyan]")

    nws = NWSClient()
    summary = nws.get_daily_summary(target_date)

    if not summary:
        console.print("[yellow]Could not fetch data from NWS. Try manual entry.[/yellow]")
        return

    console.print("\n[bold]Retrieved Data:[/bold]")
    console.print(f"  High: {summary['temp_high']}°F" if summary['temp_high'] else "  High: N/A")
    console.print(f"  Low: {summary['temp_low']}°F" if summary['temp_low'] else "  Low: N/A")
    console.print("  [yellow]Snow/Rain: Manual entry required[/yellow]")

    # Prompt for snow/rain
    from rich.prompt import Prompt, Confirm

    if Confirm.ask("\nSave to database?"):
        snow_str = Prompt.ask("Snow total (inches, or press Enter to skip)", default="")
        snow = float(snow_str) if snow_str else None

        rain_str = Prompt.ask("Rain total (inches, or press Enter to skip)", default="")
        rain = float(rain_str) if rain_str else None

        db = WMWDDatabase()
        db.add_actual(
            event_date=target_date,
            snow=snow,
            rain=rain,
            temp_high=summary['temp_high'],
            temp_low=summary['temp_low'],
            data_source="NWS + Manual"
        )
        console.print("[green]✓ Weather data saved[/green]")
        db.close()


@cli.command()
@click.option('--date', prompt='Date (YYYY-MM-DD)', help='Date of weather event')
@click.option('--snow', type=float, default=None, help='Snow total (inches)')
@click.option('--rain', type=float, default=None, help='Rain total (inches)')
@click.option('--temp-high', type=int, default=None, help='High temperature (°F)')
@click.option('--temp-low', type=int, default=None, help='Low temperature (°F)')
def add(date, snow, rain, temp_high, temp_low):
    """Manually add actual weather data"""
    try:
        event_date = datetime.strptime(date, '%Y-%m-%d').date()
    except ValueError:
        console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
        return

    db = WMWDDatabase()
    db.add_actual(
        event_date=event_date,
        snow=snow,
        rain=rain,
        temp_high=temp_high,
        temp_low=temp_low,
        data_source="Manual"
    )

    console.print(f"[green]✓ Weather data added for {event_date}[/green]")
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
@click.option('--date', required=True, help='Date (YYYY-MM-DD)')
def show(date):
    """Show actual weather data for a date"""
    try:
        event_date = datetime.strptime(date, '%Y-%m-%d').date()
    except ValueError:
        console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
        return

    db = WMWDDatabase()
    actual = db.get_actual(event_date)

    if not actual:
        console.print(f"[yellow]No weather data found for {event_date}[/yellow]")
        db.close()
        return

    console.print(f"\n[bold]Actual Weather - {event_date}[/bold]")
    console.print(f"  Snow: {actual['snow_actual']}\"" if actual['snow_actual'] is not None else "  Snow: N/A")
    console.print(f"  Rain: {actual['rain_actual']}\"" if actual['rain_actual'] is not None else "  Rain: N/A")
    console.print(f"  High: {actual['temp_high_actual']}°F" if actual['temp_high_actual'] is not None else "  High: N/A")
    console.print(f"  Low: {actual['temp_low_actual']}°F" if actual['temp_low_actual'] is not None else "  Low: N/A")
    console.print(f"  Source: {actual['data_source']}")

    db.close()


@cli.command()
def test():
    """Test NWS API connection"""
    console.print("[cyan]Testing NWS API connection...[/cyan]")

    nws = NWSClient()

    # Test gridpoint lookup
    console.print(f"\nLooking up gridpoint for Boston ({BOSTON_LAT}, {BOSTON_LON})...")
    grid_id, grid_x, grid_y = nws.get_gridpoint(BOSTON_LAT, BOSTON_LON)

    if grid_id:
        console.print(f"[green]✓ Gridpoint: {grid_id}/{grid_x},{grid_y}[/green]")
    else:
        console.print("[red]✗ Failed to get gridpoint[/red]")
        return

    # Test observations
    console.print("\nTesting observations from KBOS (Logan Airport)...")
    yesterday = datetime.now().date() - timedelta(days=1)
    summary = nws.get_daily_summary(yesterday)

    if summary:
        console.print(f"[green]✓ Successfully retrieved data for {yesterday}[/green]")
        console.print(f"  High: {summary['temp_high']}°F")
        console.print(f"  Low: {summary['temp_low']}°F")
    else:
        console.print("[yellow]⚠ Could not retrieve observation data[/yellow]")
        console.print("[dim]This is normal - NWS API can be finicky. Manual entry is always an option.[/dim]")


if __name__ == '__main__':
    cli()
