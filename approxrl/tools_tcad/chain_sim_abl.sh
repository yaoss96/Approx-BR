#!/bin/bash
# Simulated-mask ablations once the rule power runs have freed their streams.
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "designs in" runs/tcad/glp_rules_a.log 2>/dev/null && grep -q "designs in" runs/tcad/glp_rules_b.log 2>/dev/null; do sleep 60; done
python -u "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools/queue_runner.py" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_abl.json" --parallel 2 > "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_abl.log" 2>&1
python -u "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools/queue_runner.py" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_abl_post.json" --parallel 1 > "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_abl_post.log" 2>&1
echo "chain sim_abl done" >> runs/tcad/chain_post.log
