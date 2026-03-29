"""
TradeTrack CLI v2.0 - Storage Module
SQLite-backed storage with one-time JSON migration support.
"""

import json
import sqlite3
from pathlib import Path
from typing import Dict, Iterable, List, Optional


class SQLiteStorage:
    """Persist trades in SQLite while keeping a v1-like public API."""

    def __init__(self, db_path: Optional[Path] = None):
        """Open the SQLite database and ensure the schema exists."""
        base_dir = Path(__file__).resolve().parent
        self.db_path = Path(db_path) if db_path else base_dir / "trades.db"
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._initialize_schema()

    def _initialize_schema(self) -> None:
        """Create tables and indexes required by the v2 trade model."""
        with self.conn:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL CHECK(side IN ('buy', 'sell')),
                    price REAL NOT NULL CHECK(price > 0),
                    quantity REAL NOT NULL CHECK(quantity > 0),
                    timestamp TEXT NOT NULL,
                    remarks TEXT NOT NULL DEFAULT '',
                    commission REAL NOT NULL DEFAULT 0.0 CHECK(commission >= 0),
                    metadata TEXT NOT NULL DEFAULT '{}'
                )
                """
            )
            self.conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_trades_symbol ON trades(symbol)"
            )
            self.conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_trades_timestamp ON trades(timestamp)"
            )
            self.conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_trades_symbol_side ON trades(symbol, side)"
            )

    def has_trades(self) -> bool:
        """Return whether the database already contains at least one trade."""
        row = self.conn.execute("SELECT 1 FROM trades LIMIT 1").fetchone()
        return row is not None

    def load_trades(self) -> List[Dict]:
        """Load all trades from SQLite and normalize them to dict records."""
        rows = self.conn.execute(
            """
            SELECT id, symbol, side, price, quantity, timestamp, remarks, commission, metadata
            FROM trades
            ORDER BY id
            """
        ).fetchall()
        return [self._row_to_trade(row) for row in rows]

    def save_trades(self, trades: List[Dict]) -> None:
        """Persist the full in-memory trade list back into SQLite."""
        normalized_trades = [self._normalize_trade(trade) for trade in trades]
        ids = [trade["id"] for trade in normalized_trades]

        with self.conn:
            if ids:
                placeholders = ", ".join("?" for _ in ids)
                self.conn.execute(
                    f"DELETE FROM trades WHERE id NOT IN ({placeholders})",
                    ids,
                )
            else:
                self.conn.execute("DELETE FROM trades")

            self.conn.executemany(
                """
                INSERT INTO trades (
                    id, symbol, side, price, quantity, timestamp, remarks, commission, metadata
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    symbol = excluded.symbol,
                    side = excluded.side,
                    price = excluded.price,
                    quantity = excluded.quantity,
                    timestamp = excluded.timestamp,
                    remarks = excluded.remarks,
                    commission = excluded.commission,
                    metadata = excluded.metadata
                """,
                [
                    (
                        trade["id"],
                        trade["symbol"],
                        trade["side"],
                        trade["price"],
                        trade["quantity"],
                        trade["timestamp"],
                        trade["remarks"],
                        trade["commission"],
                        json.dumps(trade["metadata"], ensure_ascii=False),
                    )
                    for trade in normalized_trades
                ],
            )

    def insert_trade(self, trade: Dict) -> Dict:
        """Insert one trade and return the stored normalized record with its new ID."""
        metadata = self._deserialize_metadata(trade.get("metadata", {}))
        remarks = str(trade.get("remarks") or metadata.get("note") or "")
        commission = float(trade.get("commission", metadata.get("commission", 0.0)) or 0.0)

        if remarks:
            metadata.setdefault("note", remarks)
        if commission != 0.0:
            metadata.setdefault("commission", commission)

        with self.conn:
            cursor = self.conn.execute(
                """
                INSERT INTO trades (
                    symbol, side, price, quantity, timestamp, remarks, commission, metadata
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(trade["symbol"]).upper(),
                    str(trade["side"]),
                    float(trade["price"]),
                    float(trade["quantity"]),
                    str(trade["timestamp"]),
                    remarks,
                    commission,
                    json.dumps(metadata, ensure_ascii=False),
                ),
            )

        return self.get_by_id(int(cursor.lastrowid))

    def get_by_id(self, trade_id: int) -> Optional[Dict]:
        """Fetch a single trade by primary key."""
        row = self.conn.execute(
            """
            SELECT id, symbol, side, price, quantity, timestamp, remarks, commission, metadata
            FROM trades
            WHERE id = ?
            """,
            (trade_id,),
        ).fetchone()
        return self._row_to_trade(row) if row else None

    def migrate_from_json(self, candidate_paths: Iterable[Path]) -> Optional[Path]:
        """Import legacy JSON data into an empty SQLite database once."""
        if self.has_trades():
            return None

        for candidate in candidate_paths:
            path = Path(candidate)
            if not path.exists() or not path.is_file():
                continue

            trades = self._load_json_trades(path)
            if not trades:
                continue

            self.save_trades(trades)
            return path

        return None

    def close(self) -> None:
        """Close the underlying SQLite connection."""
        self.conn.close()

    def _load_json_trades(self, path: Path) -> List[Dict]:
        """Read and normalize legacy JSON records from a candidate path."""
        try:
            with open(path, "r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, json.JSONDecodeError):
            return []

        if not isinstance(data, list):
            return []

        return [self._normalize_trade(trade) for trade in data if isinstance(trade, dict)]

    def _row_to_trade(self, row: sqlite3.Row) -> Dict:
        """Convert a SQLite row into the public trade dictionary format."""
        metadata = self._deserialize_metadata(row["metadata"])
        remarks = row["remarks"] or metadata.get("note", "")
        commission = float(row["commission"])

        if remarks:
            metadata.setdefault("note", remarks)
        if commission != 0.0:
            metadata.setdefault("commission", commission)

        return {
            "id": int(row["id"]),
            "symbol": row["symbol"],
            "side": row["side"],
            "price": float(row["price"]),
            "quantity": float(row["quantity"]),
            "timestamp": row["timestamp"],
            "remarks": remarks,
            "commission": commission,
            "metadata": metadata,
        }

    def _normalize_trade(self, trade: Dict) -> Dict:
        """Normalize raw input or migrated data into the canonical trade shape."""
        metadata = self._deserialize_metadata(trade.get("metadata", {}))
        remarks = str(
            trade.get("remarks")
            or metadata.get("note")
            or ""
        )
        commission = float(trade.get("commission", metadata.get("commission", 0.0)) or 0.0)

        if remarks:
            metadata.setdefault("note", remarks)
        if commission != 0.0:
            metadata.setdefault("commission", commission)

        return {
            "id": int(trade["id"]),
            "symbol": str(trade["symbol"]).upper(),
            "side": str(trade["side"]),
            "price": float(trade["price"]),
            "quantity": float(trade["quantity"]),
            "timestamp": str(trade["timestamp"]),
            "remarks": remarks,
            "commission": commission,
            "metadata": metadata,
        }

    def _deserialize_metadata(self, value) -> Dict:
        """Decode metadata from either a dict or a JSON string payload."""
        if isinstance(value, dict):
            return dict(value)

        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError:
                return {}
            return parsed if isinstance(parsed, dict) else {}

        return {}
