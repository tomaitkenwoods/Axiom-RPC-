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

## Interim verdict after run 2

With the sample roughly doubled, no holding horizon passes the
mean-AND-median-positive test. Not yet conclusive — the runs share a day
and two tokens — so the test needed a genuinely independent replication.

---

## Run 3 (2026-08-06, independent replication)

Run on a different machine, on a later day, and — critically — on a
**completely disjoint token set**: OMOJI, まる, PEEKO, WIZCAT, 2027,
CASHCAT, DYSON. No overlap with any token in runs 1–2, so this is the
first clean out-of-sample test. 199 unique early buyers, 6 repeat
wallets, 47 copy-trade instances:

| Hold | n | mean | median | win rate | worst | best |
|---|---|---|---|---|---|---|
| 15 min | 17 | **−6.79%** | **−1.25%** | 41% | −39.30% | +35.76% |
| 60 min | 17 | **−1.62%** | +6.88% | 71% | −51.74% | +48.44% |
| 240 min | 13 | **−5.79%** | **−0.41%** | 46% | **−96.14%** | +73.02% |

All three horizons fail on mean. Two features matter more than the
headline numbers:

**The 60-min bucket is a trap.** A 71% win rate with a *negative* mean is
severe negative skew — many small wins funding occasional −50% losses.
It is the exact mirror of run 1's failure mode (positive mean propped by
a few outliers), and it is why the mean-AND-median rule is stated as an
AND. Either statistic alone would have passed a bad strategy here.

**The tail got worse every time the sample grew.** Worst-case return by
run: −7.99% → −40.04% → **−96.14%**. That last one is a near-total loss
on a single position. A strategy whose downside keeps deepening as you
observe more of it has an unmeasured tail, not a small one.

## Final verdict: clean null

| Hold | pooled n | pooled mean | group A (runs 1+2, shared tokens) | group B (run 3, independent) |
|---|---|---|---|---|
| 15 min | 46 | −5.02% | −3.98% | −6.79% |
| 60 min | 37 | +5.47% | +11.49% | −1.62% |
| 240 min | 29 | +3.61% | +11.25% | −5.79% |

Across 112 copy-trade instances in three runs, **exactly one bucket in
one run ever passed the mean-AND-median-positive test** (run 1, 240 min,
n=5) — and it failed both later replications. Every positive pooled mean
that remains is carried entirely by group A, whose two runs share a day
and two tokens; the independent group is negative at all three horizons.

**The hypothesis is not supported.** Wallets that buy early into multiple
unrelated Solana memecoin pumps are real and findable (5–6 repeat wallets
per run, consistently), but copying them 30 seconds later produced no
cost-covering edge at any tested horizon. Same discipline that killed the
AVAX spread: this is a null, reported as a null, with the filters
untouched.

### What is NOT claimed

- Not "copy-trading never works" — only this specific signal, entry rule,
  lag, and horizon set, on boosted-token candidates.
- Not a statement about faster reaction times. A 30s lag was assumed;
  sub-second copying is a different (and unmeasured) strategy.
- Three runs is a real test, not a definitive one. But the burden of
  proof has flipped: the null is now the default, and reopening the case
  needs positive out-of-sample results, not looser filters.

### If pursued further

The one lead worth following is not a parameter tweak but the
tape-painting signature this pipeline already detects: in run 1 the
losses concentrated in pools whose displayed price diverged from real
executed prices. Filtering candidates on *price integrity* before
committing capital is a different hypothesis from "follow smart wallets,"
and it is the one the data actually pointed at.
