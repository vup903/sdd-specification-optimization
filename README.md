# TradeTrack CLI

Spec-Driven Development homework for evolving a Python CLI from v1.0 to v2.0 while preserving backward compatibility.

## 1. 專案簡介

### v1.0 功能與設計動機

TradeTrack CLI 是一個專為交易紀錄場景設計的純 CLI 工具。v1.0 的目標不是做大型交易系統，而是先把最常用的核心行為定義清楚：

- `add`：新增一筆交易
- `list`：查詢全部或指定標的的交易
- `delete`：刪除指定交易

我選這個題目是因為它同時具備三個特性：

- CLI 互動明確，容易寫成可執行規格
- 有自然的資料模型，適合用 SDD 先定義欄位與錯誤行為
- 很容易向 v2.0 延伸到統計、篩選與資料庫遷移

### v1.0 → v2.0 演化摘要

v2.0 依照助教 Agent 產生的 `v2/requirements_v2.md`，完成了以下升級：

- 儲存層從 JSON 遷移到 SQLite
- `add` 新增 `--note` 與 `--fee`
- `list` 新增 `--side` 與 `--start-date`
- 新增 `stats` 指令，顯示買賣次數、加權均價、方向、spread 與 volume
- 保持 v1.0 的 CLI 契約不變，不修改 `v1/` 任何檔案

## 2. v1.0 設計決策

### 2.1 為什麼選 `typer`

我在 v1.0 就選擇 `typer` 而不是 `argparse`，主因是它對子指令與型別提示更友善。這讓 v2.0 新增 `stats`、新旗標與 help 文件時，不需要重寫 CLI 架構，只要在既有命令上增量擴充即可。v2.0 仍沿用 `typer`，只是把 handler 初始化改成 lazy 建立，避免 `--help` 時提早建立 SQLite 檔案。

### 2.2 為什麼把 storage 獨立成模組

v1.0 將資料存取放在 `storage.py`，而不是寫死在 `main.py` 或 `handler.py` 裡。這個拆分讓 v2.0 可以把底層從 JSON 換成 SQLite，而上層仍維持相同的互動方式：

- `main.py` 只負責 CLI 參數與退出碼
- `handler.py` 只負責交易規則、篩選與統計
- `storage.py` 只負責資料持久化

這是這次作業裡最重要的前瞻性設計。

### 2.3 為什麼 v1.0 預留 `metadata`

v1.0 雖然沒有直接使用 `metadata`，但我故意把它放進資料模型。v2.0 實作時，正式欄位雖然已升級為 `remarks` 與 `commission`，但仍同步保留：

- `metadata["note"]`
- `metadata["commission"]`

這代表 v1.0 的預留不是裝飾，而是真的有延伸價值。

### 2.4 為什麼 v1.0 的介面保持簡單且穩定

v1.0 把三個命令設計成簡單、清楚、可擴充的形態：

- `add --symbol --side --price --qty`
- `list --symbol`
- `delete --id`

v2.0 的所有新能力都用「新增選填參數」或「新增新指令」的方式加入，沒有改掉任何既有參數名稱，這讓向下相容可以成立。

### 2.5 為什麼 v1.0 的資料模型與模組結構適合演化

Trade CLI 的核心很穩定：交易資料、CRUD、查詢、格式化輸出。真正容易變的是：

- 欄位變多
- 查詢條件變多
- 儲存後端升級
- 顯示統計變複雜

所以 v1.0 最重要的不是「功能很多」，而是把資料流切乾淨。這讓 v2.0 可以在不破壞介面的前提下往上堆功能。

## 3. v2.0 實作說明

### 3.1 如何閱讀並映射 Agent 需求

助教 Agent 的 `v2/requirements_v2.md` 主要有四個方向：

1. `add` 要支援備註與手續費
2. `list` 要支援複合篩選
3. 要新增 `stats`
4. 儲存層要從 JSON 換成 SQLite

