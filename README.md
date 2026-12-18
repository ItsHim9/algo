# algo — Early Algorithmic Trading Research

Early Python research into algorithmic trading strategies, beginning with
Bitcoin (BTC/USDT) volatility-squeeze strategies on Binance spot data.
This repository is an honest record of the research process — including
dead ends, frozen protocols, and unfinished work — rather than a
showcase of finished results.

> **Status: historical research project.** Active development has moved
> to a successor research platform. No validated trading edge was
> established in this repository. Nothing here is financial advice.

## Background

This project predates my current research platform
(`trading-research-platform`). It began as a personal quant-research
effort: download real market data, define a strategy hypothesis, freeze
the evaluation protocol *before* running experiments, and hold the
results to a pre-registered kill rule.

## Research objectives

- Test whether a volatility-squeeze breakout strategy on BTC/USDT 15m
  candles produces out-of-sample results that survive realistic
  transaction costs.
- Build the supporting infrastructure honestly: data auditing,
  look-ahead-bias prevention, gap handling, and benchmark comparison.

## Implemented functionality

`crypto_squeeze/` package:

| Module | Purpose |
|---|---|
| `data_pull.py` | Downloads and validates Binance OHLCV (15m, 4h) via ccxt |
| `indicators.py` | Bollinger Bands, Keltner Channel (ATR), SMA, EMA |
| `signals.py` | Squeeze signal generation, 4h trend mapping, stop-distance precheck |
| `squeeze_engine.py` | 15m backtest strategy (risk-sized entries, stops, targets, gap rule) |
| `audit_and_benchmark.py` | Data-quality events + 4h benchmark with transaction costs |
| `audit_recover_gaps.py` | Attempts to recover missing candles from the exchange |
| `check_timeframes.py` | Reconciles 15m data against native 4h candles |
| `synthetic.py` | Synthetic data generators for tests |
| `config.py` | Frozen strategy parameters and cost assumptions |

`tests/` contains pytest coverage for indicators and signal generation,
including planted-signal detection, truncation invariance, and
future-data perturbation invariance.

`session1_review/` preserves the session-1 snapshot of the audit and
benchmark scripts for provenance.

## Experiments and findings

**Data audit (completed).** Binance BTC/USDT spot OHLCV starting
2021-01-01 (15m and 4h timeframes, downloaded October 2026 via ccxt)
was audited: 203,504 15m candles and 12,723 native 4h candles. UTC
alignment verified, zero duplicate timestamps, zero OHLCV mismatches
across 12,711 reconstructed 4h windows. Seven gaps totaling 70 missing
15m candles remain unresolved — they were never fabricated or
forward-filled.

**4h benchmark (completed, provisional).** An EMA50 trend filter and
raw buy-and-hold were evaluated over a frozen in-sample period
(dataset start through 2023-12-31 inclusive) and out-of-sample period
(2024-01-01 through dataset end), at 0.13% cost per side
(0.10% fee + 0.03% slippage) and repeated at 2x costs. Recorded
results (from `HANDOFF.md`, explicitly labelled provisional pending
accounting validation):

| Period | Costs | EMA-filter return | EMA-filter PF | EMA-filter max DD | Buy-and-hold return |
|---|---|---:|---:|---:|---:|
| IS | Base | -35.09% | 1.00 | -70.83% | +44.04% |
| OOS | Base | -18.49% | 0.99 | -61.69% | +92.84% |
| IS | 2x | -65.35% | 0.84 | -78.15% | +43.67% |
| OOS | 2x | -56.72% | 0.78 | -74.48% | +92.33% |

These are benchmark results only — the EMA filter is a reference
point, not the squeeze strategy, and they say nothing about whether
the squeeze engine passes its kill rule.

**15m squeeze backtest (engine implemented; no recorded results).**
`squeeze_engine.py` implements the frozen protocol — squeeze
detection, volume confirmation, 4h trend filter using only closed
candles, gap-skipping, 2% equity risk sizing, SMA20 stop, 3R target —
but **no backtest results are recorded in this repository**. Whether
the frozen single in-sample / single out-of-sample runs were completed
is not documented here, and no performance claims are made.

## Methodology notes

- The IS/OOS split (2023-12-31 / 2024-01-01) was frozen before results
  were examined and must not be moved.
- Costs: 0.10% fee + 0.03% slippage per side; every scenario repeated
  at 2x costs.
- Pre-registered kill rule: dead if OOS profit factor < 1.0, max
  drawdown > 15%, fewer than ~100 trades, or failure at 2x costs.
- No grid search was permitted.

## Reproducing this project

Reproducing the original results requires additional setup and data
validation:

- `ccxt` is used to access Binance market data; `data_pull.py`
  re-downloads the OHLCV CSVs (gitignored) from the exchange.
- `squeeze_engine.py` depends on the `backtesting` package, which is
  **not** listed in `requirements.txt` — a fresh install will need it
  added manually.
- `audit_recover_gaps.py` and `check_timeframes.py` contain
  environment-specific `/root/algo/...` paths from the original WSL
  setup and must be adjusted to run elsewhere.
- Historical data gaps (7 gaps, 70 missing 15m candles) remain
  unresolved; the gap-recovery probe did not return the missing
  candles. Any reproduction inherits this data-quality limitation.

## Known limitations

- Benchmark metrics in `HANDOFF.md` were marked provisional at time of
  writing.
- The 15m strategy backtest has no recorded results in this repository.
- Earlier workstreams mentioned in `HANDOFF.md` (XAUUSD, US100) were
  closed after failed out-of-sample results and are not part of this
  codebase.

## Current status and evolution

Active development moved to `trading-research-platform`, a more
complete research platform. This repository remains as the research
baseline and honest record of the first iteration — including the
discipline of freezing protocols before seeing results.

## Repository contents

- `crypto_squeeze/` — strategy, signals, engine, audit and benchmark code
- `tests/` — pytest suite
- `session1_review/` — session-1 snapshot for provenance
- `HANDOFF.md` — running research log and decision record
- `README_session1.txt` — original session-1 instructions
- `requirements.txt` — pinned Python dependencies
