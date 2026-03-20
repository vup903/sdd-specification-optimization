# 📝 TradeTrack CLI v1.0 规格文件

## 1. 专案概览
- **程式名稱**：TradeTrack CLI
- **版本**：v1.0
- **一句話描述**：專為量化交易者設計的輕量化交易紀錄指令工具。
- **目標使用者**：需要快速紀錄交易買賣點、進行初步統計的開發者。
- **核心價值**：提供結構化的交易資料儲存，為未來的自動化分析奠定基礎。

## 2. 指令規格
### `python main.py <command> [options]`

| 指令 | 參數 | 說明 | 範例 | 必填 |
|---|---|---|---|---|
| `add` | `--symbol TEXT` | 標的名稱（如 AAPL, BTC） | `python main.py add --symbol AAPL --side buy --price 150 --qty 10` | ✅ |
| | `--side TEXT` | 交易方向（buy/sell） | | ✅ |
| | `--price FLOAT` | 成交價格 | | ✅ |
| | `--qty FLOAT` | 成交數量 | | ✅ |
| `list` | `--symbol TEXT` | 按標的篩選（選填） | `python main.py list` 或 `python main.py list --symbol BTC` | - |
| `delete` | `--id INT` | 刪除指定 ID 的紀錄 | `python main.py delete --id 1` | ✅ |

## 3. 資料模型

### TradeRecord
| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| id | int | 自動遞增序號 | ✅ |
| symbol | str | 交易標的代碼 | ✅ |
| side | str | 買入 (buy) 或 賣出 (sell) | ✅ |
| price | float | 每單位成交價格 | ✅ |
| quantity | float | 成交總數量 | ✅ |
| timestamp | str | ISO-8601 格式時間（YYYY-MM-DD HH:MM:SS） | ✅ |
| metadata | dict | 預留給 v2.0 的擴充欄位 | ❌ |

## 4. 模組架構

```mermaid
graph TD
    A["main.py<br/>(CLI Entry)"] --> B["handler.py<br/>(Business Logic)"]
    B --> C["storage.py<br/>(Data Access Layer)"]
    C --> D["trades.json<br/>(File Storage)"]
```

### 模組職責
- **main.py**：使用 typer 框架處理 CLI 參數，將用戶指令轉發至 handler
- **handler.py**：核心業務邏輯，負責新增、查詢、刪除交易紀錄，計算 ID
- **storage.py**：資料持久化層，封裝 JSON 讀寫邏輯，為 v2.0 改用 SQLite 預留介面
- **trades.json**：自動建立的資料檔案，儲存所有交易紀錄（JSON 陣列格式）

## 5. 錯誤處理規格

| 情境 | 預期行為 | 退出碼 |
|---|---|---|
| 價格或數量 ≤ 0 | 輸出 `Error: Invalid numeric value` | 1 |
| 刪除不存在的 ID | 輸出 `Error: Trade ID not found` | 1 |
| side 不是 buy 或 sell | 輸出 `Error: Side must be 'buy' or 'sell'` | 2 |
| 缺少必填參數 | 輸出 usage hint（typer 自動處理） | 2 |

## 6. 測試案例

在乾淨環境下（`rm -f v1/trades.json`），依序執行以下指令，驗證輸出與預期相符。

### 基礎功能測試案例

| # | 輸入指令 | 預期輸出 | 驗證條件 |
|---|---|---|---|
| 1 | `python main.py add --symbol TSLA --side buy --price 200 --qty 5` | `Added: [1] TSLA buy 5 units at $200.00` | stdout 含 "Added: [1]" 且 exit code 為 0 |
| 2 | `python main.py list` | 顯示交易清單表格，包含 TSLA 買 5 股 | stdout 含表格，exit code 為 0 |
| 3 | `python main.py add --symbol BTC --side sell --price 60000 --qty 0.1` | `Added: [2] BTC sell 0.1 units at $60000.00` | stdout 含 "Added: [2]"，exit code 為 0 |
| 4 | `python main.py delete --id 1` | `Deleted trade 1` | stdout 含 "Deleted trade 1"，exit code 為 0 |
| 5 | `python main.py add --symbol ETH --side hold --price 3000 --qty 1` | `Error: Side must be 'buy' or 'sell'` | stdout 含錯誤訊息，exit code 為 2 |

