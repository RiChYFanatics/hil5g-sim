#!/usr/bin/env python3
"""H2 matched-load A/B comparison report.

For each (RB, load-level) pair, compare:
  - steady BULK-RB{rb}-C<cap>  vs  bursty BURST-RB{rb}-D<duty>
The two should produce the same average TCP throughput; the question is
whether they produce different UDP-foreground tail latency.

Pairs:
  D100  ~  C0_3   (avg 0.3 Mbit/s/flow)
  D250  ~  C0_75  (avg 0.75)
  D500  ~  C1_5   (avg 1.5; D500 has 1s period, 50% duty)
  D1000 ~  C1_5   (avg 1.5; D1000 has 2s period, 50% duty)
"""
import csv, statistics as st
from pathlib import Path

SUM = Path("/home/opp_env/thesis_artifacts/summaries")

PAIRS = [
    ("D100",  "C0_3",  "0.30 Mbit/s/flow (D100 = 10% duty)"),
    ("D250",  "C0_75", "0.75 Mbit/s/flow (D250 = 25% duty)"),
    ("D500",  "C1_5",  "1.50 Mbit/s/flow (D500 = 50% duty, 1s period)"),
    ("D1000", "C1_5",  "1.50 Mbit/s/flow (D1000 = 50% duty, 2s period)"),
]


def load(file):
    p = SUM / file
    if not p.exists():
        return None
    with open(p) as f:
        rows = list(csv.DictReader(f))
    return rows


def mean(rows, col):
    vals = [float(r[col]) for r in rows if r[col] not in ("", "nan")]
    return st.mean(vals) if vals else float("nan")


def stat_line(rows, label):
    return (f"{label:<24} "
            f"n={len(rows)}  "
            f"p50={mean(rows, 'p50_ms'):>6.2f}  "
            f"p95={mean(rows, 'p95_ms'):>7.2f}  "
            f"p99={mean(rows, 'p99_ms'):>7.2f}  "
            f"p99.9={mean(rows, 'p99_9_ms'):>7.2f}  "
            f"p99.99={mean(rows, 'p99_99_ms'):>7.2f}")


print("=" * 100)
print(" H2 MATCHED-LOAD A/B: UDP FOREGROUND END-TO-END DELAY (mean across 5 reps)")
print(" Same average TCP load, different traffic pattern (steady BULK vs bursty BURST)")
print("=" * 100)

for rb in (10, 5):
    print(f"\n### RB{rb}")
    for d, c, descr in PAIRS:
        burst = f"Mixed-BURST-RB{rb}-{d}_UDP_summary.csv"
        bulk  = f"Mixed-BULK-RB{rb}-{c}_UDP_summary.csv"
        br = load(burst); bk = load(bulk)
        if not br or not bk:
            print(f"  [skip] {d} or {c}: missing"); continue
        print(f"\n  --- {descr} ---")
        print("  " + stat_line(bk, f"steady (BULK-{c})"))
        print("  " + stat_line(br, f"bursty (BURST-{d})"))
        # diff line
        diffs = {col: mean(br, col) - mean(bk, col) for col in ("p50_ms","p95_ms","p99_ms","p99_9_ms","p99_99_ms")}
        print(f"  {'delta (bursty - steady)':<24} "
              f"        "
              f"p50={diffs['p50_ms']:+6.2f}  "
              f"p95={diffs['p95_ms']:+7.2f}  "
              f"p99={diffs['p99_ms']:+7.2f}  "
              f"p99.9={diffs['p99_9_ms']:+7.2f}  "
              f"p99.99={diffs['p99_99_ms']:+7.2f}")

print()
print("=" * 100)
print(" SAME A/B FOR TCP DELAY AT SINK (one-way TCP delay, mean across 5 reps)")
print("=" * 100)

for rb in (10, 5):
    print(f"\n### RB{rb}")
    for d, c, descr in PAIRS:
        burst = f"Mixed-BURST-RB{rb}-{d}_TCP_summary.csv"
        bulk  = f"Mixed-BULK-RB{rb}-{c}_TCP_summary.csv"
        br = load(burst); bk = load(bulk)
        if not br or not bk:
            print(f"  [skip] {d} or {c}: missing"); continue
        print(f"\n  --- {descr} ---")
        print("  " + stat_line(bk, f"steady (BULK-{c})"))
        print("  " + stat_line(br, f"bursty (BURST-{d})"))
        diffs = {col: mean(br, col) - mean(bk, col) for col in ("p50_ms","p95_ms","p99_ms","p99_9_ms","p99_99_ms")}
        print(f"  {'delta (bursty - steady)':<24} "
              f"        "
              f"p50={diffs['p50_ms']:+6.2f}  "
              f"p95={diffs['p95_ms']:+7.2f}  "
              f"p99={diffs['p99_ms']:+7.2f}  "
              f"p99.9={diffs['p99_9_ms']:+7.2f}  "
              f"p99.99={diffs['p99_99_ms']:+7.2f}")
