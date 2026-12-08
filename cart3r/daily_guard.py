"""Persistent UTC-day equity baseline. A first-ever run starts its baseline at startup."""
import sqlite3
from pathlib import Path
from datetime import datetime, timezone

class DailyEquityGuard:
    def __init__(self, path="state/risk_state.sqlite3"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(self.path) as db:
            db.execute("""CREATE TABLE IF NOT EXISTS daily_baseline (
                account_id TEXT NOT NULL, utc_date TEXT NOT NULL,
                starting_equity REAL NOT NULL,
                PRIMARY KEY(account_id, utc_date))""")

    def drawdown_fraction(self, account_id, equity):
        if equity is None or equity <= 0:
            return None
        day = datetime.now(timezone.utc).date().isoformat()
        with sqlite3.connect(self.path) as db:
            row = db.execute("SELECT starting_equity FROM daily_baseline WHERE account_id=? AND utc_date=?",
                             (account_id, day)).fetchone()
            if row is None:
                db.execute("INSERT INTO daily_baseline VALUES (?, ?, ?)", (account_id, day, equity))
                return 0.0
            start = float(row[0])
        if start <= 0:
            return None
        return max(0.0, (start - equity) / start)
