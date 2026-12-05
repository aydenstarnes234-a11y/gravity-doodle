# btc15_paper — PAPER-ONLY BTC 15-minute up/down logger

Records **hypothetical** picks on BTC 15-minute up/down event contracts and settles them
against the official settlement value. **It never places real orders.** It holds no credentials
and has no order code. Every network call is a read-only GET through `http_get()`.

## Data sources: what is official and what is approximate

| Field | Source | Status |
|---|---|---|
| markets: ticker, window, target_price, quoted prices | Kalshi public API, series `KXBTC15M` | Exchange data. Robinhood's event contracts are Kalshi-listed, and Robinhood has no public API for them. Quotes in the Robinhood app may differ slightly. |
| settlements.settle_value | Kalshi `expiration_value` (60-second average of CF Benchmarks BRTI before close) | **Official.** A pick stays pending until it is published. There is no fallback. |
| picks.spot_at_entry | Median bid/ask midpoint of public BTC-USD tickers from Coinbase, Kraken, Bitstamp and Gemini (BRTI constituents) | **APPROXIMATION, NOT BRTI.** BRTI has no free public feed. Every pick is labelled in `spot_source`. Used only to choose a side, never to settle. |
| settlements.fee_usd | Kalshi taker formula `ceil(0.07·C·P·(1−P))` + $0.01/contract commission | **Estimate.** Edit `FEE_*` in the script to match Robinhood's current schedule. |

Settlement rule (from the market rules): UP wins if `settle_value >= target_price`.
The script also checks this against the published result. If they disagree, the pick
is left pending for manual review instead of being guessed.

## Tables (`btc15_paper.db`)
- `markets`: one row per quote snapshot (ticker, target_price, window_start_utc, window_end_utc, quoted_yes_price, quoted_no_price, fetched_at_utc)
- `picks`: id, ticker, side UP/DOWN, entry_price, spot_at_entry, implied_prob, reason, picked_at_utc, stake_usd, plus `contracts` and `spot_source`
- `settlements`: pick_id, settle_value, outcome WIN/LOSS, payout_usd, fee_usd, net_pnl_usd, settled_at_utc

## Usage
```
python3 btc15_paper.py markets                      # snapshot open markets + approx spot
python3 btc15_paper.py pick --stake 10              # one paper pick (waits until 5 min into window)
python3 btc15_paper.py settle
python3 btc15_paper.py run --stake 10 --windows 4   # loop: snapshot, pick, settle
python3 btc15_paper.py report
```
Baseline strategy `spot_vs_target`: 5 minutes into the window, pick the side the approximate spot is on relative to the target.
It is a baseline, not an edge. Python 3.10+, standard library only. Network hosts needed:
`api.elections.kalshi.com`, `api.exchange.coinbase.com`, `api.kraken.com`, `www.bitstamp.net`, `api.gemini.com`.
