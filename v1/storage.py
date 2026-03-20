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
    
    為 v2.0 預留的升級空間：
    - SQLiteStorage 可直接替換此類，只需實現相同的 public 方法
    - 上層代碼（handler.py、main.py）無需修改
    """
    
    def __init__(self, filename: str = 'trades.json'):
        """
        初始化儲存管理器
        
        Args:
            filename: 儲存檔案名稱（預設 trades.json）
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
        
        Returns:
            交易紀錄列表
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
        
        Args:
            trades: 交易紀錄列表
        """
        with open(self.filename, 'w') as f:
            json.dump(trades, f, indent=2, ensure_ascii=False)
    
    def get_by_id(self, trade_id: int) -> Dict:
        """
        依 ID 取得單筆交易紀錄
        
        Args:
            trade_id: 交易 ID
        
        Returns:
            交易紀錄字典，若不存在則回傳 None
        """
        trades = self.load_trades()
        for trade in trades:
            if trade['id'] == trade_id:
                return trade
        return None
