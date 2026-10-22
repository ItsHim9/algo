from pathlib import Path
import pandas as pd

base = Path("/root/algo/crypto_squeeze/data")
m15 = pd.read_csv(base / "BTCUSDT_15m_2021_present.csv",
                  parse_dates=["timestamp"])
h4 = pd.read_csv(base / "BTCUSDT_4h_2021_present.csv",
                 parse_dates=["timestamp"])

m15 = m15.sort_values("timestamp").set_index("timestamp")
h4 = h4.sort_values("timestamp").set_index("timestamp")

# Reconstruct each 4h candle from its 16 expected 15m candles.
groups = m15.groupby(m15.index.floor("4h"))
complete = []
mismatches = []

for t, bar in h4.iterrows():
    expected = pd.date_range(t, periods=16, freq="15min", tz="UTC")
    part = m15.reindex(expected)

    if part.isna().any().any():
        continue

    reconstructed = {
        "open": part["open"].iloc[0],
        "high": part["high"].max(),
        "low": part["low"].min(),
        "close": part["close"].iloc[-1],
        "volume": part["volume"].sum(),
    }
    complete.append(t)

    bad = {}
    for col, value in reconstructed.items():
        if abs(float(value) - float(bar[col])) > 1e-6:
            bad[col] = (float(bar[col]), float(value))

    if bad:
        mismatches.append((t, bad))

print("4h candles total:", len(h4))
print("Complete 15m windows checked:", len(complete))
print("Mismatching complete windows:", len(mismatches))

for t, differences in mismatches[:20]:
    print(t, differences)

if len(mismatches) > 20:
    print("Additional mismatches omitted:", len(mismatches) - 20)