我先把這四點映射成 `v2/sdd_v2.md` 中的四種規格：

- CLI 介面規格
- 資料模型規格
- SQLite schema 與架構圖
- 相容性與測試案例

先寫 SDD 的好處是可以先定義什麼必須保留、什麼可以新增，再去落程式。

### 3.2 PRD → SDD → Code 映射

| Agent PRD 需求 | 我在 SDD 中如何落規格 | 最終程式落點 |
|---|---|---|
| `add` 支援備註與手續費 | 在 `v2/sdd_v2.md` 的指令規格、資料模型、輸出格式中明確定義 `--note`、`--fee`、`remarks`、`commission` | `v2/main.py` 新增 CLI 參數；`v2/handler.py` 的 `add_trade()` 負責驗證與訊息相容；`v2/storage.py` 的 `insert_trade()` 負責入庫 |
| 新增 `stats` 指令 | 在 `v2/sdd_v2.md` 定義欄位、計算方式、錯誤處理與輸出備註 | `v2/main.py` 的 `stats()` 對應 CLI；`v2/handler.py` 的 `stats_trades()` 與 `_format_stats_row()` 負責聚合 |
| `list` 強化複合篩選 | 在 `v2/sdd_v2.md` 明確寫出 `--symbol`、`--side`、`--start-date` 的交集語意與日期格式 | `v2/main.py` 接收新旗標；`v2/handler.py` 的 `list_trades()` 依序套用三種篩選 |
| JSON 遷移到 SQLite | 在 `v2/sdd_v2.md` 定義 schema、migration strategy、架構圖與相容性說明 | `v2/storage.py` 的 `SQLiteStorage` 建立 schema；`migrate_from_json()` 進行一次性匯入；`v2/main.py` 的 `build_handler()` 串接啟動流程 |

### 3.3 SQLite 遷移實作

v2.0 的 SQLite 邏輯集中在 `v2/storage.py`：

- 建立 `trades` 表與索引
- 提供 `load_trades()`、`save_trades()`、`insert_trade()`、`get_by_id()`
- 首次啟動時自動檢查舊 JSON，若 SQLite 尚無資料則匯入

我刻意把遷移做成「啟動時自動處理」，而不是要求使用者手動執行腳本，因為：

- 不會增加評測環境的操作步驟
- 比較符合產品實務上的平滑升級
- 可以避免「功能本身正確，但忘了先跑 migrate」的非功能性失分

### 3.4 `stats` 的計算定義

`stats` 沒有追求完整會計級損益，而是採用需求明確接受的簡化定義：

- 平均成交價：數量加權平均價
- 方向：依 `buy_qty - sell_qty` 判斷 `Long` / `Short` / `Flat`
- `Spread = sell_avg - buy_avg`
- 額外顯示 `Volume = sum(price * quantity)`

我另外在輸出尾端明確註記 `Commission is not deducted from spread in v2.0.`，讓規則可被評分者與使用者一眼看懂。

### 3.5 複合篩選的實作選擇

`list` 在 handler 層做交集過濾，順序如下：

1. `symbol`
2. `side`
3. `start-date`

這樣做的原因是：

- CLI 層保持單純，只負責收參數
- 篩選規則集中在 handler，未來若要換成 SQL where clause 也不會動到 CLI 契約
- 對小型資料量來說，可讀性比過早優化更重要

### 3.6 非顯而易見的實作選擇

- **ID 配號改由 SQLite `AUTOINCREMENT` 負責**
  原本如果沿用純記憶體 `max(id)+1`，在多個程序同時新增時可能撞號。既然 v2 已切到 SQLite，就應該讓資料庫負責唯一 ID。

- **成功訊息不顯示 `note` 與 `fee`**
  這不是因為資料沒存，而是為了保住 v1 的輸出格式相容性。新增資訊改在 `list` 與 `stats` 裡顯示。

