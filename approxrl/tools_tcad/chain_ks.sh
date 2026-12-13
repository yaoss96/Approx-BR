#!/bin/bash
# Samples-per-query study once seed 0's main evaluation has finished.
cd "D:/0906论文工程备份/Approx-RL/approxrl"
until grep -q "\[done\] sim-s0\|\[FAIL\] sim-s0" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_main.log" 2>/dev/null; do sleep 60; done
python -u "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/tools/queue_runner2.py" "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_ks.json" --parallel 1 > "C:/Users/Razer/AppData/Local/Temp/claude/D--0906-------Approx-RL/117b459f-3fe4-4494-932c-d59bcfe75377/scratchpad/tcad/queue/sim_ks.log" 2>&1
echo "chain ks done" >> runs/tcad/chain_post.log
