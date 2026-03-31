"""
TradeTrack CLI v2.0 - Main entry point.
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

from handler import TradeHandler
from storage import SQLiteStorage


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


def create_parser() -> argparse.ArgumentParser:
    """Build the argparse CLI parser for the v2 command surface."""
    parser = argparse.ArgumentParser(
        prog="main.py",
        description="TradeTrack CLI v2.0 - trade record manager",
    )
    subparsers = parser.add_subparsers(dest="command")

    add_parser = subparsers.add_parser("add", help="Add a trade record.")
    add_parser.add_argument("--symbol", required=True, help="Trading symbol, e.g. AAPL or BTC.")
    add_parser.add_argument("--side", required=True, help="Trade side: buy or sell.")
    add_parser.add_argument("--price", required=True, type=float, help="Trade price.")
    add_parser.add_argument("--qty", required=True, type=float, help="Trade quantity.")
    add_parser.add_argument("--note", default="", help="Optional remarks.")
    add_parser.add_argument("--fee", default=0.0, type=float, help="Optional commission amount.")
    add_parser.set_defaults(handler=run_add)

    list_parser = subparsers.add_parser("list", help="List stored trades.")
    list_parser.add_argument("--symbol", help="Filter by symbol.")
    list_parser.add_argument("--side", help="Filter by side.")
    list_parser.add_argument(
        "--start-date",
        dest="start_date",
        help="Filter by YYYY-MM-DD or YYYY-MM-DD HH:MM:SS.",
    )
    list_parser.set_defaults(handler=run_list)

    stats_parser = subparsers.add_parser("stats", help="Show trading statistics.")
    stats_parser.add_argument("--symbol", help="Limit stats to one symbol.")
    stats_parser.set_defaults(handler=run_stats)

    delete_parser = subparsers.add_parser("delete", help="Delete a trade by ID.")
    delete_parser.add_argument("--id", required=True, type=int, help="Trade ID.")
    delete_parser.set_defaults(handler=run_delete)

    return parser


def run_add(args: argparse.Namespace) -> int:
    """Handle the add command and keep the v2 exit-code contract."""
    try:
        result = get_handler().add_trade(
            args.symbol,
            args.side,
            args.price,
            args.qty,
            note=args.note,
            fee=args.fee,
        )
        print(result)
        return 0
    except ValueError as error:
        error_msg = str(error)
        print(f"Error: {error_msg}", file=sys.stderr)
        return 2 if "Side must be" in error_msg else 1
    except Exception as error:  # pragma: no cover - defensive CLI boundary
        print(f"Error: {error}", file=sys.stderr)
        return 1


def run_list(args: argparse.Namespace) -> int:
    """Handle the list command and preserve filter validation behaviour."""
    try:
        result = get_handler().list_trades(
            symbol=args.symbol,
            side=args.side,
            start_date=args.start_date,
        )
        print(result)
        return 0
    except ValueError as error:
        error_msg = str(error)
        print(f"Error: {error_msg}", file=sys.stderr)
        return 2 if (
            "Side must be" in error_msg or "start date format" in error_msg
        ) else 1
    except Exception as error:  # pragma: no cover - defensive CLI boundary
        print(f"Error: {error}", file=sys.stderr)
        return 1


def run_stats(args: argparse.Namespace) -> int:
    """Handle the stats command."""
    try:
        print(get_handler().stats_trades(symbol=args.symbol))
        return 0
    except Exception as error:  # pragma: no cover - defensive CLI boundary
        print(f"Error: {error}", file=sys.stderr)
        return 1


def run_delete(args: argparse.Namespace) -> int:
    """Handle the delete command."""
    try:
        result = get_handler().delete_trade(args.id)
        if result:
            print(f"Deleted trade {args.id}")
            return 0

        print(f"Error: Trade ID {args.id} not found", file=sys.stderr)
        return 1
    except Exception as error:  # pragma: no cover - defensive CLI boundary
        print(f"Error: {error}", file=sys.stderr)
        return 1


def main(argv: Optional[list[str]] = None) -> int:
    """Parse CLI arguments and dispatch to the selected subcommand."""
    parser = create_parser()
    args = parser.parse_args(argv)
    command_handler = getattr(args, "handler", None)

    if command_handler is None:
        parser.print_help()
        return 0

    return command_handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
