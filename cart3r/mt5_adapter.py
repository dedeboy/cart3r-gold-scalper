class MT5Adapter:
    """Read-only Windows adapter for the currently logged-in Exness/Deriv MT5 terminal."""
    def __init__(self,s):
        try: import MetaTrader5 as mt5
        except ImportError as e: raise RuntimeError("MT5 Python integration requires Windows + desktop MT5.") from e
        self.mt5=mt5;self.s=s
    def connect(self):
        if not self.mt5.initialize(path=self.s.mt5_path or None): raise RuntimeError(self.mt5.last_error())
        return self.mt5.account_info()
    def symbols(self):
        all_symbols=self.mt5.symbols_get()
        if all_symbols is None: raise RuntimeError(self.mt5.last_error())
        wanted=None if self.s.watchlist.strip()=="*" else set(self.s.watchlist.split(","))
        found=[]
        for item in all_symbols:
            if wanted is not None and item.name not in wanted: continue
            info=self.mt5.symbol_info(item.name)
            if info and (info.visible or self.mt5.symbol_select(item.name,True)): found.append(item.name)
        return found
    def rates(self,symbol,tf,count):
        import pandas as pd
        table={"M5":self.mt5.TIMEFRAME_M5,"M15":self.mt5.TIMEFRAME_M15,"H1":self.mt5.TIMEFRAME_H1}
        raw=self.mt5.copy_rates_from_pos(symbol,table[tf],0,count)
        return pd.DataFrame(raw) if raw is not None and len(raw) else None
    def quote(self,symbol):
        t=self.mt5.symbol_info_tick(symbol);i=self.mt5.symbol_info(symbol)
        if t is None or i is None or i.point<=0:return None
        return {"spread_points":(t.ask-t.bid)/i.point,"tick_size":i.trade_tick_size,"tick_value":i.trade_tick_value,"volume_min":i.volume_min,"volume_max":i.volume_max,"volume_step":i.volume_step}
    def close(self): self.mt5.shutdown()
