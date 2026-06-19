#!/usr/bin/env python3
"""
Compute per-scenario achieved aggregate TCP throughput from .sca files.

For BULK/Tradeoff scenarios the TCP sinks are server.app[1] and server.app[2].
For TCP-baseline scenarios the TCP sinks are server.app[0..N-1] (TcpEchoApp);
we report request-side received bytes the same way.

Output: data/fix3_throughput.csv with columns:
  scenario, rep, n_tcp_flows, bytes_received, mbps_achieved, mbps_cap_per_flow, mbps_cap_aggregate
"""

import csv, os, re, glob, sys

RES = "/home/opp_env/default_workspace/simu5g/simulations/nr/standalone/results"
OUT_CSV = "/home/opp_env/thesis_artifacts/data/fix3_throughput.csv"

ACTIVE_WINDOW_S = 18.5   # tSend=1.5 -> tClose=20

CAP_FROM_BULK = {
    "C0_25": 0.25, "C0_3": 0.3, "C0_5": 0.5, "C0_75": 0.75,
    "C1": 1.0, "C1_5": 1.5, "C2": 2.0, "C2_5": 2.5, "C3": 3.0,
}
# For BURST scenarios, "cap" is the average per-flow rate (= burst_rate × duty).
# Burst_rate is 3 Mbit/s/flow in all 8 configs.
BURST_AVG_FROM_D = {
    "D100":  0.3,    # 100/1000  duty
    "D250":  0.75,   # 250/1000
    "D500":  1.5,    # 500/1000
    "D1000": 1.5,    # 1000/2000
}
CAP_FROM_TRADEOFF = {"U20": 3.0, "U50": 1.5, "U80": 0.5}


def scenario_cap(cfg):
    if cfg.startswith("Mixed-BULK-"):
        c = cfg.rsplit("-", 1)[1]
        return CAP_FROM_BULK.get(c)
    if cfg.startswith("Mixed-TRADEOFF-"):
        u = cfg.rsplit("-", 1)[1]
        return CAP_FROM_TRADEOFF.get(u)
    if cfg.startswith("Mixed-BURST-"):
        d = cfg.rsplit("-", 1)[1]
        return BURST_AVG_FROM_D.get(d)
    return None


def parse_sca(path):
    """Return list of (app_index, bytes) for server.app[*] packetReceived:sum(packetBytes)."""
    rows = []
    pat = re.compile(r"scalar SingleCell_Standalone\.server\.app\[(\d+)\] packetReceived:sum\(packetBytes\)\s+(\d+(?:\.\d+)?)")
    with open(path) as f:
        for L in f:
            m = pat.search(L)
            if m:
                rows.append((int(m.group(1)), float(m.group(2))))
    return rows


def main():
    out = []
    cfgs = sorted([d for d in os.listdir(RES) if os.path.isdir(os.path.join(RES, d)) and not d.startswith("_")])

    for cfg in cfgs:
        if not (cfg.startswith("Mixed-BULK-") or cfg.startswith("Mixed-TRADEOFF-")
                or cfg.startswith("Mixed-BURST-") or cfg.startswith("TCP-")):
            continue
        cap = scenario_cap(cfg)
        scadir = os.path.join(RES, cfg)
        for rep in range(5):
            scapath = os.path.join(scadir, f"{rep}.sca")
            if not os.path.exists(scapath):
                continue
            apps = parse_sca(scapath)
            if cfg.startswith("TCP-"):
                # all server.app[*] are TcpEchoApp; sum all
                tcp_bytes = sum(b for _, b in apps)
                n_flows = len(apps)
            else:
                # Mixed-BULK / Mixed-TRADEOFF / Mixed-BURST: server.app[0] is UdpSink, app[1..] are TcpSinkApp
                tcp_bytes = sum(b for i, b in apps if i >= 1)
                n_flows = sum(1 for i, _ in apps if i >= 1)
            mbps = tcp_bytes * 8 / 1e6 / ACTIVE_WINDOW_S
            cap_agg = (cap * n_flows) if cap is not None else None
            out.append({
                "scenario": cfg,
                "rep": rep,
                "n_tcp_flows": n_flows,
                "bytes_received": int(tcp_bytes),
                "mbps_achieved_aggregate": round(mbps, 3),
                "mbps_cap_per_flow": cap if cap is not None else "",
                "mbps_cap_aggregate": cap_agg if cap_agg is not None else "",
            })

    os.makedirs(os.path.dirname(OUT_CSV), exist_ok=True)
    with open(OUT_CSV, "w", newline="") as f:
        if not out:
            print("no rows", file=sys.stderr); sys.exit(1)
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader()
        for r in out:
            w.writerow(r)
    print(f"wrote {len(out)} rows to {OUT_CSV}")

    # Also print a compact per-scenario summary (mean across reps)
    by_cfg = {}
    for r in out:
        by_cfg.setdefault(r["scenario"], []).append(r["mbps_achieved_aggregate"])
    print()
    print(f"{'scenario':<32} {'cap_agg':>9} {'mean_achieved':>13} {'min':>7} {'max':>7}")
    for cfg in sorted(by_cfg):
        vals = by_cfg[cfg]
        cap_agg = ""
        for r in out:
            if r["scenario"] == cfg and r["mbps_cap_aggregate"] != "":
                cap_agg = r["mbps_cap_aggregate"]
                break
        avg = sum(vals)/len(vals)
        print(f"{cfg:<32} {str(cap_agg):>9} {avg:>13.2f} {min(vals):>7.2f} {max(vals):>7.2f}")


if __name__ == "__main__":
    main()