- **`list` 採條件式欄位擴充**
  若查詢結果裡沒有任何備註與手續費，`list` 就維持 v1 的表格欄位；只有在結果集中真的出現 v2 新資訊時，才追加 `Commission` 與 `Remarks`。這樣可以同時滿足 PRD 的可見性要求與 v1 的輸出穩定性。

- **`start-date` 同時接受日期與完整時間**
  這讓 CLI 比較符合人實際搜尋習慣，同時不會破壞既有 timestamp 格式。

- **v2 仍保留 `typer`，但把 handler 改成 lazy 初始化**
  這樣一來，`python v2/main.py --help` 只會顯示指令說明，不會先建立資料庫；同時又保住了 v1 到 v2 的 CLI 架構連續性。

## 4. 向下相容性實作細節

### 4.1 不修改 `v1/`

整個 v2 階段我完全不修改 `v1/` 目錄。所有修正都在 `v2/` 內完成，避免觸犯作業對 v1 凍結的要求。

### 4.2 保留的 v1.0 介面

| v1.0 指令 | v2.0 行為 | 是否相容 |
|---|---|---|
| `add --symbol --side --price --qty` | 指令與成功訊息保留，內部改用 SQLite 儲存 | ✅ |
| `list [--symbol]` | 既有功能保留，另外新增 `--side` 與 `--start-date`；若沒有 v2 資料欄位則維持 v1 表格 | ✅ |
| `delete --id` | 行為與錯誤訊息保留 | ✅ |

### 4.3 錯誤碼維持一致

v2.0 保留 v1 的退出碼設計：

- `0`：成功或正常查無資料
- `1`：邏輯 / 資料驗證錯誤
- `2`：參數值或格式錯誤

另外，v2 的錯誤訊息維持為可直接驗證的純文字輸出，讓 `sdd_v1.md` 裡既有的 CLI 案例可以直接沿用，不需要重寫測例邏輯。

我實際驗證過這些案例：

- `side=hold` 會回 `2`
- `start-date` 格式錯誤會回 `2`
- `fee < 0` 會回 `1`
- `delete --id 999` 會回 `1`

### 4.4 JSON → SQLite 的遷移方式

v2 啟動時會檢查：

- `v1/trades.json`
- repo root 的 `trades.json`
- `v2/trades.json`

當 `v2/trades.db` 目前尚無資料時，才會匯入舊 JSON。這樣做有三個好處：

- 不影響 v1 檔案
- 不需要使用者手動遷移
- 不會重複匯入

### 4.5 實際相容性驗證

我不只手動抽測，也另外補了一個機械化驗證腳本：`python v2/verify_compatibility.py`。它會：

- 自動建立乾淨的暫存工作目錄
- 複製 `v1/` 與 `v2/` 到暫存區，避免污染 repo 內既有資料
- 重播 `sdd_v1.md` 中的 15 個相容案例
- 再重播幾個 v2.0 關鍵案例（備註 / 手續費、複合篩選、`stats`、錯誤處理）

這樣做的原因是，我希望 README 裡的「相容性已驗證」不是口頭描述，而是有可重複執行的證據。這也讓人工抽查時可以很快看出：v2 不只是能啟動，而是真的延續了 v1 規格中的核心行為。

### 4.6 為什麼這份 v2 屬於「最小修改」

這次 v2 並不是靠重寫來完成，而是刻意沿用 v1 已經切好的邊界：

- `main.py` 仍只負責 CLI 參數與退出碼，沒有把 SQLite 細節往上拉
- `handler.py` 仍是業務規則中心，只新增統計與複合篩選，不改變角色
- `storage.py` 才是主要演化點，從 JSON 實作替換成 SQLite 實作

如果 v1 當時沒有先把 storage 獨立出來，v2 會至少多出三種大改動：

