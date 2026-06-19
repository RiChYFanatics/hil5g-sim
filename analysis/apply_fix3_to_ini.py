#!/usr/bin/env python3
"""
Surgically rewrite omnetpp.ini for Fix 3:
  - Remove the old Mixed-UDP-TCP-INT-* family (LIGHT/MED/HEAVY/HEAVY2 x RB5/RB10).
  - Preserve UDP-HEAVY2-RB5 and UDP-HEAVY2-RB10 (they happen to be defined
    interleaved inside that block).
  - Remove the old Mixed-TRADEOFF-* family (replaced by bulk version below).
  - Append the new Fix 3 section (Mixed-BULK + bulk-TCP Tradeoff).
  - Add server.app[*].endToEndDelay recording rule for TcpSinkApp delays.

Idempotent: re-running with the new ini is a no-op (the markers are checked).
"""

import re, sys
from pathlib import Path

INI = Path("/home/opp_env/default_workspace/simu5g/simulations/nr/standalone/omnetpp.ini")
FIX3_BLOCK = Path("/tmp/fix3_section.ini")
BACKUP = INI.with_suffix(".ini.bak_before_fix3")

text = INI.read_text()

if "[Config Mixed-BULK-Base-RB10]" in text:
    print("Fix 3 already applied (found Mixed-BULK-Base-RB10). Aborting.")
    sys.exit(0)

# Make a backup
BACKUP.write_text(text)
print(f"Wrote backup: {BACKUP}")

lines = text.splitlines()

# 1. Find and extract the UDP-HEAVY2-RB{5,10} blocks - we want to keep these
# They live between the Mixed-UDP-TCP-INT-HEAVY2-RB5-BAL and Mixed-UDP-TCP-INT-HEAVY2-RB10-BAL
keep_blocks = []
def find_config(name):
    """Return (start_idx, end_idx_exclusive) for [Config name] section."""
    for i, L in enumerate(lines):
        if L.strip() == f"[Config {name}]":
            j = i + 1
            while j < len(lines) and not lines[j].lstrip().startswith("[Config "):
                j += 1
            # trim trailing blank lines
            while j > i + 1 and lines[j-1].strip() == "":
                j -= 1
            return i, j
    return None

for cfg in ["UDP-HEAVY2-RB5", "UDP-HEAVY2-RB10"]:
    rng = find_config(cfg)
    if rng is None:
        raise RuntimeError(f"Could not find [Config {cfg}]")
    keep_blocks.append("\n".join(lines[rng[0]:rng[1]]))

# 2. Identify the line range to DELETE: from the "Balanced mixed (RB10): ..."
#    section header all the way through the end of the Tradeoff family,
#    stopping right before the KNEE block.
def find_line(pat, start=0):
    for i in range(start, len(lines)):
        if re.search(pat, lines[i]):
            return i
    return None

del_start = find_line(r"^# Balanced mixed \(RB10\): UDP load sweep")
if del_start is None:
    # fallback: start at the section banner line that precedes it
    del_start = find_line(r"^# =+\s*$")
    while del_start is not None and "Balanced mixed" not in lines[del_start+1] and "Balanced mixed" not in lines[del_start+2]:
        del_start = find_line(r"^# =+\s*$", del_start+1)
    # walk back to the leading banner line
del_start_banner = del_start - 1  # the '# ============================' line above
while del_start_banner > 0 and lines[del_start_banner].strip().startswith("#"):
    del_start_banner -= 1
del_start_banner += 1

# Find KNEE block start
knee_start = find_line(r"^# Hours-long knee sweep")
if knee_start is None:
    raise RuntimeError("Could not find KNEE block")
# Walk back to its banner
knee_banner = knee_start - 1
while knee_banner > 0 and lines[knee_banner].strip().startswith("#"):
    knee_banner -= 1
knee_banner += 1

del_end = knee_banner  # exclusive

print(f"Will delete lines [{del_start_banner+1}, {del_end+1}) "
      f"({del_end - del_start_banner} lines)")

# 3. Build the new file
new_block_text = FIX3_BLOCK.read_text().rstrip() + "\n"

# Glue the UDP-HEAVY2 configs back in at the top of the new section
udp_heavy2_section = (
    "\n\n# ============================\n"
    "# UDP-only HEAVY2 baselines (preserved from old Mixed-INT block)\n"
    "# ============================\n\n"
    + "\n\n".join(keep_blocks)
    + "\n"
)

new_lines = (
    lines[:del_start_banner]
    + udp_heavy2_section.splitlines()
    + [""]
    + new_block_text.splitlines()
    + [""]
    + lines[del_end:]
)

# 4. Make the server.app[*] endToEndDelay recording rule generic
# Find the line "**.server.app[0].endToEndDelay.result-recording-modes = vector,histogram"
# and replace with "**.server.app[*].endToEndDelay.result-recording-modes = vector,histogram"
# (this captures TcpSinkApp delay for bulk scenarios)
final_text_lines = []
swapped = 0
for L in new_lines:
    if L.strip() == "**.server.app[0].endToEndDelay.result-recording-modes = vector,histogram":
        if swapped == 0:
            # Only swap the rule under the "# UDP/Mixed KPI" block (the simple top-level one)
            final_text_lines.append("**.server.app[*].endToEndDelay.result-recording-modes = vector,histogram")
            swapped += 1
            continue
    final_text_lines.append(L)
print(f"Swapped server.app[0] -> server.app[*] recording rule: {swapped} occurrence(s)")

INI.write_text("\n".join(final_text_lines) + "\n")
print(f"Wrote: {INI}")
print(f"New file length: {len(final_text_lines)} lines")
