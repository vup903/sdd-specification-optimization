"""
TradeTrack CLI v1.0 - Main Entry Point
交易紀錄指令工具的 CLI 框架層

使用 Typer 框架定義命令，並將邏輯委託給 handler.py
"""

import typer
from handler import TradeHandler
from typing import Optional

# 初始化 Typer app 與 handler
app = typer.Typer(help="TradeTrack CLI v1.0 - 交易紀錄管理工具")
handler = TradeHandler()


@app.command()
def add(
    symbol: str = typer.Option(..., help="交易標的（如 AAPL, BTC）"),
    side: str = typer.Option(..., help="交易方向：buy 或 sell"),
    price: float = typer.Option(..., help="成交價格"),
    qty: float = typer.Option(..., help="成交數量"),
):
    """
    新增一筆交易紀錄
    
    範例：
    python main.py add --symbol TSLA --side buy --price 200 --qty 5
    """
    try:
        result = handler.add_trade(symbol, side, price, qty)
        typer.echo(result)
    except ValueError as e:
        error_msg = str(e)
        typer.echo(f"Error: {error_msg}", err=True)
        # side 驗證錯誤 -> exit code 2
        if "Side must be" in error_msg:
            raise typer.Exit(code=2)
        # 其他數值驗證錯誤 -> exit code 1
        else:
            raise typer.Exit(code=1)
    except Exception as e:
        typer.echo(f"Error: {str(e)}", err=True)
        raise typer.Exit(code=1)


@app.command("list")
def list_trades(
    symbol: Optional[str] = typer.Option(None, help="按標的篩選（選填）"),
):
    """
    列出所有交易紀錄或按標的篩選
    
    範例：
    python main.py list
    python main.py list --symbol BTC
    """
    try:
        result = handler.list_trades(symbol)
        typer.echo(result)
    except Exception as e:
        typer.echo(f"Error: {str(e)}", err=True)
        raise typer.Exit(code=1)


@app.command()
def delete(
    id: int = typer.Option(..., help="欲刪除的交易 ID"),
):
    """
    刪除指定 ID 的交易紀錄
    
    範例：
    python main.py delete --id 1
    """
    try:
        result = handler.delete_trade(id)
        if result:
            typer.echo(f"Deleted trade {id}")
        else:
            typer.echo(f"Error: Trade ID {id} not found", err=True)
            raise typer.Exit(code=1)
    except Exception as e:
        typer.echo(f"Error: {str(e)}", err=True)
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
