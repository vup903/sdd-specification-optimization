"""
TradeTrack CLI v2.0 - Main entry point.
"""

from pathlib import Path
from typing import Optional

import typer

from handler import TradeHandler
from storage import SQLiteStorage


app = typer.Typer(help="TradeTrack CLI v2.0 - trade record manager")
_handler: Optional[TradeHandler] = None


def build_handler() -> TradeHandler:
    """Create the shared handler and perform one-time legacy data migration."""
    base_dir = Path(__file__).resolve().parent
    storage = SQLiteStorage(base_dir / "trades.db")
    storage.migrate_from_json(
        [
            base_dir.parent / "v1" / "trades.json",
            base_dir.parent / "trades.json",
            base_dir / "trades.json",
        ]
    )
    return TradeHandler(storage=storage)


def get_handler() -> TradeHandler:
    """Lazily initialize the trade handler so help stays side-effect free."""
    global _handler
    if _handler is None:
        _handler = build_handler()
    return _handler


@app.command()
def add(
    symbol: str = typer.Option(..., help="Trading symbol, e.g. AAPL or BTC."),
    side: str = typer.Option(..., help="Trade side: buy or sell."),
    price: float = typer.Option(..., help="Trade price."),
    qty: float = typer.Option(..., help="Trade quantity."),
    note: str = typer.Option("", help="Optional remarks."),
    fee: float = typer.Option(0.0, help="Optional commission amount."),
):
    """Handle the add command and keep the v2 exit-code contract."""
    try:
        result = get_handler().add_trade(
            symbol,
            side,
            price,
            qty,
            note=note,
            fee=fee,
        )
        typer.echo(result)
    except ValueError as error:
        error_msg = str(error)
        typer.echo(f"Error: {error_msg}")
        if "Side must be" in error_msg:
            raise typer.Exit(code=2)
        raise typer.Exit(code=1)
    except Exception as error:  # pragma: no cover - defensive CLI boundary
        typer.echo(f"Error: {error}")
        raise typer.Exit(code=1)


@app.command("list")
def list_trades(
    symbol: Optional[str] = typer.Option(None, help="Filter by symbol."),
    side: Optional[str] = typer.Option(None, help="Filter by side."),
    start_date: Optional[str] = typer.Option(
        None,
        "--start-date",
        help="Filter by YYYY-MM-DD or YYYY-MM-DD HH:MM:SS.",
    ),
):
    """Handle the list command and preserve filter validation behaviour."""
    try:
        result = get_handler().list_trades(
            symbol=symbol,
            side=side,
            start_date=start_date,
        )
        typer.echo(result)
    except ValueError as error:
        error_msg = str(error)
        typer.echo(f"Error: {error_msg}")
        if "Side must be" in error_msg or "start date format" in error_msg:
            raise typer.Exit(code=2)
        raise typer.Exit(code=1)
    except Exception as error:  # pragma: no cover - defensive CLI boundary
        typer.echo(f"Error: {error}")
        raise typer.Exit(code=1)


@app.command()
def stats(
    symbol: Optional[str] = typer.Option(None, help="Limit stats to one symbol."),
):
    """Handle the stats command."""
    try:
        typer.echo(get_handler().stats_trades(symbol=symbol))
    except Exception as error:  # pragma: no cover - defensive CLI boundary
        typer.echo(f"Error: {error}")
        raise typer.Exit(code=1)


@app.command()
def delete(
    id: int = typer.Option(..., help="Trade ID."),
):
    """Handle the delete command."""
    try:
        result = get_handler().delete_trade(id)
        if result:
            typer.echo(f"Deleted trade {id}")
            return

        typer.echo(f"Error: Trade ID {id} not found")
        raise typer.Exit(code=1)
    except typer.Exit:
        raise
    except Exception as error:  # pragma: no cover - defensive CLI boundary
        typer.echo(f"Error: {error}")
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
