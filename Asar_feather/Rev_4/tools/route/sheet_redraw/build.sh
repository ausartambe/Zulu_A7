#!/bin/sh
# Redraw the seven Asar sheets from the originals, draw them and check them:
#
#     bash build.sh <folder with the seven original SchDocs> <work folder> [sheet numbers, default 0 1 2 3 4 5 6]
#
# The originals are the sheets of git HEAD (unchanged since 355b6b0; md5 asar_a7_0..6: 3c11622a fa1b3f35 31ad3e0b a1cf175d
# 03c78ea6 4d60b4eb dcd1a524).  Nothing is written outside the work folder:
#   <work>/out/asar_a7_N.SchDoc    the redrawn sheets (UniqueIDs are random: two builds differ in bytes, not in content)
#   <work>/pic/asar_a7_N.png .pdf  each sheet as Altium prints it (DPI=300 bash build.sh ... for sharper pictures; default 200)
#   <work>/logN.txt                what sheetN.py printed (its first line is the comparison with the original)
#   <work>/check.txt               check.py --notes: project netlist against the originals, connections, grid, overlaps of
#                                  texts, wires and parts, the owner's rules (ground down, one ground per wire net, Arial only)
#   <work>/baseline_orig.txt, baseline_new.txt, baseline.diff
#                                  every net with its pins and every part with library, Comment, footprint and pin=net; the
#                                  diff may hold only the seven title-block parts FRAME1 to FRAME7, which the redraw removes
#   <work>/netlist_orig.txt, netlist_new.txt
#                                  the same project read by the independent reader ../../sch_netlist.py; must be identical
# A sheet without its sheetN.py is skipped; check.py then takes it from the originals.  The baseline and sch_netlist steps run
# only when all seven sheets were built.  At most two python processes run at a time.  Exit 1 when a sheet script fails, when
# check.py finds a HARD line, or when the baselines or the netlists differ by more than FRAME1 to FRAME7.
cd "$(dirname "$0")" || exit 1
S="$1"; O="$2"
if [ -z "$S" ] || [ -z "$O" ]; then echo "usage: bash build.sh <originals> <work folder> [0 1 2 ...]"; exit 2; fi
shift 2
N="${*:-0 1 2 3 4 5 6}"
DPI="${DPI:-200}"
mkdir -p "$O/out" "$O/pic"
: > "$O/failed.txt"
one() {
  if [ ! -f "sheet$1.py" ]; then echo "$1 no sheet$1.py, skipped"; return 0; fi
  rm -f "$O/out/asar_a7_$1.SchDoc"
  if ! python -B "sheet$1.py" "$S" "$O/out" > "$O/log$1.txt" 2>&1; then echo "$1" >> "$O/failed.txt"; fi
  echo "$1 $(head -1 "$O/log$1.txt" | cut -c1-200)"
  if [ -f "$O/out/asar_a7_$1.SchDoc" ]; then python -B render.py "$O/out/asar_a7_$1.SchDoc" "$O/pic" --dpi "$DPI" > /dev/null; fi
}
set -- $N
while [ $# -gt 0 ]; do
  one "$1" &
  if [ $# -gt 1 ]; then one "$2" & shift; fi
  shift
  wait
done
rc=0
if [ -s "$O/failed.txt" ]; then echo "FAILED: sheet script(s) $(tr '\n' ' ' < "$O/failed.txt")- see $O/logN.txt"; rc=1; fi
python -B check.py "$O/out" "$S" --notes > "$O/check.txt" 2>&1 || rc=1
head -1 "$O/check.txt"
grep -E '^(HARD|RESULT)' "$O/check.txt"
n=0
for k in 0 1 2 3 4 5 6; do [ -f "$O/out/asar_a7_$k.SchDoc" ] && n=$((n + 1)); done
if [ "$n" -eq 7 ]; then
  python -B check.py --baseline "$S" "$O/baseline_orig.txt" > /dev/null &
  python -B check.py --baseline "$O/out" "$O/baseline_new.txt" > /dev/null &
  wait
  diff "$O/baseline_orig.txt" "$O/baseline_new.txt" > "$O/baseline.diff"
  other=$(grep '^[<>]' "$O/baseline.diff" | grep -v -E '^< +FRAME[1-7] \| DOCFIELD \| ' |
          grep -v -E '^[<>] (designators: |-- asar_a7_[0-6]\.SchDoc: )' | wc -l)
  frames=$(grep -c -E '^< +FRAME[1-7] \| DOCFIELD \| ' "$O/baseline.diff")
  if [ "$other" -eq 0 ]; then
    echo "baseline: same nets, pins and parts as the originals; removed: $frames title-block parts (FRAME1-FRAME7)"
  else
    echo "baseline: $other unexpected line(s), see $O/baseline.diff"; rc=1
  fi
  python -B ../../sch_netlist.py "$S" > "$O/netlist_orig.txt" &
  python -B ../../sch_netlist.py "$O/out" > "$O/netlist_new.txt" &
  wait
  if cmp -s "$O/netlist_orig.txt" "$O/netlist_new.txt"; then
    echo "sch_netlist: identical, $(wc -l < "$O/netlist_new.txt") nets"
  else
    echo "sch_netlist: DIFFERENT, see diff $O/netlist_orig.txt $O/netlist_new.txt"; rc=1
  fi
else
  echo "baseline and sch_netlist skipped: $n of 7 sheets built"
fi
exit $rc
