#!/usr/bin/env python3
"""Paper-trade logger for Kalshi's BTC 15-minute "up or down" markets (series KXBTC15M).

PAPER ONLY. This script makes read-only GET requests to Kalshi's public market-data
API. It has no API keys, no authentication, and no order endpoints. Nothing it does
can place, modify or cancel an order.

How a KXBTC15M market works (from the market's own rules text):
  * floor_strike    = 60-second average of CF Benchmarks BRTI before the window opens
  * expiration_value = 60-second average of BRTI before the window closes
                       (the official settlement value, published by Kalshi)
  * YES ("up") wins if expiration_value >= floor_strike, otherwise NO ("down") wins.

Commands:
  pick    Log a hypothetical pick on the currently open window (records the ask you
          would have paid at that moment).
  settle  Settle every pending pick whose market has an official expiration_value.
  run     Loop: pick once per window, settle as results arrive.
  replay  Apply the strategy to recently settled windows using only information that
          was known at each window's open. Stored with source='replay' and no entry
          price, so they never mix with live paper picks in P&L.
  report  Print the picks table and summary.

Strategy (deliberately simple, a baseline to beat): "momentum" picks the same
direction as the previous window's official result. No result yet, no pick.
"""

from __future__ import annotations

import argparse
import json
import sqlite3
import ssl
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

API = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = "KXBTC15M"
DEFAULT_DB = Path(__file__).with_name("btc15m_picks.sqlite")

SCHEMA = """
CREATE TABLE IF NOT EXISTS picks (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    ticker           TEXT    NOT NULL,
    source           TEXT    NOT NULL CHECK (source IN ('live', 'replay')),
    strategy         TEXT    NOT NULL,
    side             TEXT    NOT NULL CHECK (side IN ('up', 'down')),
    picked_at        TEXT    NOT NULL,          -- UTC ISO-8601
    window_open      TEXT    NOT NULL,
    window_close     TEXT    NOT NULL,
    floor_strike     TEXT,                      -- BRTI avg at open (decimal string)
    entry_price      TEXT,                      -- ask for the chosen side, $ per contract; NULL for replay
    reason           TEXT,
    -- filled in by settle
    expiration_value TEXT,                      -- official BRTI avg at close
    kalshi_result    TEXT,                      -- 'yes' / 'no' as published
    computed_result  TEXT,                      -- 'yes' / 'no' recomputed from the two values
    won              INTEGER,                   -- 1 / 0
    pnl              TEXT,                      -- per 1 contract, before fees; NULL for replay
    settled_at       TEXT,
    UNIQUE (ticker, source, strategy)
);
"""


# --------------------------------------------------------------------------- API (read-only)

def _ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    bundle = Path("/root/.ccr/ca-bundle.crt")  # cloud sandbox proxy CA; harmless elsewhere
    if bundle.exists():
        ctx.load_verify_locations(cafile=str(bundle))
    return ctx


_CTX = _ssl_context()


def api_get(path: str, **params) -> dict:
    """GET only. There is intentionally no POST/PUT/DELETE helper in this file."""
    qs = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
    url = f"{API}{path}" + (f"?{qs}" if qs else "")
    req = urllib.request.Request(url, headers={"Accept": "application/json",
                                               "User-Agent": "btc15m-paper-logger/1.0"})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=20, context=_CTX) as r:
                return json.load(r)
        except Exception:
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)
    raise RuntimeError("unreachable")


def get_market(ticker: str) -> dict:
    return api_get(f"/markets/{ticker}")["market"]


def open_market() -> dict | None:
    ms = api_get("/markets", series_ticker=SERIES, status="open", limit=10)["markets"]
    ms.sort(key=lambda m: m["close_time"])
    return ms[0] if ms else None


