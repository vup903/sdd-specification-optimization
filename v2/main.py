"""
TradeTrack CLI v2.0 - Main Entry Point
"""

from pathlib import Path
from typing import Optional

import typer

from handler import TradeHandler
from storage import SQLiteStorage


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


app = typer.Typer(help="TradeTrack CLI v2.0 - 交易紀錄管理工具")
handler = build_handler()


@app.command()
def add(
    symbol: str = typer.Option(..., help="交易標的（如 AAPL, BTC）"),
    side: str = typer.Option(..., help="交易方向：buy 或 sell"),
    price: float = typer.Option(..., help="成交價格"),
    qty: float = typer.Option(..., help="成交數量"),
    note: str = typer.Option("", "--note", help="交易備註（選填）"),
    fee: float = typer.Option(0.0, "--fee", help="交易手續費（選填，非負數）"),
):
    """新增一筆交易紀錄。"""
    try:
        result = handler.add_trade(symbol, side, price, qty, note=note, fee=fee)
        typer.echo(result)
    except ValueError as error:
        error_msg = str(error)
        typer.echo(f"Error: {error_msg}", err=True)
        if "Side must be" in error_msg:
            raise SystemExit(2)
        raise SystemExit(1)
    except Exception as error:
        typer.echo(f"Error: {str(error)}", err=True)
        raise SystemExit(1)


@app.command("list")
def list_trades(
    symbol: Optional[str] = typer.Option(None, help="按標的篩選（選填）"),
    side: Optional[str] = typer.Option(None, help="按方向篩選（選填）"),
    start_date: Optional[str] = typer.Option(
        None,
        "--start-date",
        help="起始日期，接受 YYYY-MM-DD 或 YYYY-MM-DD HH:MM:SS",
    ),
):
    """列出所有交易紀錄，支援複合篩選。"""
    try:
        result = handler.list_trades(symbol=symbol, side=side, start_date=start_date)
        typer.echo(result)
    except ValueError as error:
        error_msg = str(error)
        typer.echo(f"Error: {error_msg}", err=True)
        if "Side must be" in error_msg or "start date format" in error_msg:
            raise SystemExit(2)
        raise SystemExit(1)
    except Exception as error:
        typer.echo(f"Error: {str(error)}", err=True)
        raise SystemExit(1)


@app.command()
def stats(
    symbol: Optional[str] = typer.Option(None, help="指定標的（選填）"),
):
    """顯示交易統計。"""
    try:
        result = handler.stats_trades(symbol=symbol)
        typer.echo(result)
    except Exception as error:
        typer.echo(f"Error: {str(error)}", err=True)
        raise SystemExit(1)


@app.command()
def delete(
    id: int = typer.Option(..., help="欲刪除的交易 ID"),
):
    """刪除指定 ID 的交易紀錄。"""
    try:
        result = handler.delete_trade(id)
        if result:
            typer.echo(f"Deleted trade {id}")
        else:
            typer.echo(f"Error: Trade ID {id} not found", err=True)
            raise SystemExit(1)
    except Exception as error:
        typer.echo(f"Error: {str(error)}", err=True)
        raise SystemExit(1)


if __name__ == "__main__":
    app()
