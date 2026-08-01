"""
dashboard.py

Local terminal-themed console for the backtest pipeline. Serves
dashboard.html at / and an aggregated live view of data/*.json at
/api/state. Stdlib only -- no extra dependencies.

Usage:
    python dashboard.py [port]        # default port 8787

Run it in one terminal, `python run_pipeline.py` in another; the console
shows the run's live stage, scan target, page progress and API telemetry
via data/status.json, plus every stage's on-disk output.
"""
import json
import os
import statistics as stats
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DATA_DIR = "data"
HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PORT = 8787

DATA_FILES = ["status.json", "candidates.json", "pool_activity.json",
              "repeat_wallets.json", "backtest_results.json"]


def _load(name):
    try:
        with open(os.path.join(DATA_DIR, name)) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def pipeline_config():
    """Scan sources + filter thresholds, read from the stage modules so the
    dashboard can never drift from what the pipeline actually does."""
    cfg = {}
    try:
        import discover_candidates as dc
        cfg["discovery"] = {
            "sources": dc.BOOSTS_URLS + [dc.PAIRS_URL_TMPL],
            "min_liquidity_usd": dc.MIN_LIQUIDITY_USD,
            "min_price_change_h24": dc.MIN_PRICE_CHANGE_H24,
            "max_candidates": dc.MAX_CANDIDATES,
        }
    except Exception:
        pass
    try:
        import find_early_buyers as fb
        cfg["scan"] = {
            "source": "api.helius.xyz/v0/addresses/{pool}/transactions",
            "early_buyer_window": fb.EARLY_BUYER_WINDOW,
            "min_buy_sol": fb.MIN_BUY_SOL,
            "max_pages": fb.MAX_PAGES,
            "target_span_hours": fb.TARGET_SPAN_HOURS,
        }
    except Exception:
        pass
    try:
        import backtest as bt
        cfg["backtest"] = {
            "round_trip_cost_pct": bt.ROUND_TRIP_COST_PCT,
            "lag_seconds": bt.LAG_SECONDS,
            "hold_windows_minutes": bt.HOLD_WINDOWS_MINUTES,
            "min_notional_sol": bt.MIN_NOTIONAL_SOL,
        }
    except Exception:
        pass
    return cfg


CONFIG = pipeline_config()


def build_state():
    state = {
        "server_time": time.time(),
        "config": CONFIG,
        "status": _load("status.json") or {},
        "candidates": _load("candidates.json") or [],
    }

    pools = []
    for p in _load("pool_activity.json") or []:
        swaps = p.get("all_swaps_chronological", [])
        real = [s for s in swaps if (s.get("sol_amount") or 0) >= 0.001]
        pools.append({
            "token_symbol": p.get("token_symbol"),
            "pair_address": p.get("pair_address"),
            "n_raw_txs": p.get("n_raw_txs"),
            "n_swaps": len(swaps),
            "n_real": len(real),
            "n_dust": len(swaps) - len(real),
            "buys": sum(1 for s in swaps if s.get("direction") == "buy"),
            "sells": sum(1 for s in swaps if s.get("direction") == "sell"),
            "window_start_ts": p.get("window_start_ts"),
            "window_end_ts": p.get("window_end_ts"),
            "early_buyers": len(p.get("early_buyers", [])),
            "last_real_price": real[-1].get("implied_price_sol") if real else None,
        })
    state["pools"] = pools

    state["repeat_wallets"] = [
        {"wallet": w, "n_pools": len(entries), "entries": entries}
        for w, entries in (_load("repeat_wallets.json") or {}).items()
    ]

    results = _load("backtest_results.json") or []
    summary = []
    for hold in sorted({r["hold_minutes"] for r in results}):
        sub = [r["net_return_pct"] for r in results if r["hold_minutes"] == hold]
        summary.append({
            "hold": hold,
            "n": len(sub),
            "mean": stats.mean(sub),
            "median": stats.median(sub),
            "win_rate": sum(1 for x in sub if x > 0) / len(sub) * 100,
            "worst": min(sub),
            "best": max(sub),
        })
    state["backtest"] = {"n": len(results), "summary": summary, "instances": results}

    files = {}
    for name in DATA_FILES:
        path = os.path.join(DATA_DIR, name)
        try:
            st = os.stat(path)
            files[name] = {"size": st.st_size, "mtime": st.st_mtime}
        except OSError:
            files[name] = None
    state["files"] = files
    return state


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] in ("/", "/index.html"):
            with open(os.path.join(HERE, "dashboard.html"), "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif self.path.split("?")[0] == "/api/state":
            body = json.dumps(build_state()).encode()
            self._send(200, body, "application/json")
        else:
            self._send(404, b"not found", "text/plain")

    def log_message(self, *args):
        pass  # keep the terminal quiet; the dashboard is the log


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PORT
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"dashboard: http://127.0.0.1:{port}  (ctrl-c to stop)")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
