"""
discover_candidates.py
Pull currently-boosted Solana tokens from DexScreener (no key needed),
filter to ones with real liquidity and a real price move (to avoid
the illiquid-market trap), save candidates to data/candidates.json.
"""
import json
import os
import time

import requests

import status

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)

# Both boost lists, deduped: same quality filters, roughly double the
# candidate sample vs top/v1 alone.
BOOSTS_URLS = [
    "https://api.dexscreener.com/token-boosts/top/v1",
    "https://api.dexscreener.com/token-boosts/latest/v1",
]
PAIRS_URL_TMPL = "https://api.dexscreener.com/token-pairs/v1/{chain}/{token}"

MIN_LIQUIDITY_USD = 20_000     # filters out dead markets with no real trading
MIN_PRICE_CHANGE_H24 = 50      # percent
MAX_CANDIDATES = 15            # keep Helius call volume manageable on a free tier


def fetch_boosted_solana_tokens():
    seen, boosted = set(), []
    for url in BOOSTS_URLS:
        status.counter("dexscreener_calls")
        resp = requests.get(url, timeout=20)
        resp.raise_for_status()
        for b in resp.json():
            addr = b.get("tokenAddress")
            if b.get("chainId") == "solana" and addr and addr not in seen:
                seen.add(addr)
                boosted.append(b)
    return boosted


def fetch_pair_data(chain_id, token_address):
    url = PAIRS_URL_TMPL.format(chain=chain_id, token=token_address)
    status.counter("dexscreener_calls")
    resp = requests.get(url, timeout=20)
    if resp.status_code != 200:
        return None
    pairs = resp.json()
    if not pairs:
        return None
    return sorted(pairs, key=lambda p: (p.get("liquidity") or {}).get("usd", 0), reverse=True)[0]


def discover():
    status.update(stage=1, stage_name="discover",
                  activity="fetching DexScreener boost lists",
                  scan_target=None, scan_symbol=None)
    status.event("stage 1: discovery started")
    candidates = []
    boosted = fetch_boosted_solana_tokens()
    status.event(f"stage 1: {len(boosted)} unique boosted solana tokens")
    for i, b in enumerate(boosted):
        token_address = b.get("tokenAddress")
        if not token_address:
            continue
        status.update(activity=f"screening boosted token {i + 1}/{len(boosted)}",
                      scan_target=token_address,
                      scan_source="dexscreener token-pairs")
        pair = fetch_pair_data("solana", token_address)
        time.sleep(0.25)
        if not pair:
            continue
        liquidity = (pair.get("liquidity") or {}).get("usd", 0)
        price_change_h24 = (pair.get("priceChange") or {}).get("h24", 0)
        if liquidity < MIN_LIQUIDITY_USD or (price_change_h24 or 0) < MIN_PRICE_CHANGE_H24:
            continue
        candidates.append({
            "token_address": token_address,
            "token_symbol": (pair.get("baseToken") or {}).get("symbol"),
            "pair_address": pair.get("pairAddress"),
            "dex_id": pair.get("dexId"),
            "pair_created_at": pair.get("pairCreatedAt"),
            "liquidity_usd": liquidity,
            "price_change_h24": price_change_h24,
            "price_native": pair.get("priceNative"),  # SOL price for parser cross-check
        })
        if len(candidates) >= MAX_CANDIDATES:
            break
    with open(f"{DATA_DIR}/candidates.json", "w") as f:
        json.dump(candidates, f, indent=2)
    print(f"Saved {len(candidates)} candidates")
    status.update(activity=f"stage 1 done: {len(candidates)} candidates")
    status.event(f"stage 1 done: {len(candidates)} candidates passed filters")
    return candidates


if __name__ == "__main__":
    discover()
