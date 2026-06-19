#!/usr/bin/env bash
set -euo pipefail

CFG="${1:?Usage: kpi_delay.sh <ConfigName> <module_regex> <name_regex> <tag>}"
MOD_RE="${2:?module_regex required}"
NAME_RE="${3:?name_regex required}"
TAG="${4:?tag required (e.g., UDP or TCP)}"

SIMDIR="$HOME/default_workspace/simu5g/simulations/nr/standalone"
RESDIR="$SIMDIR/results"
EXPORTDIR="$HOME/thesis_artifacts/exports"
SUMDIR="$HOME/thesis_artifacts/summaries"
PY="$HOME/thesis_artifacts/archive/artifacts/commands/summarize_vectors_csv.py"

mkdir -p "$EXPORTDIR" "$SUMDIR"

if [ ! -d "$RESDIR/$CFG" ]; then
  echo "ERROR: results folder not found: $RESDIR/$CFG"
  exit 2
fi

shopt -s nullglob
vecfiles=( "$RESDIR/$CFG"/*.vec )
if [ ${#vecfiles[@]} -eq 0 ]; then
  echo "ERROR: no .vec files found in $RESDIR/$CFG/"
  exit 3
fi

echo "=== Exporting vectors for: $CFG ($TAG) ==="
opp_scavetool x -F CSV-R \
  -o "$EXPORTDIR/${CFG}_${TAG}_vectors.csv" \
  -f 'type =~ "vector" and name =~ "*endToEndDelay*"' \
  "${vecfiles[@]}"

echo "=== Summarizing p50/p95/jitter for: $CFG ($TAG) ==="
python3 "$PY" \
  "$EXPORTDIR/${CFG}_${TAG}_vectors.csv" \
  "$SUMDIR/${CFG}_${TAG}_summary.csv" \
  "$MOD_RE" \
  "$NAME_RE"

echo "DONE:"
echo "  Export:  $EXPORTDIR/${CFG}_${TAG}_vectors.csv"
echo "  Summary: $SUMDIR/${CFG}_${TAG}_summary.csv"
