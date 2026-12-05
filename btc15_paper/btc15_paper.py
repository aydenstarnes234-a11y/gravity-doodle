#!/usr/bin/env python3
"""Paper-trading logger for BTC 15-minute up/down event contracts (as offered on Robinhood).

================================  PAPER ONLY  ================================
This program never places, changes or cancels an order. It has no credentials,
no order endpoints and no POST/PUT/DELETE code: every network call goes through
http_get(). It only records hypothetical picks and settles them on paper.
==============================================================================

DATA SOURCES (read this before trusting the numbers)

* Markets, quotes and the official settlement value come from Kalshi's public
  market-data API, series KXBTC15M. Robinhood's prediction-market contracts are
  Kalshi-listed, and Robinhood has no public API for them (its agent connector
  exposes no event-contract tools). Quotes shown inside the Robinhood app can
  differ slightly from the exchange order book recorded here.

* Settlement index: CF Benchmarks BRTI (Bitcoin Real Time Index). The market
  rules settle on the 60-second simple average of BRTI before the window close,
  compared with the 60-second average before the window open (target price).
  - settle_value is Kalshi's published `expiration_value` -- the OFFICIAL
    BRTI-derived settlement value. It is not an approximation. Picks are only
    settled once it exists; there is no fallback.
  - BRTI itself has no free public real-time feed (CF Benchmarks licenses it).
    spot_at_entry is therefore an APPROXIMATION: the median mid-price of public
    BTC-USD tickers from four BRTI constituent exchanges (Coinbase, Kraken,
    Bitstamp, Gemini). Every pick stores spot_source = 'APPROX_...' so this is
    never mistaken for BRTI. It is used only to make the pick, never to settle.

* Fees are an ESTIMATE (see FEE_* below): Kalshi's published taker-fee formula
  plus a per-contract broker commission. Check Robinhood's current fee schedule
  and adjust the constants; fee_usd is recorded per settlement.
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
import ssl
import statistics
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from decimal import ROUND_CEILING, Decimal
from pathlib import Path

KALSHI_API = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = "KXBTC15M"
DEFAULT_DB = Path(__file__).with_name("btc15_paper.db")

# Fee ESTIMATE. Kalshi taker fee: ceil_to_cent(0.07 * contracts * P * (1 - P)).
# Robinhood commission per contract. Both are assumptions -- verify and edit.
FEE_KALSHI_TAKER_RATE = Decimal("0.07")
FEE_BROKER_PER_CONTRACT = Decimal("0.01")

# APPROXIMATION of BRTI for spot_at_entry only. Not used for settlement.
SPOT_SOURCE_LABEL = "APPROX_median_mid_coinbase_kraken_bitstamp_gemini (NOT BRTI)"
SPOT_FEEDS = {
    "coinbase": ("https://api.exchange.coinbase.com/products/BTC-USD/ticker",
                 lambda j: (j["bid"], j["ask"])),
    "kraken": ("https://api.kraken.com/0/public/Ticker?pair=XBTUSD",
               lambda j: (j["result"]["XXBTZUSD"]["b"][0], j["result"]["XXBTZUSD"]["a"][0])),
    "bitstamp": ("https://www.bitstamp.net/api/v2/ticker/btcusd/",
                 lambda j: (j["bid"], j["ask"])),
    "gemini": ("https://api.gemini.com/v1/pubticker/btcusd",
               lambda j: (j["bid"], j["ask"])),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS markets (            -- one row per quote snapshot
    ticker            TEXT NOT NULL,
    target_price      TEXT,                     -- BRTI 60s avg at window open (official)
    window_start_utc  TEXT NOT NULL,
    window_end_utc    TEXT NOT NULL,
    quoted_yes_price  TEXT,                     -- best ask to buy YES (UP), $/contract
    quoted_no_price   TEXT,                     -- best ask to buy NO (DOWN), $/contract
    fetched_at_utc    TEXT NOT NULL,
    PRIMARY KEY (ticker, fetched_at_utc)
);
CREATE TABLE IF NOT EXISTS picks (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker            TEXT NOT NULL UNIQUE,     -- at most one paper pick per window
    side              TEXT NOT NULL CHECK (side IN ('UP', 'DOWN')),
    entry_price       TEXT NOT NULL,            -- quoted ask for that side at pick time
    spot_at_entry     TEXT,                     -- APPROXIMATION, see spot_source
    implied_prob      TEXT NOT NULL,            -- = entry_price (market-implied win prob)
    reason            TEXT NOT NULL,
    picked_at_utc     TEXT NOT NULL,
    stake_usd         TEXT NOT NULL,            -- contracts * entry_price
    contracts         INTEGER NOT NULL,
    spot_source       TEXT
);
CREATE TABLE IF NOT EXISTS settlements (
    pick_id           INTEGER PRIMARY KEY REFERENCES picks(id),
    settle_value      TEXT NOT NULL,            -- OFFICIAL BRTI 60s avg at close (Kalshi expiration_value)
    outcome           TEXT NOT NULL CHECK (outcome IN ('WIN', 'LOSS')),
    payout_usd        TEXT NOT NULL,            -- $1 per winning contract
    fee_usd           TEXT NOT NULL,            -- ESTIMATE
    net_pnl_usd       TEXT NOT NULL,            -- payout - stake - fee
    settled_at_utc    TEXT NOT NULL
);
"""

