#!/bin/bash
# Per-query time of the policy (revised protocol) and of the per-budget GA,
# measured back to back on the same four area-delay budgets, so that both
# see the same machine load, and the time of one exhaustive verification
# (time_exh.py, before any exhaustive pass could cache these designs).
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
T="$S/tcad/tools"
P1="$S/tcad/pairs/pairs_eval.bin"
P2="$S/tcad/pairs/pairs15_eval.bin"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
date
python -u "$T/run_eval_win.py" --run runs/tcad/sim08c_s0 --pairs "$P1" --pairs15 "$P2" \
    --nbudget 4 --eps-lo 0.001 --eps-hi 0.05 --samples 64 --prefs ADP --threads 2 \
    --seed 7 --query-mult 1.25 --topk 8 --out results/tcad/timing_rl.json \
    --designs runs/tcad/sim08c_s0/designs_timing
date
python -u "$T/time_exh.py" rl results/tcad/timing_rl.json@runs/tcad/sim08c_s0/designs_timing
date
python -u "$T/run_search_win.py" --algo ga --budget 1200 --seed 0 --pairs "$P1" \
    --pairs15 "$P2" --prefs ADP --ga-eps 0.001,0.003684,0.01357,0.05 \
    --mask sim --mask-slack 0.8 --cal-from runs/tcad/main_s0 \
    --out results/tcad/timing_ga.json
date
python -u "$T/time_exh.py" ga results/tcad/timing_ga.json@results/tcad/timing_ga_designs
date
echo "chain timing done"
