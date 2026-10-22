# BTC squeeze session 1 files

Copy `HANDOFF.md` to `/root/algo/HANDOFF.md` after reviewing it, and copy
`audit_and_benchmark.py` to `/root/algo/crypto_squeeze/audit_and_benchmark.py`.

Run:
    cd /root/algo
    source venv/bin/activate
    python crypto_squeeze/audit_and_benchmark.py

Outputs:
- crypto_squeeze/data/data_quality_events.csv
- crypto_squeeze/data/benchmark_4h_results.csv
- crypto_squeeze/data/benchmark_4h_report.txt

The script does not implement the 15m squeeze strategy, so it cannot yet
count skipped squeeze signals/trades. It reports that explicitly rather than
inventing a count. Review the benchmark accounting before using the metrics
for decisions.
