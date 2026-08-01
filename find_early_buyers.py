"""
find_early_buyers.py
For each candidate pool, pull its trade history and find the earliest N
unique buyer wallets. Also keeps the full chronological swap list so
Stage 4 can compute forward returns from real executed prices, not an
external candle API.

Coverage caveat: Helius pages newest-first, so the pulled window is the
most recent slice of the pool's life, not its full history. "Early buyer"
therefore means earliest-in-window; the window covered is recorded per
pool so the final report can say so honestly. Paging is adaptive because
dust-spam bots (seen live: hundreds of 4-lamport trades per minute
painting the tape) can compress a fixed page count into seconds of
coverage -- too short to backtest any holding horizon.
"""
import json

import status
from helius_client import HeliusAuthError, get_all_transactions, parse_swap

EARLY_BUYER_WINDOW = 30
MAX_PAGES = 20                    # hard cap on Helius pages per pool
TARGET_SPAN_HOURS = 6             # stop paging once the window covers this much
MIN_BUY_SOL = 0.01                # a 4-lamport dust-bot "buy" is tape-painting,
                                  # not a conviction entry; don't qualify it


def process_pool(pair_address, token_mint=None, max_pages=MAX_PAGES):
    raw_txs = get_all_transactions(pair_address, max_pages=max_pages,
                                   target_span_seconds=TARGET_SPAN_HOURS * 3600)
    swaps = sorted([s for s in (parse_swap(tx, pool_address=pair_address)
                                for tx in raw_txs) if s],
                   key=lambda s: s["timestamp"])
    # Multi-hop router txs through this pool can parse to some other token;
    # keep only swaps of the candidate token when the mint is known.
    if token_mint:
        swaps = [s for s in swaps if s["token_mint"] == token_mint]
    buys = [s for s in swaps
            if s["direction"] == "buy" and s["sol_amount"] >= MIN_BUY_SOL]
    seen, early_buyers = set(), []
    for s in buys:
        if s["wallet"] in seen:
            continue
        seen.add(s["wallet"])
        early_buyers.append(s)
        if len(early_buyers) >= EARLY_BUYER_WINDOW:
            break
    return {
        "pair_address": pair_address,
        "n_raw_txs": len(raw_txs),
        "window_start_ts": swaps[0]["timestamp"] if swaps else None,
        "window_end_ts": swaps[-1]["timestamp"] if swaps else None,
        "all_swaps_chronological": swaps,
        "early_buyers": early_buyers,
    }


def run():
    with open("data/candidates.json") as f:
        candidates = json.load(f)
    status.update(stage=2, stage_name="early_buyers")
    status.event(f"stage 2: pulling trade history for {len(candidates)} pools")
    results = []
    for c in candidates:
        print(f"Pulling {c['token_symbol']} ({c['pair_address']})...")
        status.update(activity=f"scanning pool {c['token_symbol']}",
                      scan_target=c["pair_address"],
                      scan_symbol=c["token_symbol"],
                      scan_source="helius v0/addresses/{pool}/transactions",
                      scan_page=0, scan_window_h=0, scan_txs_fetched=0)
        try:
            activity = process_pool(c["pair_address"], token_mint=c["token_address"])
        except HeliusAuthError:
            # a rejected key fails every pool identically; abort the run
            # instead of producing an empty-but-plausible-looking result
            raise
        except Exception as e:
            print(f"  FAILED: {e}")
            status.event(f"stage 2: {c['token_symbol']} FAILED: {e}")
            continue
        activity["token_symbol"] = c["token_symbol"]
        results.append(activity)
        hours = ((activity["window_end_ts"] or 0) - (activity["window_start_ts"] or 0)) / 3600
        print(f"  {activity['n_raw_txs']} raw txs -> {len(activity['all_swaps_chronological'])} swaps "
              f"over {hours:.1f}h, {len(activity['early_buyers'])} early buyers")
        status.event(f"stage 2: {c['token_symbol']}: {activity['n_raw_txs']} txs, "
                     f"{hours:.1f}h window, {len(activity['early_buyers'])} early buyers")
    with open("data/pool_activity.json", "w") as f:
        json.dump(results, f, indent=2)
    status.update(activity=f"stage 2 done: {len(results)} pools scanned")
    return results


if __name__ == "__main__":
    run()
