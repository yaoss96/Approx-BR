#!/bin/bash
# Gate-level power of the NSGA-II answers once the EvoApproxLib run has finished.
S="C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad"
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "designs in" runs/tcad/glp_evo.log 2>/dev/null; do sleep 60; done
python -u "$S/tcad/tools/run_glp_win.py" rows results/tcad/nsga2_s0.json results/tcad/nsga2_s1.json results/tcad/nsga2_s2.json > runs/tcad/glp_nsga.log 2>&1
echo "chain glp_nsga done" >> runs/tcad/chain_post.log
