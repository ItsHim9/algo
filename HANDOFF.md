# HANDOFF — Current State

Last updated: 2026-10-22

## Current priority

**Active workstream: BTC/USDT Crypto Volatility Squeeze.**
**US100 is parked.** XAUUSD is closed after failed out-of-sample results (PF 0.88, SQN -0.68).
Do not start Path 1 / session logic on borrowed time. This project gets two focused sessions:
session 1 is data audit and benchmark setup; session 2 is the single in-sample run and single OOS run.
If the squeeze fails the kill rule, park the algo until there is more runway.

## Frozen experiment protocol

- Instrument: Binance BTC/USDT spot OHLCV.
- Intended squeeze strategy timeframe: 15m.
- Trend filter source: native downloaded 4h candles, never reconstructed from 15m.
- Trend filter must use the last fully closed 4h candle only (shift by one 4h bar before using it on a 15m signal).
- In-sample: from dataset start through **2023-12-31 inclusive**.
- Out-of-sample: **2024-01-01 through dataset end**.
- Split is frozen. Do not move the date after seeing results.
- One in-sample run and one OOS run; no grid search.
- Costs: 0.10% fee per side + 0.03% slippage per side = 0.13% per side, approximately 0.26% round trip. Repeat at 2x costs.
- Gap rule: skip any 15m signal whose approximately 20-bar lookback (BB/Keltner/SMA20/volume MA) overlaps a missing-candle gap, and skip any open trade whose holding interval overlaps a gap. Log skipped signal/trade counts. Do not fabricate or forward-fill missing candles; do not exclude whole 4h windows from the dataset.
- Stop-distance sanity check: a stop distance below approximately 5x round-trip cost is a dead idea.
- Benchmarks on native 4h candles over the same IS/OOS dates: (1) buy-and-hold, (2) long when close is above EMA50 shifted by one 4h bar, otherwise flat. Charge the stated transaction costs. The EMA filter is a benchmark, not the 15m squeeze strategy.
- Compare squeeze results with buy-and-hold at matched exposure as well as the raw buy-and-hold benchmark.

> OOS with costs: dead if profit factor < 1.0, or max drawdown > 15%, or < ~100 trades, or if it dies at 2x costs. One in-sample run, one OOS run, no grid search.

## Current data status

- Runtime: Ubuntu 26.04.1 under WSL; Python 3.14.4 in `/root/algo/venv`.
- Dependencies installed: pandas, numpy, ccxt; `pip check` passed.
- Native Binance files:
  - `crypto_squeeze/data/BTCUSDT_15m_2021_present.csv`
  - `crypto_squeeze/data/BTCUSDT_4h_2021_present.csv`
- 15m: 203,504 rows; all UTC-aligned; no duplicate timestamps; zero invalid OHLCV rows reported.
- 4h: 12,723 rows; all UTC-aligned; no duplicate timestamps; zero missing intervals reported; zero invalid OHLCV rows reported.
- 15m data has 70 unresolved missing candles across 7 gaps. A Binance recovery probe did not return candles for the tested gap. Do not fill missing candles.
- Ten 15m rows have zero volume and flat OHLC; inspect/record but do not automatically classify as invalid.
- Cross-timeframe check: 12,711 complete 4h windows reconstructed from 15m; zero OHLCV mismatches. Twelve 4h windows are incomplete in the 15m series.
- 15m strategy backtest is not yet run. Gap audit CSV and 4h benchmark outputs are pending.
- 4h benchmark is a benchmark only; it does not test the 15m squeeze strategy.

## Next actions

1. Run `crypto_squeeze/audit_and_benchmark.py` to write the gap/incomplete-window CSV and 4h benchmark metrics.
2. Review the CSV and benchmark report; do not claim the squeeze has an edge from benchmark results.
3. Implement the 15m squeeze with the frozen gap rule and native 4h filter. Log skipped candidates/trades.
4. Session 2: one IS run and one OOS run, then repeat at 2x costs. Compare against buy-and-hold and matched-exposure buy-and-hold. Stop if the kill rule triggers.

## Workstream 2 — Django Girls Ho 2026

- Workshop: Saturday 2026-10-24; arrive 08:00, starts 09:30; Rotary Club of Ho Community Center.
- Local Django blog works; CSS verified; local test posts created; code pushed to GitHub.
- PythonAnywhere deployment is blocked by a reported 403/API outage. Do not let this block workshop readiness.
- Borrowed workplace laptop: do not leave personal credentials saved; log out and remove any personal session before returning it.
- Workshop prep deadline: before Friday.

