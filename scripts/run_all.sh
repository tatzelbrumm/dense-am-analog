#!/usr/bin/env bash
# Rerun every simulation of this repository (steps 0, 2-9 of TASK.md).
# Needs: ngspice-47 on PATH, PDK_ROOT=/foss/pdks, PDK=ihp-sg13g2, python3 with numpy + matplotlib.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SPICEINIT="$PDK_ROOT/$PDK/libs.tech/ngspice/.spiceinit"
mkdir -p "$ROOT/sims/out" "$ROOT/report/fig"
echo "== step 0: smoke tests";  cp "$SPICEINIT" "$ROOT/sims/smoke/"
( cd "$ROOT/sims/smoke" && ngspice -b npn13G2_op.cir > ../out/smoke_npn13G2.log 2>&1 && ngspice -b nmos_op.cir > ../out/smoke_nmos.log 2>&1 )
cat "$ROOT/sims/out/smoke_npn13G2.txt" "$ROOT/sims/out/smoke_nmos.txt"
echo "== step 2: original netlist (expected to fail as-is) and ngspice version"
cp "$SPICEINIT" "$ROOT/sims/original/"; cp "$SPICEINIT" "$ROOT/sims/ngspice/"
( cd "$ROOT/sims/original" && ngspice -b single_neuron_appA3.cir > ../out/step2_original_asis.log 2>&1 || true )
( cd "$ROOT/sims/ngspice" && ngspice -b single_neuron_appA3_ngspice.cir > ../out/step2_ngspice.log 2>&1 )
cd "$ROOT/scripts"
echo "== step 9: SG13G2 LV MOS characterization"
cp "$SPICEINIT" "$ROOT/sims/step9/"; ( cd "$ROOT/sims/step9" && ngspice -b char_mos.cir > ../out/step9_char_mos.log 2>&1 )
for s in step3_c1_c2.py step4_c3.py step5_c4.py step6_c5.py step6_attr.py step7_c6.py step8_gbw.py step9_char.py step9_cmos.py; do
  if [ -f "$s" ]; then echo "== $s"; python3 "$s" > "$ROOT/sims/out/${s%.py}.stdout"; fi
done
echo "done: results in sims/out/, plots in report/fig/"
