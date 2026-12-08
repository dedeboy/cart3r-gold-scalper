from dataclasses import dataclass
from .indicators import enrich
@dataclass
class Signal:
    symbol:str; action:str; score:int; entry:float; stop_loss:float; take_profit:float; reasons:list
def evaluate(symbol,m5,m15=None,h1=None):
    x=enrich(m5).dropna()
    if len(x)<210: return Signal(symbol,"HOLD",0,0,0,0,["Insufficient M5 history"])
    r=x.iloc[-1]; entry=float(r.close); atr=float(r.atr)
    if atr<=0: return Signal(symbol,"HOLD",0,entry,0,0,["Invalid ATR"])
    bull=r.ema9>r.ema21>r.ema50 and r.macd>r.macd_signal and 50<r.rsi<72
    bear=r.ema9<r.ema21<r.ema50 and r.macd<r.macd_signal and 28<r.rsi<50
    if not (bull or bear): return Signal(symbol,"HOLD",0,entry,0,0,["Trend/momentum not aligned"])
    action="BUY" if bull else "SELL"; score=65
    reasons=["M5 EMA alignment","MACD confirmation","RSI momentum"]
    for frame,label in ((m15,"M15"),(h1,"H1")):
        if frame is None or len(frame)<60: continue
        q=enrich(frame).iloc[-1]; aligned=q.ema9>q.ema21 if action=="BUY" else q.ema9<q.ema21
        score+=15 if aligned else -20; reasons.append(f"{label} {'agrees' if aligned else 'conflicts'}")
    direction=1 if action=="BUY" else -1
    return Signal(symbol,action if score>=75 else "HOLD",max(0,min(100,score)),entry,entry-direction*1.5*atr,entry+direction*2*atr,reasons)
