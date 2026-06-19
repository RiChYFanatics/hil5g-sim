#!/usr/bin/env python3
"""
Generates Fix 4 Mixed-BURST family ini section.

8 scenarios: Mixed-BURST-RB{5,10}-D{100,250,500,1000}.
Per-flow ON-phase rate cap = 3 Mbit/s (rescaled from HIL's 60 to fit sim cell).
Two background TCP flows, phase-synced (same sendScript).
UDP foreground = Mixed-MED (1200B @ 200 pps).

Per the user's choice on burst realisation, each ON-phase writes
(rate * ON_duration) bytes into the TCP socket at burst start. TCP delivers
as fast as the radio allows; if the cell can't keep up the queue builds
during ON and drains during OFF.
"""

BURST_RATE_MBPS = 3.0           # per flow during ON phase
DUTY_CYCLES_MS = [
    (100, 900),                  # D100: 10% duty
    (250, 750),                  # D250: 25% duty
    (500, 500),                  # D500: 50% duty
    (1000, 1000),                # D1000: 50% duty, long period
]

T_START_FIRST_BURST = 1.5        # first burst start (= tSend for TcpSessionApp)
T_END = 20.0                     # last allowed burst start

def gen_burst_script(on_ms, off_ms, rate_mbps=BURST_RATE_MBPS,
                     t_start=T_START_FIRST_BURST, t_end=T_END):
    """Return a sendScript string: one entry per burst start.
    Burst bytes = rate_mbps * on_ms * 125."""
    burst_bytes = max(1, round(rate_mbps * on_ms * 125))
    period_s = (on_ms + off_ms) / 1000.0
    entries = []
    t = t_start
    while t <= t_end + 1e-9:
        entries.append(f"{t:.3f} {burst_bytes}")
        t += period_s
    return ";".join(entries)


def bulk_base(name, rb):
    """Burst base block: same UDP foreground and TCP machinery as Mixed-BULK."""
    lines = []
    lines.append(f"[Config {name}]")
    lines.append("extends = Standalone")
    lines.append(f"**.numBands = {rb}")
    lines.append("")
    lines.append("*.ue[*].numApps = 3")
    lines.append("*.server.numApps = 3")
    lines.append("")
    lines.append("# UDP foreground = Mixed-MED")
    lines.append('*.ue[0].app[0].typename = "UdpBasicApp"')
    lines.append('*.ue[0].app[0].destAddresses = "server"')
    lines.append("*.ue[0].app[0].destPort = 3000")
    lines.append("*.ue[0].app[0].localPort = 3088")
    lines.append("*.ue[0].app[0].messageLength = 1200B")
    lines.append("*.ue[0].app[0].sendInterval = 5ms")
    lines.append("*.ue[0].app[0].startTime = uniform(0.8s,1.2s)")
    lines.append("")
    lines.append('*.server.app[0].typename = "UdpSink"')
    lines.append("*.server.app[0].localPort = 3000")
    lines.append("")
    lines.append("# Two bursty TCP flows, phase-synced (same sendScript on both)")
    for i, port in enumerate([5001, 5002], start=1):
        lines.append(f'*.ue[0].app[{i}].typename = "TcpSessionApp"')
        lines.append(f"*.ue[0].app[{i}].active = true")
        lines.append(f"*.ue[0].app[{i}].localPort = -1")
        lines.append(f'*.ue[0].app[{i}].connectAddress = "server"')
        lines.append(f"*.ue[0].app[{i}].connectPort = {port}")
        lines.append(f"*.ue[0].app[{i}].tOpen = uniform(0.8s, 1.1s)")
        lines.append(f"*.ue[0].app[{i}].tSend = 1.5s")
        lines.append(f"*.ue[0].app[{i}].tClose = 20s")
        lines.append(f"*.ue[0].app[{i}].sendBytes = 0B")
        lines.append(f'*.ue[0].app[{i}].dataTransferMode = "bytecount"')
        lines.append("")
    for i, port in enumerate([5001, 5002], start=1):
        lines.append(f'*.server.app[{i}].typename = "TcpSinkApp"')
        lines.append(f"*.server.app[{i}].localPort = {port}")
    lines.append("")
    return "\n".join(lines)


def burst_leaf(name, base, on_ms, off_ms):
    script = gen_burst_script(on_ms, off_ms)
    lines = [
        f"[Config {name}]",
        f"extends = {base}",
        f"# Duty cycle: ON={on_ms}ms, OFF={off_ms}ms; burst rate={BURST_RATE_MBPS} Mbit/s/flow",
        f"*.ue[0].app[1].sendScript = \"{script}\"",
        f"*.ue[0].app[2].sendScript = \"{script}\"",
        "",
    ]
    return "\n".join(lines)


def main():
    out = []
    out.append("# ============================================================")
    out.append("# Fix 4: Mixed-BURST family")
    out.append("# Persistent TCP via TcpSessionApp; app-layer write gating: one")
    out.append("# burst's worth of bytes is written at the start of each ON-phase,")
    out.append("# nothing during OFF-phase. ON rate = 3 Mbit/s per flow (rescaled")
    out.append("# from HIL's 60 to fit the sim's RB10/RB5 saturation point).")
    out.append("# Both bg flows share the same sendScript -> phase-synced.")
    out.append("# ============================================================")
    out.append("")
    out.append(bulk_base("Mixed-BURST-Base-RB10", rb=10))
    out.append(bulk_base("Mixed-BURST-Base-RB5",  rb=5))

    for rb in (10, 5):
        for on_ms, off_ms in DUTY_CYCLES_MS:
            name = f"Mixed-BURST-RB{rb}-D{on_ms}"
            base = f"Mixed-BURST-Base-RB{rb}"
            out.append(burst_leaf(name, base, on_ms, off_ms))

    print("\n".join(out))


if __name__ == "__main__":
    main()
