"""
cross_reference.py
The actual test of "smart" vs "lucky once": find wallets that appear as
an early buyer in 2+ DIFFERENT candidate pools.
"""
import json
from collections import defaultdict

import status

MIN_REPEAT_COUNT = 2


def run():
    status.update(stage=3, stage_name="cross_reference",
                  activity="cross-referencing early buyers",
                  scan_target=None, scan_symbol=None)
    with open("data/pool_activity.json") as f:
        pool_activity = json.load(f)
    appearances = defaultdict(list)
    for pool in pool_activity:
        for b in pool["early_buyers"]:
            appearances[b["wallet"]].append({
                "pair_address": pool["pair_address"],
                "token_symbol": pool["token_symbol"],
                "timestamp": b["timestamp"],
                "sol_amount": b["sol_amount"],
                "implied_price_sol": b["implied_price_sol"],
            })
    repeat_wallets = {w: e for w, e in appearances.items() if len(e) >= MIN_REPEAT_COUNT}
    with open("data/repeat_wallets.json", "w") as f:
        json.dump(repeat_wallets, f, indent=2)
    print(f"Found {len(repeat_wallets)} repeat-early-buyer wallets "
          f"(out of {len(appearances)} unique early buyers)")
    status.update(activity=f"stage 3 done: {len(repeat_wallets)} repeat wallets")
    status.event(f"stage 3 done: {len(repeat_wallets)} repeat wallets "
                 f"/ {len(appearances)} unique early buyers")
    if not repeat_wallets:
        print("None found -- with a small candidate pool this is an honest null "
              "on a small sample, not evidence the idea is dead. Widen "
              "MAX_CANDIDATES and re-run on a different day before concluding anything.")
    return repeat_wallets


if __name__ == "__main__":
    run()
