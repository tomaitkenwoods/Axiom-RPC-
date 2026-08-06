"""
helius_client.py

Client for Helius Enhanced Transactions API + swap parser.

parse_swap() was verified against live responses on 2026-08-01 (see
verify_schema.py and README). Field names match the documented schema
(type == "SWAP", tokenTransfers, nativeTransfers, feePayer), but two
semantics differ from the original draft, both confirmed on real data:

1. For AMM swaps (e.g. PUMP_AMM) the SOL leg moves as WRAPPED SOL inside
   tokenTransfers; nativeTransfers carries only token-account rent
   (exactly 2039280 lamports) and wrap/unwrap shuffles. Summing
   nativeTransfers produces garbage prices.

2. Aggregator routes (TITAN, Jupiter, ...) pass the same wSOL/token
   amounts through intermediate accounts, so summing every transfer that
   touches the fee payer double-counts. The reliable frame is the POOL's:
   the swap's real legs are the transfers that touch the pool's accounts.
   parse_swap therefore takes the pool address and reads both legs from
   the pool's perspective.
"""
import os
import time

import requests

import status

def load_dotenv(path=".env"):
    """Minimal .env loader, deliberately not python-dotenv: it must accept
    the UTF-16-with-BOM files that PowerShell's `>` redirect writes on
    Windows, which python-dotenv rejects with UnicodeDecodeError."""
    if not os.path.exists(path):
        return
    with open(path, "rb") as f:
        raw = f.read()
    text = ""
    for enc in ("utf-8-sig", "utf-16", "latin-1"):
        try:
            decoded = raw.decode(enc)
        except UnicodeError:
            continue
        # a "successful" decode of the wrong encoding leaves NUL bytes
        # (e.g. UTF-16 bytes read as UTF-8), which os.environ rejects
        if "\x00" not in decoded:
            text = decoded
            break
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_dotenv()

HELIUS_API_KEY = os.environ.get("HELIUS_API_KEY")
if not HELIUS_API_KEY or "your_real_key" in HELIUS_API_KEY:
    raise RuntimeError(
        "HELIUS_API_KEY is not set (or still the placeholder). Get a free "
        "key at https://dashboard.helius.dev, then put it in a .env file "
        "next to this script:  HELIUS_API_KEY=<your key>")


class HeliusAuthError(RuntimeError):
    """The API key was rejected -- no point continuing with other pools."""
HELIUS_BASE_URL = "https://api.helius.xyz"
SOL_MINT = "So11111111111111111111111111111111111111112"
RENT_EXEMPT_TOKEN_ACCOUNT_LAMPORTS = 2_039_280


def get_address_transactions(address, limit=100, before=None, max_retries=3):
    url = f"{HELIUS_BASE_URL}/v0/addresses/{address}/transactions"
    params = {"api-key": HELIUS_API_KEY, "limit": limit}
    if before:
        params["before"] = before
    status.counter("helius_calls")
    status.update(last_helius_address=address)
    for attempt in range(max_retries):
        resp = requests.get(url, params=params, timeout=30)
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code == 429:
            status.counter("helius_429_retries")
            time.sleep(2 ** attempt)
            continue
        if resp.status_code in (401, 403):
            raise HeliusAuthError(
                f"Helius rejected the API key (HTTP {resp.status_code}). "
                "Check that .env contains your real key from "
                "https://dashboard.helius.dev")
        raise RuntimeError(f"Helius error {resp.status_code}: {resp.text[:500]}")
    raise RuntimeError(f"Rate-limited repeatedly for {address}")


def get_all_transactions(address, max_pages=5, page_size=100, target_span_seconds=None):
    """Pages newest-first. If target_span_seconds is set, keeps paging (up to
    max_pages) only until the fetched window spans that much time -- dust-bot
    spam can pack hundreds of transactions into seconds, so a fixed page count
    alone can yield a window too short to backtest any holding horizon."""
    all_txs, before = [], None
    for page in range(max_pages):
        batch = get_address_transactions(address, limit=page_size, before=before)
        if not batch:
            break
        all_txs.extend(batch)
        before = batch[-1].get("signature")
        stamps = [t.get("timestamp") for t in all_txs if t.get("timestamp")]
        span = (max(stamps) - min(stamps)) if stamps else 0
        status.update(scan_page=page + 1, scan_pages_max=max_pages,
                      scan_window_h=round(span / 3600, 2),
                      scan_txs_fetched=len(all_txs))
        if target_span_seconds is not None and span >= target_span_seconds:
            break
        time.sleep(0.3)
    return all_txs


