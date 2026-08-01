"""
backtest.py
For every repeat-wallet entry, find the price shortly AFTER their buy
(realistic reaction lag, not their exact price) and the price at several
holding horizons later, using REAL executed trades from Stage 2 -- not an
external candle feed. Net out realistic round-trip costs.
"""
import json
import statistics as stats

import status

ROUND_TRIP_COST_PCT = 1.75   # Axiom fee tiers run 0.75-0.95% per side -- CHECK against your actual tier
LAG_SECONDS = 30             # realistic time to notice + copy a wallet's entry
HOLD_WINDOWS_MINUTES = [15, 60, 240]
MIN_NOTIONAL_SOL = 0.001     # dust trades give absurd implied prices; keep them out of the price series


def price_after(swaps, entry_ts, lag_seconds, hold_minutes):
    target_entry = entry_ts + lag_seconds
    target_exit = target_entry + hold_minutes * 60
    priced = [s for s in swaps
              if s["implied_price_sol"] and s["sol_amount"] >= MIN_NOTIONAL_SOL]

    def closest(t):
        c = [s for s in priced if s["timestamp"] >= t]
        return c[0]["implied_price_sol"] if c else None

    return closest(target_entry), closest(target_exit)


def run():
    status.update(stage=4, stage_name="backtest",
                  activity="computing copy-trade returns")
    with open("data/repeat_wallets.json") as f:
        repeat_wallets = json.load(f)
    with open("data/pool_activity.json") as f:
        pool_activity = json.load(f)
    swaps_by_pool = {p["pair_address"]: p["all_swaps_chronological"] for p in pool_activity}

    results = []
    for wallet, entries in repeat_wallets.items():
        for entry in entries:
            swaps = swaps_by_pool.get(entry["pair_address"])
            if not swaps:
                continue
            for hold_min in HOLD_WINDOWS_MINUTES:
                entry_p, exit_p = price_after(swaps, entry["timestamp"], LAG_SECONDS, hold_min)
                if entry_p is None or exit_p is None:
                    continue
                raw_return = (exit_p - entry_p) / entry_p * 100
                results.append({
                    "wallet": wallet,
                    "token_symbol": entry["token_symbol"],
                    "hold_minutes": hold_min,
                    "raw_return_pct": raw_return,
                    "net_return_pct": raw_return - ROUND_TRIP_COST_PCT,
                })

    if not results:
        print("No backtestable trades -- widen the candidate sample before concluding anything.")
        status.update(activity="stage 4 done: no backtestable trades")
        status.event("stage 4 done: no backtestable trades")
        return

    print(f"{len(results)} copy-trade instances (cost assumption: {ROUND_TRIP_COST_PCT}% round trip)\n")
    for hold_min in HOLD_WINDOWS_MINUTES:
        subset = [r["net_return_pct"] for r in results if r["hold_minutes"] == hold_min]
        if not subset:
            continue
        win_rate = sum(1 for x in subset if x > 0) / len(subset) * 100
        print(f"Hold {hold_min}min: n={len(subset)} mean={stats.mean(subset):+.2f}% "
              f"median={stats.median(subset):+.2f}% win_rate={win_rate:.0f}%")
        if len(subset) > 1:
            print(f"  worst={min(subset):+.2f}% best={max(subset):+.2f}%")

    with open("data/backtest_results.json", "w") as f:
        json.dump(results, f, indent=2)
    status.update(activity=f"stage 4 done: {len(results)} instances")
    status.event(f"stage 4 done: {len(results)} copy-trade instances")
    return results


if __name__ == "__main__":
    run()
