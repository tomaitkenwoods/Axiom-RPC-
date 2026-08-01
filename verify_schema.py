"""
verify_schema.py

Stage 0: hit the Helius Enhanced Transactions API once and print the raw
response, so the parsing assumptions in helius_client.parse_swap() can be
re-checked against real data at any time. Run this before trusting a fresh
pipeline run if the API may have changed.
"""
import json

from helius_client import get_address_transactions, parse_swap, SOL_MINT


def main():
    txs = get_address_transactions(SOL_MINT, limit=3)
    print(json.dumps(txs, indent=2)[:8000])
    print("\n--- parse_swap() on each ---")
    for tx in txs:
        print(json.dumps(parse_swap(tx), indent=2))


if __name__ == "__main__":
    main()
