"""
run_pipeline.py
Run all four stages in order. Each stage writes its output to data/*.json
so every intermediate result can be inspected on disk.
"""
import discover_candidates
import find_early_buyers
import cross_reference
import backtest


def header(title):
    print(f"\n{'=' * 64}\n  {title}\n{'=' * 64}")


def main():
    header("STAGE 1 -- Discover candidate pumped tokens (DexScreener)")
    candidates = discover_candidates.discover()
    if not candidates:
        print("No candidates passed the filters today; nothing to test.")
        return

    header("STAGE 2 -- Pull pool trade history, find earliest buyers (Helius)")
    find_early_buyers.run()

    header("STAGE 3 -- Cross-reference repeat early buyers")
    repeat_wallets = cross_reference.run()
    if not repeat_wallets:
        return

    header("STAGE 4 -- Backtest copy-trading the repeat wallets")
    backtest.run()


if __name__ == "__main__":
    main()
