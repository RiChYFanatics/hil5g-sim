#!/usr/bin/env python3
"""Append Fix 4 (Mixed-BURST) section to the canonical ini, then list configs.

Idempotent: if the BURST base config is already present, do nothing.
"""
from pathlib import Path
import sys

INI = Path("/home/opp_env/default_workspace/simu5g/simulations/nr/standalone/omnetpp.ini")
FIX4 = Path("/tmp/fix4_section.ini")
BACKUP = INI.with_suffix(".ini.bak_before_fix4")

text = INI.read_text()
if "[Config Mixed-BURST-Base-RB10]" in text:
    print("Fix 4 already applied (found Mixed-BURST-Base-RB10). Aborting.")
    sys.exit(0)

BACKUP.write_text(text)
print(f"Wrote backup: {BACKUP}")

new_section = FIX4.read_text().rstrip() + "\n"
new_text = text.rstrip() + "\n\n" + new_section
INI.write_text(new_text)
print(f"Appended {new_section.count(chr(10))} lines; new file length: {new_text.count(chr(10))}")

# Sanity print: list new burst configs
for L in new_text.splitlines():
    if L.startswith("[Config Mixed-BURST"):
        print("  +", L.strip())
