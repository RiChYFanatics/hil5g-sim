#!/usr/bin/env python3
"""
Generates the Fix 3 omnetpp.ini section: Mixed-BULK family (14 scenarios)
and bulk-TCP-revised Mixed-TRADEOFF family (6 scenarios), using
TcpSessionApp + TcpSinkApp with a sendScript-based per-flow rate cap.

Rate-cap implementation: app-layer write gating. The script writes
chunk_bytes into the socket every chunk_ms milliseconds. TCP delivers
as fast as the network allows; if the radio cannot sustain the offered
rate, TCP self-paces and the achieved throughput becomes the air
interface bottleneck (which is what we want to observe at high caps).
"""

# --- script parameters ----
T_START = 1.5     # first write (must be after TcpSessionApp.tOpen of ~1.0s)
T_END   = 20.0    # last write (== tClose; final write at this time is fine)
CHUNK_MS = 10     # write granularity
# Caps rescaled to RB10 reality (per-flow saturation observed at ~1.88 Mbit/s
# under 2-flow + UDP-foreground contention). Sweep spans below/at/above sat.
MIXED_CAPS = [0.25, 0.5, 1, 1.5, 2, 2.5, 3]   # Mbit/s, per-flow
# Tradeoff: anti-correlated TCP intensity vs UDP dominance.
TRADEOFF_CAPS = {"U20": 3, "U50": 1.5, "U80": 0.5}  # cap per U-level


def gen_sendscript(rate_mbps, t_start=T_START, t_end=T_END, chunk_ms=CHUNK_MS):
    """Generate the sendScript string for a target per-flow rate.

    rate_mbps × 125 = bytes per ms. chunk_bytes = rate_mbps × 125 × chunk_ms.
    Entries are 'time_in_seconds numBytes;...' (no unit suffix; INET parser
    rejects 'B').
    """
    chunk_bytes = max(1, round(rate_mbps * 125 * chunk_ms))
    chunk_s = chunk_ms / 1000.0
    entries = []
    t = t_start
    while t <= t_end + 1e-9:
        entries.append(f"{t:.3f} {chunk_bytes}")
        t += chunk_s
    return ";".join(entries)


def cap_to_name(c):
    """Convert a cap value to a config-name fragment. 0.25 -> '0_25', 1 -> '1', 1.5 -> '1_5'."""
    if float(c).is_integer():
        return str(int(c))
    return str(c).replace(".", "_")


def bulk_base(name, rb, udp_send_interval_ms=5, udp_msg=1200,
              tcp_port_base=5001):
    """Common bulk-base block for both Mixed-BULK and Tradeoff."""
    lines = []
    lines.append(f"[Config {name}]")
    lines.append("extends = Standalone")
    lines.append(f"**.numBands = {rb}")
    lines.append("")
    lines.append("*.ue[*].numApps = 3")
    lines.append("*.server.numApps = 3")
    lines.append("")
    lines.append("# UDP foreground flow (UE app[0] -> server.app[0])")
    lines.append('*.ue[0].app[0].typename = "UdpBasicApp"')
    lines.append('*.ue[0].app[0].destAddresses = "server"')
    lines.append("*.ue[0].app[0].destPort = 3000")
    lines.append("*.ue[0].app[0].localPort = 3088")
    lines.append(f"*.ue[0].app[0].messageLength = {udp_msg}B")
    lines.append(f"*.ue[0].app[0].sendInterval = {udp_send_interval_ms}ms")
    lines.append("*.ue[0].app[0].startTime = uniform(0.8s,1.2s)")
    lines.append("")
    lines.append('*.server.app[0].typename = "UdpSink"')
    lines.append("*.server.app[0].localPort = 3000")
    lines.append("")
    lines.append("# Two bulk TCP flows from UE to server, persistent, rate-capped via sendScript")
    for i, port in enumerate([5001, 5002], start=1):
        lines.append(f'*.ue[0].app[{i}].typename = "TcpSessionApp"')
        lines.append(f"*.ue[0].app[{i}].active = true")
        lines.append(f"*.ue[0].app[{i}].localPort = -1")
        lines.append(f'*.ue[0].app[{i}].connectAddress = "server"')
        lines.append(f"*.ue[0].app[{i}].connectPort = {port}")
        lines.append(f"*.ue[0].app[{i}].tOpen = uniform(0.8s, 1.1s)")
        lines.append(f"*.ue[0].app[{i}].tSend = 1.5s")
        lines.append(f"*.ue[0].app[{i}].tClose = 20s")
        # sendBytes must be 0 when sendScript is used (else TcpSessionApp errors)
        lines.append(f"*.ue[0].app[{i}].sendBytes = 0B")
        lines.append(f'*.ue[0].app[{i}].dataTransferMode = "bytecount"')
        lines.append("")
    for i, port in enumerate([5001, 5002], start=1):
        lines.append(f'*.server.app[{i}].typename = "TcpSinkApp"')
        lines.append(f"*.server.app[{i}].localPort = {port}")
    lines.append("")
    return "\n".join(lines)