CENT = Decimal("0.01")


# --------------------------------------------------------------------------- network (GET only)

def _ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    bundle = Path("/root/.ccr/ca-bundle.crt")  # sandbox proxy CA, if present
    if bundle.exists():
        ctx.load_verify_locations(cafile=str(bundle))
    return ctx


_CTX = _ssl_context()


def http_get(url: str, retries: int = 3) -> dict:
    """The only network function in this file. GET, read-only."""
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "User-Agent": "btc15-paper-logger/1.0"})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(req, timeout=15, context=_CTX) as r:
                return json.load(r)
        except Exception:
            if attempt == retries:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def kalshi(path: str, **params) -> dict:
    qs = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    return http_get(f"{KALSHI_API}{path}" + (f"?{qs}" if qs else ""))


def approx_spot() -> tuple[Decimal | None, str]:
    """APPROXIMATION of BRTI: median mid across constituent-exchange public tickers."""
    mids, used = [], []
    for name, (url, parse) in SPOT_FEEDS.items():
        try:
            bid, ask = parse(http_get(url, retries=1))
            mids.append((Decimal(bid) + Decimal(ask)) / 2)
            used.append(name)
        except Exception as e:  # one dead feed is fine; it is recorded below
            print(f"  spot feed {name} failed: {e}", file=sys.stderr)
    if len(mids) < 2:
        return None, f"{SPOT_SOURCE_LABEL}; only {used} available -> not used"
    return Decimal(statistics.median(mids)).quantize(CENT), f"{SPOT_SOURCE_LABEL}; used={','.join(used)}"


# --------------------------------------------------------------------------- helpers

def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds").replace("+00:00", "Z")


def parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def dec(x) -> Decimal | None:
    return None if x in (None, "") else Decimal(str(x))


def estimate_fee(contracts: int, price: Decimal) -> Decimal:
    kalshi_fee = (FEE_KALSHI_TAKER_RATE * contracts * price * (1 - price)).quantize(CENT, ROUND_CEILING)
    return kalshi_fee + FEE_BROKER_PER_CONTRACT * contracts


def connect(db: Path) -> sqlite3.Connection:
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


# --------------------------------------------------------------------------- commands

def fetch_markets(con: sqlite3.Connection) -> list[dict]:
    """Snapshot every open BTC 15-minute market into `markets`."""
    ms = kalshi("/markets", series_ticker=SERIES, status="open", limit=20)["markets"]
    now = iso(utcnow())
    for m in ms:
        con.execute(
            "INSERT OR IGNORE INTO markets VALUES (?,?,?,?,?,?,?)",
            (m["ticker"], None if m.get("floor_strike") is None else str(m["floor_strike"]),
             m["open_time"], m["close_time"], m.get("yes_ask_dollars"), m.get("no_ask_dollars"), now))
    con.commit()
    return sorted(ms, key=lambda m: m["close_time"])


