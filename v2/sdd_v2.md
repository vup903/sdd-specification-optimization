# TradeTrack CLI v2.0 規格文件

## 1. 專案概覽
- **程式名稱**：TradeTrack CLI
- **版本**：v2.0
- **一句話描述**：延續 v1.0 CLI 介面，新增交易備註、手續費、統計分析與 SQLite 持久化的交易紀錄工具。
- **目標使用者**：需要在終端機快速記錄交易、查詢歷史紀錄並檢視基礎損益摘要的使用者。
- **核心目標**：
  1. 不破壞 v1.0 的既有指令與輸出體驗。
  2. 以最小的上層介面變動完成儲存層從 JSON 遷移到 SQLite。
  3. 提供足以支援 v2.0 需求的資料模型與篩選能力。

## 2. 相容性原則

v2.0 延續 v1.0 的 `add`、`list`、`delete` 三個指令名稱與核心行為：

- 舊有必填參數保持不變。
- 舊有成功訊息與錯誤碼規則保持不變。
- 新功能一律以「選填參數」或「新增指令」方式加入。
- `TradeHandler` 維持為主要業務邏輯入口，儲存層改由 SQLite 實作，但對 handler 的使用方式不應大幅改寫。

## 3. 指令規格

### `python v2/main.py <command> [options]`

| 指令 | 參數 | 說明 | 範例 | 必填 |
|---|---|---|---|---|
| `add` | `--symbol TEXT` | 交易標的（如 AAPL, BTC） | `python v2/main.py add --symbol AAPL --side buy --price 150 --qty 10` | ✅ |
| | `--side TEXT` | 交易方向，只允許 `buy` 或 `sell` |  | ✅ |
| | `--price FLOAT` | 成交價格，必須大於 0 |  | ✅ |
| | `--qty FLOAT` | 成交數量，必須大於 0 |  | ✅ |
| | `--note TEXT` | 交易備註，對應資料模型 `remarks` 欄位 | `python v2/main.py add --symbol BTC --side buy --price 60000 --qty 0.1 --note "breakout entry"` | - |
| | `--fee FLOAT` | 交易手續費，對應資料模型 `commission` 欄位，必須為非負數，預設 `0.0` | `python v2/main.py add --symbol BTC --side buy --price 60000 --qty 0.1 --fee 12.5` | - |
| `list` | `--symbol TEXT` | 依標的篩選 | `python v2/main.py list --symbol BTC` | - |
| | `--side TEXT` | 依方向篩選，只允許 `buy` 或 `sell` | `python v2/main.py list --side buy` | - |
| | `--start-date TEXT` | 依起始時間篩選，接受 `YYYY-MM-DD` 或 `YYYY-MM-DD HH:MM:SS` | `python v2/main.py list --symbol BTC --side buy --start-date 2025-01-01` | - |
| `stats` | `--symbol TEXT` | 顯示指定標的統計；未提供時列出所有標的摘要 | `python v2/main.py stats --symbol BTC` | - |
| `delete` | `--id INT` | 刪除指定 ID 的交易紀錄 | `python v2/main.py delete --id 1` | ✅ |

### 指令行為補充

#### `add`
- 若未提供 `--note`，`remarks` 儲存為空字串 `""`。
- 若未提供 `--fee`，`commission` 儲存為 `0.0`。
- 成功訊息沿用 v1.0 格式：
  `Added: [<id>] <SYMBOL> <side> <qty> units at $<price>`
- `--note` 不納入成功訊息，避免破壞 v1.0 自動評測格式。

#### `list`
- 三個篩選條件 `--symbol`、`--side`、`--start-date` 可同時使用，採交集邏輯。
- 若無符合資料，輸出 `No trades found.`。
- 若結果集中所有資料都沒有 `remarks` 且 `commission == 0.0`，則沿用 v1.0 表格欄位。
- 一旦結果集中任一資料包含備註或手續費，表格才額外顯示 `Commission` 與 `Remarks` 欄位，確保新資訊可見且不破壞舊體驗。

#### `stats`
- 若指定 `--symbol` 但查無資料，輸出 `No trades found for symbol <SYMBOL>.`
- 若未指定 `--symbol`，依標的代碼排序列出所有標的摘要。
- 輸出為純文字表格，並在表格下方附上計算說明。

#### `delete`
- 行為與 v1.0 相同。
- 成功時輸出 `Deleted trade <id>`。
- 找不到 ID 時輸出 `Error: Trade ID <id> not found` 並以 exit code `1` 結束。