def recent_settled(n: int) -> list[dict]:
    out, cursor = [], None
    while len(out) < n:
        page = api_get("/markets", series_ticker=SERIES, status="settled",
                       limit=min(200, n - len(out)), cursor=cursor)
        out.extend(page["markets"])
        cursor = page.get("cursor")
        if not cursor or not page["markets"]:
            break
    return sorted(out, key=lambda m: m["close_time"])


# --------------------------------------------------------------------------- helpers

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def official_outcome(m: dict) -> tuple[str, str] | None:
    """Return (computed_result, expiration_value) once Kalshi has published the value."""
    ev = m.get("expiration_value") or ""
    if not ev or m.get("floor_strike") is None:
        return None
    if m.get("strike_type") != "greater_or_equal":
        raise ValueError(f"{m['ticker']}: unexpected strike_type {m.get('strike_type')!r}")
    up = Decimal(ev) >= Decimal(str(m["floor_strike"]))
    return ("yes" if up else "no"), ev


def momentum_side(prev: dict | None) -> tuple[str, str] | None:
    if not prev:
        return None
    out = official_outcome(prev)
    if not out:
        return None
    res, ev = out
    side = "up" if res == "yes" else "down"
    return side, f"prev {prev['ticker']} settled {ev} vs strike {prev['floor_strike']} -> {side}"


def connect(db: Path) -> sqlite3.Connection:
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    return con


# --------------------------------------------------------------------------- commands

def cmd_pick(con: sqlite3.Connection, strategy: str = "momentum") -> None:
    m = open_market()
    if not m:
        print("no open KXBTC15M market right now")
        return
    if con.execute("SELECT 1 FROM picks WHERE ticker=? AND source='live' AND strategy=?",
                   (m["ticker"], strategy)).fetchone():
        print(f"already picked {m['ticker']}")
        return
    # previous window = the one that closed when this one opened
    prev = [p for p in recent_settled(4) if p["close_time"] == m["open_time"]]
    decided = momentum_side(prev[0] if prev else None)
    if not decided:
        print(f"{m['ticker']}: previous window not settled yet, skipping")
        return
    side, reason = decided
    ask = m["yes_ask_dollars"] if side == "up" else m["no_ask_dollars"]
    con.execute(
        """INSERT INTO picks (ticker, source, strategy, side, picked_at, window_open,
               window_close, floor_strike, entry_price, reason)
           VALUES (?, 'live', ?, ?, ?, ?, ?, ?, ?, ?)""",
        (m["ticker"], strategy, side, now_iso(), m["open_time"], m["close_time"],
         str(m["floor_strike"]), ask, reason))
    con.commit()
    print(f"PAPER PICK {m['ticker']}: {side.upper()} @ ${ask}  ({reason})")


def cmd_settle(con: sqlite3.Connection) -> int:
    pending = con.execute("SELECT * FROM picks WHERE settled_at IS NULL").fetchall()
    n = 0
    for p in pending:
        m = get_market(p["ticker"])
        out = official_outcome(m)
        if not out or not m.get("result"):
            continue
        computed, ev = out
        if computed != m["result"]:
            print(f"WARNING {p['ticker']}: recomputed {computed} but Kalshi published {m['result']}"
                  " - using Kalshi's published result")
        won = (m["result"] == "yes") == (p["side"] == "up")
        pnl = None
        if p["entry_price"] is not None:
            e = Decimal(p["entry_price"])
            pnl = str((Decimal(1) - e) if won else -e)
        con.execute(
            """UPDATE picks SET expiration_value=?, kalshi_result=?, computed_result=?,
                   won=?, pnl=?, settled_at=? WHERE id=?""",
            (ev, m["result"], computed, int(won), pnl, now_iso(), p["id"]))
        n += 1
    con.commit()
    print(f"settled {n} pick(s); {len(pending) - n} still pending")
    return n