def pick(con: sqlite3.Connection, stake: Decimal, min_elapsed_min: float,
         forced_side: str | None = None) -> None:
    ms = fetch_markets(con)
    now = utcnow()
    live = [m for m in ms if parse_ts(m["open_time"]) <= now < parse_ts(m["close_time"])]
    if not live:
        print("no live BTC 15-minute window right now")
        return
    m = live[0]
    t = m["ticker"]
    if con.execute("SELECT 1 FROM picks WHERE ticker=?", (t,)).fetchone():
        return
    elapsed = (now - parse_ts(m["open_time"])).total_seconds() / 60
    if elapsed < min_elapsed_min:
        print(f"{t}: {elapsed:.1f} min into window, waiting until {min_elapsed_min} min")
        return
    target = dec(m.get("floor_strike"))
    if target is None:
        print(f"{t}: target price not published yet")
        return

    spot, spot_src = approx_spot()
    if forced_side:
        side, reason = forced_side, "manual"
    elif spot is None:
        print(f"{t}: no spot approximation available, skipping (no silent substitute)")
        return
    else:
        # Baseline strategy: side the approximate spot is currently on vs the target.
        side = "UP" if spot >= target else "DOWN"
        reason = (f"spot_vs_target: approx spot {spot} {'>=' if side == 'UP' else '<'} "
                  f"target {target} at {elapsed:.1f} min in")

    price = dec(m["yes_ask_dollars"] if side == "UP" else m["no_ask_dollars"])
    if price is None or price <= 0 or price >= 1:
        print(f"{t}: no usable {side} ask ({price}), skipping")
        return
    contracts = math.floor(stake / price)
    if contracts < 1:
        print(f"{t}: stake ${stake} buys no contracts at ${price}")
        return
    con.execute(
        """INSERT INTO picks (ticker, side, entry_price, spot_at_entry, implied_prob, reason,
                              picked_at_utc, stake_usd, contracts, spot_source)
           VALUES (?,?,?,?,?,?,?,?,?,?)""",
        (t, side, str(price), None if spot is None else str(spot), str(price), reason,
         iso(now), str((price * contracts).quantize(CENT)), contracts, spot_src))
    con.commit()
    print(f"PAPER PICK {t}: {side} x{contracts} @ ${price} "
          f"(implied {float(price):.0%}, stake ${price * contracts:.2f}) -- {reason}")


def settle(con: sqlite3.Connection) -> None:
    rows = con.execute(
        """SELECT p.* FROM picks p LEFT JOIN settlements s ON s.pick_id = p.id
           WHERE s.pick_id IS NULL""").fetchall()
    done = 0
    for p in rows:
        m = kalshi(f"/markets/{p['ticker']}")["market"]
        ev, target = dec(m.get("expiration_value")), dec(m.get("floor_strike"))
        if ev is None or target is None or not m.get("result"):
            continue  # official value not published yet: stay pending, never guess
        if m.get("strike_type") != "greater_or_equal":
            print(f"{p['ticker']}: unexpected strike_type {m.get('strike_type')}, left pending")
            continue
        up = ev >= target
        if ("yes" if up else "no") != m["result"]:
            print(f"{p['ticker']}: settle value {ev} vs target {target} disagrees with published "
                  f"result {m['result']!r}; left pending for manual review")
            continue
        win = up == (p["side"] == "UP")
        n = p["contracts"]
        payout = Decimal(n) if win else Decimal(0)
        fee = estimate_fee(n, Decimal(p["entry_price"]))
        net = payout - Decimal(p["stake_usd"]) - fee
        con.execute("INSERT INTO settlements VALUES (?,?,?,?,?,?,?)",
                    (p["id"], str(ev), "WIN" if win else "LOSS", str(payout.quantize(CENT)),
                     str(fee), str(net.quantize(CENT)), iso(utcnow())))
        done += 1
        print(f"SETTLED {p['ticker']}: {p['side']} -> {'WIN' if win else 'LOSS'} "
              f"(official {ev} vs target {target}) net ${net:+.2f}")
    con.commit()
    pending = len(rows) - done
    if rows:
        print(f"settled {done}, pending {pending}")


