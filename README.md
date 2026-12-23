# Solana "smart money" copy-trading backtest

**A test of a popular trading idea: find the wallets that buy early into
several unrelated Solana memecoin pumps, then copy them. Across three runs and
112 copied trades, copying them did not pay.**

## In plain terms

One early, profitable buy is luck. The same wallet doing it across unrelated
tokens, before the crowd, looks like skill. This project checks whether that
pattern exists and, separately, whether following it makes money after costs.

What it does, in four steps that each save their output so they can be checked:

1. Finds tokens that have just pumped.
2. Pulls each token's real trade history and lists its earliest genuine buyers.
3. Keeps the wallets that were early in two or more different tokens.
4. Backtests copying each of those entries 30 seconds late, at real executed
   prices, after a 1.75% round-trip cost.

What it found, from three runs in August 2026 ([RESULTS.md](RESULTS.md)):

- **The pattern exists.** Five or six repeat early buyers turned up in every
  run.
- **Copying them did not pay.** The third run used a different day and
  entirely different tokens. It lost money on average at all three holding
  periods tested: 15, 60 and 240 minutes.
- **The early promise did not survive.** In the first run, one holding period
  looked strongly profitable on five trades. It failed in both later runs.
- **The downside grew with the sample.** The worst single trade was -8% in the
  first run, -40% in the second and -96% in the third.

The verdict in RESULTS.md is a null: no edge after costs. It covers this
signal, this entry rule and a 30-second delay only. It is not a claim that
copy-trading never works.

Built with Claude Code as the coding assistant.

---

# Technical detail

## Setup

```
pip install -r requirements.txt
python run_pipeline.py
```

Before the first run, create a `.env` file (it's gitignored) containing:

```
HELIUS_API_KEY=your_real_key_here
```

Any text editor works, or from a shell:

- bash/zsh: `echo "HELIUS_API_KEY=your_key" > .env`
- PowerShell: `Set-Content .env "HELIUS_API_KEY=your_key"`

The only dependency is `requests`. The `.env` loader is built in and
tolerates UTF-8/UTF-16 with or without BOM — PowerShell's `>` redirect
writes UTF-16, which breaks python-dotenv, so this project deliberately
doesn't use it.

## Architecture: four stages, each output inspectable on disk

Every stage writes its result to `data/*.json` (gitignored) so each step
can be checked, not just trusted at the end.

| Stage | Script | Output |
|---|---|---|
| 1 | `discover_candidates.py` — boosted Solana tokens from DexScreener (both `top` and `latest` boost lists, deduped), filtered to ≥$20k displayed liquidity and ≥+50% 24h move | `data/candidates.json` |
| 2 | `find_early_buyers.py` — pool trade history via Helius, earliest 30 unique real-notional buyers per pool | `data/pool_activity.json` |
| 3 | `cross_reference.py` — wallets appearing as early buyers in ≥2 different pools | `data/repeat_wallets.json` |
| 4 | `backtest.py` — copy each repeat-wallet entry 30s late, hold 15/60/240 min, exit at real executed prices, net of 1.75% round-trip cost | `data/backtest_results.json` |

`verify_schema.py` (stage 0) prints a raw Helius response plus the parsed
form, so the parsing assumptions can be re-checked any time.

## Live dashboard

```
python dashboard.py            # http://127.0.0.1:8787 (or: python dashboard.py <port>)
python run_pipeline.py         # in another terminal
```

`dashboard.py` is a stdlib-only local server rendering a terminal-themed
console (`dashboard.html`) over the pipeline's on-disk state. Stages
heartbeat their progress into `data/status.json` via `status.py`; the
console polls `/api/state` (selectable 1s/2s/5s/10s/paused) and shows:

- **Pipeline** — active stage, live activity line, current scan target
  (symbol + pool address + endpoint), page progress and window span;
- **Telemetry** — Helius/DexScreener call counts, 429 retries, heartbeat
  age, size and age of every `data/*.json`;
- **Sources / filters** — the exact endpoints scanned and every threshold,
  imported from the stage modules so the panel can't drift from the code;
- **Stage outputs** — candidates, per-pool scan stats (with a ⚠ flag when
  >50% of a pool's prints are sub-0.001-SOL dust — the tape-painting
  signature), repeat wallets, backtest summary, per-instance net returns,
  and the run event log.

Read-only: the dashboard only renders `data/*.json`; it never calls
external APIs or triggers runs.

## What live verification against real data changed (2026-08-01)

The Helius Enhanced Transactions schema matched the documented field names
(`type == "SWAP"`, `tokenTransfers`, `nativeTransfers`, `feePayer`), but
two semantics differed from the draft parser, both confirmed on live
transactions — either one would have silently corrupted every downstream
number:

1. **The SOL leg of AMM swaps moves as wrapped SOL inside
   `tokenTransfers`.** `nativeTransfers` carries token-account rent
   (exactly 2,039,280 lamports) and wrap/unwrap shuffles. Summing
   `nativeTransfers`, as the draft did, produces garbage prices.

2. **Aggregator routes double-count from the user's perspective.** A TITAN
   sell was observed passing the same wSOL amount through an intermediate
   account, so summing every transfer touching the fee payer counted the
   SOL twice. The parser therefore reads both legs from the **pool's**
   perspective (`parse_swap(tx, pool_address=...)`): token out of pool =
   buy, token into pool = sell, SOL leg = largest wSOL transfer on the
   pool side. Router pass-throughs and unwrap tricks can't distort that.

### Tape-painting found on a live "boosted" token

Cross-checking parsed prices against DexScreener exposed why executed
prices — not displayed prices — are the only usable ground truth here. On
one boosted candidate, a bot was printing hundreds of ~2-lamport dust
trades per minute at exactly the DexScreener-displayed price (2.35e-6
SOL), while real buys and sells both cleared at ~4.4e-8 SOL — **~53x
lower** — consistent with the pool's actual on-chain reserves. The
displayed price and liquidity of a boosted token can be fabrications.
Consequences built into the pipeline:

- backtest prices come only from real executed trades with ≥0.001 SOL
  notional (`MIN_NOTIONAL_SOL`), so painted dust can't set entry/exit;
- "early buyer" requires ≥0.01 SOL (`MIN_BUY_SOL`) — a 2-lamport print is
  tape-painting, not a conviction entry;
- paging is adaptive (`TARGET_SPAN_HOURS`), because dust spam can compress
  a fixed page count into seconds of coverage.

## Known limitations (read before trusting any number)

- Helius pages newest-first, so "early buyer" means earliest **within the
  fetched window** (recorded per pool as `window_start_ts`/`window_end_ts`),
  not earliest in the token's life.
- One day's discovery run over a handful of pools is a pilot, not a
  conclusion. A null result on this sample is honest but weak evidence.
- `ROUND_TRIP_COST_PCT = 1.75%` reflects Axiom's 0.75–0.95% per-side fee
  tiers and must be checked against the actual tier; it does not model
  slippage on size.

## Reporting discipline

- Sample size before headline number.
- Mean AND median must both be positive — one outlier propping up an
  average isn't a strategy.
- Win rate matters as much as size.
- Report the worst case alongside the average.
- A clean null is a valid answer; do not loosen filters until something
  looks positive.

## Deliberately out of scope

No execution, no wallet keys, no live monitoring. This only answers
whether the idea survives contact with real historical data.
