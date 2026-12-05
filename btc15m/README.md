# BTC 15-minute paper picks

`btc15m_picks.py` logs **hypothetical** picks on Kalshi's BTC 15-minute "up or down" markets
(series `KXBTC15M`) to SQLite and settles them against Kalshi's official `expiration_value`
(the 60-second CF Benchmarks BRTI average at the window close).

**It cannot trade.** It makes only read-only GET requests to Kalshi's public API, with no keys and no order code.

```
python3 btc15m_picks.py replay -n 96   # strategy on recent settled windows (no entry price)
python3 btc15m_picks.py run            # live paper loop: pick each window, settle on result
python3 btc15m_picks.py report
```

- Settlement: UP wins if `expiration_value >= floor_strike`. The script recalculates this and
  checks it against Kalshi's published `result`. If they disagree, it prints a warning and uses Kalshi's result.
- Live picks record the ask for the chosen side when the pick is made. P&L is per 1 contract, before fees.
- Replay rows are stored with `source='replay'` and no entry price, so they never count in P&L.
- Strategy: `momentum`, which repeats the previous window's official result. It is a baseline, not an edge.
- Python 3.10+, standard library only. Needs network access to `api.elections.kalshi.com`.