def report(con: sqlite3.Connection, limit: int) -> None:
    rows = con.execute(
        """SELECT p.*, s.settle_value, s.outcome, s.payout_usd, s.fee_usd, s.net_pnl_usd
           FROM picks p LEFT JOIN settlements s ON s.pick_id = p.id
           ORDER BY p.id DESC LIMIT ?""", (limit,)).fetchall()[::-1]
    h = (f"{'id':>3} {'ticker':25} {'side':4} {'n':>3} {'entry':>6} {'stake':>7} {'spot~':>10} "
         f"{'target':>10} {'settle':>10} {'out':4} {'fee':>5} {'net':>7}")
    print(h + "\n" + "-" * len(h))
    for r in rows:
        m = con.execute("SELECT target_price FROM markets WHERE ticker=? AND target_price IS NOT NULL "
                        "LIMIT 1", (r["ticker"],)).fetchone()
        print(f"{r['id']:>3} {r['ticker']:25} {r['side']:4} {r['contracts']:>3} {r['entry_price']:>6} "
              f"{r['stake_usd']:>7} {r['spot_at_entry'] or '-':>10} {m[0] if m else '-':>10} "
              f"{r['settle_value'] or 'pending':>10} {r['outcome'] or '-':4} {r['fee_usd'] or '-':>5} "
              f"{r['net_pnl_usd'] or '-':>7}")
    s = con.execute(
        """SELECT COUNT(*) n, SUM(outcome='WIN') w, SUM(CAST(net_pnl_usd AS REAL)) pnl,
                  SUM(CAST(fee_usd AS REAL)) fees, SUM(CAST(p.stake_usd AS REAL)) staked
           FROM settlements s JOIN picks p ON p.id = s.pick_id""").fetchone()
    total = con.execute("SELECT COUNT(*) FROM picks").fetchone()[0]
    print(f"\npicks {total}, settled {s['n']}, wins {s['w'] or 0}"
          + (f" ({100 * s['w'] / s['n']:.0f}%), staked ${s['staked']:.2f}, est. fees ${s['fees']:.2f}, "
             f"net P&L ${s['pnl']:+.2f}" if s["n"] else ""))
    print("spot_at_entry (spot~) is an APPROXIMATION of BRTI; settle values are official. PAPER ONLY.")


def run(con: sqlite3.Connection, stake: Decimal, min_elapsed: float, windows: int, poll: int) -> None:
    start = con.execute("SELECT COUNT(*) FROM picks").fetchone()[0]
    while True:
        try:
            settle(con)
            pick(con, stake, min_elapsed)
        except Exception as e:  # keep the logger alive through transient API errors
            print(f"error: {e}", file=sys.stderr)
        made = con.execute("SELECT COUNT(*) FROM picks").fetchone()[0] - start
        pending = con.execute("""SELECT COUNT(*) FROM picks p LEFT JOIN settlements s
                                 ON s.pick_id=p.id WHERE s.pick_id IS NULL""").fetchone()[0]
        if windows and made >= windows and not pending:
            return
        time.sleep(poll)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description="BTC 15-minute PAPER-ONLY pick logger (never trades).")
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("markets", help="snapshot open markets and print them")
    p = sub.add_parser("pick", help="log one paper pick on the live window")
    p.add_argument("--stake", type=Decimal, default=Decimal("10"))
    p.add_argument("--min-elapsed", type=float, default=5.0, help="minutes into window before picking")
    p.add_argument("--side", choices=["UP", "DOWN"], help="manual pick instead of the strategy")
    sub.add_parser("settle", help="settle picks against the official settlement value")
    r = sub.add_parser("run", help="loop: snapshot, pick, settle")
    r.add_argument("--stake", type=Decimal, default=Decimal("10"))
    r.add_argument("--min-elapsed", type=float, default=5.0)
    r.add_argument("--windows", type=int, default=0, help="stop after N picks have settled (0 = forever)")
    r.add_argument("--poll", type=int, default=20, help="seconds between polls")
    rp = sub.add_parser("report")
    rp.add_argument("--limit", type=int, default=50)
    a = ap.parse_args(argv)

    con = connect(a.db)
    if a.cmd == "markets":
        for m in fetch_markets(con):
            print(f"{m['ticker']:25} target {m.get('floor_strike')}  {m['open_time']} -> {m['close_time']}  "
                  f"UP ask {m.get('yes_ask_dollars')}  DOWN ask {m.get('no_ask_dollars')}")
        spot, src = approx_spot()
        print(f"approx spot {spot}  [{src}]")
    elif a.cmd == "pick":
        pick(con, a.stake, a.min_elapsed, a.side)
    elif a.cmd == "settle":
        settle(con)
    elif a.cmd == "run":
        run(con, a.stake, a.min_elapsed, a.windows, a.poll)
    elif a.cmd == "report":
        report(con, a.limit)


if __name__ == "__main__":
    main()
