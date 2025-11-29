"""
Grading Engine Module
Compares forecasts vs actuals and assigns letter grades
"""

import click
from datetime import datetime
from pathlib import Path
import sys
from rich.console import Console
from rich.table import Table
import yaml

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from database import WMWDDatabase

console = Console()


class ForecastGrader:
    """Grades weather forecasts against actual outcomes"""

    def __init__(self, config_path="config/forecasters.yaml"):
        self.db = WMWDDatabase()
        self.load_config(config_path)

    def load_config(self, config_path):
        """Load grading configuration"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
                self.grading_rules = config.get('grading', {})
                self.tier_thresholds = config.get('tier_thresholds', {})
        except FileNotFoundError:
            console.print(f"[yellow]Config file not found: {config_path}[/yellow]")
            # Use defaults
            self.grading_rules = {
                'snow': {'A_range': 1.0, 'B_range': 2.0, 'C_range': 3.0, 'D_range': 4.0},
                'temperature': {'A_range': 3, 'B_range': 5, 'C_range': 8, 'D_range': 10}
            }
            self.tier_thresholds = {
                'trust_tree_min': 85,
                'watch_list_min': 60,
                'promotion_events': 5
            }

    def calculate_score(self, forecast, actual):
        """
        Calculate numerical score (0-100) for a forecast
        Returns: (score, breakdown)
        """
        if not forecast or not actual:
            return None, None

        score = 100
        breakdown = []

        # Snow accuracy
        if forecast.get('snow_prediction') is not None and actual.get('snow_actual') is not None:
            diff = abs(forecast['snow_prediction'] - actual['snow_actual'])
            snow_rules = self.grading_rules.get('snow', {})

            if diff <= snow_rules.get('A_range', 1.0):
                deduction = 0
                breakdown.append(f"Snow: ±{diff:.1f}\" (excellent)")
            elif diff <= snow_rules.get('B_range', 2.0):
                deduction = 10
                breakdown.append(f"Snow: ±{diff:.1f}\" (good, -10)")
            elif diff <= snow_rules.get('C_range', 3.0):
                deduction = 20
                breakdown.append(f"Snow: ±{diff:.1f}\" (fair, -20)")
            elif diff <= snow_rules.get('D_range', 4.0):
                deduction = 35
                breakdown.append(f"Snow: ±{diff:.1f}\" (poor, -35)")
            else:
                deduction = 50
                breakdown.append(f"Snow: ±{diff:.1f}\" (miss, -50)")

            score -= deduction

        # Temperature accuracy (high)
        if forecast.get('temp_high') is not None and actual.get('temp_high_actual') is not None:
            diff = abs(forecast['temp_high'] - actual['temp_high_actual'])
            temp_rules = self.grading_rules.get('temperature', {})

            if diff <= temp_rules.get('A_range', 3):
                deduction = 0
                breakdown.append(f"High temp: ±{diff}° (excellent)")
            elif diff <= temp_rules.get('B_range', 5):
                deduction = 5
                breakdown.append(f"High temp: ±{diff}° (good, -5)")
            elif diff <= temp_rules.get('C_range', 8):
                deduction = 10
                breakdown.append(f"High temp: ±{diff}° (fair, -10)")
            elif diff <= temp_rules.get('D_range', 10):
                deduction = 15
                breakdown.append(f"High temp: ±{diff}° (poor, -15)")
            else:
                deduction = 25
                breakdown.append(f"High temp: ±{diff}° (miss, -25)")

            score -= deduction

        # Temperature accuracy (low)
        if forecast.get('temp_low') is not None and actual.get('temp_low_actual') is not None:
            diff = abs(forecast['temp_low'] - actual['temp_low_actual'])
            temp_rules = self.grading_rules.get('temperature', {})

            if diff <= temp_rules.get('A_range', 3):
                deduction = 0
                breakdown.append(f"Low temp: ±{diff}° (excellent)")
            elif diff <= temp_rules.get('B_range', 5):
                deduction = 5
                breakdown.append(f"Low temp: ±{diff}° (good, -5)")
            elif diff <= temp_rules.get('C_range', 8):
                deduction = 10
                breakdown.append(f"Low temp: ±{diff}° (fair, -10)")
            elif diff <= temp_rules.get('D_range', 10):
                deduction = 15
                breakdown.append(f"Low temp: ±{diff}° (poor, -15)")
            else:
                deduction = 25
                breakdown.append(f"Low temp: ±{diff}° (miss, -25)")

            score -= deduction

        return max(0, score), breakdown

    def score_to_grade(self, score):
        """Convert numerical score to letter grade"""
        if score >= 95:
            return "A+"
        elif score >= 90:
            return "A"
        elif score >= 85:
            return "A-"
        elif score >= 80:
            return "B+"
        elif score >= 75:
            return "B"
        elif score >= 70:
            return "B-"
        elif score >= 65:
            return "C+"
        elif score >= 60:
            return "C"
        elif score >= 55:
            return "C-"
        elif score >= 50:
            return "D+"
        elif score >= 45:
            return "D"
        elif score >= 40:
            return "D-"
        else:
            return "F"

    def grade_event(self, event_date):
        """Grade all forecasts for a specific event"""
        # Get actual weather data
        actual = self.db.get_actual(event_date)
        if not actual:
            console.print(f"[red]No actual weather data found for {event_date}[/red]")
            console.print("Run: [cyan]python src/weather_collector.py add --date {event_date}[/cyan]")
            return []

        # Get all forecasts for this event
        forecasts = self.db.get_forecasts_for_event(event_date)
        if not forecasts:
            console.print(f"[yellow]No forecasts found for {event_date}[/yellow]")
            return []

        results = []

        for forecast in forecasts:
            score, breakdown = self.calculate_score(forecast, actual)

            if score is None:
                console.print(f"[yellow]Skipping {forecast['name']} - insufficient data[/yellow]")
                continue

            grade = self.score_to_grade(score)

            # Generate basic commentary
            commentary = self._generate_commentary(forecast, actual, score, breakdown)

            # Save grade to database
            grade_id = self.db.add_grade(
                forecaster_id=forecast['forecaster_id'],
                event_date=event_date,
                forecast_id=forecast['id'],
                grade=grade,
                score=int(score),
                commentary=commentary
            )

            results.append({
                'forecaster': forecast['name'],
                'handle': forecast['handle'],
                'grade': grade,
                'score': score,
                'breakdown': breakdown,
                'commentary': commentary
            })

        return results

    def _generate_commentary(self, forecast, actual, score, breakdown):
        """Generate basic commentary about the forecast accuracy"""
        comments = []

        # Snow commentary
        if forecast.get('snow_prediction') is not None and actual.get('snow_actual') is not None:
            diff = forecast['snow_prediction'] - actual['snow_actual']
            if abs(diff) <= 1.0:
                comments.append("nailed the snow totals")
            elif diff > 0:
                comments.append(f"over predicted snow by {abs(diff):.1f}\"")
            else:
                comments.append(f"under predicted snow by {abs(diff):.1f}\"")

        # Temp commentary
        if forecast.get('temp_high') is not None and actual.get('temp_high_actual') is not None:
            diff = abs(forecast['temp_high'] - actual['temp_high_actual'])
            if diff <= 3:
                comments.append("close on high temp")
            elif diff > 5:
                comments.append(f"missed high temp by {diff}°")

        return ". ".join(comments).capitalize() if comments else "See breakdown for details"

    def update_forecaster_tiers(self):
        """Update forecaster tier rankings based on performance"""
        forecasters = self.db.get_all_forecasters()
        updates = []

        for forecaster in forecasters:
            if forecaster['total_events'] < self.tier_thresholds.get('promotion_events', 5):
                continue  # Need minimum events

            avg_score = forecaster['avg_score']
            current_tier = forecaster['tier']
            new_tier = current_tier

            # Determine new tier based on avg score
            if avg_score >= self.tier_thresholds.get('trust_tree_min', 85):
                new_tier = 'trust_tree'
            elif avg_score >= self.tier_thresholds.get('watch_list_min', 60):
                new_tier = 'watch_list'
            else:
                new_tier = 'fire'

            if new_tier != current_tier:
                self.db.update_forecaster_tier(forecaster['id'], new_tier)
                updates.append({
                    'forecaster': forecaster['name'],
                    'old_tier': current_tier,
                    'new_tier': new_tier,
                    'avg_score': avg_score
                })

        return updates


@click.group()
def cli():
    """WMWD Grading Engine - Grade forecaster accuracy"""
    pass


@cli.command()
@click.option('--event-date', required=True, help='Event date (YYYY-MM-DD)')
def grade(event_date):
    """Grade all forecasts for an event"""
    try:
        event_dt = datetime.strptime(event_date, '%Y-%m-%d').date()
    except ValueError:
        console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
        return

    grader = ForecastGrader()
    results = grader.grade_event(event_dt)

    if not results:
        return

    # Display results
    table = Table(title=f"Grading Results - {event_dt}")
    table.add_column("Forecaster", style="cyan")
    table.add_column("Grade", justify="center", style="bold")
    table.add_column("Score", justify="right")
    table.add_column("Commentary", style="dim")

    for r in sorted(results, key=lambda x: x['score'], reverse=True):
        grade_color = "green" if r['score'] >= 85 else "yellow" if r['score'] >= 70 else "red"
        table.add_row(
            f"{r['forecaster']} ({r['handle']})",
            f"[{grade_color}]{r['grade']}[/{grade_color}]",
            f"{r['score']:.0f}",
            r['commentary']
        )

    console.print(table)
    console.print("\n[dim]Grades saved to database. Generate tweets with: python src/content_generator.py generate[/dim]")


@cli.command()
@click.option('--event-date', required=True, help='Event date (YYYY-MM-DD)')
def list(event_date):
    """List grades for an event"""
    try:
        event_dt = datetime.strptime(event_date, '%Y-%m-%d').date()
    except ValueError:
        console.print("[red]Invalid date format. Use YYYY-MM-DD[/red]")
        return

    db = WMWDDatabase()
    forecasters = db.get_all_forecasters()

    grades = []
    for f in forecasters:
        grade = db.get_grade(f['id'], event_dt)
        if grade:
            grades.append(grade)

    if not grades:
        console.print(f"[yellow]No grades found for {event_dt}[/yellow]")
        return

    table = Table(title=f"Grades - {event_dt}")
    table.add_column("Forecaster")
    table.add_column("Grade", justify="center")
    table.add_column("Score", justify="right")
    table.add_column("Posted", justify="center")

    for g in sorted(grades, key=lambda x: x['score'], reverse=True):
        posted_icon = "✓" if g['posted'] else "○"
        table.add_row(
            f"{g['name']} ({g['handle']})",
            g['grade'],
            str(g['score']),
            posted_icon
        )

    console.print(table)


@cli.command()
def update_tiers():
    """Update forecaster tier rankings"""
    grader = ForecastGrader()
    updates = grader.update_forecaster_tiers()

    if not updates:
        console.print("[green]All forecasters are in appropriate tiers[/green]")
        return

    console.print("[bold]Tier Updates:[/bold]\n")
    for u in updates:
        console.print(f"  {u['forecaster']}: {u['old_tier']} → {u['new_tier']} (avg: {u['avg_score']:.1f})")

    console.print("\n[green]✓ Tier rankings updated[/green]")


if __name__ == '__main__':
    cli()
