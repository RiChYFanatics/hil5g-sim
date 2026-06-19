from pathlib import Path
import re
import pandas as pd
import matplotlib.pyplot as plt

BASE = Path(r"C:\Users\fhgfg\Desktop\Thesis")
SUM_DIR = BASE / "data" / "summaries"
FIG_DIR = BASE / "figures" / "thesis"
FIG_DIR.mkdir(parents=True, exist_ok=True)

pattern = re.compile(r"Mixed-TRADEOFF-RB(?P<rb>\d+)-U(?P<level>\d+)_(?P<traffic>UDP|TCP)_summary\.csv")

rows = []
for f in SUM_DIR.glob("Mixed-TRADEOFF-*_*_summary.csv"):
    m = pattern.match(f.name)
    if not m:
        continue
    df = pd.read_csv(f)
    rows.append({
        "file": f.name,
        "rb": f"RB{m.group('rb')}",
        "level_num": int(m.group("level")),
        "level": f"U{m.group('level')}",
        "traffic": m.group("traffic"),
        "p50_ms_mean": df["p50_ms"].mean(),
        "p95_ms_mean": df["p95_ms"].mean(),
        "mean_ms_mean": df["mean_ms"].mean(),
        "jitter_mad_ms_mean": df["jitter_mad_ms"].mean(),
        "jitter_rfc_ms_mean": df["jitter_rfc_ms"].mean(),
        "p50_ms_std": df["p50_ms"].std(ddof=1),
        "p95_ms_std": df["p95_ms"].std(ddof=1),
        "mean_ms_std": df["mean_ms"].std(ddof=1),
        "jitter_mad_ms_std": df["jitter_mad_ms"].std(ddof=1),
        "jitter_rfc_ms_std": df["jitter_rfc_ms"].std(ddof=1),
    })

if not rows:
    raise SystemExit(f"No tradeoff summary files found in {SUM_DIR}")

agg = pd.DataFrame(rows).sort_values(["traffic", "rb", "level_num"])
agg.to_csv(FIG_DIR / "tradeoff_agg_results.csv", index=False)

level_order = ["U20", "U50", "U80"]

def make_plot(traffic: str, metric_col: str, err_col: str, ylabel: str, out_name: str):
    sub = agg[agg["traffic"] == traffic].copy()
    if sub.empty:
        return

    plt.figure(figsize=(7, 4.5))
    for rb in ["RB10", "RB5"]:
        d = sub[sub["rb"] == rb].copy()
        if d.empty:
            continue
        d["level"] = pd.Categorical(d["level"], categories=level_order, ordered=True)
        d = d.sort_values("level")
        plt.errorbar(
            d["level"],
            d[metric_col],
            yerr=d[err_col],
            marker="o",
            capsize=4,
            label=rb,
        )

    plt.xlabel("Tradeoff level")
    plt.ylabel(ylabel)
    plt.title(f"{traffic} {ylabel} vs tradeoff level")
    plt.legend()
    plt.tight_layout()
    plt.savefig(FIG_DIR / out_name, dpi=300)
    plt.close()

make_plot("UDP", "p95_ms_mean", "p95_ms_std", "p95 latency (ms)", "tradeoff_udp_p95.png")
make_plot("TCP", "p95_ms_mean", "p95_ms_std", "p95 latency (ms)", "tradeoff_tcp_p95.png")
make_plot("UDP", "jitter_mad_ms_mean", "jitter_mad_ms_std", "Jitter MAD (ms)", "tradeoff_udp_jitter_mad.png")
make_plot("TCP", "jitter_mad_ms_mean", "jitter_mad_ms_std", "Jitter MAD (ms)", "tradeoff_tcp_jitter_mad.png")

print("Wrote:")
print(FIG_DIR / "tradeoff_agg_results.csv")
print(FIG_DIR / "tradeoff_udp_p95.png")
print(FIG_DIR / "tradeoff_tcp_p95.png")
print(FIG_DIR / "tradeoff_udp_jitter_mad.png")
print(FIG_DIR / "tradeoff_tcp_jitter_mad.png")