## 4. 資料模型

### TradeRecord

| 欄位 | 型別 | 說明 | 必填 | 預設值 |
|---|---|---|---|---|
| id | int | 自動遞增序號 | ✅ | SQLite `AUTOINCREMENT` |
| symbol | str | 交易標的代碼，儲存時轉為大寫 | ✅ | - |
| side | str | `buy` 或 `sell` | ✅ | - |
| price | float | 每單位成交價格 | ✅ | - |
| quantity | float | 成交數量 | ✅ | - |
| timestamp | str | 建立時的時間戳記，格式 `YYYY-MM-DD HH:MM:SS` | ✅ | `datetime.now()` |
| remarks | str | 交易備註，對應 CLI 參數 `--note` | ❌ | `""` |
| commission | float | 手續費，對應 CLI 參數 `--fee`，必須為非負數 | ❌ | `0.0` |
| metadata | dict | 保留作為未來擴充欄位，例如策略標籤、來源系統、匯率資訊 | ❌ | `{}` |

### 設計決策
- `remarks` 與 `commission` 升級為一級欄位，而非藏在 `metadata` 中，因為這兩個欄位已是 v2.0 的正式需求，後續查詢與統計都會直接使用。
- `metadata` 仍保留，以延續 v1.0 的前瞻設計，避免未來擴充再修改 schema。
- 對外仍以 Python `dict` 表示交易資料，降低 handler 對儲存後端的耦合。

## 5. SQLite 儲存設計

### 資料庫檔案
- 預設檔名：`trades.db`
- 建議存放位置：`v2/trades.db`

### 資料表 schema

| 欄位 | SQLite 型別 | 約束 |
|---|---|---|
| id | INTEGER | `PRIMARY KEY AUTOINCREMENT` |
| symbol | TEXT | `NOT NULL` |
| side | TEXT | `NOT NULL CHECK(side IN ('buy','sell'))` |
| price | REAL | `NOT NULL CHECK(price > 0)` |
| quantity | REAL | `NOT NULL CHECK(quantity > 0)` |
| timestamp | TEXT | `NOT NULL` |
| remarks | TEXT | `NOT NULL DEFAULT ''` |
| commission | REAL | `NOT NULL DEFAULT 0.0 CHECK(commission >= 0)` |
| metadata | TEXT | `NOT NULL DEFAULT '{}'` |

### 建議索引
- `idx_trades_symbol`：加速 `list --symbol` 與 `stats --symbol`
- `idx_trades_timestamp`：加速 `list --start-date`
- `idx_trades_symbol_side`：加速複合條件篩選

## 6. 模組架構

```mermaid
graph TD
    subgraph V1["v1.0"]
        A1["main.py<br/>(Typer CLI)"] --> B["TradeHandler<br/>(Business Logic)"]
        B --> C1["StorageManager<br/>(JSON implementation)"]
        C1 --> D1["trades.json"]
    end

    subgraph V2["v2.0"]
        A2["v2/main.py<br/>(Typer CLI)"] --> B
        B --> C2["SQLiteStorage / StorageManager<br/>(same public API)"]
        C2 --> D2["trades.db"]
    end
```

### 核心功能流程圖：初始化遷移與新增交易

```mermaid
sequenceDiagram
    participant User
    participant CLI as v2/main.py
    participant Storage as SQLiteStorage
    participant JSON as v1/trades.json
    participant DB as trades.db

    CLI->>Storage: __init__()
    Storage->>DB: CREATE TABLE / CREATE INDEX
    alt DB is empty and legacy JSON exists
        Storage->>JSON: load_trades()
        Storage->>DB: INSERT migrated rows
    end
    User->>CLI: add --symbol BTC --side buy ...
    CLI->>Storage: insert_trade(trade)
    Storage->>DB: INSERT INTO trades (...)
    DB-->>Storage: row_id
    Storage-->>CLI: stored trade dict
    CLI-->>User: Added: [id] BTC buy ...
```

### 模組職責
- **`v2/main.py`**：定義 CLI 參數與命令，處理 Typer 的輸入驗證例外與退出碼。
- **`handler.py`**：維持交易新增、查詢、刪除與統計的業務規則，是 v1.0 到 v2.0 的穩定邏輯層。
- **`storage.py`**：將持久化後端從 JSON 換成 SQLite，維持統一的資料存取介面。
- **`trades.db`**：唯一持久化來源，取代 v1.0 的 `trades.json`。

