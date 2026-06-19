#!/usr/bin/env python3
import argparse
import os
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

LOAD_ORDER = ["LIGHT", "MED", "HEAVY2"]

# What we want to compare for UDP endToEndDelay at server.app[0]
# (UDP-only vs Mixed) x (RB10 vs RB5) over load levels.
UDP_FILES = {
    "UDP-only RB10": {
        "LIGHT": "UDP-LIGHT-RB10_UDP_summary.csv",
        "MED": "UDP-MED-RB10_UDP_summary.csv",
        "HEAVY2": "UDP-HEAVY2-RB10_UDP_summary.csv",
    },
    "Mixed RB10 (UDP)": {
        "LIGHT": "Mixed-UDP-TCP-INT-LIGHT-RB10-BAL_UDP_summary.csv",
        "MED": "Mixed-UDP-TCP-INT-MED-RB10-BAL_UDP_summary.csv",
        "HEAVY2": "Mixed-UDP-TCP-INT-HEAVY2-RB10-BAL_UDP_summary.csv",
    },
    "UDP-only RB5": {
        "LIGHT": "UDP-LIGHT-RB5_UDP_summary.csv",
        "MED": "UDP-MED-RB5_UDP_summary.csv",
        "HEAVY2": "UDP-HEAVY2-RB5_UDP_summary.csv",
    },
    "Mixed RB5 (UDP)": {
        "LIGHT": "Mixed-UDP-TCP-INT-LIGHT-RB5-BAL_UDP_summary.csv",
        "MED": "Mixed-UDP-TCP-INT-MED-RB5-BAL_UDP_summary.csv",
        "HEAVY2": "Mixed-UDP-TCP-INT-HEAVY2-RB5-BAL_UDP_summary.csv",
    },
}

METRICS = {
    "p50_ms": "p50 latency (ms)",
    "p95_ms": "p95 latency (ms)",
    "mean_ms": "mean latency (ms)",
    "jitter_mad_ms": "jitter MAD (ms)",
    "jitter_rfc_ms": "jitter RFC3550-like (ms)",
}


def read_summary_csv(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    # Common case: run names are stored in an unnamed first column
    if "run" not in df.columns:
        if df.columns[0].lower().startswith("unnamed"):
            df = df.rename(columns={df.columns[0]: "run"})
        else:
            # If the first column looks like run IDs, rename it
            df = df.rename(columns={df.columns[0]: "run"})
    return df


def agg_metric(df: pd.DataFrame, metric: str) -> tuple[float, float, int]:
    """Return (mean, std, n_runs) across repetitions."""
    s = pd.to_numeric(df[metric], errors="coerce").dropna()
    return float(s.mean()), float(s.std(ddof=1)) if len(s) > 1 else 0.0, int(len(s))


def ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def plot_metric(series_map: dict, metric: str, ylabel: str, outpath: Path, title: str) -> None:
    x = list(range(len(LOAD_ORDER)))
    xlabels = LOAD_ORDER

    plt.figure()
    for label, pts in series_map.items():
        # pts: list of (mean, std, n)
        means = [p[0] for p in pts]
        stds = [p[1] for p in pts]
        ns = [p[2] for p in pts]

        # Use std as error bars (n is small=5; std is fine + honest)
        plt.errorbar(x, means, yerr=stds, marker="o", capsize=3, label=label)

    plt.xticks(x, xlabels)
    plt.xlabel("Load level")
    plt.ylabel(ylabel)
    plt.title(title)
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(outpath, dpi=200)
    plt.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--summaries", default="~/thesis_artifacts/summaries", help="Folder with *_summary.csv")
    ap.add_argument("--outdir", default="~/thesis_artifacts/plots", help="Where to write PNGs")
    ap.add_argument("--show", action="store_true", help="Also show plots interactively")
    args = ap.parse_args()

    summaries_dir = Path(os.path.expanduser(args.summaries))
    outdir = Path(os.path.expanduser(args.outdir))
    ensure_dir(outdir)

    # Build series_map per metric: label -> [ (mean,std,n) for each load ]
    for metric, ylabel in METRICS.items():
        series_map = {}
        for label, files_by_load in UDP_FILES.items():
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
            print(f"[WARN] No data found for metric '{metric}'.")
            continue

        outpath = outdir / f"UDP_{metric}.png"
        title = f"UDP endToEndDelay @ server.app[0] — {ylabel}"
        plot_metric(series_map, metric, ylabel, outpath, title)
        print(f"[OK] wrote {outpath}")

    if args.show:
        # If you want interactive, easiest is to re-run one metric manually.
        print("[INFO] --show is set, but plots are saved then closed. Re-run and comment out plt.close() if needed.")


if __name__ == "__main__":
    main()