def parse_swap(tx, pool_address=None):
    """Parse one Enhanced-API transaction into a normalized swap.

    With pool_address (the pipeline's mode): both legs are read from the
    pool's own transfers, so router pass-throughs and wrap/unwrap tricks
    can't distort amounts. Token OUT of pool = trader bought; token INTO
    pool = trader sold; the SOL leg is the largest wSOL transfer on the
    pool side (small protocol-fee transfers also touch the pool).

    Without pool_address (ad-hoc probing): falls back to the fee payer's
    NET wSOL flow, which at least cannot double-count pass-throughs.
    """
    if tx.get("type") != "SWAP" or tx.get("transactionError"):
        return None
    fee_payer = tx.get("feePayer")
    transfers = tx.get("tokenTransfers", [])
    if not transfers:
        return None

    if pool_address:
        touching = [t for t in transfers
                    if pool_address in (t.get("fromUserAccount"), t.get("toUserAccount"))]
        non_sol = [t for t in touching
                   if t.get("mint") != SOL_MINT and t.get("tokenAmount")]
        wsol = [t for t in touching
                if t.get("mint") == SOL_MINT and t.get("tokenAmount")]
        if not non_sol:
            return None
        token_leg = max(non_sol, key=lambda t: t["tokenAmount"])
        if token_leg.get("fromUserAccount") == pool_address:
            direction = "buy"
        elif token_leg.get("toUserAccount") == pool_address:
            direction = "sell"
        else:
            return None
        if wsol:
            sol_leg = max(wsol, key=lambda t: t["tokenAmount"])
            # a real swap moves SOL opposite to the token; anything else
            # (liquidity ops mislabeled SWAP, etc.) is not priceable
            sol_in = sol_leg.get("toUserAccount") == pool_address
            if (direction == "buy") != sol_in:
                return None
            sol_amount = sol_leg["tokenAmount"]
        else:
            # native-SOL venues: largest non-rent native transfer touching the pool
            native = [n.get("amount", 0) for n in tx.get("nativeTransfers", [])
                      if pool_address in (n.get("fromUserAccount"), n.get("toUserAccount"))
                      and n.get("amount", 0) != RENT_EXEMPT_TOKEN_ACCOUNT_LAMPORTS]
            sol_amount = max(native, default=0) / 1e9
        token_amount = token_leg["tokenAmount"]
        token_mint = token_leg.get("mint")
    else:
        non_sol = [t for t in transfers
                   if t.get("mint") != SOL_MINT and t.get("tokenAmount")]
        if not non_sol:
            return None
        involving_fp = [t for t in non_sol
                        if fee_payer in (t.get("fromUserAccount"), t.get("toUserAccount"))]
        token_leg = max(involving_fp or non_sol, key=lambda t: t["tokenAmount"])
        if token_leg.get("toUserAccount") == fee_payer:
            direction = "buy"
        elif token_leg.get("fromUserAccount") == fee_payer:
            direction = "sell"
        else:
            direction = None
        wsol_in = sum(t["tokenAmount"] for t in transfers
                      if t.get("mint") == SOL_MINT and t.get("tokenAmount")
                      and t.get("toUserAccount") == fee_payer)
        wsol_out = sum(t["tokenAmount"] for t in transfers
                       if t.get("mint") == SOL_MINT and t.get("tokenAmount")
                       and t.get("fromUserAccount") == fee_payer)
        sol_amount = abs(wsol_in - wsol_out)
        if sol_amount == 0:
            wsol_all = [t["tokenAmount"] for t in transfers
                        if t.get("mint") == SOL_MINT and t.get("tokenAmount")]
            if wsol_all:
                sol_amount = max(wsol_all)
            else:
                native_fp = [n.get("amount", 0) for n in tx.get("nativeTransfers", [])
                             if fee_payer in (n.get("fromUserAccount"), n.get("toUserAccount"))
                             and n.get("amount", 0) != RENT_EXEMPT_TOKEN_ACCOUNT_LAMPORTS]
                sol_amount = max(native_fp, default=0) / 1e9
        token_amount = token_leg["tokenAmount"]
        token_mint = token_leg.get("mint")

    implied_price = (sol_amount / token_amount) if (token_amount and sol_amount > 0) else None
    return {
        "signature": tx.get("signature"),
        "timestamp": tx.get("timestamp"),
        "wallet": fee_payer,
        "direction": direction,
        "token_amount": token_amount,
        "token_mint": token_mint,
        "sol_amount": sol_amount,
        "implied_price_sol": implied_price,
    }
