#!/usr/bin/env bash
# Full reproduction pipeline.  Every stage caches its results, so re-running is
# cheap and the numbers are bit-identical.
set -euo pipefail

PY=${PY:-/opt/aprl/venv/bin/python}
export PATH=${OPENROAD_DIR:-/opt/aprl/OpenROAD/build/bin}:$PATH
cd "$(dirname "$0")"
mkdir -p results

echo "=== 0. environment ==="
$PY - <<'EOF'
import json, os, platform, subprocess, sys
import numpy, scipy, torch
import synth
info = dict(python=sys.version.split()[0], platform=platform.platform(),
            numpy=numpy.__version__, scipy=scipy.__version__,
            torch=torch.__version__, cpu_count=os.cpu_count(),
            **synth.tool_versions())
try:
    info["verilator"] = subprocess.run(["verilator", "--version"],
                                       capture_output=True, text=True).stdout.strip()
except Exception as e:
    info["verilator"] = str(e)
json.dump(info, open("results/env.json", "w"), indent=1)
print(json.dumps(info, indent=1))
EOF

echo "=== 1. core correctness (exhaustive for n<=8) ==="
$PY test_core.py

echo "=== 2. characterise the 25 library cells in Nangate45 ==="
$PY ppa.py

echo "=== 3. simulator vs Verilator on the emitted netlist ==="
$PY validate.py

echo "=== 4. baselines: error (16-bit unsigned + 15-bit non-negative) and PPA ==="
$PY run_baselines.py --npairs 4194304

echo "=== 5. train (CPU only) ==="
$PY train.py --out runs/main --episodes "${EPISODES:-2560}" --ep-per-iter 32 \
   --nenv 16 --sim-pairs 65536 --synth-prob 0.06 --max-synth 300 --seed 0

echo "=== 6. query the policy over the budget grid, plus GA/random search ==="
$PY run_eval.py --run runs/main --nbudget 20 --samples 64 \
   --prefs ADP,PDP,AREA --search --search-budget 1200

echo "=== 7. re-verify the reported netlists with Verilator ==="
$PY verify_designs.py

echo "=== 8. applications: quality, then whole-system PPA ==="
$PY run_apps.py  --run runs/main
$PY run_apphw.py --run runs/main

echo "=== 9. ablations (matched compute) ==="
for v in ref no-cond no-42 no-mask no-drop; do
  flag=""; [ "$v" = "ref" ] || flag="--$v"
  $PY train.py --out "runs/abl-$v" --episodes "${ABL_EPISODES:-900}" \
      --ep-per-iter 30 --nenv 15 --sim-pairs 65536 --synth-prob 0.06 \
      --max-synth 120 --seed 0 $flag
  $PY run_eval.py --run "runs/abl-$v" --nbudget 10 --samples 24 \
      --prefs ADP --out "results/abl-$v.json"
done

echo "=== 10. tables, plot data and paper macros ==="
$PY gen_celltabs.py
$PY gen_numbers.py
echo "done -- now build the paper:  cd ../paper && pdflatex approx-rl"

echo "=== 11. journal version: exact references and the rule-based floor ==="
$PY run_p0.py
$PY gen_tcad.py
echo "done -- now build:  cd ../paper && pdflatex approx-rl-tcad"
