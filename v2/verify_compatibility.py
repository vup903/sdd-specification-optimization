"""
Lightweight CLI verification script for v2 backward compatibility and key v2 features.

The script copies `v1/` and `v2/` into a temporary directory, then replays the
documented CLI scenarios against the copied `v2` program so the repository
working tree and persisted data stay untouched.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional


@dataclass
class Case:
    """Describe one CLI validation scenario."""

    name: str
    argv: List[str]
    expected_exit: int
    workspace: str = "legacy"
    required_substrings: List[str] = field(default_factory=list)
    forbidden_substrings: List[str] = field(default_factory=list)
    expected_table_rows: Optional[int] = None


def build_cases() -> List[Case]:
    """Return the ordered CLI cases used for compatibility verification."""
    return [
        Case(
            name="v1_case_01_add_tsla",
            argv=["main.py", "add", "--symbol", "TSLA", "--side", "buy", "--price", "200", "--qty", "5"],
            expected_exit=0,
            required_substrings=["Added: [1] TSLA buy 5 units at $200.00"],
        ),
        Case(
            name="v1_case_02_list_tsla",
            argv=["main.py", "list"],
            expected_exit=0,
            required_substrings=["TSLA"],
            expected_table_rows=1,
        ),
        Case(
            name="v1_case_03_add_btc_sell",
            argv=["main.py", "add", "--symbol", "BTC", "--side", "sell", "--price", "60000", "--qty", "0.1"],
            expected_exit=0,
            required_substrings=["Added: [2] BTC sell 0.1 units at $60000.00"],
        ),
        Case(
            name="v1_case_04_delete_tsla",
            argv=["main.py", "delete", "--id", "1"],
            expected_exit=0,
            required_substrings=["Deleted trade 1"],
        ),
        Case(
            name="v1_case_05_invalid_side",
            argv=["main.py", "add", "--symbol", "ETH", "--side", "hold", "--price", "3000", "--qty", "1"],
            expected_exit=2,
            required_substrings=["Error: Side must be 'buy' or 'sell'"],
        ),
        Case(
            name="v1_case_06_invalid_zero_price",
            argv=["main.py", "add", "--symbol", "AAPL", "--side", "buy", "--price", "0", "--qty", "10"],
            expected_exit=1,
            required_substrings=["Error: Invalid numeric value"],
        ),
        Case(
            name="v1_case_07_invalid_negative_price",
            argv=["main.py", "add", "--symbol", "AAPL", "--side", "buy", "--price", "-150", "--qty", "10"],
            expected_exit=1,
            required_substrings=["Error: Invalid numeric value"],
        ),
        Case(
            name="v1_case_08_invalid_zero_qty",
            argv=["main.py", "add", "--symbol", "AAPL", "--side", "buy", "--price", "150", "--qty", "0"],
            expected_exit=1,
            required_substrings=["Error: Invalid numeric value"],
        ),
        Case(
            name="v1_case_09_list_missing_symbol",
            argv=["main.py", "list", "--symbol", "NONEXIST"],
            expected_exit=0,
            required_substrings=["No trades found."],
        ),
        Case(
            name="v1_case_10_delete_missing_id",
            argv=["main.py", "delete", "--id", "999"],
            expected_exit=1,
            required_substrings=["Error: Trade ID 999 not found"],
        ),
        Case(
            name="v1_case_11_add_eth",
            argv=["main.py", "add", "--symbol", "ETH", "--side", "buy", "--price", "2000.5", "--qty", "0.5"],
            expected_exit=0,
            required_substrings=["Added: [3] ETH buy 0.5 units at $2000.50"],
        ),
        Case(
            name="v1_case_12_list_eth",
            argv=["main.py", "list", "--symbol", "ETH"],
            expected_exit=0,
            required_substrings=["ETH"],
            expected_table_rows=1,
        ),
        Case(
            name="v1_case_13_add_btc_buy",
            argv=["main.py", "add", "--symbol", "BTC", "--side", "buy", "--price", "50000", "--qty", "0.2"],
            expected_exit=0,
            required_substrings=["Added: [4] BTC buy 0.2 units at $50000.00"],
        ),
        Case(
            name="v1_case_14_list_all_three_rows",
            argv=["main.py", "list"],
            expected_exit=0,
            required_substrings=["BTC", "ETH"],
            expected_table_rows=3,
        ),
        Case(
            name="v1_case_15_add_gold",
            argv=["main.py", "add", "--symbol", "GOLD", "--side", "sell", "--price", "1950.75", "--qty", "100"],
            expected_exit=0,
            required_substrings=["Added: [5] GOLD sell 100 units at $1950.75"],
        ),
        Case(
            name="v2_case_16_add_note_and_fee",
            argv=[
                "main.py",
                "add",
                "--symbol",
                "BTC",
                "--side",
                "buy",
                "--price",
                "60000",
                "--qty",
                "0.1",
                "--note",
                "breakout entry",
                "--fee",
                "12.5",
            ],
            expected_exit=0,
            workspace="v2",
            required_substrings=["Added: [1] BTC buy 0.1 units at $60000.00"],
        ),
        Case(
            name="v2_case_17_list_extended_layout",
            argv=["main.py", "list"],
            expected_exit=0,
            workspace="v2",
            required_substrings=["Commission", "Remarks", "breakout entry", "$12.50"],
            expected_table_rows=1,
        ),
        Case(
            name="v2_case_18_filtered_list",
            argv=[
                "main.py",
                "list",
                "--symbol",
                "BTC",
                "--side",
                "buy",
                "--start-date",
                "2025-01-01",
            ],
            expected_exit=0,
            workspace="v2",
            required_substrings=["BTC", "buy"],
            forbidden_substrings=[" sell "],
            expected_table_rows=1,
        ),
        Case(
            name="v2_case_19_stats",
            argv=["main.py", "stats", "--symbol", "BTC"],
            expected_exit=0,
            workspace="v2",
            required_substrings=["BTC", "Buy Count", "Sell Count", "Volume"],
        ),
        Case(
            name="v2_case_20_invalid_fee",
            argv=["main.py", "add", "--symbol", "AAPL", "--side", "buy", "--price", "150", "--qty", "10", "--fee", "-1"],
            expected_exit=1,
            workspace="v2",
            required_substrings=["Error: Commission must be non-negative"],
        ),
        Case(
            name="v2_case_21_invalid_start_date",
            argv=["main.py", "list", "--start-date", "2025/01/01"],
            expected_exit=2,
            workspace="v2",
            required_substrings=["Error: Invalid start date format"],
        ),
    ]


def prepare_workspace(repo_root: Path) -> tuple[Path, Path]:
    """Copy v1/v2 into a temporary workspace and return the copied v2 directory."""
    temp_root = Path(tempfile.mkdtemp(prefix="tradetrack_verify_"))
    copied_root = temp_root / repo_root.name
    copied_root.mkdir(parents=True, exist_ok=True)

    ignore = shutil.ignore_patterns("__pycache__", "*.pyc", "*.db")
    shutil.copytree(repo_root / "v1", copied_root / "v1", ignore=ignore)
    shutil.copytree(repo_root / "v2", copied_root / "v2", ignore=ignore)

    for relative_path in ("v1/trades.json", "v2/trades.db", "v2/trades.json"):
        candidate = copied_root / relative_path
        if candidate.exists():
            candidate.unlink()

    return temp_root, copied_root / "v2"


def count_table_rows(output: str) -> int:
    """Count rendered table rows after the dashed separator line."""
    lines = [line.rstrip() for line in output.splitlines() if line.strip()]
    for index, line in enumerate(lines):
        if set(line) == {"-"}:
            return len(lines[index + 1 :])
    return 0


def run_case(v2_dir: Path, case: Case) -> tuple[bool, str]:
    """Execute one CLI case and return whether it passed plus debug output."""
    process = subprocess.run(
        [sys.executable, *case.argv],
        cwd=v2_dir,
        capture_output=True,
        text=True,
    )
    combined_output = (process.stdout + process.stderr).strip()

    errors = []
    if process.returncode != case.expected_exit:
        errors.append(
            f"expected exit {case.expected_exit}, got {process.returncode}"
        )

    for required in case.required_substrings:
        if required not in combined_output:
            errors.append(f"missing substring: {required!r}")

    for forbidden in case.forbidden_substrings:
        if forbidden in combined_output:
            errors.append(f"unexpected substring present: {forbidden!r}")

    if case.expected_table_rows is not None:
        row_count = count_table_rows(combined_output)
        if row_count != case.expected_table_rows:
            errors.append(
                f"expected {case.expected_table_rows} table rows, got {row_count}"
            )

    if errors:
        details = "\n".join(errors)
        debug_output = (
            f"[FAIL] {case.name}\n"
            f"{details}\n"
            f"Command: {' '.join(case.argv)}\n"
            f"Output:\n{combined_output}\n"
        )
        return False, debug_output

    return True, f"[PASS] {case.name}"


def main() -> int:
    """Run all compatibility checks and exit non-zero when any case fails."""
    repo_root = Path(__file__).resolve().parent.parent
    temp_workspaces = {}

    try:
        cases = build_cases()
        passed = 0

        for case in cases:
            if case.workspace not in temp_workspaces:
                temp_workspaces[case.workspace] = prepare_workspace(repo_root)
                temp_root, _ = temp_workspaces[case.workspace]
                print(f"Temporary workspace [{case.workspace}]: {temp_root}")

            _, copied_v2_dir = temp_workspaces[case.workspace]
            ok, message = run_case(copied_v2_dir, case)
            print(message)
            if ok:
                passed += 1

        total = len(cases)
        if passed != total:
            print(f"\nSummary: {passed}/{total} cases passed.")
            return 1

        print(f"\nSummary: all {total} cases passed.")
        return 0
    finally:
        for temp_root, _ in temp_workspaces.values():
            shutil.rmtree(temp_root, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
