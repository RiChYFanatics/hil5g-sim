import sys
import pandas as pd
import numpy as np

inp = sys.argv[1]
out = sys.argv[2]
module_pat = sys.argv[3]
name_pat = sys.argv[4] if len(sys.argv) > 4 else "endToEndDelay"

df = pd.read_csv(inp)
df = df[df["type"] == "vector"].copy()

# Regex match (contains uses regex by default)
df = df[df["module"].astype(str).str.contains(module_pat, na=False, regex=True)]
df = df[df["name"].astype(str).str.contains(name_pat, na=False, regex=True)]

def parse_series(x):
    if pd.isna(x): return np.array([], dtype=float)
    s = str(x).strip()
    if not s or s == "nan": return np.array([], dtype=float)
    return np.array([float(v) for v in s.split()], dtype=float)

def rfc3550_jitter_ms(samples_ms):
    if len(samples_ms) < 2: return np.nan
    d = np.diff(samples_ms)
    j = 0.0
    for di in d:
        j += (abs(di) - j) / 16.0
    return j

# Collect per-run, across all matching vectors
by_run = {}
for _, row in df.iterrows():
    run = row["run"]
    times = parse_series(row.get("vectime", np.nan))
    vals  = parse_series(row.get("vecvalue", np.nan))  # seconds
    if len(vals) == 0:
        continue
    delays_ms = vals * 1000.0

    if len(times) == len(delays_ms) and len(times) > 0:
        pairs = np.column_stack([times, delays_ms])
    else:
        pairs = np.column_stack([np.arange(len(delays_ms)), delays_ms])

    by_run.setdefault(run, []).append(pairs)

rows = []
for run, chunks in by_run.items():
    all_pairs = np.vstack(chunks)
    all_pairs = all_pairs[np.argsort(all_pairs[:, 0])]
    delays_ms = all_pairs[:, 1]

    rows.append({
        "run": run,
        "n_samples": int(len(delays_ms)),
        "p50_ms": float(np.percentile(delays_ms, 50)),
        "p95_ms": float(np.percentile(delays_ms, 95)),
        "mean_ms": float(np.mean(delays_ms)),
        "jitter_mad_ms": float(np.mean(np.abs(np.diff(delays_ms)))) if len(delays_ms) > 1 else np.nan,
        "jitter_rfc_ms": float(rfc3550_jitter_ms(delays_ms)),
        "p99_ms": float(np.percentile(delays_ms, 99)),
        "p99_9_ms": float(np.percentile(delays_ms, 99.9)),
        "p99_99_ms": float(np.percentile(delays_ms, 99.99)),
    })

outdf = pd.DataFrame(rows).sort_values("run")
outdf.to_csv(out, index=False)
print("Wrote:", out)
print(outdf.to_string(index=False))