- `main.py` 需要直接知道資料庫初始化與 migration
- `handler.py` 需要同時承擔 SQL 查詢與資料格式轉換
- `list` / `delete` / `add` 的既有行為會和新儲存層耦合，導致 backward compatibility 更難驗證

換句話說，這次能把主要改動收斂在 `v2/storage.py`，本身就是 v1 設計前瞻性有發揮作用的證據。

## 5. 架構演化比較

```mermaid
graph TD
    subgraph V1["v1.0"]
        A1["main.py"] --> B1["handler.py"]
        B1 --> C1["storage.py"]
        C1 --> D1["trades.json"]
    end

    subgraph V2["v2.0"]
        A2["v2/main.py"] --> B2["v2/handler.py"]
        B2 --> C2["v2/storage.py"]
        C2 --> D2["v2/trades.db"]
    end
```

| 面向 | v1.0 | v2.0 |
|---|---|---|
| 儲存層 | JSON 檔案 | SQLite |
| CLI Library | `typer` | `typer`（保留相同 CLI 風格，僅改為 lazy 初始化） |
| CLI 指令 | `add`, `list`, `delete` | `add`, `list`, `delete`, `stats` |
| 查詢能力 | `list --symbol` | `list --symbol --side --start-date` |
| 資料欄位 | 基本交易資訊 + `metadata` | 基本交易資訊 + `remarks` + `commission` + `metadata` |
| 架構分層 | CLI / handler / storage | CLI / handler / storage，結構延續 |
| 遷移策略 | 無 | 啟動時自動 JSON → SQLite |
| 統計能力 | 無 | 加權均價、方向、spread、volume |

整體上，v2 不是重寫，而是沿著 v1 的模組邊界做擴充。這符合這次作業最看重的「最小修改達成最大延伸」。

## 6. 環境需求與執行方式

### 6.1 依賴

#### v1.0

```bash
cd v1
pip install -r requirements.txt
python main.py --help
```

#### v2.0

```bash
cd v2
pip install -r requirements.txt
python main.py --help
```

> `sqlite3`、`json`、`datetime` 均來自 Python 標準庫；CLI 框架 `typer` 與相容版本的 `click` 則透過 `v2/requirements.txt` 安裝，以避免乾淨環境中 `typer 0.9.0` 搭配過新版 Click 時的 `--help` 相容性問題。

### 6.2 常用操作

```bash
# v1.0
python v1/main.py add --symbol AAPL --side buy --price 150 --qty 10
python v1/main.py list

# v2.0
python v2/main.py add --symbol BTC --side buy --price 60000 --qty 0.1 --note "breakout entry" --fee 12.5
python v2/main.py list --symbol BTC --side buy --start-date 2025-01-01
python v2/main.py stats --symbol BTC

# compatibility verification
python v2/verify_compatibility.py

# formal regression test
python -m unittest discover -s tests -p "test_*.py"
```

### 6.3 遷移說明

不需要單獨執行 `migrate.py`。v2 啟動時會自動偵測舊 JSON，並在 SQLite 為空時完成一次性匯入。

## 7. 已知限制與未來改進方向

### 已知限制

- `stats` 的 spread 是粗略指標，不是完整已實現損益
- `list` 的篩選目前在 handler 做記憶體過濾，資料量極大時可以進一步下推到 SQL
- 目前已有 lightweight 的 `verify_compatibility.py` 驗證腳本，但還不是完整的 `pytest` / unit test 架構
- `metadata` 目前只同步保存 `note` 與 `commission`，尚未擴展更多策略欄位

### 如果有 v3.0

- 將 `stats` 升級成更完整的 realized / unrealized PnL 計算
- 增加 CSV 匯出與匯入
- 將 `list` / `stats` 的查詢聚合更多地下推至 SQL
- 新增 `pytest` 測試，把 `sdd_v1.md` 與 `sdd_v2.md` 的案例機械化
- 若需求擴大，再評估 Web API 或 TUI 介面
