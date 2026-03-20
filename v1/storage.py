"""
TradeTrack CLI v1.0 - Storage Module
負責資料的持久化，封裝 JSON 讀寫邏輯

設計為抽象層，便於 v2.0 改用 SQLite 而無需修改上層代碼
"""

import json
import os
from typing import List, Dict
from pathlib import Path


class StorageManager:
    """
    JSON 檔案儲存管理器
    
    核心設計原則：「為 v2.0 的無痛升級預留接口」
    
    v1.0 使用 JSON 檔案儲存，v2.0 將改用 SQLite 資料庫。
    為此，StorageManager 設計為「抽象儲存層」，定義統一的 public API：
    - load_trades() → List[Dict]
    - save_trades(trades: List[Dict]) → None
    - get_by_id(trade_id: int) → Dict or None
    
    v2.0 升級時，只需建立 SQLiteStorage 類實現相同的三個方法，
    然後在 TradeHandler.__init__() 改一行即可：
    
    v1.0: self.storage = StorageManager()
    v2.0: self.storage = SQLiteStorage()
    
    這樣做的好處：
    1. handler.py 和 main.py 代碼完全無需改動
    2. 可單獨為 StorageManager 撰寫單元測試（Mock storage）
    3. 為未來 support 多種儲存後端（File/SQLite/PostgreSQL/Cloud）鋪路
    
    Limitations of v1.0:
    - 無並發支援（多進程修改會 race condition）
    - 無索引（list_trades 是 O(n) 線性掃描）
    - 無快取機制（每次查詢都讀檔案）
    
    v2.0 改善：
    - SQLite 內建行級鎖，多進程安全
    - 加入索引後 O(log n) 查詢
    - 可在 StorageManager 上層加包裝實現 LRU 快取
    """
    
    def __init__(self, filename: str = 'trades.json'):
        """
        初始化儲存管理器
        
        v2.0 升級提示：
        - SQLiteStorage 的 __init__ 應接受 db_path 參數（而非 filename）
        - 但簽名應保持一致，e.g. def __init__(self, db_path="trades.db")
        - 這樣上層 TradeHandler 的 __init__ 無需改動
        
        Args:
            filename: 儲存檔案名稱（預設 trades.json）
                     v1.0 支援自訂路徑以利測試：
                     e.g. storage = StorageManager("/tmp/test_trades.json")
        """
        self.filename = filename
        
        # 檔案不存在則建立
        if not os.path.exists(self.filename):
            self._create_empty_file()
    
    def _create_empty_file(self):
        """建立空的 JSON 檔案"""
        with open(self.filename, 'w') as f:
            json.dump([], f)
    
    def load_trades(self) -> List[Dict]:
        """
        從 JSON 檔案載入所有交易紀錄
        
        v2.0 升級設計：
        SQLiteStorage.load_trades() 應實現為：
        ```python
        def load_trades(self):
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM trades ORDER BY id")
            return [dict(row) for row in cursor.fetchall()]
        ```
        
        關鍵點：無論後端是 JSON 或 SQLite，都應回傳 List[Dict] 格式
        以便上層代碼（handler.py）無需修改
        
        Returns:
            交易紀錄列表，每筆記錄為 Dict：
            {
                'id': 1,
                'symbol': 'AAPL',
                'side': 'buy',
                'price': 150.0,
                'quantity': 10.0,
                'timestamp': '2026-03-20 12:00:00',
                'metadata': {}
            }
            
            若檔案不存在或格式錯誤，回傳空列表 []（Graceful fallback）
        
        Side Effects:
            - 首次呼叫若檔案不存在，會自動建立空 JSON
            - 後續呼叫只進行讀操作
        """
        try:
            with open(self.filename, 'r') as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except (json.JSONDecodeError, FileNotFoundError):
            return []
    
    def save_trades(self, trades: List[Dict]):
        """
        將交易紀錄保存到 JSON 檔案
        
        v1.0 實現：全量覆寫 JSON（簡單但低效）
        v2.0 實現：應該改為 INSERT/UPDATE 操作（更高效）
        
        ```python
        # v2.0 SQLite 實現
        def save_trades(self, trades):
            cursor = self.conn.cursor()
            for trade in trades:
                cursor.execute('''
                    INSERT OR REPLACE INTO trades 
                    (id, symbol, side, price, quantity, timestamp, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (trade['id'], trade['symbol'], ...))
            self.conn.commit()
        ```
        
        Args:
            trades: 交易紀錄列表，每筆記錄格式如 load_trades() 的回傳
        
        Side Effects:
            - 直接寫入檔案/資料庫，無 transaction 框架（v2.0 可添加）
            - v1.0 是全量覆寫（原子操作，但低效）
            - v2.0 應改為逐筆 insert/update 並啟用 transaction
        
        Error Handling:
            - 寫入失敗會拋出例外，由上層 handler.py 捕捉
            - 未實施 rollback 邏輯（v2.0 Todo）
        """
        with open(self.filename, 'w') as f:
            json.dump(trades, f, indent=2, ensure_ascii=False)
    
    def get_by_id(self, trade_id: int) -> Dict:
        """
        依 ID 取得單筆交易紀錄
        
        設計用途：
        - v1.0 未使用此方法（因 delete 只需找到物件即可）
        - 預留給 v2.0：當使用者查詢特定 ID：`python main.py get --id 5`
        - 也為快取層預留：CachedStorage 可包裝此方法
        
        性能考量：
        - v1.0：O(n) 線性掃描（無索引）
        - v2.0 SQLite：O(log n) 索引查詢
        
        ```python
        # v2.0 SQLite 實現
        def get_by_id(self, trade_id: int):
            cursor = self.conn.cursor()
            cursor.execute("SELECT * FROM trades WHERE id = ?", (trade_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
        ```
        
        Args:
            trade_id: 交易 ID（整數）
        
        Returns:
            交易紀錄 Dict 如果存在，格式同 load_trades()
            None 如果記錄不存在
        
        Examples:
            >>> storage = StorageManager()
            >>> storage.load_trades()  # 先新增一筆記錄
            >>> result = storage.get_by_id(1)
            >>> if result:
            ...     print(f"{result['symbol']} {result['side']}")
        """
        trades = self.load_trades()
        for trade in trades:
            if trade['id'] == trade_id:
                return trade
        return None