### 穩定性設計
- handler 對 storage 的互動仍以「載入資料 / 儲存資料 / 查詢單筆 / 刪除單筆」這類方法為主。
- CLI 層不直接接觸 SQLite 細節，避免指令邏輯與儲存實作耦合。
- `stats` 的聚合可在 handler 層完成；storage 僅負責提供交易資料或必要查詢結果。
- `v2/main.py` 透過 lazy `get_handler()` 延後建立 SQLite 連線，讓 `python v2/main.py --help` 不會產生資料庫副作用。

## 7. 向下相容性設計（Backward Compatibility）

### 保留的 v1.0 介面

| v1.0 指令 | v2.0 行為 | 是否相容 |
|---|---|---|
| `add --symbol --side --price --qty` | 指令名稱、必要參數與成功訊息格式不變，內部改用 SQLite 儲存 | ✅ 完全相容 |
| `list [--symbol]` | 原本的 symbol 篩選保留，另新增 `--side` 與 `--start-date`；若沒有 v2 欄位資料則維持 v1 表格欄位 | ✅ 完全相容 |
| `delete --id` | 刪除語意與錯誤訊息保留 | ✅ 完全相容 |

- 錯誤訊息維持為可直接觀察的純文字輸出，並搭配 v1 既有 exit code 規則，方便沿用原本的 CLI 測試案例。

### Breaking Changes

本版本無 Breaking Changes。

### Migration Strategy

- v2 啟動時由 `build_handler()` 建立 SQLite storage，並檢查舊 JSON 是否需要匯入。
- 只有在 `trades.db` 尚未有資料時，才會執行一次性 JSON → SQLite 遷移。
- 遷移來源依序檢查 `v1/trades.json`、repo root 的 `trades.json`、`v2/trades.json`。
- 遷移過程不修改 `v1/` 任何檔案，符合作業對 v1 凍結的要求。

## 8. 輸出格式規格

### `list` 輸出

為兼顧向下相容與新欄位展示，`list` 有兩種合法輸出樣式。

#### Legacy layout

當結果集中所有資料都沒有備註與手續費時，沿用 v1.0 欄位：

| 欄位 | 說明 |
|---|---|
| ID | 交易 ID |
| Symbol | 標的 |
| Side | 方向 |
| Quantity | 數量 |
| Price | 價格 |
| Timestamp | 建立時間 |

範例：

```text
ID    Symbol     Side   Quantity     Price        Timestamp
-----------------------------------------------------------
1     TSLA       buy    5.00         $200.00      2025-01-01 09:30:00
```

#### Extended layout

當結果集中任一資料含備註或手續費時，追加 v2.0 欄位：

| 欄位 | 說明 |
|---|---|
| ID | 交易 ID |
| Symbol | 標的 |
| Side | 方向 |
| Quantity | 數量 |
| Price | 價格 |
| Commission | 手續費 |
| Timestamp | 建立時間 |
| Remarks | 備註 |

範例：

```text
ID    Symbol     Side   Quantity     Price        Commission   Timestamp            Remarks
--------------------------------------------------------------------------------------------
1     BTC        buy    0.10         $60000.00    $12.50       2025-01-01 09:30:00 breakout entry
2     BTC        sell   0.10         $62000.00    $8.00        2025-01-03 10:10:00 partial exit
```

### `stats` 輸出

建議欄位如下：

| 欄位 | 說明 |
|---|---|
| Symbol | 標的 |
| Buy Count | buy 筆數 |
| Sell Count | sell 筆數 |
| Buy Avg | buy 平均成交價 |
| Sell Avg | sell 平均成交價 |
| Net Qty | 淨部位數量，`buy_qty - sell_qty` |
| Direction | `Long`、`Short` 或 `Flat` |
| Spread | `sell_avg - buy_avg`，若任一側缺資料則顯示 `N/A` |
| Volume | 該標的總成交額，`sum(price * quantity)` |

範例：

```text
Symbol     Buy Count  Sell Count  Buy Avg      Sell Avg     Net Qty    Direction  Spread       Volume
------------------------------------------------------------------------------------------------------
BTC        2          1           $59000.00    $62000.00    0.20       Long       $3000.00    $18000.00
ETH        1          0           $2000.50     N/A          0.50       Long       N/A          $1000.25

* Avg price is quantity-weighted.
* Spread = sell_avg - buy_avg.
* Commission is not deducted from spread in v2.0.
```

