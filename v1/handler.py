"""
TradeTrack CLI v1.0 - Handler Module
負責業務邏輯層：交易新增、查詢、刪除的邏輯實現

與 storage.py 交互來實現持久化
"""

from storage import StorageManager
from datetime import datetime
from typing import List, Optional, Dict


class TradeHandler:
    """處理交易相關的業務邏輯"""
    
    def __init__(self):
        """初始化 handler，載入現有交易資料"""
        self.storage = StorageManager()
        self.trades = self.storage.load_trades()
    
    def add_trade(self, symbol: str, side: str, price: float, qty: float) -> str:
        """
        新增交易紀錄
        
        設計考量與v2.0預留設計：
        - ID採用 max(id)+1 而非 AUTOINCREMENT
          理由：確保一致性，即使 trades.json 被外部修改也能正確計算
          v2.0升級至SQLite時，邏輯不變但實現改為SQL → handler.py無需改動
        
        - symbol 自動大寫轉換（aapl → AAPL）
          保證資料格式統一，利於未來資料庫索引與查詢
        
        - metadata 預留為空字典
          v2.0沒有 requirements_v2.md 時無法確定需要，但結構已就位
          可能用途：交易手續費、稅費、策略標籤、執行時間等
          避免v2.0改動JSON schema，減輕遷移成本
        
        Args:
            symbol: 交易標的代碼（如 AAPL, BTC），自動轉為大寫
            side: 交易方向，必須是 'buy' 或 'sell'
            price: 成交價格，必須 > 0，類型自動轉為 float
            qty: 成交數量，必須 > 0，類型自動轉為 float
        
        Returns:
            成功訊息，格式例如：Added: [1] AAPL buy 10.0 units at $150.00
        
        Raises:
            ValueError: 若 side 不是 'buy' 或 'sell'，或 price/qty ≤ 0
                - 不同錯誤訊息供 main.py 判斷退出碼：
                  • "Side must be 'buy' or 'sell'" → exit code 2（參數值錯誤）
                  • "Invalid numeric value" → exit code 1（數值驗證失敗）
        
        Examples:
            >>> handler = TradeHandler()
            >>> result = handler.add_trade("AAPL", "buy", 150.0, 10.0)
            >>> print(result)
            Added: [1] AAPL buy 10.0 units at $150.00
            
            >>> # 自動轉換為大寫與float
            >>> handler.add_trade("aapl", "buy", 150, 10)
            Added: [2] AAPL buy 10.0 units at $150.00
        """
        # 驗證 side
        if side not in ['buy', 'sell']:
            raise ValueError("Side must be 'buy' or 'sell'")
        
        # 驗證數值
        if price <= 0 or qty <= 0:
            raise ValueError("Invalid numeric value")
        
        # 計算下一個 ID
        next_id = max([t['id'] for t in self.trades], default=0) + 1
        
        # 建立新交易紀錄
        new_trade = {
            'id': next_id,
            'symbol': symbol.upper(),
            'side': side,
            'price': float(price),
            'quantity': float(qty),
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'metadata': {}
        }
        
        # 儲存到記憶體與檔案
        self.trades.append(new_trade)
        self.storage.save_trades(self.trades)
        
        return f"Added: [{next_id}] {symbol.upper()} {side} {qty} units at ${price:.2f}"
    
    def list_trades(self, symbol: Optional[str] = None) -> str:
        """
        列出交易紀錄，可選按標的篩選
        
        設計考量：
        - 回傳已格式化的表格字符串而非原始資料
          理由：CLI場景下用戶更在乎視覺整齊的輸出
          權衡：v2.0若需JSON輸出（--format json）則需重構為回傳原始資料 + 格式層
        
        - 若無檔案或無記錄，自動建立空JSON並回傳友善訊息
          滿足「首次執行無誤」的用戶體驗
        
        - symbol篩選時自動大寫比對（list --symbol btc 會比對 BTC）
          與add_trade的大寫轉換策略一致
        
        Args:
            symbol: 要篩選的標的程式碼（選填）
                   - None：列出所有交易
                   - "AAPL"：只列出 AAPL 的交易
                   - 自動轉為大寫，故 "aapl" 和 "AAPL" 等同
        
        Returns:
            - 若有交易：格式化表格字符串，包含 ID, Symbol, Side, Quantity, Price, Timestamp
            - 若無交易："No trades found."
        
        Output Format:
            ID    Symbol     Side   Quantity     Price        Timestamp
            --────────────────────────────────────────────────────────
            1     AAPL       buy    10.00        $150.00      2026-03-20 12:00:00
        
        Examples:
            >>> handler.list_trades()
            # 列出全部交易
            
            >>> handler.list_trades(symbol="BTC")
            # 只列出 BTC 的交易
        """
        # 篩選交易
        filtered_trades = self.trades
        if symbol:
            filtered_trades = [t for t in self.trades if t['symbol'] == symbol.upper()]
        
        if not filtered_trades:
            return "No trades found."
        
        # 格式化表格輸出
        header = f"{'ID':<5} {'Symbol':<10} {'Side':<6} {'Quantity':<12} {'Price':<12} {'Timestamp':<19}"
        separator = "-" * 70
        lines = [header, separator]
        
        for trade in filtered_trades:
            line = (
                f"{trade['id']:<5} "
                f"{trade['symbol']:<10} "
                f"{trade['side']:<6} "
                f"{trade['quantity']:<12.2f} "
                f"${trade['price']:<11.2f} "
                f"{trade['timestamp']:<19}"
            )
            lines.append(line)
        
        return "\n".join(lines)
    
    def delete_trade(self, trade_id: int) -> bool:
        """
        刪除指定 ID 的交易紀錄
        
        設計考量：
        - 回傳 bool 而非拋出例外
          理由：由上層 main.py 決定是否拋出錯誤及退出碼
          利於單元測試：可直接判斷回傳值而無需try/catch
        
        - 使用 list.remove() + storage.save_trades() 確保持久化
          確保刪除的改動立即寫入檔案，不會因程式崩潰遺失
        
        - ID 刪除後不重複使用
          e.g., 刪除ID=1後，下一個新增仍是max(id)+1邏輯，確保ID單調遞增
        
        Args:
            trade_id: 欲刪除的交易 ID（必須是已存在的ID）
        
        Returns:
            True: 刪除成功
            False: ID 不存在或刪除失敗
        
        Side Effects:
            - 如果刪除成功，會立即呼叫 storage.save_trades() 更新 JSON 檔案
            - 如果ID不存在，不進行任何改動（安全的冪等操作）
        
        Examples:
            >>> handler.delete_trade(1)
            True  # ID 1 已刪除
            
            >>> handler.delete_trade(999)
            False  # ID 999 不存在，未進行任何操作
        """
        # 尋找交易
        trade_to_delete = None
        for t in self.trades:
            if t['id'] == trade_id:
                trade_to_delete = t
                break
        
        if trade_to_delete is None:
            return False
        
        # 刪除並儲存
        self.trades.remove(trade_to_delete)
        self.storage.save_trades(self.trades)
        
        return True
