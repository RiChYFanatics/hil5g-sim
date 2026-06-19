#!/usr/bin/env python3
import argparse
import os
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

LOAD_ORDER = ["LIGHT", "MED", "HEAVY2"]

# TCP endToEndDelay is recorded at UE TCP client apps (your RTT-like KPI)
TCP_FILES = {
    "Mixed RB10 (TCP)": {
        "LIGHT": "Mixed-UDP-TCP-INT-LIGHT-RB10-BAL_TCP_summary.csv",
        "MED": "Mixed-UDP-TCP-INT-MED-RB10-BAL_TCP_summary.csv",
        "HEAVY2": "Mixed-UDP-TCP-INT-HEAVY2-RB10-BAL_TCP_summary.csv",
    },
    "Mixed RB5 (TCP)": {
        "LIGHT": "Mixed-UDP-TCP-INT-LIGHT-RB5-BAL_TCP_summary.csv",
        "MED": "Mixed-UDP-TCP-INT-MED-RB5-BAL_TCP_summary.csv",
        "HEAVY2": "Mixed-UDP-TCP-INT-HEAVY2-RB5-BAL_TCP_summary.csv",
    },
}

METRICS = {
    "p50_ms": "p50 RTT-like delay (ms)",
    "p95_ms": "p95 RTT-like delay (ms)",
    "mean_ms": "mean RTT-like delay (ms)",
    "jitter_mad_ms": "jitter MAD (ms)",
    "jitter_rfc_ms": "jitter RFC3550-like (ms)",
}


def read_summary_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    if "run" not in df.columns:
        if df.columns[0].lower().startswith("unnamed"):
            df = df.rename(columns={df.columns[0]: "run"})
        else:
            df = df.rename(columns={df.columns[0]: "run"})
    return df


def agg_metric(df: pd.DataFrame, metric: str) -> tuple[float, float, int]:
    s = pd.to_numeric(df[metric], errors="coerce").dropna()
    return float(s.mean()), float(s.std(ddof=1)) if len(s) > 1 else 0.0, int(len(s))


def plot_metric(series_map: dict, ylabel: str, outpath: Path, title: str) -> None:
    x = list(range(len(LOAD_ORDER)))
    plt.figure()
    for label, pts in series_map.items():
        means = [p[0] for p in pts]
        stds = [p[1] for p in pts]
        plt.errorbar(x, means, yerr=stds, marker="o", capsize=3, label=label)

    plt.xticks(x, LOAD_ORDER)
    plt.xlabel("Load level (UDP load sweep; TCP background present)")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summaries", default="~/thesis_artifacts/summaries")
    ap.add_argument("--outdir", default="~/thesis_artifacts/plots")
    args = ap.parse_args()

    summaries_dir = Path(os.path.expanduser(args.summaries))
    outdir = Path(os.path.expanduser(args.outdir))
    outdir.mkdir(parents=True, exist_ok=True)

    for metric, ylabel in METRICS.items():
        series_map = {}
        for label, files_by_load in TCP_FILES.items():
            pts = []
            ok = True
            for load in LOAD_ORDER:
                f = files_by_load.get(load)
                path = summaries_dir / f
                if not path.exists():
                    print(f"[WARN] missing {path} -> skipping series '{label}' for metric '{metric}'")
                    ok = False
                    break
                df = read_summary_csv(path)
                m, sd, n = agg_metric(df, metric)
                pts.append((m, sd, n))
            if ok:
                series_map[label] = pts

        if not series_map:
            print(f"[WARN] No data for metric '{metric}'.")
            continue

        outpath = outdir / f"TCP_{metric}.png"
        title = f"TCP endToEndDelay @ UE client(s) — {ylabel}"
        plot_metric(series_map, ylabel, outpath, title)
        print(f"[OK] wrote {outpath}")


if __name__ == "__main__":
    main()