### 統計計算定義
- 平均成交價採「數量加權平均價」：
  `sum(price * quantity) / sum(quantity)`
- `Net Qty = buy_total_quantity - sell_total_quantity`
- `Direction` 判定：
  - `Net Qty > 0`：`Long`
  - `Net Qty < 0`：`Short`
  - `Net Qty == 0`：`Flat`
- `Spread` 僅作為粗略價差指標，不等同已實現損益。
- `Volume = sum(price * quantity)`，用來表示總成交額而非損益。

## 9. 錯誤處理規格

| 情境 | 預期行為 | 退出碼 |
|---|---|---|
| `price <= 0` 或 `qty <= 0` | 輸出 `Error: Invalid numeric value` | 1 |
| `fee < 0` | 輸出 `Error: Commission must be non-negative` | 1 |
| `side` 不是 `buy` 或 `sell` | 輸出 `Error: Side must be 'buy' or 'sell'` | 2 |
| `list --start-date` 格式錯誤 | 輸出 `Error: Invalid start date format` | 2 |
| `list --side` 值錯誤 | 輸出 `Error: Side must be 'buy' or 'sell'` | 2 |
| `stats --symbol` 查無資料 | 輸出 `No trades found for symbol <SYMBOL>.` | 0 |
| 刪除不存在的 ID | 輸出 `Error: Trade ID <id> not found` | 1 |
| 缺少必要參數 | 由 Typer 輸出 usage hint | 2 |

### 退出碼一致性
- `0`：成功或查無資料但屬正常查詢結果
- `1`：邏輯或資料驗證錯誤
- `2`：CLI 參數格式錯誤或參數值不合法

## 10. 測試案例

在乾淨環境下（刪除 `v2/trades.db` 後重新執行），依序驗證以下案例。

> 補充說明：
> - 以下「既有功能相容性」完整延續 `v1/sdd_v1.md` 中的 15 個案例，作為 v2.0 的主要 backward compatibility 契約。
> - 另提供 `python v2/verify_compatibility.py` 作為機械化驗證腳本，用乾淨暫存目錄重播這些案例與新增功能案例。

### 既有功能相容性

| # | 輸入指令 | 預期輸出 | 驗證條件 |
|---|---|---|---|
| 1 | `python v2/main.py add --symbol TSLA --side buy --price 200 --qty 5` | `Added: [1] TSLA buy 5 units at $200.00` | stdout 含 `Added: [1]`，exit code 為 0 |
| 2 | `python v2/main.py list` | 顯示交易清單表格，包含 TSLA 買進紀錄 | stdout 含 `TSLA`，exit code 為 0 |
| 3 | `python v2/main.py add --symbol BTC --side sell --price 60000 --qty 0.1` | `Added: [2] BTC sell 0.1 units at $60000.00` | stdout 含 `Added: [2]`，exit code 為 0 |
| 4 | `python v2/main.py delete --id 1` | `Deleted trade 1` | stdout 含 `Deleted trade 1`，exit code 為 0 |
| 5 | `python v2/main.py add --symbol ETH --side hold --price 3000 --qty 1` | `Error: Side must be 'buy' or 'sell'` | stdout 含錯誤訊息，exit code 為 2 |
| 6 | `python v2/main.py add --symbol AAPL --side buy --price 0 --qty 10` | `Error: Invalid numeric value` | stdout 含錯誤訊息，exit code 為 1 |
| 7 | `python v2/main.py add --symbol AAPL --side buy --price -150 --qty 10` | `Error: Invalid numeric value` | stdout 含錯誤訊息，exit code 為 1 |
| 8 | `python v2/main.py add --symbol AAPL --side buy --price 150 --qty 0` | `Error: Invalid numeric value` | stdout 含錯誤訊息，exit code 為 1 |
| 9 | `python v2/main.py list --symbol NONEXIST` | `No trades found.` | stdout 含 `No trades found`，exit code 為 0 |
| 10 | `python v2/main.py delete --id 999` | `Error: Trade ID 999 not found` | stdout 含錯誤訊息，exit code 為 1 |
| 11 | `python v2/main.py add --symbol ETH --side buy --price 2000.5 --qty 0.5` | `Added: [3] ETH buy 0.5 units at $2000.50` | stdout 含 `[3]`，exit code 為 0 |
| 12 | `python v2/main.py list --symbol ETH` | 顯示 ETH 的交易記錄 | stdout 含 `ETH`，exit code 為 0 |
| 13 | `python v2/main.py add --symbol BTC --side buy --price 50000 --qty 0.2` | `Added: [4] BTC buy 0.2 units at $50000.00` | stdout 含 `[4]`，exit code 為 0 |
| 14 | `python v2/main.py list` | 顯示所有交易（應包含 3 筆：BTC×2、ETH） | stdout 含表格與 BTC、ETH，exit code 為 0 |
| 15 | `python v2/main.py add --symbol GOLD --side sell --price 1950.75 --qty 100` | `Added: [5] GOLD sell 100 units at $1950.75` | stdout 含 `[5]`，exit code 為 0 |