def cmd_replay(con: sqlite3.Connection, n: int, strategy: str = "momentum") -> None:
    ms = recent_settled(n + 1)
    by_close = {m["close_time"]: m for m in ms}
    added = 0
    for m in ms:
        decided = momentum_side(by_close.get(m["open_time"]))
        if not decided:
            continue
        side, reason = decided
        cur = con.execute(
            """INSERT OR IGNORE INTO picks (ticker, source, strategy, side, picked_at,
                   window_open, window_close, floor_strike, entry_price, reason)
               VALUES (?, 'replay', ?, ?, ?, ?, ?, ?, NULL, ?)""",
            (m["ticker"], strategy, side, now_iso(), m["open_time"], m["close_time"],
             str(m["floor_strike"]), reason))
        added += cur.rowcount
    con.commit()
    print(f"replay: logged {added} pick(s) from {len(ms)} settled windows")


def cmd_report(con: sqlite3.Connection, limit: int = 30) -> None:
    rows = con.execute(
        """SELECT * FROM picks ORDER BY window_close DESC, source LIMIT ?""", (limit,)).fetchall()
    hdr = f"{'source':6} {'ticker':26} {'side':4} {'entry':>6} {'strike':>10} {'settle':>10} {'res':3} {'won':3} {'pnl':>7}"
    print(hdr)
    print("-" * len(hdr))
    for r in reversed(rows):
        print(f"{r['source']:6} {r['ticker']:26} {r['side']:4} {r['entry_price'] or '-':>6} "
              f"{r['floor_strike'] or '-':>10} {r['expiration_value'] or 'pending':>10} "
              f"{r['kalshi_result'] or '-':3} {'' if r['won'] is None else ('Y' if r['won'] else 'N'):3} "
              f"{r['pnl'] or '-':>7}")
    print()
    for src in ("live", "replay"):
        s = con.execute(
            """SELECT COUNT(*) n, SUM(settled_at IS NOT NULL) settled, SUM(won) wins,
                      SUM(CAST(pnl AS REAL)) pnl FROM picks WHERE source=?""", (src,)).fetchone()
        if not s["n"]:
            continue
        settled = s["settled"] or 0
        wins = s["wins"] or 0
        rate = f"{100 * wins / settled:.1f}%" if settled else "n/a"
        line = f"{src:6}: {s['n']} picks, {settled} settled, {wins} won ({rate})"
        if src == "live" and settled:
            line += f", paper P&L ${s['pnl']:+.4f} per 1-contract pick, before fees"
        print(line)


def cmd_run(con: sqlite3.Connection, windows: int) -> None:
    """Pick each new window, then settle. Polls every 30s. Ctrl-C to stop."""
    seen = 0
    last_ticker = None
    while True:
        cmd_settle(con)
        m = open_market()
        if m and m["ticker"] != last_ticker:
            before = con.total_changes
            cmd_pick(con)
            if con.total_changes != before:
                seen += 1
                last_ticker = m["ticker"]
        pending = con.execute(
            "SELECT COUNT(*) FROM picks WHERE source='live' AND settled_at IS NULL").fetchone()[0]
        if windows and seen >= windows and not pending:
            break
        time.sleep(30)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", type=Path, default=DEFAULT_DB)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pick")
    sub.add_parser("settle")
    r = sub.add_parser("replay")
    r.add_argument("-n", type=int, default=24, help="number of recent settled windows")
    rr = sub.add_parser("run")
    rr.add_argument("--windows", type=int, default=0, help="stop after N live picks settle (0 = forever)")
    rp = sub.add_parser("report")
    rp.add_argument("--limit", type=int, default=30)
    a = ap.parse_args(argv)

    con = connect(a.db)
    if a.cmd == "pick":
        cmd_pick(con)
    elif a.cmd == "settle":
        cmd_settle(con)
    elif a.cmd == "replay":
        cmd_replay(con, a.n)
        cmd_settle(con)
    elif a.cmd == "run":
        cmd_run(con, a.windows)
    elif a.cmd == "report":
        cmd_report(con, a.limit)


if __name__ == "__main__":
    sys.exit(main())
