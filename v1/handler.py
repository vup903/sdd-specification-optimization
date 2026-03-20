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
        
        Args:
            symbol: 交易標的代碼
            side: 交易方向（buy 或 sell）
            price: 成交價格
            qty: 成交數量
        
        Returns:
            成功訊息，包含新增記錄的 ID
        
        Raises:
            ValueError: 若參數無效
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
        
        Args:
            symbol: 要篩選的標的（選填）
        
        Returns:
            格式化的表格字符串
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
        
        Args:
            trade_id: 欲刪除的交易 ID
        
        Returns:
            True 若刪除成功，False 若 ID 不存在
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
