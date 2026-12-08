"""Read-only TickerAll REST adapter for Exness and Deriv MT5 demo sessions."""
import requests
import pandas as pd

BASE = "https://api.tickerall.com"

class TickerAllAdapter:
    def __init__(self, settings):
        self.s = settings
        if not settings.tickerall_key:
            raise RuntimeError("Set TICKERALL_API_KEY in .env")
        self.http = requests.Session()
        self.http.headers.update({"Authorization": "Bearer " + settings.tickerall_key})
        self.accounts = {}

    def _request(self, method, path, **kwargs):
        r = self.http.request(method, BASE + path, timeout=25, **kwargs)
        r.raise_for_status()
        return r.json() if r.content else {}

    def connect(self):
        profiles = [
            ("exness", self.s.exness_server, self.s.exness_login, self.s.exness_password),
            ("deriv", self.s.deriv_server, self.s.deriv_login, self.s.deriv_password),
        ]
        for name, server, login, password in profiles:
            if not all((server, login, password)):
                continue
            data = self._request("POST", "/v1/sessions", json={
                "broker": "mt5", "server": server, "account": login,
                "password": password, "terminalType": "MOBILE",
            })
            account_id = data.get("accountId")
            if not account_id:
                raise RuntimeError(f"{name}: TickerAll did not return accountId")
            if data.get("isDemo") is not True:
                try:
                    self._request("DELETE", f"/v1/sessions/{account_id}")
                finally:
                    raise RuntimeError(f"{name}: non-demo account refused; use a demo account")
            self.accounts[name] = account_id
        if not self.accounts:
            raise RuntimeError("Configure at least one demo broker session in .env")
        return self.accounts.copy()

    def symbols(self, account_id):
        data = self._request("GET", f"/v1/accounts/{account_id}/symbols")
        symbols = data.get("symbols")
        if not isinstance(symbols, list) or not symbols:
            raise RuntimeError("TickerAll symbol catalog unavailable/empty")
        if self.s.watchlist.strip() != "*":
            wanted = {v.strip() for v in self.s.watchlist.split(",") if v.strip()}
            symbols = [v for v in symbols if v in wanted]
        return symbols

    def specs(self, account_id):
        data = self._request("GET", f"/v1/accounts/{account_id}/symbol-specs")
        return {x["name"]: x for x in data.get("specs", []) if x.get("name")}

    def rates(self, account_id, symbol, timeframe, count):
        hours = {"M5": 72, "M15": 216, "H1": 720}.get(timeframe)
        if hours is None:
            raise ValueError("Unsupported timeframe")
        data = self._request("GET", f"/v1/accounts/{account_id}/candles",
                             params={"symbol": symbol, "timeframe": timeframe, "hours": hours})
        frame = pd.DataFrame(data.get("candles", []))
        if frame.empty:
            return None
        frame = frame.rename(columns={"tickVolume": "volume"})
        if "volume" not in frame:
            frame["volume"] = 0
        # Exclude the current/forming bar; analyze closed candles only.
        return frame.iloc[:-1].reset_index(drop=True) if len(frame) > 1 else None

    def quote(self, account_id, symbol, spec):
        data = self._request("GET", f"/v1/accounts/{account_id}/symbols/{symbol}/quote")
        point, bid, ask = spec.get("point"), data.get("bid"), data.get("ask")
        if bid is None or ask is None or not point:
            return None
        return {
            "spread_points": (ask - bid) / point, "bid": bid, "ask": ask, "point": point,
            "tick_size": spec.get("tickSize"), "tick_value_account": spec.get("tickValueAccount"),
            "volume_min": spec.get("volumeMin"), "volume_max": spec.get("volumeMax"),
            "volume_step": spec.get("volumeStep"), "spec_source": spec.get("specSource"),
        }

    def close(self):
        for account_id in self.accounts.values():
            try:
                self._request("DELETE", f"/v1/sessions/{account_id}")
            except requests.RequestException:
                pass
        self.accounts.clear()
