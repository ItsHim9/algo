from pathlib import Path
import time

import ccxt
import pandas as pd

DATA = Path("/root/algo/crypto_squeeze/data")
FILE = DATA / "BTCUSDT_15m_2021_present.csv"
OUT = DATA / "BTCUSDT_15m_gap_recheck.csv"

df = pd.read_csv(FILE, parse_dates=["timestamp"])
df = df.sort_values("timestamp").drop_duplicates("timestamp").reset_index(drop=True)

ts = df["timestamp"]
minute_of_day = ts.dt.hour * 60 + ts.dt.minute
aligned = (
    minute_of_day.mod(15).eq(0)
    & ts.dt.second.eq(0)
    & ts.dt.microsecond.eq(0)
)
print("15m UTC-aligned:", int(aligned.sum()), "/", len(df))
print("Misaligned rows:", int((~aligned).sum()))

interval = pd.Timedelta(minutes=15)
delta = ts.diff()
gap_rows = df.index[delta > interval].tolist()

expected_missing = []
for idx in gap_rows:
    previous = ts.iloc[idx - 1]
    current = ts.iloc[idx]
    missing_count = int((current - previous) / interval) - 1
    expected_missing.extend(
        previous + interval * n for n in range(1, missing_count + 1)
    )

print("Expected missing candles:", len(expected_missing))

exchange = ccxt.binance({"enableRateLimit": True})
symbol = "BTC/USDT"
recovered = {}

# Fetch each gap as a small batch rather than making one request per candle.
for idx in gap_rows:
    previous = ts.iloc[idx - 1]
    current = ts.iloc[idx]
    first_missing = previous + interval
    missing_count = int((current - previous) / interval) - 1

    since_ms = int(first_missing.timestamp() * 1000)
    candles = exchange.fetch_ohlcv(
        symbol, timeframe="15m", since=since_ms, limit=missing_count
    )

    for candle in candles:
        candle_ts = pd.to_datetime(candle[0], unit="ms", utc=True)
        if first_missing <= candle_ts < current:
            recovered[candle_ts] = candle[1:]

    time.sleep(exchange.rateLimit / 1000)

expected_set = set(expected_missing)
recovered_set = set(recovered)
unrecovered = sorted(expected_set - recovered_set)

print("Recovered candles:", len(expected_set & recovered_set))
print("Still missing:", len(unrecovered))
for t in unrecovered:
    print("  UNRECOVERED:", t)

if recovered:
    repair = pd.DataFrame(
        [
            {
                "timestamp": t,
                "open": values[0],
                "high": values[1],
                "low": values[2],
                "close": values[3],
                "volume": values[4],
            }
            for t, values in recovered.items()
        ]
    )
    repair["timestamp"] = pd.to_datetime(repair["timestamp"], utc=True)
    candidate = pd.concat([df, repair], ignore_index=True)
    candidate = (
        candidate.drop_duplicates("timestamp")
        .sort_values("timestamp")
        .reset_index(drop=True)
    )
else:
    candidate = df.copy()

candidate.to_csv(OUT, index=False)
print("Original rows:", len(df))
print("Candidate rows:", len(candidate))
print("Candidate saved to:", OUT)
