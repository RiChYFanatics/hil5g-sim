#!/usr/bin/env python3
"""Generate two extra Mixed-BULK configs (C0_3, C0_75) as matched-load
comparators for the Burst family, plus an additional results-header line
documenting the H2 matched-load design.

C0_3  matches D100  (avg 0.3 Mbit/s/flow)
C0_75 matches D250  (avg 0.75 Mbit/s/flow)
C1_5  matches D500 and D1000 (already exists)
"""
import sys
sys.path.insert(0, "/home/opp_env/thesis_artifacts/archive/artifacts/commands")
from gen_fix3_ini import gen_sendscript, cap_to_name

NEW_CAPS = [0.3, 0.75]


def cap_block(scenario_name, base_name, rate_mbps):
    script = gen_sendscript(rate_mbps)
    lines = [
        f"[Config {scenario_name}]",
        f"extends = {base_name}",
        f'*.ue[0].app[1].sendScript = "{script}"',
        f'*.ue[0].app[2].sendScript = "{script}"',
        "",
    ]
    return "\n".join(lines)


def main():
    out = []
    out.append("# ============================================================")
    out.append("# Matched-load comparators for Burst family (H2 A/B test):")
    out.append("#   Mixed-BURST-RB{5,10}-D100  ~  Mixed-BULK-RB{5,10}-C0_3")
    out.append("#   Mixed-BURST-RB{5,10}-D250  ~  Mixed-BULK-RB{5,10}-C0_75")
    out.append("#   Mixed-BURST-RB{5,10}-D500  ~  Mixed-BULK-RB{5,10}-C1_5")
    out.append("#   Mixed-BURST-RB{5,10}-D1000 ~  Mixed-BULK-RB{5,10}-C1_5")
    out.append("# (matching is on average aggregate per-flow rate, not peak.)")
    out.append("# ============================================================")
    out.append("")
    for rb in (10, 5):
        for c in NEW_CAPS:
            name = f"Mixed-BULK-RB{rb}-C{cap_to_name(c)}"
            base = f"Mixed-BULK-Base-RB{rb}"
            out.append(cap_block(name, base, c))
    print("\n".join(out))


if __name__ == "__main__":
    main()
