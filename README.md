# TradeTrack CLI — HW2 完整設計說明

## 📚 目錄
1. [專案簡介](#1-專案簡介)
2. [v1.0 設計決策](#2-v10-設計決策最重要的章節)
3. [v1.0 程式實作說明](#3-v10-程式實作說明)
4. [已知限制與v2.0預期改進](#4-已知限制與v20預期改進)
5. [v1.0 測試驗證](#5-v10-測試驗證)
6. [環境需求與執行方式](#6-環境需求與執行方式)

---

## 1. 專案簡介

### TradeTrack CLI 背景與動機

**TradeTrack CLI** 是一款專為量化交易者（Quantitative Traders）設計的輕量化交易紀錄工具。針對以下真實痛點而生：

- **現有問題**：許多量化交易者使用 Excel 或臨時文本記錄交易，缺乏結構化資料儲存
- **核心痛點**：
  - 資料易散落，難以查詢與統計
  - 不同格式的手動輸入導致不一致
  - 難以為後續的自動化分析奠定基礎
  
- **我們的解決方案**：
  - 提供 CLI 介面，快速紀錄買賣點
  - 結構化 JSON 儲存，便於後續分析
  - 簡潔設計，易於理解與擴展

### v1.0 與 v2.0 演化摘要

**v1.0（當前版本）**：
- 核心CRUD功能：Add（新增交易）、List（查詢）、Delete（刪除）
- 簡單JSON檔案儲存
- 為v2.0演化預留設計空間

**v2.0（預期方向）**：
- 數據層升級：JSON → SQLite + 快取
- 功能擴展：新增統計、篩選、匯出功能
- 查詢效能提升：從O(n)優化至O(log n)
- 向下相容性：v1.0所有CLI指令與行為保持完全不變

---

## 2. v1.0 設計決策（最重要的章節）

### 2.1 CLI框架選型：typer vs argparse

**決策**：✅ 選擇 `typer`

**替代方案評估**：

| 特性 | argparse | click | typer |
|---|---|---|---|
| 參數定義方式 | 命令式 | 裝飾器 | 裝飾器 + 型別提示 |
| 型別驗證 | 手動 | 手動 | 原生支援 |
| 文檔自動生成 | 部分 | 部分 | ✅完整 |
| 子指令擴展 | 複雜 | 簡單 | ✅簡單 |
| 代碼可讀性 | 中等 | 良好 | ✅最佳 |

**選擇 typer 的具體理由**：

1. **型別提示原生支援**
   - v1.0 實例：
     ```python
     @app.command()
     def add(
         symbol: str = typer.Option(...),
         side: str = typer.Option(...),
         price: float = typer.Option(...),
         qty: float = typer.Option(...),
     ):
     ```
   - 好處：參數型別在簽名中即可看到，無需額外驗證代碼
   - v2.0延伸性：新增功能時直接增加參數即可，不需改動框架

2. **文檔自動生成**
   - `python main.py --help` 自動列出所有參數與說明
   - 未來若要生成HTML文檔或API文檔，typer可直接支援
   - vs argparse需要手動維護help text

3. **子指令機制完善**
   - v1.0尚未使用sub-command，但v2.0可能需要：
     ```python
     app = typer.Typer()
     
     @app.command()
     def stats(): ...          # stats 指令
     
     @app.command("export")
     def export_data(): ...    # export 指令
     ```
   - 與argparse相比，無需定義parser與subparser層級

4. **與現代Python生態整合**
   - Typer基於FastAPI同樣的Starlette/Pydantic理念
   - 若v2.0升級為API伺服器，可快速轉換FastAPI
   - 代碼重用率高

**預期的v2.0擴展場景**：
```python
# v2.0 可能的演化方向
app = typer.Typer()

# v1.0 保留的指令
@app.command()
def add(...): ...

@app.command()
def list(...): ...

# v2.0 新增的指令（無需修改v1.0代碼）
@app.command()
def stats(--symbol Optional[str]): ...

@app.command()
def export(--format str = "csv"): ...

@app.command()
def import_trades(--file str): ...
```

---

### 2.2 儲存層獨立設計（Storage Layer Abstraction）

**決策**：✅ 將資料存取邏輯獨立為 `storage.py`

**架構設計**：

```
Business Logic (handler.py)
        ↓
Storage Interface (storage.py public API)
        ↓
Storage Implementation (JSON in v1.0, SQLite in v2.0)
```

**v1.0 實現**：

```python
# storage.py 定義統一介面
class StorageManager:
    def load_trades(self) -> List[Dict]: ...
    def save_trades(self, trades: List[Dict]): ...
    def get_by_id(self, trade_id: int) -> Dict: ...
```

**為什麼獨立儲存層**：

1. **職責分離 (Separation of Concerns)**
   - `handler.py` 只關心業務邏輯（驗證、計算ID）
   - `storage.py` 只關心資料持久化
   - `main.py` 只關心CLI參數解析
   - 利於單元測試（可Mock儲存層）

2. **v2.0無痛升級策略**
   
   v1.0下，handler.py依賴storage提供的5個方法：
   ```python
   def load_trades() -> List[Dict]
   def save_trades(trades: List[Dict]) -> None
   def get_by_id(trade_id: int) -> Dict
   ```

   v2.0，只需新建SQLiteStorage類：
   ```python
   class SQLiteStorage:
       def load_trades(self) -> List[Dict]:
           cursor = self.db.execute("SELECT * FROM trades")
           return cursor.fetchall()
       
       def save_trades(self, trades: List[Dict]) -> None:
           for trade in trades:
               self.db.execute("INSERT INTO trades ...")
       
       def get_by_id(self, trade_id: int) -> Dict:
           cursor = self.db.execute("SELECT * FROM trades WHERE id = ?", (trade_id,))
           return cursor.fetchone()
   ```

   然後在`handler.py`中：
   ```python
   # 幾乎無需修改
   class TradeHandler:
       def __init__(self):
           self.storage = SQLiteStorage()  # ← 只改這一行！
           self.trades = self.storage.load_trades()
   ```

3. **快取機制預留空間**
   
   v2.0若需加入LRU快取，可在storage層實現：
   ```python
   class CachedStorage:
       def __init__(self, backend_storage):
           self.backend = backend_storage
           self.cache = {}
       
       def get_by_id(self, trade_id: int):
           if trade_id in self.cache:
               return self.cache[trade_id]
           
           result = self.backend.get_by_id(trade_id)
           self.cache[trade_id] = result
           return result
   ```
   上層代碼完全無感。

**收益**：
- ✅ v2.0遷移代價預計 **< 50行代碼改動**
- ✅ 增加單元測試可覆蓋性
- ✅ 便於未來支援多種儲存後端（File, SQLite, PostgreSQL, Cloud Storage等）

---

### 2.3 資料模型中的 metadata 欄位預留

**決策**：✅ 每筆交易紀錄包含 `metadata: dict` 空欄位

**v1.0當前狀態**：
```json
{
  "id": 1,
  "symbol": "TSLA",
  "side": "buy",
  "price": 200.0,
  "quantity": 5.0,
  "timestamp": "2026-03-20 12:09:46",
  "metadata": {}  // ← 空欄位
}
```

**為什麼預留此欄位**：

1. **v2.0可能的需求**（預測）：
   - 交易手續費：`metadata: {"fee": 10.5, "fee_rate": 0.0005}`
   - 稅務資訊：`metadata: {"tax": 50.0, "country": "US"}`
   - 交易備註：`metadata: {"note": "反轉信號", "strategy": "moving_average_crossover"}`
   - 風險參數：`metadata: {"stop_loss": 190, "take_profit": 210}`
   - 執行細節：`metadata: {"execution_time": "09:30:45", "order_type": "limit"}`

2. **不預留的成本**：
   
   若v1.0不預留metadata，v2.0需要遷移策略：
   ```python
   # 舊資料格式（v1.0）
   old_data = {
       "id": 1,
       "symbol": "TSLA",
       "side": "buy",
       ...
   }
   
   # v2.0需要轉換為新格式
   new_data = {
       **old_data,
       "metadata": {}  # ← 手動加入
   }
   ```
   
   涉及：
   - 遷移腳本複雜度↑
   - 資料庫schema變更↑
   - 測試覆蓋面↑

3. **實際成本零（或極低）**：
   - JSON檔案大小增加可忽略（JSON overhead < 10 bytes）
   - 序列化/反序列化無額外開銷
   - v2.0可直接填充此欄位，無需schema遷移

**設計啟示**：
> 在不增加實現複雜度的前提下，預留合理的擴展空間，是「向前看」的設計哲學

---

### 2.4 ID 自動遞增邏輯與一致性保證

**決策**：✅ 以 `max(id) + 1` 方式自動遞增

**實現細節**：
```python
def add_trade(self, symbol, side, price, qty):
    # 計算下一個 ID
    next_id = max([t['id'] for t in self.trades], default=0) + 1
    
    new_trade = {
        'id': next_id,
        ...
    }
```

**為什麼此設計**：

1. **一致性保證**：
   - 即使trades.json被外部編輯（如手動修改JSON），也能正確計算下一個ID
   - 不依賴外部序列化機制（如AUTOINCREMENT檔案）

2. **v1.0與v2.0通用**：
   - v1.0：讀JSON → max(id) + 1
   - v2.0升級SQLite後：
     ```python
     cursor = self.db.execute("SELECT MAX(id) FROM trades")
     next_id = (cursor.fetchone()[0] or 0) + 1
     ```
   - 邏輯相同，實現不同，無需改動handler.py

3. **並發安全考量**（為v2.0預留的討論）：
   - v1.0單進程環境安全
   - v2.0若升級SQLite，內建行級鎖保證ID唯一性
   - 若升級為多進程/分佈式，可改用UUID或資料庫序列

**限制與權衡**：
| 場景 | 目前方案 | 備註 |
|---|---|---|
| 單進程 (v1.0) | ✅安全 | — |
| 多進程 (v2.0 with SQLite) | ✅安全 | 依賴資料庫鎖 |
| 分佈式 | ⚠️需調整 | 可改用UUID或全局序列 |

---

## 3. v1.0 程式實作說明

### 3.1 模組職責與設計

#### main.py（CLI Entry Point）
```python
✏️ 職責：參數解析 + 錯誤處理
• 使用typer定義每個指令
• 將用戶輸入轉發至handler
• 捕捉並適當顯示錯誤訊息
• 退出碼設定（0=成功, 1=資料驗證失敗, 2=參數格式錯誤）

代碼量：~70行
修改時機：v2.0新增指令時
```

#### handler.py（業務邏輯層）
```python
✏️ 職責：交易CRUD + 驗證邏輯
• add_trade()：驗證side/price/qty，計算ID，呼叫storage.save
• list_trades()：篩選+格式化表格輸出
• delete_trade()：尋找並刪除，呼叫storage.save

代碼量：~130行
修改時機：v2.0加入新的業務規則（如手續費計算）
```

#### storage.py（資料持久化層）
```python
✏️ 職責：JSON讀寫，為v2.0預留介面
• load_trades()：讀取trades.json並返回List[Dict]
• save_trades()：序列化至JSON
• get_by_id()：單筆查詢（預留給v2.0的快取機制）

代碼量：~80行
修改時機：v2.0改用SQLite時，此類被SQLiteStorage取代
```

### 3.2 關鍵實作選擇

#### 為什麼list()返回格式化的表格字符串？

v1.0：
```python
def list_trades(self, symbol=None):
    # ... 篩選邏輯 ...
    header = f"{'ID':<5} {'Symbol':<10} ..."
    lines = [header, separator]
    for trade in filtered_trades:
        lines.append(f"{trade['id']:<5} {trade['symbol']:<10} ...")
    return "\n".join(lines)
```

理由：
- ✅ CLI場景下，用戶更在乎視覺整齊的輸出
- ✅ 減輕main.py的格式化負擔
- ⚠️ 但v2.0可能要求JSON輸出（`--format json`），需調整

v2.0预期改進：
```python
def list_trades(self, symbol=None, format="table"):
    data = [...]  # 原始資料
    
    if format == "table":
        return format_as_table(data)
    elif format == "json":
        return json.dumps(data)
    elif format == "csv":
        return format_as_csv(data)
```

---

## 4. 已知限制與v2.0預期改進

### 4.1 v1.0的限制

#### 限制1：檔案並發訪問
```
問題：多個進程同時修改trades.json時，可能data race
現象：
  - 進程A讀取[{id:1}, {id:2}]
  - 進程B讀取[{id:1}, {id:2}]
  - 進程A計算next_id=3，寫入
  - 進程B計算next_id=3，也寫入  ← 重複ID！

v1.0未實施鎖機制，假設單進程環境
```

v2.0改善：
- SQLite內建檔案級鎖，多進程安全
- 或改用多執行緒連線池

#### 限制2：查詢效率O(n)

v1.0實現：
```python
# 每次list都遍歷整個JSON
filtered = [t for t in self.trades if t['symbol'] == symbol]
```

v2.0改善：
- SQLite索引：`CREATE INDEX idx_symbol ON trades(symbol)`
- 複雜查詢用SQL，效率↑至O(log n)

#### 限制3：無持久快取

v1.0：每次list都讀檔案

v2.0：
```python
class CachedStorage:
    def list_trades(self, symbol=None):
        cache_key = f"list_{symbol or 'all'}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        result = self._fetch_from_db()
        self.cache[cache_key] = result
        return result
```

#### 限制4：無統計功能

v1.0能做：新增、查詢、刪除

v1.0不能做：
- 計算總投入金額
- 計算平均成本
- 勝率、最大虧損等

v2.0預期新指令：`python main.py stats --symbol BTC`

### 4.2 v2.0 具體設計預案

基於現有v1.0架構的預測，v2.0可能會涉及以下演化：

#### 存儲層升級：JSON → SQLite

v1.0的Limitation：
- 並發不安全（無行級鎖）
- 查詢O(n)效率
- 無法做複雜統計

v2.0設計思路：
```python
# v2.0新類：SQLiteStorage（替換v1.0的StorageManager）
class SQLiteStorage:
    def __init__(self, db_path="trades.db"):
        self.conn = sqlite3.connect(db_path)
        self._init_schema()
    
    def _init_schema(self):
        """建立資料表與索引"""
        cursor = self.conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT NOT NULL,
                side TEXT NOT NULL,
                price REAL NOT NULL,
                quantity REAL NOT NULL,
                timestamp TEXT NOT NULL,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        # 加入索引提升查詢效能
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_symbol ON trades(symbol)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_side ON trades(side)")
        self.conn.commit()
    
    def load_trades(self) -> List[Dict]:
        """載入所有交易（v1.0相容）"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM trades ORDER BY id")
        # 轉換為和v1.0 JSON相同的Dict格式
        return [dict(row) for row in cursor.fetchall()]
    
    def save_trades(self, trades: List[Dict]):
        """儲存交易（改用INSERT/UPDATE而非全量覆寫）"""
        cursor = self.conn.cursor()
        for trade in trades:
            cursor.execute("""
                INSERT OR REPLACE INTO trades 
                (id, symbol, side, price, quantity, timestamp, metadata)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (trade['id'], trade['symbol'], trade['side'], 
                  trade['price'], trade['quantity'], 
                  trade['timestamp'], json.dumps(trade.get('metadata', {}))))
        self.conn.commit()
    
    def get_by_id(self, trade_id: int) -> Dict:
        """依ID快速查詢（O(1)而非O(n)）"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM trades WHERE id = ?", (trade_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
```

**升級步驟**：
1. handler.py第3行改為 `self.storage = SQLiteStorage()` ← 即可！
2. 無需改動handler.py其他代碼
3. main.py完全無改動
4. 數據遷移腳本會自動將v1.0的trades.json導入SQLite

#### CLI 指令擴展

v2.0可能新增指令：

| 新指令 | 功能 | 預期實現 |
|---|---|---|
| `stats --symbol AAPL` | 顯示該標的的統計資訊：總投入、平均成本、交易次數 | handler.py新增`stats_trade()`方法 |
| `export --format csv` | 導出交易記錄為CSV | handler.py新增`export_trades()`方法 |
| `import --file data.csv` | 批量導入歷史交易 | 新建`import_handler.py` |
| `summary` | 全局統計：總投入金額、交易對數、勝率 | handler.py新增`get_summary()`方法 |

**CLI框架無需改動**（typer已支援無痛擴展）：
```python
# v2.0只需在main.py新增命令（不改既有命令）
@app.command()
def stats(symbol: Optional[str] = typer.Option(None)):
    """顯示交易統計"""
    result = handler.stats_trade(symbol)
    typer.echo(result)

@app.command()
def export(format: str = typer.Option("csv")):
    """匯出交易記錄"""
    result = handler.export_trades(format)
    typer.echo(result)
```

#### 性能對比

| 度量 | v1.0 | v2.0 |
|---|---|---|
| 資料儲存 | JSON檔案 | SQLite資料庫 |
| 查詢特定標的 | O(n) 列表遍歷 | O(log n) 索引查詢 |
| 並發支援 | ❌ 否（無鎖） | ✅ 是（行級鎖） |
| 資料規模上限 | ~50K筆開始卡 | ~百萬筆企業級 |
| 統計計算 | 手動遍歷 | SQL聚合函數 |
| 快取支援 | ❌ 無 | ✅ 可添加LRU快取 |

#### 數據遷移策略（v1→v2）

首次運行v2.0時自動遷移：
```python
# v2.0初始化邏輯
class SQLiteStorage:
    def __init__(self, db_path="trades.db"):
        self.conn = sqlite3.connect(db_path)
        if not os.path.exists(db_path):
            self._init_schema()
            # 自動遷移v1.0的trades.json
            self._migrate_from_json()
    
    def _migrate_from_json(self):
        """將v1.0的JSON資料遷移至SQLite"""
        if os.path.exists("trades.json"):
            with open("trades.json", "r") as f:
                old_trades = json.load(f)
            for trade in old_trades:
                self.save_trades([trade])
            print("✓ 自動遷移完成：trades.json → trades.db")
```

用戶無需手動操作，升級v2.0時會自動執行。

### 4.3 v3.0 及未來方向

如果有v3.0，我會考慮：

1. **Web API升級**
   - v2.0仍是CLI
   - v3.0：改為FastAPI微服務，CLI/Web/移動端通用後端

2. **機器學習整合**
   - 股票預測、風險評估

3. **多幣種支援**
   - 目前假設單一交易所
   - v3.0：支援多交易所同步（Binance, Kraken, Coinbase...）

4. **團隊協作**
   - 目前個人本地使用
   - v3.0：多人編輯、權限管理、雲端同步

---

## 5. v1.0 測試驗證

### 5.1 環境準備

```bash
# 進入v1目錄
cd v1

# 清空舊資料
rm -f trades.json

# 安裝依賴
pip install -r requirements.txt
```

### 5.2 執行測試案例（摘要）

```bash
# 測試1：新增交易
python main.py add --symbol TSLA --side buy --price 200 --qty 5
# Expected: Added: [1] TSLA buy 5 units at $200.00

# 測試2：列出所有交易
python main.py list
# Expected: 表格包含TSLA記錄

# 測試5：驗證參數錯誤
python main.py add --symbol ETH --side hold --price 3000 --qty 1
# Expected: Error: Side must be 'buy' or 'sell'
# Exit code: 2

# 完整測試套組詳見 sdd_v1.md 第6節
```

### 5.3 預期測試結果

所有15個測試案例（sdd_v1.md中定義）應通過：
- ✅ 基礎功能（案例1-5）
- ✅ 邊界情況（案例6-10）
- ✅ 進階場景（案例11-15）

---

## 6. 環境需求與執行方式

### 6.1 依賴套件

```
typer[all]==0.9.0
python-dateutil==2.8.2
```

### 6.2 系統要求

- Python 3.10+
- Windows / macOS / Linux

### 6.3 快速開始

#### v1.0執行

```bash
# 1. 進入v1目錄並安裝依賴
cd v1
pip install -r requirements.txt

# 2. 查看幫助
python main.py --help

# 3. 新增交易
python main.py add --symbol AAPL --side buy --price 150 --qty 10

# 4. 查看所有交易
python main.py list

# 5. 查看特定標的
python main.py list --symbol AAPL

# 6. 刪除交易
python main.py delete --id 1
```

#### 驗證程式碼行數

```bash
# 計算實現程式碼行數（不含空行與註解）
# 預期結果：~280行 ✅
wc -l v1/main.py v1/handler.py v1/storage.py
```

---

## 📝 附錄：v2.0 升級時的參考清單

當Agent產生v2.0需求時，參考以下檢查清單：

```
□ 閱讀v2/requirements_v2.md
□ 識別v2.0需要改動的模組
□ 撰寫v2/sdd_v2.md（含Mermaid圖、向下相容章節）
□ 實作v2儲存層（SQLiteStorage）
□ 更新v2/handler.py（若有新業務規則）
□ 更新v2/main.py（新增指令）
□ 撰寫v2/migrate.py（JSON→SQLite遷移）
□ 測試：確保v1/sdd_v1.md的全部15個測試案例在v2通過
□ 驗證：v2結構與v1差異盡量最小化
```

---

**文件版本**：v1.0  
**最後更新**：2026-03-20  
**課程**：AIASE2026 HW2 - Spec-Driven Development