### 邊界與異常情況測試案例

| # | 輸入指令 | 預期輸出 | 驗證條件 |
|---|---|---|---|
| 6 | `python main.py add --symbol AAPL --side buy --price 0 --qty 10` | `Error: Invalid numeric value` | stdout 含錯誤訊息，exit code 為 1 |
| 7 | `python main.py add --symbol AAPL --side buy --price -150 --qty 10` | `Error: Invalid numeric value` | stdout 含錯誤訊息，exit code 為 1 |
| 8 | `python main.py add --symbol AAPL --side buy --price 150 --qty 0` | `Error: Invalid numeric value` | stdout 含錯誤訊息，exit code 為 1 |
| 9 | `python main.py list --symbol NONEXIST` | `No trades found.` | stdout 含 "No trades found"，exit code 為 0 |
| 10 | `python main.py delete --id 999` | `Error: Trade ID 999 not found` | stdout 含錯誤訊息，exit code 為 1 |

### 進階場景測試案例

| # | 輸入指令 | 預期輸出 | 驗證條件 |
|---|---|---|---|
| 11 | `python main.py add --symbol ETH --side buy --price 2000.5 --qty 0.5` | `Added: [3] ETH buy 0.5 units at $2000.50` | stdout 含 "[3]"，exit code 為 0 |
| 12 | `python main.py list --symbol ETH` | 顯示 ETH 的交易記錄 | stdout 含 "ETH"，exit code 為 0 |
| 13 | `python main.py add --symbol BTC --side buy --price 50000 --qty 0.2` | `Added: [4] BTC buy 0.2 units at $50000.00` | stdout 含 "[4]"，exit code 為 0 |
| 14 | `python main.py list` | 顯示所有交易（應包含3筆：TSLA, BTC×2, ETH） | stdout 含表格，共3筆交易，exit code 為 0 |
| 15 | `python main.py add --symbol GOLD --side sell --price 1950.75 --qty 100` | `Added: [5] GOLD sell 100 units at $1950.75` | stdout 含 "[5]"，exit code 為 0 |

> **備註**：
> - symbol 自動轉為大寫儲存（如 aapl → AAPL）
> - price 與 qty 支援浮點數，保留到小數點第 2 位顯示
> - 空 JSON 環境首筆交易 ID 應為 1，依序遞增

## 7. 架構前瞻性說明（為 v2.0 預留的設計考量）

### 為什麼選擇 typer？
- 現代 CLI 框架，原生支援子指令與參數驗證
- 比 argparse 更易於擴展（v2.0 可輕鬆新增 `stats`, `export` 等新指令）

### 為什麼將 storage 獨立出來？
- v1.0 使用 JSON 檔案儲存，v2.0 將改用 SQLite
- 透過統一的 Storage 介面（get_all(), get_by_id(), insert() 等），實作層可完全替換，而 handler.py 和 main.py 無需修改

### 為什麼資料模型包含 metadata 欄位？
- 預留給 v2.0 儲存額外資訊（如交易手續費、稅金、筆記等）
- v1.0 不使用，但結構已就位，避免 v2.0 改動資料格式

### 為什麼用 id 自動遞增？
- 確保資料一致性與查找效率
- 即使 JSON 被外部修改，也能正確管理

## 8. 編譯環境與執行方式

### 必要套件
```
typer[all]==0.9.0
```
> **說明**：v1.0 時間戳記使用 Python 標準庫 `datetime` 模組實現，無需外部相依。

### 執行步驟
```bash
# 1. 安裝依賴
pip install -r v1/requirements.txt

# 2. 查看幫助
python v1/main.py --help

# 3. 新增交易
python v1/main.py add --symbol AAPL --side buy --price 150 --qty 10

# 4. 查看所有交易
python v1/main.py list

# 5. 查看特定標的
python v1/main.py list --symbol AAPL

# 6. 刪除交易
python v1/main.py delete --id 1
```