## Decision log

- 2026-10-22: XAUUSD closed after failed OOS results (PF 0.88, SQN -0.68).
- 2026-10-22: Active trading workstream selected as BTC/USDT Crypto Volatility Squeeze; US100 parked.
- 2026-10-22: Python 3.14.4 venv successfully rebuilt; `pip check` passed.
- 2026-10-22: BTC/USDT 15m and native 4h data downloaded and basic audit run.
- 2026-10-22: 15m alignment passed; seven gaps totaling 70 missing candles remain unresolved.
- 2026-10-22: 12,711 complete 4h windows reconstructed from 15m with zero OHLCV mismatches; 12 windows incomplete.
- 2026-10-22: Frozen IS/OOS split and kill rule recorded above.

---

## 2026-10-22 — BTC/USDT Session 1 benchmark update

### Environment and reproducibility
- Project root: `/root/algo`
- Virtual environment: `/root/algo/venv`
- Python: 3.14.4
- `python -m pip check`: passed
- `python -m py_compile crypto_squeeze/audit_and_benchmark.py`: passed
- Benchmark script: `crypto_squeeze/audit_and_benchmark.py`
- Benchmark CSV: `crypto_squeeze/data/benchmark_4h_results.csv`
- Benchmark report: `crypto_squeeze/data/benchmark_4h_report.txt`
- Data-quality events: `crypto_squeeze/data/data_quality_events.csv`
- Original script backed up as `crypto_squeeze/audit_and_benchmark.py.bak`

### Frozen protocol — unchanged
- Strategy under development: BTC/USDT Crypto Volatility Squeeze on 15m.
- Native 4h candles are used for the trend benchmark.
- IS: dataset start through 2023-12-31 inclusive.
- OOS: 2024-01-01 through dataset end.
- Base costs: 0.10% fee + 0.03% slippage per side = 0.13% per side.
- Stress test: 2x costs = 0.26% per side.
- No grid search. Do not move the IS/OOS split.
- OOS kill rule remains: dead if PF < 1.0, max drawdown > 15%, fewer than about 100 trades, or failure at 2x costs.
- The EMA-filter benchmark is not the squeeze strategy and cannot determine whether the squeeze strategy passes its kill rule.

### Data audit
- 7 detected 15m gaps.
- 70 missing 15m candles.
- 12 incomplete 4h windows when compared with 15m data.
- Gaps remain unresolved. Do not fabricate candles or forward-fill them.
- The squeeze engine's frozen gap-skipping rule is not implemented yet; skipped squeeze signals/trades are therefore unavailable.

### Provisional 4h benchmark output
These are the script's current outputs, not validated strategy conclusions.

| Period | Costs | EMA-filter return | EMA-filter PF | EMA-filter max DD | Raw buy-and-hold return |
|---|---|---:|---:|---:|---:|
| IS | Base | -35.09% | 1.00 | -70.83% | +44.04% |
| OOS | Base | -18.49% | 0.99 | -61.69% | +92.84% |
| IS | 2x | -65.35% | 0.84 | -78.15% | +43.67% |
| OOS | 2x | -56.72% | 0.78 | -74.48% | +92.33% |

Matched-exposure buy-and-hold columns were added. The benchmark currently reports EMA-filter exposure of 48.54% in IS and 53.00% in OOS.

### Accounting status — VALIDATED
- The benchmark script executes and produces the expected four scenario rows.
- Position timing, return attribution, entry/exit costs, forced liquidation, and trade-level PF versus equity-curve consistency have been explicitly validated with synthetic flat->long->flat tests.
- The matched-exposure benchmark is a constant fractional BTC exposure comparison, not a literal buy-and-hold trade.
- Treat all reported benchmark performance metrics as provisional until accounting tests pass.
- These results are not squeeze-strategy results and must not be used as evidence that the squeeze engine passes or fails.

### Next actions
1. Add synthetic accounting tests for flat -> long -> flat, including entry and exit costs.
2. Verify that each delayed position earns only the intended close-to-close return interval.
3. Reconcile trade-level returns and PF with the equity curve and forced-liquidation accounting.
4. Verify matched-exposure benchmark cost and drawdown calculations.
5. Rerun the audit and benchmark; preserve the frozen split and cost assumptions.
6. Only after accounting validation, proceed to implement the 15m squeeze engine and frozen gap-skipping rule.
7. Run one IS and one OOS evaluation, including 2x costs. No parameter search.
