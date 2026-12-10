"""TickerAll REST adapter using documented endpoints. Demo sessions only."""
import uuid
import requests
import pandas as pd

BASE = "https://api.tickerall.com"


class TickerAllAdapter:
    def __init__(self, settings):
        if not settings.tickerall_key:
            raise RuntimeError("Set TICKERALL_API_KEY in .env")
        self.s = settings
        self.http = requests.Session()
        self.http.headers.update({"Authorization": "Bearer " + settings.tickerall_key})
        self.accounts = {}

    def _request(self, method, path, **kwargs):
        response = self.http.request(method, BASE + path, timeout=30, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else {}

    def connect(self):
        profiles = [
            ("exness", self.s.exness_server, self.s.exness_login, self.s.exness_password),
            ("deriv", self.s.deriv_server, self.s.deriv_login, self.s.deriv_password),
        ]
        for name, server, login, password in profiles:
            if not all((server, login, password)):
                continue
            data = self._request("POST", "/v1/sessions", json={
                "broker": "mt5", "server": server, "account": login, "password": password,
                "terminalType": "MOBILE",
            })
            account_id = data.get("accountId")
            if not account_id:
                raise RuntimeError(f"{name}: session response omitted accountId")
            if data.get("isDemo") is not True:
                try:
                    self._request("DELETE", f"/v1/sessions/{account_id}")
                finally:
                    raise RuntimeError(f"{name}: refusing non-demo account")
            self.accounts[name] = account_id
        if not self.accounts:
            raise RuntimeError("Configure at least one Exness/Deriv demo account")
        for name, account_id in self.accounts.items():
            snap = self.account_snapshot(account_id)
            if snap.get("status") != "online" or snap.get("isDemo") is not True:
                raise RuntimeError(f"{name}: account is offline or not confirmed demo")
        return self.accounts.copy()

    def account_snapshot(self, account_id):
        return self._request("GET", f"/v1/accounts/{account_id}")

    def positions(self, account_id):
        data = self._request("GET", f"/v1/accounts/{account_id}/positions")
        rows = data.get("positions")
        if not isinstance(rows, list):
            raise RuntimeError("TickerAll positions response is invalid")
        return rows

    def modify_position_stop(self, account_id, ticket, stop_loss):
        if account_id not in self.accounts.values():
            raise RuntimeError("Unknown account id")
        if float(stop_loss) <= 0:
            raise ValueError("A protective stop must be positive; clearing stops is prohibited")
        return self._request(
            "PATCH", f"/v1/accounts/{account_id}/positions/{int(ticket)}",
            headers={"Idempotency-Key": str(uuid.uuid4())},
            json={"stopLoss": float(stop_loss)},
        )

    def symbols(self, account_id):
        data = self._request("GET", f"/v1/accounts/{account_id}/symbols")
        symbols = data.get("symbols")
        if not isinstance(symbols, list) or not symbols:
            raise RuntimeError("TickerAll returned no usable symbol catalog")
        if self.s.watchlist.strip() != "*":
            wanted = {s.strip() for s in self.s.watchlist.split(",") if s.strip()}
            symbols = [s for s in symbols if s in wanted]
        return symbols

    def specs(self, account_id):
        data = self._request("GET", f"/v1/accounts/{account_id}/symbol-specs")
        rows = data.get("specs")
        if not isinstance(rows, list):
            raise RuntimeError("TickerAll symbol-specs response is invalid")
        return {row["name"]: row for row in rows if row.get("name")}

    def rates(self, account_id, symbol, timeframe, count):
        hours = {"M5": 72, "M15": 216, "H1": 720}.get(timeframe)
        if hours is None:
            raise ValueError(f"Unsupported timeframe: {timeframe}")
        data = self._request("GET", f"/v1/accounts/{account_id}/candles",
                             params={"symbol": symbol, "timeframe": timeframe, "hours": hours})
        rows = data.get("candles")
        if not isinstance(rows, list) or not rows:
            return None
        frame = pd.DataFrame(rows)
        needed = {"open", "high", "low", "close"}
        if not needed.issubset(frame.columns):
            raise RuntimeError(f"{symbol} {timeframe}: candle fields incomplete")
        frame["volume"] = frame.get("tickVolume", 0)
        frame = frame.iloc[:-1].tail(count).reset_index(drop=True)
        return frame if len(frame) else None

    def quote(self, account_id, symbol):
        return self._request("GET", f"/v1/accounts/{account_id}/symbols/{symbol}/quote")

    def place_market_order(self, account_id, symbol, side, volume, stop_loss, take_profit):
        if account_id not in self.accounts.values():
            raise RuntimeError("Unknown account id")
        return self._request("POST", f"/v1/accounts/{account_id}/orders",
            headers={"Idempotency-Key": str(uuid.uuid4())},
            json={"type": "market", "symbol": symbol, "side": side, "volume": volume,
                  "stopLoss": stop_loss, "takeProfit": take_profit, "comment": "CART3R-AI"})

    def close(self):
        for account_id in list(self.accounts.values()):
            try:
                self._request("DELETE", f"/v1/sessions/{account_id}")
            except requests.RequestException:
                pass
        self.accounts.clear()
