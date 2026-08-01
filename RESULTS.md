# Pilot run results — 2026-08-01

Two same-day runs. Pilot samples, not conclusions — but the second run
materially weakens the first run's one hopeful number (see bottom).

## Run 1 (morning)

## Sample

5 candidate pools passed the filters (LOOP, :p, DANNY, dolan, BOGE — all
PumpSwap). 130 unique real-notional early buyers; **5 wallets were early
in 2+ different pools** (two of them in 3 of 5 pools), with real entry
sizes (0.02–4.05 SOL). The repeat-early-buyer pattern exists and is
findable. Whether copying it pays is a separate question:

## Copy-trade backtest (30s lag, net of 1.75% round trip)

| Hold | n | mean | median | win rate | worst | best |
|---|---|---|---|---|---|---|
| 15 min | 12 | +1.64% | **−2.90%** | 42% | −15.97% | +64.30% |
| 60 min | 9 | +18.11% | **−4.92%** | 44% | −16.96% | +82.82% |
| 240 min | 5 | +32.84% | +24.71% | 80% | −7.99% | +67.49% |

## Honest read

- **15/60 min horizons fail.** Positive means are propped entirely by
  BOGE outliers; medians are negative and win rates below 50%. Remove
  the single best trade and both means go negative. Not investable on
  this evidence.
- **240 min looks good but cannot be trusted at n=5.** All five
  instances come from just two tokens (BOGE ×2, dolan ×3), and the
  240-min horizon was only computable for the two pools whose fetched
  windows were long enough — which are exactly the least dust-spammed,
  most organic markets in the sample. Entries within one token share the
  same pump, so this is effectively ~2 independent observations dressed
  up as 5.
- **Where the wins live is itself informative.** Profits concentrate in
  BOGE (900 txs over 7.3h — the one clearly organic market) and dolan;
  entries in the heavily tape-painted pools (LOOP, :p) and the
  short-window DANNY mostly lost. Consistent with the tape-painting
  finding in README: boosted-token "pumps" are frequently fabricated,
  and copying into a fabricated pump loses money.

## Verdict

Not a clean null, not a confirmation. The wallet signature (repeat early
buyers across unrelated tokens, real size) exists in the data. The edge
from copying them is **unproven**: the only horizon that passes the
mean-AND-median-positive test rests on ~2 independent token events.

## What would settle it

Re-run discovery on several different days to accumulate 30+ copy-trade
instances across 10+ independent tokens at the 240-min horizon, keeping
the current filters exactly as they are (no loosening to chase a
result). Add a filter that discards candidates whose displayed price
diverges from real executed prices (the tape-painting signature this
pipeline already detects) — on this sample that filter alone would have
avoided most of the losing entries.

---

## Run 2 (same day, ~5h later)

A second discovery pass found 9 candidates (WHEN, LOOP, UNTIE, Cog, :p,
OMEN, Tilly, dolan, BOGE — dolan and BOGE overlap run 1, so the two runs
are **not independent samples**). 239 unique early buyers, 6 repeat
wallets, 39 copy-trade instances:

| Hold | n | mean | median | win rate | worst | best |
|---|---|---|---|---|---|---|
| 15 min | 17 | **−7.95%** | **−3.71%** | 18% | −26.96% | +64.30% |
| 60 min | 11 | +6.08% | **−2.69%** | 45% | −45.29% | +82.82% |
| 240 min | 11 | +1.43% | **−12.92%** | 45% | −40.04% | +67.49% |

The 240-min horizon — the only bucket that passed mean-AND-median in
run 1 — collapsed once the sample widened beyond the two tokens that
drove it: n=5 → 11, mean +32.84% → +1.43%, median +24.71% → −12.92%,
win rate 80% → 45%, worst −7.99% → −40.04%. The best-case returns are
unchanged (the same BOGE outliers), which is exactly the signature of a
few lucky trades propping up an average.

## Updated verdict

With the sample roughly doubled, **no holding horizon passes the
mean-AND-median-positive test**. The repeat-early-buyer wallet pattern
remains real and findable, but the evidence now leans toward "no
copy-trade edge net of costs" for this strategy as specified. Not yet
conclusive — the runs share a day and two tokens — but the burden of
proof has shifted: it would take several independent days of positive
results to reopen the case, and per the discipline above, the filters
stay exactly as they are while collecting them.
