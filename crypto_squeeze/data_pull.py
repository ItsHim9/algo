
import time
from pathlib import Path

import ccxt
import pandas as pd

SYMBOL = "BTC/USDT"
START_DATE = "2021-01-01T00:00:00Z"
TIMEFRAMES = {"15m": 15 * 60_000, "4h": 4 * 60 * 60_000}
LIMIT = 1000

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

exchange = ccxt.binance({
    "enableRateLimit": True,
    "timeout": 30_000,
})

def download_timeframe(timeframe: str, interval_ms: int) -> None:
    since = exchange.parse8601(START_DATE)
    end_ms = exchange.milliseconds()
    candles = []

    print(f"\nDownloading {SYMBOL} {timeframe} from {START_DATE}")

    while since + interval_ms <= end_ms:
        try:
            batch = exchange.fetch_ohlcv(
                SYMBOL,
                timeframe=timeframe,
                since=since,
                limit=LIMIT,
            )
        except (ccxt.NetworkError, ccxt.ExchangeNotAvailable,
                ccxt.RequestTimeout) as exc:
            print(f"Temporary network error: {exc}. Retrying in 5s.")
            time.sleep(5)
            continue
        except ccxt.BaseError as exc:
            raise RuntimeError(
                f"Exchange error for {timeframe}: {exc}"
            ) from exc

        if not batch:
            break

        # Keep only fully closed candles.
        closed = [
            row for row in batch
            if row[0] + interval_ms <= end_ms
        ]
        candles.extend(closed)

        latest_timestamp = batch[-1][0]
        next_since = latest_timestamp + interval_ms

        if next_since <= since:
            raise RuntimeError("Pagination did not advance.")

        since = next_since

        if len(candles) % 10_000 < LIMIT:
            print(f"Collected {len(candles):,} candles")

    columns = [
        "timestamp_ms", "open", "high", "low", "close", "volume"
    ]
    df = pd.DataFrame(candles, columns=columns)

    if df.empty:
        raise RuntimeError(f"No candles returned for {timeframe}")

    df = df.drop_duplicates(subset="timestamp_ms")
    df = df.sort_values("timestamp_ms").reset_index(drop=True)

    price_cols = ["open", "high", "low", "close", "volume"]
    df[price_cols] = df[price_cols].apply(
        pd.to_numeric, errors="raise"
    )

    if df[price_cols].isna().any().any():
        raise ValueError("Missing numeric OHLCV values.")

    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("Non-positive price found.")

    if (df["volume"] < 0).any():
        raise ValueError("Negative volume found.")

    if (df["high"] < df[["open", "close", "low"]].max(axis=1)).any():
        raise ValueError("Invalid candle high.")

    if (df["low"] > df[["open", "close", "high"]].min(axis=1)).any():
        raise ValueError("Invalid candle low.")

    df["timestamp"] = pd.to_datetime(
        df.pop("timestamp_ms"), unit="ms", utc=True
    )

    output = DATA_DIR / f"BTCUSDT_{timeframe}_2021_present.csv"
    df.to_csv(output, index=False)

    gaps = (
        df["timestamp"].diff().dropna()
        > pd.Timedelta(milliseconds=interval_ms)
    ).sum()

    print(f"Saved: {output}")
    print(f"Rows: {len(df):,}")
    print(f"First candle: {df['timestamp'].iloc[0]}")
    print(f"Last candle:  {df['timestamp'].iloc[-1]}")
    print(f"Timestamp gaps: {gaps:,}")
    print(f"Duplicate timestamps: {df['timestamp'].duplicated().sum()}")

def main():
    try:
        exchange.load_markets()
        if SYMBOL not in exchange.markets:
            raise RuntimeError(f"{SYMBOL} is unavailable on Binance.")

        for timeframe, interval_ms in TIMEFRAMES.items():
            download_timeframe(timeframe, interval_ms)
    finally:
        exchange.close()

if __name__ == "__main__":
    main()
