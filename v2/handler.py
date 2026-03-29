"""
TradeTrack CLI v2.0 - Handler Module
Business logic for add/list/delete plus v2 statistics and filtering.
"""

from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Optional

from storage import SQLiteStorage


class TradeHandler:
    """Handle trade-related business logic."""

    def __init__(self, storage: Optional[SQLiteStorage] = None):
        """Initialize the handler with a storage backend and cached trade list."""
        self.storage = storage or SQLiteStorage()
        self.trades = self.storage.load_trades()

    def add_trade(
        self,
        symbol: str,
        side: str,
        price: float,
        qty: float,
        note: str = "",
        fee: float = 0.0,
    ) -> str:
        """Validate input, persist a trade, and return the v1-compatible success message."""
        self._validate_side(side)

        if price <= 0 or qty <= 0:
            raise ValueError("Invalid numeric value")

        if fee < 0:
            raise ValueError("Commission must be non-negative")

        normalized_symbol = symbol.upper()
        remarks = note.strip()
        commission = float(fee)

        metadata = {}
        if remarks:
            metadata["note"] = remarks
        if commission != 0.0:
            metadata["commission"] = commission

        new_trade = {
            "symbol": normalized_symbol,
            "side": side,
            "price": float(price),
            "quantity": float(qty),
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "remarks": remarks,
            "commission": commission,
            "metadata": metadata,
        }

        stored_trade = self.storage.insert_trade(new_trade)
        self.trades = self.storage.load_trades()

        quantity_text = self._format_units(float(qty))
        return (
            f"Added: [{stored_trade['id']}] {normalized_symbol} "
            f"{side} {quantity_text} units at ${price:.2f}"
        )

    def list_trades(
        self,
        symbol: Optional[str] = None,
        side: Optional[str] = None,
        start_date: Optional[str] = None,
    ) -> str:
        """Return a formatted table of trades after applying optional intersection filters."""
        filtered_trades = list(self.trades)

        if symbol:
            filtered_trades = [
                trade for trade in filtered_trades if trade["symbol"] == symbol.upper()
            ]

        if side:
            self._validate_side(side)
            filtered_trades = [
                trade for trade in filtered_trades if trade["side"] == side
            ]

        if start_date:
            start_dt = self._parse_start_date(start_date)
            filtered_trades = [
                trade
                for trade in filtered_trades
                if self._parse_trade_timestamp(trade["timestamp"]) >= start_dt
            ]

        if not filtered_trades:
            return "No trades found."

        show_extended_columns = any(
            trade["remarks"] or trade["commission"] != 0.0 for trade in filtered_trades
        )
        if show_extended_columns:
            return self._render_extended_list(filtered_trades)
        return self._render_legacy_list(filtered_trades)

    def stats_trades(self, symbol: Optional[str] = None) -> str:
        """Build a text summary of aggregate trade statistics for one or all symbols."""
        grouped_trades = defaultdict(list)
        for trade in self.trades:
            grouped_trades[trade["symbol"]].append(trade)

        if symbol:
            normalized_symbol = symbol.upper()
            symbol_trades = grouped_trades.get(normalized_symbol, [])
            if not symbol_trades:
                return f"No trades found for symbol {normalized_symbol}."
            grouped_trades = {normalized_symbol: symbol_trades}
        elif not grouped_trades:
            return "No trades found."

        header = (
            f"{'Symbol':<10} {'Buy Count':<10} {'Sell Count':<11} "
            f"{'Buy Avg':<12} {'Sell Avg':<12} {'Net Qty':<10} "
            f"{'Direction':<10} {'Spread':<12} {'Volume':<12}"
        )
        separator = "-" * len(header)
        lines = [header, separator]

        for trade_symbol in sorted(grouped_trades):
            lines.append(self._format_stats_row(trade_symbol, grouped_trades[trade_symbol]))

        lines.append("")
        lines.append("* Avg price is quantity-weighted.")
        lines.append("* Spread = sell_avg - buy_avg.")
        lines.append("* Commission is not deducted from spread in v2.0.")

        return "\n".join(lines)

    def delete_trade(self, trade_id: int) -> bool:
        """Delete a trade by ID and persist the remaining records."""
        trade_to_delete = None
        for trade in self.trades:
            if trade["id"] == trade_id:
                trade_to_delete = trade
                break

        if trade_to_delete is None:
            return False

        self.trades.remove(trade_to_delete)
        self.storage.save_trades(self.trades)
        return True

    def _format_stats_row(self, symbol: str, trades: List[Dict]) -> str:
        """Format one row of the stats table for a single symbol."""
        buy_trades = [trade for trade in trades if trade["side"] == "buy"]
        sell_trades = [trade for trade in trades if trade["side"] == "sell"]

        buy_qty = sum(trade["quantity"] for trade in buy_trades)
        sell_qty = sum(trade["quantity"] for trade in sell_trades)
        total_volume = sum(trade["price"] * trade["quantity"] for trade in trades)

        buy_avg = self._weighted_average_price(buy_trades)
        sell_avg = self._weighted_average_price(sell_trades)
        net_qty = buy_qty - sell_qty

        if net_qty > 0:
            direction = "Long"
        elif net_qty < 0:
            direction = "Short"
        else:
            direction = "Flat"

        spread = sell_avg - buy_avg if buy_avg is not None and sell_avg is not None else None

        return (
            f"{symbol:<10} "
            f"{len(buy_trades):<10} "
            f"{len(sell_trades):<11} "
            f"{self._format_currency(buy_avg):<12} "
            f"{self._format_currency(sell_avg):<12} "
            f"{net_qty:<10.2f} "
            f"{direction:<10} "
            f"{self._format_currency(spread):<12} "
            f"{self._format_currency(total_volume):<12}"
        )

    def _weighted_average_price(self, trades: List[Dict]) -> Optional[float]:
        """Compute quantity-weighted average price for one side of trades."""
        total_quantity = sum(trade["quantity"] for trade in trades)
        if total_quantity == 0:
            return None
        total_notional = sum(trade["price"] * trade["quantity"] for trade in trades)
        return total_notional / total_quantity

    def _format_currency(self, value: Optional[float]) -> str:
        """Format a currency value or return N/A when the value is missing."""
        if value is None:
            return "N/A"
        return f"${value:.2f}"

    def _format_units(self, value: float) -> str:
        """Format quantities without a trailing .0 to match the v1 contract."""
        if float(value).is_integer():
            return str(int(value))
        return f"{value:.15f}".rstrip("0").rstrip(".")

    def _render_legacy_list(self, trades: List[Dict]) -> str:
        """Render the original v1 table when no v2-only fields need to be shown."""
        header = (
            f"{'ID':<5} {'Symbol':<10} {'Side':<6} {'Quantity':<12} "
            f"{'Price':<12} {'Timestamp':<19}"
        )
        separator = "-" * len(header)
        lines = [header, separator]

        for trade in trades:
            lines.append(
                f"{trade['id']:<5} "
                f"{trade['symbol']:<10} "
                f"{trade['side']:<6} "
                f"{trade['quantity']:<12.2f} "
                f"${trade['price']:<11.2f} "
                f"{trade['timestamp']:<19}"
            )

        return "\n".join(lines)

    def _render_extended_list(self, trades: List[Dict]) -> str:
        """Render the v2 table when remarks or commission must be visible."""
        header = (
            f"{'ID':<5} {'Symbol':<10} {'Side':<6} {'Quantity':<12} "
            f"{'Price':<12} {'Commission':<12} {'Timestamp':<19} {'Remarks'}"
        )
        separator = "-" * len(header)
        lines = [header, separator]

        for trade in trades:
            remarks = trade["remarks"] if trade["remarks"] else "-"
            lines.append(
                f"{trade['id']:<5} "
                f"{trade['symbol']:<10} "
                f"{trade['side']:<6} "
                f"{trade['quantity']:<12.2f} "
                f"${trade['price']:<11.2f} "
                f"${trade['commission']:<11.2f} "
                f"{trade['timestamp']:<19} "
                f"{remarks}"
            )

        return "\n".join(lines)

    def _validate_side(self, side: str) -> None:
        """Ensure the trade side is one of the accepted CLI values."""
        if side not in ["buy", "sell"]:
            raise ValueError("Side must be 'buy' or 'sell'")

    def _parse_start_date(self, raw_value: str) -> datetime:
        """Parse CLI start-date input using supported date or datetime formats."""
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                return datetime.strptime(raw_value, fmt)
            except ValueError:
                continue
        raise ValueError("Invalid start date format")

    def _parse_trade_timestamp(self, raw_value: str) -> datetime:
        """Parse stored trade timestamps into datetime objects for filtering."""
        return datetime.strptime(raw_value, "%Y-%m-%d %H:%M:%S")