### v2.0 新增功能

| # | 輸入指令 | 預期輸出 | 驗證條件 |
|---|---|---|---|
| 16 | `python v2/main.py add --symbol BTC --side buy --price 60000 --qty 0.1 --note "breakout entry" --fee 12.5` | `Added: [1] BTC buy 0.1 units at $60000.00` | `list` 結果可看到 `breakout entry` 與 `$12.50` |
| 17 | `python v2/main.py add --symbol BTC --side sell --price 62000 --qty 0.1 --note "partial exit" --fee 8` | `Added: [2] BTC sell 0.1 units at $62000.00` | exit code 為 0 |
| 18 | `python v2/main.py list --symbol BTC --side buy --start-date 2025-01-01` | 僅顯示符合條件的 BTC buy 紀錄 | 不應出現 `sell` 或其他標的 |
| 19 | `python v2/main.py stats --symbol BTC` | 顯示 BTC 的 buy/sell 統計、spread 與 volume | stdout 含 `BTC`、`Buy Count`、`Sell Count`、`Volume` |
| 20 | `python v2/main.py stats` | 顯示所有標的摘要 | 多個標的時依 Symbol 排序 |

### 邊界與錯誤案例

| # | 輸入指令 | 預期輸出 | 驗證條件 |
|---|---|---|---|
| 21 | `python v2/main.py add --symbol AAPL --side buy --price 150 --qty 10 --fee -1` | `Error: Commission must be non-negative` | exit code 為 1 |
| 22 | `python v2/main.py list --start-date 2025/01/01` | `Error: Invalid start date format` | exit code 為 2 |
| 23 | `python v2/main.py list --side hold` | `Error: Side must be 'buy' or 'sell'` | exit code 為 2 |
| 24 | `python v2/main.py stats --symbol DOGE` | `No trades found for symbol DOGE.` | exit code 為 0 |
| 25 | `python v2/main.py delete --id 999` | `Error: Trade ID 999 not found` | exit code 為 1 |

## 11. 實作重點與取捨

### 為什麼 `remarks` 與 `commission` 不直接塞進 `metadata`
- 這兩個欄位會參與顯示與統計，是一級需求，不適合藏在鬆散結構中。
- 明確欄位有利於 SQLite schema、查詢條件與後續測試。

### 為什麼 `stats` 採數量加權平均
- 比單純算術平均更貼近實際交易成本。
- 實作複雜度仍低，適合作為 CLI 工具的 v2.0 基礎統計。

### 為什麼 `list --start-date` 同時接受日期與完整時間
- 只接受完整時間較簡單，但使用者常以「某天之後」思考查詢。
- 接受 `YYYY-MM-DD` 可降低輸入成本，系統可視為當日 `00:00:00` 起算。

### 為什麼 handler 仍保留穩定角色
- v2.0 的主要變更是資料欄位、聚合邏輯與儲存後端，不應讓 CLI 層直接知道 SQLite 細節。
- 這能驗證 v1.0 拆出 `storage.py` 與預留 `metadata` 的設計確實有效。

## 12. 執行環境與操作方式

### 必要套件
```text
typer[all]==0.9.0
click==8.1.7
```

### 執行步驟
```bash
# 1. 安裝依賴
pip install -r v2/requirements.txt

# 2. 查看幫助
python v2/main.py --help

# 3. 新增含備註與手續費的交易
python v2/main.py add --symbol BTC --side buy --price 60000 --qty 0.1 --note "breakout entry" --fee 12.5

# 4. 依條件查詢
python v2/main.py list --symbol BTC --side buy --start-date 2025-01-01

# 5. 查看統計
python v2/main.py stats --symbol BTC

# 6. 刪除交易
python v2/main.py delete --id 1

# 7. 執行相容性驗證
python v2/verify_compatibility.py
```
