"""
CLI interface for Prediction Market Monitor
"""

import asyncio
import json
import sys
from pathlib import Path
from typing import Optional

import click

from .core import Monitor, ArbitrageOpportunity


def load_config(config_path: Optional[str] = None) -> dict:
    """Load configuration from file"""

    if config_path is None:
        # Check common locations
        for path in [
            Path("config.json"),
            Path.home() / ".config" / "prediction-market-monitor" / "config.json",
            Path("/etc/prediction-market-monitor/config.json"),
        ]:
            if path.exists():
                config_path = str(path)
                break

    if config_path is None:
        click.echo("[red]Error: No configuration file found![/red]")
        click.echo("[dim]Create a config.json or use --config[/dim]")
        sys.exit(1)

    with open(config_path, "r") as f:
        config = json.load(f)

    return config


def print_opportunities(opportunities: list):
    """Print opportunities in a nice format"""

    if not opportunities:
        click.echo("[green]✓ No arbitrage opportunities found[/green]")
        return

    click.echo()
    click.echo("[cyan]✅ ARBITRAGE OPPORTUNITIES DETECTED![/cyan]")
    click.echo("─" * 60)

    for i, opp in enumerate(opportunities, 1):
        click.echo()
        click.echo(f"[bold]Event:[/bold] {opp.event_title}")
        click.echo()

        click.echo("[dim]Markets:[/dim]")
        for m in opp.markets:
            click.echo(f"  {m.platform.value.title()}: {m.yes_price:.4f} (${m.liquidity:,.0f} liquidity)")

        click.echo()
        click.echo(f"[yellow]Spread:[/yellow] {opp.spread * 100:.2f}%")
        click.echo(f"[yellow]Est. Profit:[/yellow] ${opp.estimated_profit:,.2f} (at $5k position)")
        click.echo(f"[yellow]Risk:[/yellow] {opp.risk_level.value.title()}")
        click.echo(f"[yellow]Confidence:[/yellow] {opp.confidence:.2f}")
        click.echo(f"[dim]Detected:[/dim] {opp.detected_at.strftime('%Y-%m-%d %H:%M:%S')} UTC")

        if i < len(opportunities):
            click.echo()
            click.echo("─" * 60)

    click.echo()


def print_json_output(opportunities: list):
    """Print opportunities as JSON"""

    output = {
        "opportunities": [opp.to_dict() for opp in opportunities],
        "count": len(opportunities),
    }

    click.echo(json.dumps(output, indent=2))


@click.group()
def cli():
    """Prediction Market Arbitrage Monitor

    Real-time monitoring and alerting for arbitrage opportunities
    across prediction markets.
    """
    pass


@cli.command()
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    help="Path to config file",
)
@click.option(
    "--platforms",
    "-p",
    help="Comma-separated list of platforms to scan",
)
@click.option(
    "--min-spread",
    type=float,
    help="Minimum spread percentage (e.g., 0.05 for 5%)",
)
@click.option(
    "--min-liquidity",
    type=int,
    help="Minimum liquidity in USD",
)
@click.option(
    "--json",
    "json_output",
    is_flag=True,
    help="Output results as JSON",
)
def scan(config, platforms, min_spread, min_liquidity, json_output):
    """
    Scan for arbitrage opportunities once

    Example: pm-monitor scan --platforms polymarket,kalshi
    """

    # Load config
    config_data = load_config(config)

    # Override with CLI options
    if platforms:
        platform_list = [p.strip().lower() for p in platforms.split(",")]
        for platform in ["polymarket", "kalshi"]:
            enabled = platform in platform_list
            config_data.setdefault(platform, {})["enabled"] = enabled

    if min_spread is not None:
        config_data["min_spread"] = min_spread

    if min_liquidity is not None:
        config_data["min_liquidity"] = min_liquidity

    # Run scan
    click.echo("[cyan]🔍 Scanning for arbitrage opportunities...[/cyan]")
    click.echo()

    async def do_scan():
        monitor = Monitor(config_data)
        opportunities = await monitor.scan_once()
        return opportunities

    opportunities = asyncio.run(do_scan())

    # Output results
    if json_output:
        print_json_output(opportunities)
    else:
        print_opportunities(opportunities)


@cli.command()
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True),
    help="Path to config file",
)
@click.option(
    "--interval",
    "-i",
    type=int,
    default=30,
    help="Scan interval in seconds",
)
def start(config, interval):
    """
    Start continuous monitoring

    Example: pm-monitor start --interval 60
    """

    # Load config
    config_data = load_config(config)

    click.echo("[cyan]🚀 Starting Prediction Market Monitor...[/cyan]")
    click.echo(f"[dim]Scan interval: {interval} seconds[/dim]")
    click.echo(f"[dim]Press Ctrl+C to stop[/dim]")
    click.echo()

    async def run_monitor():
        monitor = Monitor(config_data)
        await monitor.start_monitoring(interval)

    try:
        asyncio.run(run_monitor())
    except KeyboardInterrupt:
        click.echo()
        click.echo("[yellow]⏹️ Monitoring stopped[/yellow]")


@cli.command()
@click.argument("directory", type=click.Path())
def init(directory):
    """
    Initialize a new config file

    Example: pm-monitor init ./
    """

    config_path = Path(directory) / "config.json"

    if config_path.exists():
        click.echo(f"[yellow]Config file already exists at {config_path}[/yellow]")
        return

    config = {
        "polymarket": {
            "enabled": True,
            "min_spread": 0.03,
            "min_liquidity": 5000,
        },
        "kalshi": {
            "enabled": False,
            "api_key": "your-kalshi-api-key-here",
        },
        "min_spread": 0.03,
        "min_liquidity": 5000,
        "alerts": {
            "telegram": {
                "enabled": False,
                "bot_token": "your-telegram-bot-token",
                "chat_id": "your-telegram-chat-id",
            },
            "slack": {
                "enabled": False,
                "webhook_url": "https://hooks.slack.com/services/YOUR/WEBHOOK/URL",
            },
        },
    }

    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)

    click.echo(f"[green]✓ Created config file at {config_path}[/green]")
    click.echo("[dim]Edit this file to configure your settings[/dim]")
    click.echo()
    click.echo("[dim]To enable Telegram alerts:[/dim]")
    click.echo("[dim]  1. Create a bot at https://t.me/BotFather[/dim]")
    click.echo("[dim]  2. Get your bot token[/dim]")
    click.echo("[dim]  3. Get your chat ID from @userinfobot[/dim]")
    click.echo("[dim]  4. Update the telegram section in config.json[/dim]")


@cli.command()
def version():
    """Show version information"""

    from . import __version__
    click.echo(f"Prediction Market Monitor v{__version__}")


def main():
    """Entry point for CLI"""
    cli()
