def validate_signal(s,spread,max_spread,score_floor,open_positions,max_positions,daily_loss,max_daily_loss):
    checks=[(s.action in ("BUY","SELL"),"No directional signal"),(s.score>=score_floor,"Score below threshold"),
    (0<=spread<=max_spread,"Spread too wide/invalid"),(open_positions is not None,"Account exposure unavailable"),
    (daily_loss is not None,"Daily P&L unavailable"),(open_positions is None or open_positions<max_positions,"Position ceiling reached"),
    (daily_loss is None or daily_loss<max_daily_loss,"Daily loss limit reached"),(min(s.entry,s.stop_loss,s.take_profit)>0,"Invalid prices")]
    for passed,reason in checks:
        if not passed:return False,reason
    return True,"Analysis gates passed"
def estimate_volume(equity,risk_fraction,stop_distance,tick_size,tick_value,vmin,vmax,step):
    if min(equity,risk_fraction,stop_distance,tick_size,tick_value,vmin,step)<=0 or vmax<vmin:
        raise ValueError("Invalid broker/risk metadata")
    loss_per_lot=stop_distance/tick_size*tick_value
    raw=equity*risk_fraction/loss_per_lot
    volume=(raw//step)*step
    if volume<vmin: raise ValueError("Risk-sized volume below broker minimum; reject trade")
    return round(min(volume,vmax),8)