def cap_block(scenario_name, base_name, rate_mbps):
    """Leaf scenario: extends base, sets sendScript per flow."""
    script = gen_sendscript(rate_mbps)
    lines = []
    lines.append(f"[Config {scenario_name}]")
    lines.append(f"extends = {base_name}")
    lines.append(f"*.ue[0].app[1].sendScript = \"{script}\"")
    lines.append(f"*.ue[0].app[2].sendScript = \"{script}\"")
    lines.append("")
    return "\n".join(lines)


def tradeoff_block(scenario_name, base_name, udp_send_interval_ms, rate_mbps):
    """Tradeoff leaf: override UDP rate AND TCP cap."""
    script = gen_sendscript(rate_mbps)
    lines = []
    lines.append(f"[Config {scenario_name}]")
    lines.append(f"extends = {base_name}")
    lines.append(f"*.ue[0].app[0].sendInterval = {udp_send_interval_ms}ms")
    lines.append(f"*.ue[0].app[1].sendScript = \"{script}\"")
    lines.append(f"*.ue[0].app[2].sendScript = \"{script}\"")
    lines.append("")
    return "\n".join(lines)


def main():
    out = []
    out.append("# ============================================================")
    out.append("# Fix 3: Mixed-BULK family + bulk-TCP Tradeoff")
    out.append("# Replaces the old TcpBasicClientApp (req/reply) cross-traffic")
    out.append("# with TcpSessionApp bulk + per-flow app-layer rate cap.")
    out.append("# Server-side sink is TcpSinkApp; record endToEndDelay at sink.")
    out.append("# ============================================================")
    out.append("")

    # Mixed-BULK base: UDP foreground = Mixed-MED (1200B @ 5ms = 200 pps)
    out.append(bulk_base("Mixed-BULK-Base-RB10", rb=10))
    out.append(bulk_base("Mixed-BULK-Base-RB5",  rb=5))

    # Cap sweep × 2 RB
    for rb in (10, 5):
        for c in MIXED_CAPS:
            name = f"Mixed-BULK-RB{rb}-C{cap_to_name(c)}"
            base = f"Mixed-BULK-Base-RB{rb}"
            out.append(cap_block(name, base, c))

    # Tradeoff family rebuilt on the same base (just different UDP rate + cap)
    out.append("# ---- Tradeoff family rebuilt with bulk TCP ----")
    out.append(bulk_base("Mixed-TRADEOFF-Base-RB10", rb=10, udp_send_interval_ms=5))
    out.append(bulk_base("Mixed-TRADEOFF-Base-RB5",  rb=5,  udp_send_interval_ms=5))

    udp_ms_per_U = {"U20": 10, "U50": 5, "U80": 3}
    for rb in (10, 5):
        for u, cap in TRADEOFF_CAPS.items():
            name = f"Mixed-TRADEOFF-RB{rb}-{u}"
            base = f"Mixed-TRADEOFF-Base-RB{rb}"
            out.append(tradeoff_block(name, base, udp_ms_per_U[u], cap))

    print("\n".join(out))


if __name__ == "__main__":
    main()
